"""Manual equipment comparison. No clipboard access, credentials or automatic retries."""
from touchstone.paths import DATA_DIR
import hashlib
import json
import math
import os
import re
import sqlite3
import time
from http.client import HTTPException
from contextlib import closing
from email.utils import parsedate_to_datetime
from functools import lru_cache
from pathlib import Path
from urllib import request, error, parse
from touchstone.appraisal import evidence

API = 'https://www.pathofexile.com/api/trade2/'
STORE = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'Touchstone' / 'trade.sqlite'
TTL = 180
LOCAL_WAIT = 5
# Conservative cutoff for expanding anonymous searches, not a published API limit.
EXPANDED_FILTER_BUDGET = 7


class TradeError(Exception):
    def __init__(self, message, hint='', *, heading='', url=None):
        super().__init__(message)
        self.heading = heading or message
        self.hint = hint
        self.url = url


def rejection_reason(raw):
    """Only show a short JSON message, never arbitrary HTML or response metadata."""
    try:
        payload = json.loads(raw)
    except (ValueError,TypeError,RecursionError):
        return ''
    value = payload.get('error',payload) if isinstance(payload,dict) else None
    if isinstance(value,dict):
        value = value.get('message')
    if not isinstance(value,str) or '<' in value or '>' in value:
        return ''
    return ' '.join(''.join(c if c.isprintable() else ' ' for c in value).split())[:180]


def http_failure(code, raw, fetching, filtered):
    stage = 'Listing fetch' if fetching else 'Search'
    reason = rejection_reason(raw)
    if code == 400 and not fetching:
        title = 'Search rejected'
        if 'too complex' in reason.lower():
            hint = 'Each affix can use several trade filters. Uncheck one affix and search again.'
        elif 'league' in reason.lower():
            hint = 'Check that the selected league is still active on the trade site.'
        elif filtered:
            hint = 'Uncheck the affixes and search again. If that works, add them back one at a time.'
        else:
            hint = 'Check the base spelling and league against the trade site.'
    elif code == 429:
        title, hint = 'Trade request limit reached', 'Wait for the Search countdown to finish.'
    elif code in (401,403):
        title, hint = 'Trade access denied', 'Open the trade site in your browser and check whether it requires sign-in.'
    elif code in (408,504):
        title, hint = 'Trade request timed out', 'Try again after the countdown.'
    elif code >= 500:
        title, hint = 'Trade service error', 'Try again later. Your filters may be fine.'
    elif fetching:
        title, hint = 'Listing details unavailable', 'Open the search on trade. Some listings may have expired.'
    elif code == 404:
        title, hint = 'Trade search address unavailable', 'Check that the league is still available on the trade site.'
    else:
        title, hint = 'Search failed', 'Check the trade site in your browser before trying again.'
    if reason:
        hint = 'Trade site reported “'+reason+'”\n'+hint
    elif code == 400 and not fetching:
        hint = 'The trade site did not specify why. The match count is unknown.\n'+hint
    return TradeError(f'{stage}   HTTP {code}   {title}',hint,heading=f'{title}  (HTTP {code})')


@lru_cache(maxsize=1)
def mapping():
    table = {}
    for line in (DATA_DIR/'trade_stats.tsv').read_text('utf8').splitlines():
        scope, pattern, ids = line.split('\t')
        table[scope, pattern] = ids.split(',')
    return table


def stat_ids(item,pattern,states=()):
    cls = item.cls
    focus = cls in ('Focuses', 'Foci')
    kind = {'Foci':'Focus', 'Focuses':'Focus', 'Staves':'Staff', 'Scepters':'Sceptre'}.get(cls, cls.removesuffix('s'))
    scopes = [cls, kind]
    if item.profile in ('Martial', 'Minions', 'Caster') and not focus:
        scopes.append('WEAPON')
    if item.profile in ('Defence','Mobility','Attack gloves','Block') or focus:
        scopes.append('ARMOUR')
    if item.profile == 'Block':
        scopes.append('Shield')
    scopes.append('*')
    ids = next((mapping()[s,pattern] for s in scopes if (s,pattern) in mapping()), [])
    for state in (*states,'Explicit'):
        prefix = state.lower()+'.'
        if any(key.startswith(prefix) for key in ids):
            return sorted(ids,key=lambda key:not key.startswith(prefix))
    return ids


def compact_search(selections):
    return sum(len(ids) for ids in selections) > EXPANDED_FILTER_BUDGET


def preferred_ids(ids):
    # Keep alternative IDs for the same source together, e.g. two explicit stats.
    source = ids[0].partition('.')[0]
    return [key for key in ids if key.partition('.')[0] == source]


def options(item):
    rows = []
    for mod, (role, _) in zip(item.mods, evidence.roles(item)):
        for text in evidence.value(mod).splitlines():
            if not text.strip():
                continue
            numbers = re.findall(r'\d+(?:\.\d+)?', text)
            pattern = re.sub(r'\+?\d+(?:\.\d+)?', '#', text.lower().strip())
            ids = stat_ids(item,pattern,mod.states)
            minimum = ''
            if len(numbers) == 1:
                val = float(numbers[0])
                minimum = f'{val:g}' if val < 10 else str(math.floor(val * .9))
            rows.append((text, ids, minimum, role))
    return rows


