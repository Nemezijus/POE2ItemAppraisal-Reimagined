"""Advice for verified elemental attack / local critical chance weapon pairs."""
import re
from profiles import DATA
from standouts import POOLS, canonical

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
        or len(r.mods)!=2 or not all(m.source=='game' and m.tier in (1,2) for m in r.mods)):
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
    if m.side!='Prefix' or m.tier not in (1,2,3) or m.source!='game':
        return ''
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

