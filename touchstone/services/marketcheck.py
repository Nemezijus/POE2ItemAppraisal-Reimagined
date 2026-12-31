"""Manual equipment comparison. No clipboard access, credentials or automatic retries."""
from touchstone.paths import DATA_DIR
import hashlib
import json
import math
import os
import re
import sqlite3
import time
from contextlib import closing
from email.utils import parsedate_to_datetime
from functools import lru_cache
from pathlib import Path
from urllib import request, error, parse
from touchstone.appraisal import evidence

API = 'https://www.pathofexile.com/api/trade2/'
STORE = Path(os.getenv('LOCALAPPDATA') or Path.home()) / 'Touchstone' / 'trade.sqlite'
TTL = 180


class TradeError(Exception):
    pass


@lru_cache(maxsize=1)
def mapping():
    table = {}
    for line in (DATA_DIR/'trade_stats.tsv').read_text('utf8').splitlines():
        scope, pattern, ids = line.split('\t')
        table[scope, pattern] = ids.split(',')
    return table


def options(item):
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
    rows = []
    for mod, (role, _) in zip(item.mods, evidence.roles(item)):
        for text in evidence.value(mod).splitlines():
            if not text.strip():
                continue
            numbers = re.findall(r'\d+(?:\.\d+)?', text)
            pattern = re.sub(r'\+?\d+(?:\.\d+)?', '#', text.lower().strip())
            ids = next((mapping()[s,pattern] for s in scopes if (s,pattern) in mapping()), [])
            minimum = ''
            if len(numbers) == 1:
                val = float(numbers[0])
                minimum = f'{val:g}' if val < 10 else str(math.floor(val * .9))
            rows.append((text, ids, minimum, role))
    return rows


def query(base, rarity, level, selected):
    if not base.strip() or len(base)>120 or rarity not in ('Normal','Magic','Rare'):
        raise TradeError('Check the base name and rarity.')
    types = {'rarity': {'option': rarity.lower()}}
    if level:
        if not re.fullmatch(r'[1-9]\d?|100', str(level)):
            raise TradeError('Use an item level from 1 to 100 or leave it blank.')
        types['ilvl'] = {'min':int(level)}
    groups = []
    for ids, minimum in selected:
        if minimum and not re.fullmatch(r'\d{1,6}(?:\.\d{1,3})?', minimum):
            raise TradeError('Enter a positive minimum or clear the field for any roll.')
        filters = [{'id':key, 'value':{'min':float(minimum)} if minimum else {}} for key in ids]
        groups.append({'type':'count','value':{'min':1},'filters':filters})
    return {'query':{'status':{'option':'available'}, 'type':base.strip(), 'stats':groups,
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
        return response.status, response.headers, response.read(2_000_000) if response.status == 200 else b''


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
        for key in ('explicitMods','craftedMods','fracturedMods','desecratedMods'):
            for line in item.get(key) or []:
                if isinstance(line, dict):
                    line = line.get('description')
                if isinstance(line, str):
                    mods.append(line)
        rows.append(dict(name=item.get('name') or item.get('typeLine',''), level=item.get('ilvl','?'),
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
                    raise TradeError(f'Cooldown • wait {max(1,math.ceil(row[0]-clock()))}s before another request.')
            def call(route, payload=None):
                guard('server')
                try:
                    code, headers, raw = transport(API+route,payload)
                except Exception as exc:
                    put('server',60)
                    raise TradeError('Connection failed. No retry scheduled. Wait a minute.') from exc
                wait = cooldown(code,headers,clock())
                if wait:
                    put('server',wait)
                if code != 200:
                    msg = {400:'Check league, base and selected stats.',401:'Sign-in required.',403:'Access denied.',
                           429:'Rate limited.'}.get(code,'Trade service unavailable.')
                    raise TradeError(f'HTTP {code} • {msg}' + (f' Wait {wait}s.' if wait else ''))
                return json.loads(raw)
            try:
                hit = db.execute('SELECT value FROM cache WHERE key=?',(key,)).fetchone()
                if hit:
                    return json.loads(hit[0]), True
                guard('server')
                guard('local')
                put('local',15)
                search = call('search/'+slug,data)
                ident = search['id']
                ids = search.get('result', [])[:10]
                if not isinstance(ids,list) or not all(re.fullmatch(r'[\w-]{1,1024}',s) for s in [ident,*ids]):
                    raise ValueError()
                result = dict(total=int(search.get('total',len(ids))),rows=[],at=clock(),
                              url=f'https://pathofexile2.com/trade/search/poe2/{slug}/{ident}')
                if ids:
                    batch = call('fetch/'+','.join(ids)+'?query='+ident)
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