def query(base, rarity, level, selected, *, any_ring=False):
    if not base.strip() or len(base)>120 or rarity not in ('Normal','Magic','Rare'):
        raise TradeError('Check the base name and rarity.')
    types = {'rarity': {'option': rarity.lower()}}
    if level:
        if not re.fullmatch(r'[1-9]\d?|100', str(level)):
            raise TradeError('Use an item level from 1 to 100 or leave it blank.')
        types['ilvl'] = {'min':int(level)}
    selected = list(selected)
    compact = compact_search(row[0] for row in selected)
    groups = []
    required = []
    for ids, minimum, *upper in selected:
        if not ids:
            raise TradeError('A selected affix has no trade filter.')
        if compact:
            ids = preferred_ids(ids)
        maximum=upper[0] if upper else ''
        if minimum and not re.fullmatch(r'\d{1,6}(?:\.\d{1,3})?', minimum):
            raise TradeError('Enter a positive minimum or clear the field for any roll.')
        if maximum and not re.fullmatch(r'\d{1,6}(?:\.\d{1,3})?',maximum):
            raise TradeError('Enter a numeric maximum or leave it blank.')
        bounds={k:float(v) for k,v in [('min',minimum),('max',maximum)] if v}
        if len(bounds)==2 and bounds['min']>bounds['max']:
            raise TradeError('A minimum is higher than its maximum.')
        filters = [{'id':key, 'value':bounds} for key in ids]
        if compact and len(filters)==1:
            required.extend(filters)
        else:
            groups.append({'type':'count','value':{'min':1},'filters':filters})
    if required:
        groups.insert(0,{'type':'and','filters':required})
    if any_ring:
        types['category']={'option':'accessory.ring'}
    base_filter={} if any_ring else {'type':base.strip()}
    return {'query':{'status':{'option':'available'}, **base_filter, 'stats':groups,
                     'filters':{'type_filters':{'filters':types}}}, 'sort':{'price':'asc'}}


def cooldown(status, headers, now):
    h = {k.lower():v for k,v in headers.items()}
    wait = 60 if status == 429 else 300 if status in (401,403) else 0
    retry = h.get('retry-after','').strip()
    if retry:
        try:
            delay = int(retry) if retry.isdigit() else parsedate_to_datetime(retry).timestamp()-now
            wait = max(wait, math.ceil(delay)+1)
        except (ValueError,TypeError,OverflowError):
            wait = max(wait, 300)
    rules = h.get('x-rate-limit-rules','').lower().split(',')
    for rule in rules:
        if not rule.strip():
            continue
        key = 'x-rate-limit-'+rule.strip()
        try:
            limits = {}
            for part in h[key].split(','):
                cap, period, penalty = map(int,part.split(':'))
                limits[period] = cap
            for part in h[key+'-state'].split(','):
                used, period, restricted = map(int,part.split(':'))
                # Leave headroom for traffic outside Touchstone.
                cap = limits.pop(period)
                if restricted or used >= max(1,cap-1):
                    wait = max(wait, period+1, restricted+1)
            if limits:
                wait = max(wait, max(limits)+1)
        except (KeyError,ValueError):
            wait = max(wait,300)
    return wait


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def send(url, data):
    req = request.Request(url, data, headers={'User-Agent':'Touchstone/1.0 (manual item comparison)',
                                             'Accept':'application/json','Content-Type':'application/json'})
    try:
        response = request.build_opener(NoRedirect).open(req, timeout=10)
    except error.HTTPError as exc:
        response = exc
    with response:
        if response.status == 200:
            return response.status, response.headers, response.read(2_000_000)
        try:
            reason = response.read(8192)
        except (OSError,HTTPException):
            reason = b''
        return response.status, response.headers, reason


def remaining(path=STORE,clock=time.time):
    """Read both shared deadlines without making a trade request or creating a cache."""
    if not path.is_file():return 0
    try:
        with closing(sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True,timeout=0)) as db:
            until=db.execute("SELECT MAX(expires) FROM cache WHERE key IN ('server','local')").fetchone()[0]
            return max(0,math.ceil((until or 0)-clock()))
    except sqlite3.Error:
        return 0  # check() still enforces the transaction lock and deadlines.


def clean(text):
    return re.sub(r'\[([^\[\]]+)\]',lambda m:m[1].split('|')[-1],text).strip()


def stat(text):
    text=clean(text).casefold()
    number=r'[+-]?\d+(?:\.\d+)?'
    return ' '.join(re.sub(number,'#',text).split()),tuple(map(float,re.findall(number,text)))


def compare(text,original):
    key,values=stat(text)
    prior=original.get(key)
    if not values or not prior or len(prior)!=len(values):return '—'
    if values==prior:return '='
    # Compare added damage by its average. Don't order unrelated multi-stat effects.
    if len(values)>1 and not (len(values)==2 and '# to #' in key):return '—'
    return '↑' if sum(values)>sum(prior) else '↓' if sum(values)<sum(prior) else '='


