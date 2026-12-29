"""Short explanations for Equipment. These annotations never change the verdict."""
import re
from profiles import DATA, tag
import standouts

COLORS={'Exceptional':'#ffda88','Strong':'#79e5bf','Combo':'#79e5bf','Useful':'#a6cfff',
        'Low tier':'#ffab98','Mismatch':'#ffab98','Off target':'#d0b6ae','Verify':'#efc980'}
NAMES={'cast':'cast speed','speed':'attack speed','physical':'physical damage','hit':'attack damage',
       'element':'elemental damage','levels':'skill levels','critical':'crit','regen':'regeneration',
       'flat ES':'flat energy shield','increased ES':'increased energy shield','on-kill recovery':'on-kill recovery',
       'hybrid defence and life':'defence and life','projectiles':'extra projectiles'}
def name(m):
    if tag(m.group)=='resist':
        return m.group+' resistance'
    return NAMES.get(m.group,m.group)

def value(m):
    return re.sub(r'\([\d.]+[-–—][\d.]+\)','',
                  '\n'.join(x for x in m.raw.splitlines() if not x.startswith('{')))

def roles(r):
    targets=DATA['priorities'].get(r.profile,())
    tags=[tag(m.group) for m in r.mods]
    split=r.cls=='Rings' and 'cast' in tags and bool({'accuracy','speed','hit'}.intersection(tags))
    stacked=(r.profile=='Defence' and r.action=='Price-check' and tags.count('resist')>=3
             and tags.count('defence')>=2 and any(tag(m.group)=='defence' and m.tier in (1,2,3) for m in r.mods))
    amulet=r.cls=='Amulets' and r.action=='Price-check' and any(tag(m.group)=='levels' and m.tier in (1,2) for m in r.mods)
    def role(m):
        k=tag(m.group)
        if not r.parsed or not m.side or not m.tier or m.tier>15 or not targets:
            return 'Verify','Check the advanced description before deciding.'
        if (rule:=standouts.match(r,m)) and r.level<rule.unlock:
            return 'Verify','Below the natural item level for this modifier. Check its source.'
        if standouts.priority(r,m) or m.peak:
            if m.source!='game':
                return 'Verify','Possible top roll. Confirm the tier in game.'
            return 'Exceptional','Matches a standout roll for this item type. Check restrictions before investing.'
        if split and k in ('accuracy','speed','hit'):
            return 'Mismatch','This attack roll does not support cast speed.'
        if stacked and k in ('defence','resist'):
            return 'Combo','Local defences work with three resistances, even with lower individual tiers.'
        if amulet and (k in ('levels','spirit') or (k in ('resist','attribute','rarity','critical','cast') and m.tier<=2)):
            return 'Combo','Supports the skill-level combination on this amulet.'
        if m.tier>=4:
            return 'Low tier','T4 or below. Upgrading rarity keeps this roll.'
        if m.group=='?':
            return 'Verify','No matching roll family in this profile.'
        if k in targets or (r.cls=='Gloves' and k in ('critical','levels')) or (r.cls=='Rings' and k=='cast'):
            if m.tier<=2:
                return 'Strong','High tier for a desired stat. The other rolls still matter.'
            return 'Useful','Relevant to the profile, below the T1–T2 target.'
        return 'Off target','Outside the priorities for '+r.profile.lower()+'. A specialist build may still use it.'
    return [role(m) for m in r.mods]

def headline(r):
    why=r.reasons[0]
    if r.action in ('Review','Identify first','Excluded') or not r.mods or not r.parsed:
        return why
    pairs=list(zip(r.mods,roles(r)))
    if r.action=='Vendor':
        if 'Mismatch' in [role for _,(role,_) in pairs]:
            return 'Attack rolls and cast speed pull in different directions.'
        if why.startswith(('Base ','All ','No strong','Too few','T4 ','T5 ','T6 ','T7 ','T8 ')):
            return why
        weak=next((m for m,(role,_) in pairs if role in ('Low tier','Off target')),None)
        if weak:
            return f'T{weak.tier} {name(weak)} weakens the pairing.'
        return why
    if why.startswith('Stacked local'):
        return 'Local defences and three resistances work together.'
    if r.cls=='Amulets' and any(tag(m.group)=='levels' and m.tier in (1,2) for m in r.mods):
        if any(m.group=='spirit' for m in r.mods):
            return 'Skill levels and Spirit work together. Check the reservation breakpoint.'
        if any(role=='Combo' for _,(role,_) in pairs):
            support=[name(m) for m,(role,_) in pairs if role=='Combo' and tag(m.group)!='levels']
            if any('rarity of items' in x.lower() for x in r.extras):
                support.append('rarity')
            if support:
                return 'Skill levels with '+' + '.join(support[:3])+'.'
    if any(m.peak and m.source!='game' for m in r.mods):
        return 'Possible top roll. Confirm the tier with advanced item text.'
    if r.action=='Craft' and len(r.mods)==2 and all(role=='Strong' for _,(role,_) in pairs):
        return 'Strong pairing   ·   '+' + '.join(name(m) for m in r.mods)
    if any(role=='Exceptional' for _,(role,_) in pairs):
        m=next(m for m,(role,_) in pairs if role=='Exceptional')
        return 'Exceptional roll   ·   '+value(m).replace('\n','  +  ')
    if len(why)>72 or 'strong finished combination' in why:
        good=[name(m) for m,(role,_) in pairs if role in ('Strong','Combo','Useful')]
        if len(good)>=2:
            return 'Strong combination   ·   '+' + '.join(good[:3])
    return why

