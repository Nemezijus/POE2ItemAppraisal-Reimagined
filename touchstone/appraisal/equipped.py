"""Local equipped-gear evidence. Never a currency price or a roll probability."""
from touchstone.paths import DATA_DIR
import gzip,json,re
from functools import lru_cache
from dataclasses import dataclass
from touchstone.appraisal import natural
from touchstone.appraisal.standouts import canonical
from touchstone.appraisal.profiles import DATA

try:
    with gzip.open((DATA_DIR/'equipped.json.gz'),'rt',encoding='utf8') as f:
        DB=json.load(f)
except (OSError,ValueError,EOFError):
    DB={'classes':[],'pools':{}}
POOLS=DB['pools']
ALL='All ascendancies'
# A preservation preference, not a claim that no special craft exists.
def hard(k):
    return k[1:].startswith('# to level of all ') or k[1:] in (
        '# to spirit','#% increased spirit','#% increased movement speed',
        'bow attacks have #% surpassing chance to fire an additional projectile',
        'gain deflection rating equal to #% of evasion rating',
        '#% of armour also applies to elemental damage')

def utility(k):
    return k[1:].endswith((' resistance',' resistances')) or k[1:] in (
        '# to dexterity','# to intelligence','# to strength','# to accuracy rating')

@lru_cache(None)
def label(k):
    t=k[1:]
    names={'#% of armour also applies to elemental damage':'Armour vs elements',
           'gain deflection rating equal to #% of evasion rating':'Deflection',
           'bow attacks have #% surpassing chance to fire an additional projectile':'Extra projectile chance',
           '#% to all elemental resistances':'All elemental res',
           '#% increased critical hit chance for spells':'Spell crit chance',
           '#% more spell damage':'More spell damage'}
    if t in names:return names[t]
    t=t.replace('# to level of all ','+ ').replace(' skills',' levels').replace('energy shield','ES')
    t=t.replace('adds # to # ','Flat ').replace(' damage to attacks',' to attacks')
    t=t.replace('allies in your presence','Nearby allies').replace('critical hit chance','crit chance')
    t=t.replace('# to maximum ','Max ').replace('#% increased ','% ').replace('#% to ','').replace('# to ','+ ')
    t=t.replace('/','&').replace('#%','%').replace('+ spirit','Spirit')
    return t[:1].upper()+t[1:]

def pair_label(key):
    return '  ×  '.join(map(label,key.split('|')))

def pool_name(key):
    key,_,setno=key.partition('@')
    return key.replace('_str',' · Armour').replace('_dex',' · Evasion').replace('_int',' · ES').replace('_',' ')+('  /  Set '+setno if setno else '')

def pool_key(r):
    if not r or r.base.endswith('Fists of Stone'):return ''
    key=natural.key_for(r)
    if key not in POOLS and key in ('Gloves','Boots','Body_Armours','Helmets','Shields'):
        # Missing defence lines. Use a base only when it maps unambiguously.
        options=[k for k in guide_keys(r.cls) if k in POOLS and r.base in POOLS[k]['bases']]
        if len(options)==1:return options[0]
    return key

@lru_cache(None)
def families(key):
    lookup={}
    for (side,ids,t),rows in natural.families(key).items():
        name=side+t
        lookup[name]=(set(ids),sorted({x[0] for x in rows},reverse=True)) if name not in lookup else None
    return lookup

def effect(m):
    return m.side[:1]+natural.effect('\n'.join(x for x in m.raw.splitlines() if not x.startswith('{')))

def valid(r,m,fam):
    if not fam or not m.side or not m.tier or m.source!='game':return False
    ids,levels=fam
    if not 1<=m.tier<=len(levels) or levels[m.tier-1]>r.level:return False
    if effect(m)[1:].startswith('# to level of all '):
        # Do not treat a special +4 amulet as an ordinary +3 natural affix.
        values={natural.effect(desc):desc for (s,ids,t),rs in natural.families(pool_key(r)).items()
                if s+t==effect(m) for lvl,name,desc in rs if lvl==levels[m.tier-1]}
        desc=values.get(effect(m)[1:],'')
        if re.match(r'^\+\d+ to level',desc,re.I) and not m.raw.splitlines()[-1].startswith(desc.split()[0]+' '):return False
    if len(levels)==1 or m.tier==len(levels):return False
    return m.tier<=3 and 'Crafted' not in m.states

