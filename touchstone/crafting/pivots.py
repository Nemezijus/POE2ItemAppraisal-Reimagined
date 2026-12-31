"""Advice for verified elemental attack / local critical chance weapon pairs."""
import re
from touchstone.appraisal.profiles import DATA
from touchstone.appraisal.standouts import POOLS, canonical

RECIPE='Elemental attack + crit'
HASTE='Greater Essence of Haste'
MELEE={'One Hand Swords','One Hand Axes','One Hand Maces','Two Hand Swords',
       'Two Hand Axes','Two Hand Maces','Spears','Quarterstaves','Daggers','Flails','Talismans'}
RANGED={'Bows','Crossbows','Traps'}
ELEMENTS=('fire','cold','lightning')

def text(m):
    return re.sub(r'\([\d.]+[-–—][\d.]+\)','',m.raw.splitlines()[-1]).strip().lower()

def qualifies(r):
    if (r.rarity!='Magic' or r.profile!='Martial' or canonical(r.cls) not in MELEE|RANGED
        or r.rank not in DATA['preferredRanks'] or r.level<DATA['minimumCraftLevel']
        or len(r.mods)!=2 or not all(m.source=='game' and m.strong for m in r.mods)):
        return False
    return (any(m.side=='Prefix' and re.fullmatch(r'\d+% increased elemental damage with attacks',text(m))
                and (m.tier!=1 or r.level>=81) for m in r.mods)
            and any(m.side=='Suffix' and re.fullmatch(r'\d+% increased critical hit chance',text(m)) for m in r.mods))

def speed(r):
    return (14,16) if canonical(r.cls) in RANGED else (23,25)

def valid_speed(r,m):
    low,high=speed(r)
    match=re.fullmatch(r'(\d+)% increased attack speed',text(m))
    return m.side=='Suffix' and match and low<=int(match[1])<=high

def ceiling(r):
    table=POOLS.get(canonical(r.cls).replace(' ','_'),[])
    caps=[]
    for element in ELEMENTS:
        rolls=[(l,d) for side,_,l,_,d in table if side=='P' and d.lower().startswith('adds ')
               and d.lower().endswith(' '+element+' damage') and '/' not in d]
        allowed=[row for row in rolls if row[0]<=r.level]
        if allowed:
            level,desc=max(allowed)
            caps.append(f'{element.title()}   '+desc[5:].split(' '+element.title())[0].replace('(','').replace(')',''))
    return '    ·    '.join(caps)

def family(m):
    if m.side!='Prefix' or not m.useful or m.source!='game':
        return ''
    return damage_type(m)

def damage_type(m):
    if m.group=='physical':
        return '% physical'
    if m.group=='hybrid physical':
        return 'hybrid physical'
    match=re.fullmatch(r'adds \d+ to \d+ (fire|cold|lightning|physical) damage',text(m))
    if match:
        return 'flat physical' if match[1]=='physical' else match[1]
    return ''

def goal(kind):
    if kind in ELEMENTS:
        return 'flat '+ ' or '.join(x for x in ELEMENTS if x!=kind)+' damage'
    if kind=='flat physical':
        return 'increased physical damage'
    if kind in ('% physical','hybrid physical'):
        return 'flat physical damage'
    return 'strong flat fire, cold or lightning damage'

def direction(kind):
    if kind in ELEMENTS:
        return 'Elemental   ·   '+kind.title()+' landed'
    if kind:
        return 'Pivot   ·   Physical damage'
    return 'Elemental damage'

def routes(r,kind='',suffix=False):
    lo,hi=speed(r)
    def attack(target):
        return [('Omen of Sinistral Exaltation','Activate to force a prefix. It cannot force the damage type.'),
                ('Greater Exalted Orb','Use once. Look for '+target+'. Copy the result before spending more.')]
    start=[(HASTE,f'Upgrade the magic weapon once. Keep both rolls and add {lo}–{hi}% attack speed.')]
    start+=attack(goal(''))
    if suffix:
        finish=[('Omen of Dextral Exaltation','Activate to force a suffix and preserve the last open prefix.'),
                ('Greater Exalted Orb','Try for critical damage bonus or useful utility. Stop after this roll.')]
    else:
        finish=attack(goal(kind) if kind else 'a second element or the physical counterpart to the first roll')
        finish.append(('Preserved Jawbone','Optional finish with one open suffix. Stop if the five-roll item is worth more unfinished.'))
    return {'Budget':start,'Premium':start+finish}