def listings(records):
    rows = []
    for rec in records[:10]:
        if not rec:
            continue
        item, listing = rec['item'], rec['listing']
        price = listing.get('price')
        if not price or not price.get('currency') or not isinstance(price.get('amount'),(int,float)):
            continue
        mods = []
        states = []
        for key in ('explicitMods','craftedMods','fracturedMods','desecratedMods'):
            for line in item.get(key) or []:
                if isinstance(line, dict):
                    line = line.get('description')
                if isinstance(line, str):
                    for part in line.splitlines():
                        if part.strip():
                            mods.append(clean(part))
                            states.append(key.removesuffix('Mods').title() if key!='explicitMods' else '')
        extended=item.get('extended')
        groups=extended.get('mods',{}) if isinstance(extended,dict) else {}
        metadata=[(str(m.get('name') or ''),str(m.get('tier') or ''))
                  for group in ('explicit','crafted','fractured','desecrated')
                  for m in (groups.get(group) or []) if isinstance(m,dict)] if isinstance(groups,dict) else []
        rows.append(dict(metadata=metadata,states=states,scaled=bool(item.get('sanctified') or item.get('quality') or
                         any('Quality (' in p.get('name','') for p in (item.get('properties') or []) if isinstance(p,dict))),
                         name=clean(item.get('name') or item.get('typeLine','')),
                         base=clean(item.get('baseType') or item.get('typeLine','')), level=item.get('ilvl','?'),
                         price=f"{price['amount']:g} {price['currency']}", mods=mods,
                         date=listing.get('indexed','')[:10], corrupted=bool(item.get('corrupted'))))
    return rows


def check(league, body, path=STORE, transport=send, clock=time.time):
    if not re.fullmatch(r"[\w \-'.()]{1,80}",league) or not any(c.isalnum() for c in league):
        raise TradeError('Enter your trade league.')
    slug = parse.quote(league,safe='')
    data = json.dumps(body,sort_keys=True).encode()
    key = hashlib.sha256(slug.encode()+data).hexdigest()
    try:
        path.parent.mkdir(parents=True,exist_ok=True)
        with closing(sqlite3.connect(path,timeout=0)) as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS cache (key TEXT PRIMARY KEY, expires REAL, value TEXT)')
            db.execute('DELETE FROM cache WHERE expires<=?',(clock(),))
            def put(k, seconds, value=None):
                db.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?)',(k,clock()+seconds,json.dumps(value)))
            def guard(k):
                row = db.execute('SELECT expires FROM cache WHERE key=?',(k,)).fetchone()
                if row:
                    raise TradeError(f'Cooldown   wait {max(1,math.ceil(row[0]-clock()))}s before another request.')
            def call(route, payload=None):
                guard('server')
                try:
                    code, headers, raw = transport(API+route,payload)
                except (OSError,HTTPException) as exc:
                    put('server',60)
                    timed_out = isinstance(getattr(exc,'reason',exc),TimeoutError)
                    raise TradeError('Connection timed out' if timed_out else 'Connection failed',
                                     'No complete response from the trade site. Check your connection and try again after the countdown.') from exc
                wait = cooldown(code,headers,clock())
                if wait:
                    put('server',wait)
                if code != 200:
                    raise http_failure(code,raw,payload is None,bool(body.get('query',{}).get('stats')))
                parsed = json.loads(raw)
                if not isinstance(parsed,dict) or 'error' in parsed or not isinstance(parsed.get('result'),list):
                    raise ValueError()
                return parsed
            try:
                hit = db.execute('SELECT value FROM cache WHERE key=?',(key,)).fetchone()
                if hit:
                    return json.loads(hit[0]), True
                guard('server')
                guard('local')
                put('local',LOCAL_WAIT)
                search = call('search/'+slug,data)
                ident = search['id']
                ids = search.get('result', [])[:10]
                if not isinstance(ids,list) or not all(re.fullmatch(r'[\w-]{1,1024}',s) for s in [ident,*ids]):
                    raise ValueError()
                result = dict(total=int(search.get('total',len(ids))),rows=[],at=clock(),
                              url=f'https://pathofexile2.com/trade/search/poe2/{slug}/{ident}')
                if ids:
                    try:
                        batch = call('fetch/'+','.join(ids)+'?query='+ident)
                    except TradeError as exc:
                        exc.url = result['url']
                        exc.hint = f"{result['total']:,} matched, but listing details could not load.\n"+exc.hint
                        raise
                    result['rows'] = listings(batch['result'])
                put(key,TTL,result)
                return result, False
            except (ValueError,TypeError,KeyError,AttributeError,IndexError) as exc:
                put('local',60)
                raise TradeError('Unexpected trade response. Check the league or use the trade site.') from exc
            finally:
                db.commit()  # Persist cooldowns even on a failed search or fetch.
    except (sqlite3.Error,OSError) as exc:
        raise TradeError('Shared market cache busy or unavailable. Try again later.') from exc