def strong(m,fam):
    return m.tier==1 or (m.tier==2 and len(fam[1])>=4)

def supported(pool,stat):
    return pool['n']>=20 and stat['plain']>=10 and stat.get('clean_high',0)>=5

def top_ascendancy(pool,stat):
    choices=[(n/(pool['den'][a]+15),n,a) for a,n in stat['by'].items() if n>=10 and pool['den'][a]>=20]
    if not choices:return None
    _,n,a=max(choices)
    return a,n,pool['den'][a]

def strongest(pool,stat):
    result=top_ascendancy(pool,stat)
    if not result:return ''
    name,n,total=result
    return f"{name} {n}/{total}"

@dataclass
class Signal:
    key:str
    rolls:dict
    match:str=''
    high:bool=False
    anchor:str=''
    @property
    def pool(self):
        return POOLS[self.key]
    @property
    def stat(self):
        return self.pool['stats'][self.match]
    @property
    def pair(self):
        return '|' in self.match
    @property
    def reliable(self):
        return self.pair and supported(self.pool,self.stat)
    def details(self,r):
        p=self.pool
        lines=[]
        if self.high:
            lines.append('HIGH VALUE  ·  Check comparable listings before spending.')
        if self.match:
            x=self.stat
            lines.append(f"{pair_label(self.match)}  ·  {x['n']}/{p['n']} rare wearers")
            lines.append(('Both T1–2' if self.pair else 'T1–2')+f" on {x['high']}  ·  {x['plain']} without mirrors or extra pools")
            group=strongest(p,x)
            if group:lines.append('Build fit  ·  '+group)
            if x['skill']:lines.append('Most frequent first skill  ·  '+x['skill'][0]+' ('+str(x['skill'][1])+')')
            if not supported(p,x):lines.append('Limited evidence. Do not spend on this signal alone.')
        base=p['bases'].get(r.base,0)
        if self.anchor:
            lines.append('Preserve '+label(self.anchor)+' first. A resistance is easier to add on eligible magic gear.')
        lines.append(f"{r.base}  ·  {base}/{p['items']} rare items in this pool. Equipped use only, no sale prices.")
        return '\n'.join(lines)
    def brief(self):
        if not self.match:return ''
        return f"{pair_label(self.match)}  ·  {self.stat['n']}/{self.pool['n']} rare wearers"
    def targets(self,r,side='',upgrade=False,floor=0):
        if not self.match or not supported(self.pool,self.stat):return []
        if r.rarity=='Rare' and (not self.pair or r.limit!=3):return []
        if r.rarity=='Magic' and len(r.mods)==2 and not self.pair:return []
        lookup=families(self.key)
        blocked={i for m in r.mods for i in m.pool_ids}
        for m in r.mods:
            f=lookup.get(effect(m))
            if f:blocked.update(f[0])
        cap=3 if upgrade else r.limit
        options=[]
        for k,n in self.stat['extra'].items():
            f=lookup.get(k)
            if not f or f[0]&blocked or not any(floor<=lvl<=r.level for lvl in f[1]) or (side and side[0]!=k[0]):continue
            if any(k==effect(m) for m in r.mods):continue
            if r.cls=='Rings' and any(m.group=='cast' for m in r.mods) and 'to attacks' in k:continue
            if sum(m.side.startswith(k[0]) for m in r.mods)>=cap:continue
            if n<5 or n<self.stat['items']*.08:continue
            # A normal roll table cannot guarantee an essence or reveal outcome.
            options.append((n*(1.4 if hard(k) else .85 if utility(k) else 1),k,n))
        return sorted(options,reverse=True)