def evaluate(index,m,first,suffix):
    if index==0:
        return 'Attack speed secured. Keep both original rolls. A strong physical hit can change the plan.'
    if index==2 and suffix:
        return 'Finish here. The last prefix stays open. Compare as-is before spending more.'
    hit=family(m)
    if not hit:
        return 'Pause. No verified T1–T3 damage prefix. Stop by default. A prefix annulment can remove the original elemental roll.'
    if index==1:
        if hit in ELEMENTS:
            return 'Keep the '+hit+' roll. Aim for '+goal(hit)+' next. Compare elemental DPS before filling the last prefix.'
        return ('Pivot to '+goal(hit)+' only if the build uses physical damage or conversion. '
                'Elemental scaling alone does not boost unconverted physical damage. Otherwise sell as-is.')
    if first in ELEMENTS and hit in ELEMENTS and first!=hit:
        return 'Two elements landed. Compare elemental DPS and sell as-is if the open suffix adds value.'
    if {first,hit} in ({'flat physical','% physical'},{'flat physical','hybrid physical'}):
        return 'Physical pair secured. Check physical DPS and conversion before the optional suffix.'
    return 'Pause. Mixed damage types or overlapping scaling. Check actual build DPS before filling the suffix.'


# Only the final damage prefix is eligible. A cheap currency does not justify
# risking an existing roll or spending on the sixth slot.
LAST='Last prefix'
STOP='Damage slots exhausted'
CHECK='Compare finished damage'
ATTEMPT=[('Omen of Sinistral Exaltation','Activate once. Check that the prefix omen is active.'),
         ('Greater Exalted Orb','Use once, then copy the item. Do not spend on a suffix or a removal.')]
MAX_EX=30
MAX_DIV=0.10

def checkpoint(r):
    if (r.rarity!='Rare' or not r.parsed or r.profile!='Martial' or canonical(r.cls) not in MELEE|RANGED
        or r.limit!=3 or r.rank not in DATA['preferredRanks'] or r.level<DATA['minimumCraftLevel']
        or set(r.states)-{'Crafted'} or any(m.source!='game' or not m.tier or m.tier>15 for m in r.mods)):
        return None
    p=[m for m in r.mods if m.side=='Prefix']
    s=[m for m in r.mods if m.side=='Suffix']
    if len(p) not in (2,3) or len(s)!=2 or len(p)+len(s)!=len(r.mods):
        return None
    elemental=[m for m in p if m.strong and re.fullmatch(r'\d+% increased elemental damage with attacks',text(m))]
    crit=[m for m in s if m.strong and re.fullmatch(r'\d+% increased critical hit chance',text(m))]
    haste=[m for m in s if m.strong and re.fullmatch(r'\d+% increased attack speed',text(m))]
    if not (len(elemental)==len(crit)==len(haste)==1 and min(x.tier for x in elemental+crit+haste)==1):
        return None
    if elemental[0].tier==1 and r.level<81:
        return None
    if any(m.states for m in p+crit) or set(haste[0].states)-{'Crafted'}:
        return None
    damage=[m for m in p if m not in elemental]
    if not all(damage_type(m) for m in damage) or len(set(map(damage_type,damage)))!=len(damage):
        return None
    if len(p)==2:
        return LAST if damage[0].tier in (4,5) else None
    if all(m.tier>=4 for m in damage):
        return STOP
    if any(m.tier>=4 for m in damage):
        return CHECK
    return None

def last_goal(r):
    taken={damage_type(m) for m in r.mods if m.side=='Prefix'}
    elements=' or '.join(e for e in ELEMENTS if e not in taken)
    goal='T1–T3 flat '+elements+' damage'
    if taken & {'hybrid physical','% physical'}:
        goal+=' or flat physical damage'
    elif 'flat physical' in taken:
        goal+=' or increased physical damage'
    return goal

def budget(snapshot,limit,now):
    import math
    rates=snapshot.get('rates',{})
    amounts=[rates.get(k) for k,_ in ATTEMPT]
    divine=rates.get('Divine Orb')
    if not all(isinstance(v,(float,int)) and math.isfinite(v) and v>0 for v in amounts+[divine]):
        return False,'Pause. Missing exchange prices. Check Rates first.'
    amount=sum(amounts)
    cap=min(MAX_EX,MAX_DIV*divine,limit if limit is not None else MAX_EX)
    if not 0<=now-snapshot.get('hour',0)<=10800:
        return False,'Pause. Refresh Rates to check the last attempt.'
    if amount>cap:
        return False,f'Stop. {amount:.2f} ex exceeds the {cap:.2f} ex limit. Keep or sell as-is.'
    return True,f'{amount:.2f} ex / {amount/divine:.3f} div   ·   limit {cap:.2f} ex'