def evaluate(r):
    key=pool_key(r)
    if not r or not r.parsed or key not in POOLS or r.rarity not in ('Magic','Rare') or not r.mods:return None
    if any(not m.side for m in r.mods) or any(sum(m.side==s for m in r.mods)>r.limit for s in ('Prefix','Suffix')):return None
    if r.rarity=='Magic' and r.restricted:return None
    p=POOLS[key];lookup=families(key)
    rolls={effect(m):m for m in r.mods if valid(r,m,lookup.get(effect(m)))}
    if not rolls:return None
    sig=Signal(key,rolls)
    hits=[]
    for a,m in rolls.items():
        for b,v in rolls.items():
            if not a.startswith('P') or not b.startswith('S') or lookup[a][0]&lookup[b][0]:continue
            pair=a+'|'+b
            x=p['stats'].get(pair)
            if not x:continue
            anchor=next((k for k in (a,b) if hard(k) and 'Desecrated' not in rolls[k].states and strong(rolls[k],lookup[k])), '')
            quality=sum(strong(rolls[k],lookup[k]) for k in (a,b))
            two_anchors=hard(a) and hard(b)
            excellent=bool(anchor and supported(p,x) and (
                (r.rarity=='Magic' and (quality==2 or (two_anchors and max(m.tier,v.tier)<=2))) or
                (r.rarity=='Rare' and (quality==2 or (hard(a) and hard(b) and len(rolls)>=3)) and
                 (len(rolls)>=3 or (hard(a) and hard(b))))))
            score=(excellent,supported(p,x),bool(anchor),quality,
                   x['plain']*(.7 if utility(b) else 1))
            hits.append((score,pair,anchor))
    if hits:
        score,sig.match,sig.anchor=max(hits)
        sig.high=score[0]
    else:
        singles=[k for k in rolls if k in p['stats'] and hard(k) and strong(rolls[k],lookup[k])]
        if singles:
            sig.match=sig.anchor=max(singles,key=lambda k:p['stats'][k]['plain'])
            sig.high=(r.rarity=='Magic' and len(r.mods)==1 and rolls[sig.anchor].tier==1
                      and supported(p,sig.stat) and (sig.anchor[1:].startswith('# to level of') or
                      sig.anchor[1:] in ('# to spirit','#% increased movement speed','#% increased spirit')))
    if not sig.match:return None
    if r.rarity=='Magic' and (r.level<DATA['minimumCraftLevel'] or r.rank not in DATA['preferredRanks']):
        sig.high=False
    if r.rarity=='Rare' and sig.high and sig.pair and not all(hard(k) for k in sig.match.split('|')):
        # A third useful roll should actually support the pair on this pool.
        sig.high=any(sig.stat['extra'].get(k,0)>=5 for k in rolls if k not in sig.match.split('|'))
    if r.action=='Review' or any(m.source!='game' or m.group=='?' or not m.tier for m in r.mods):sig.high=False
    return sig

def apply(r):
    sig=evaluate(r)
    r.equipped=sig
    if not sig:return r
    if sig.high and r.rarity=='Magic' and r.action=='Price-check' and sig.reliable and not r.restricted:
        r.finish('Keep',sig.brief(),'Compare the magic base before upgrading. Keep both rolls.')
    if r.action!='Vendor':return r
    if r.restricted:
        if sig.high and r.rarity=='Rare' and set(r.states)<=set(('Corrupted','Sanctified','Fractured','Desecrated','Crafted')):
            r.finish('Price-check',sig.brief(),'Compare the finished item as-is. Check its restrictions.')
        else:sig.high=False
        return r
    if sig.high and not sig.pair:
        return r.finish('Price-check',sig.brief(),'Compare the single roll before investing.')
    if not sig.reliable:return r
    # Extra evidence can save a drop for comparison, never authorize spending by itself.
    if sig.high or (r.rarity=='Magic' and r.rank in DATA['preferredRanks'] and
        r.level>=DATA['minimumCraftLevel'] and len(sig.rolls)==2 and
        all(m.strong for m in sig.rolls.values()) and not any(utility(k) for k in sig.rolls)
        and sig.stat['clean_high']>=20):
        r.steps=[]
        r.finish('Price-check',sig.brief(),'Compare as-is. Equipped frequency does not establish profit.')
    return r


def guidance(r,side='',upgrade=False,floor=0):
    sig=getattr(r,'equipped',None)
    if not sig or not sig.match or set(r.states)-{'Crafted','Fractured'}:return ''
    options=sig.targets(r,side,upgrade,floor)
    if not options:return ''
    _,k,n=options[0]
    return f"{'Prefix' if k[0]=='P' else 'Suffix'} · {label(k)}  ({n}/{sig.stat['items']} matching items)"

def pivot(previous,r):
    """Only acknowledge a newly completed, supported pair. Never clear a safety pause."""
    sig=getattr(r,'equipped',None)
    old=getattr(previous,'equipped',None)
    if not sig or not sig.reliable or (old and old.match==sig.match):return ''
    if r.rarity!='Rare' or len(r.mods)>=6 or set(r.states)-{'Crafted'}:return ''
    if not any(k not in {effect(m) for m in previous.mods} for k in sig.match.split('|')):return ''
    if not any(hard(k) or not utility(k) and k.startswith('S') for k in sig.match.split('|')):return ''
    if old and old.match and old.match.split('|')[-1]==sig.match.split('|')[-1] and not hard(sig.match.split('|')[0]):
        return ''
    if any(not m.useful for k,m in sig.rolls.items() if k in sig.match.split('|')):return ''
    return 'Pivot option · '+sig.brief()

def plan_line(view,r,prior=None,side='',allow=True,floor=0):
    sig=getattr(r,'equipped',None)
    if not sig or not sig.match:return
    change=pivot(prior,r) if prior else ''
    view.line(change or 'Equipped  ·  '+sig.brief(),'green' if change else 'detail')
    if allow and (not r.restricted or set(r.states)=={'Crafted'}):
        goal=guidance(r,side,r.rarity=='Magic' and len(r.mods)==2,floor)
        if goal:view.line('Build target  ·  '+goal,'material')

def guide_keys(cls):
    name=canonical(cls).replace(' ','_')
    if name=='Shields':return ['Tower_Shields','Crest_Shields','Bucklers','Targes']
    return sorted([k for k in POOLS if '@' not in k and (k==name or k.startswith(name+'_'))],
                  key=lambda k:-POOLS[k]['n'])

@lru_cache(maxsize=2048)
def leaders(key,asc=ALL):
    p=POOLS.get(key)
    if not p:return ()
    total=p['n'] if asc==ALL else p['den'].get(asc,0)
    ranks=[]
    for pair,x in p['stats'].items():
        if '|' not in pair:continue
        n=x['n'] if asc==ALL else x['by'].get(asc,0)
        if not n:continue
        ranks.append((n,pair))
    return tuple((pair,n,total) for n,pair in sorted(ranks,key=lambda t:(-t[0],t[1])))

def guide_rows(cls,current,asc,expanded,terms):
    keys=guide_keys(cls)
    active=pool_key(current)
    if active in keys:keys.remove(active);keys.insert(0,active)
    out=[]
    for key in keys:
        for table in (key,key+'@II') if expanded else (key,):
            p=POOLS.get(table)
            if not p:continue
            entries=leaders(table,asc)
            if terms:
                entries=[x for x in entries if all(t in (cls+' '+pool_name(table)+' '+pair_label(x[0])+' '+x[0]+' '+asc).casefold() for t in terms)]
            if not entries:continue
            title=pool_name(table)
            if asc==ALL:
                title+=f"   ·   {p['items']}/{p['total']} items rare"
                if expanded and p['bases']:
                    top=next(iter(p['bases']))
                    title+=f"   ·   {top} ×{p['bases'][top]}"
            out.append((title,'refsection'))
            # Surface one hard-to-replace pair even when similar resistances fill the first rows.
            subset=entries[:5 if expanded else 2]
            anchor=next((x for x in entries if any(hard(k) for k in x[0].split('|')) and x[1]>=10),None)
            if anchor and anchor not in subset:subset=(*subset,anchor)
            for pair,n,total in subset:
                x=p['stats'][pair]
                signal=any(hard(k) for k in pair.split('|'))
                reliable=n>=10 and total>=20 and supported(p,x)
                prefix='◆  ' if signal and reliable else ''
                count=f'{n}/{total}'
                if asc==ALL:count+=f"  ·  {x['high']} both T1–2"
                if not reliable:count+='  ·  Limited'
                out.append((prefix+pair_label(pair)+'    '+count,'refmatch' if signal and reliable else 'refquiet'))
                if expanded and asc==ALL and strongest(p,x):
                    out.append((strongest(p,x)+f"   ·   {x['plain']} without mirrors or extra pools",'refprefix'))
            if not expanded:return out
    return out

