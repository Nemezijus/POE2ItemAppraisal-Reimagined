"""Short explanations for Equipment. These annotations never change the verdict."""
from touchstone.appraisal import equipped
import re
from touchstone.appraisal.profiles import DATA, tag
from touchstone.appraisal import standouts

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
             and tags.count('defence')>=2 and any(tag(m.group)=='defence' and m.useful for m in r.mods))
    amulet=r.cls=='Amulets' and r.action=='Price-check' and any(tag(m.group)=='levels' and m.useful and m.tier<=2 for m in r.mods)
    def role(m):
        k=tag(m.group)
        if r.profile=='Passive' and m.tier_count==1 and not m.tier and m.side:
            return ('Useful','Untiered jewel effect that fits the profile.') if k in targets else (
                'Off target','Untiered jewel effect outside the profile.')
        if not r.parsed or not m.side or not m.tier or m.tier>15 or not targets:
            return 'Verify','Check the advanced description before deciding.'
        if (rule:=standouts.match(r,m)) and r.level<rule.unlock:
            return 'Verify','Below the natural item level for this modifier. Check its source.'
        sig=r.equipped
        if sig and sig.high and equipped.effect(m)==sig.anchor:
            return 'Exceptional','Preserve this hard-to-replace roll. Check comparable gear before spending.'
        if standouts.priority(r,m) or m.peak:
            if m.source!='game':
                return 'Verify','Possible top roll. Confirm the tier in game.'
            return 'Exceptional','Matches a standout roll for this item type. Check restrictions before investing.'
        if split and k in ('accuracy','speed','hit'):
            return 'Mismatch','This attack roll does not support cast speed.'
        if sig and sig.reliable and equipped.effect(m) in sig.match.split('|') and m.useful:
            return 'Combo',sig.brief()
        if stacked and k in ('defence','resist'):
            return 'Combo','Local defences work with three resistances, even with lower individual tiers.'
        if amulet and (k in ('levels','spirit') or (k in ('resist','attribute','rarity','critical','cast') and m.strong)):
            return 'Combo','Supports the skill-level combination on this amulet.'
        if m.bottom:
            return 'Low tier',f'{m.tier_text} is the lowest natural tier for this modifier.'
        if m.tier>=4:
            return 'Low tier','T4 or below. Upgrading rarity keeps this roll.'
        if m.group=='?':
            return 'Verify','No matching roll family in this profile.'
        if k in targets or (r.cls=='Gloves' and k in ('critical','levels')) or (r.cls=='Rings' and k=='cast'):
            if m.strong:
                return 'Strong','High tier for a desired stat. The other rolls still matter.'
            if m.tier_count==1:
                return 'Useful','Only one natural tier. Judge this roll by its effect and value.'
            return 'Useful','Relevant to this profile, below the strong roll threshold.'
        return 'Off target','Outside the priorities for '+r.profile.lower()+'. A specialist build may still use it.'
    return [role(m) for m in r.mods]

def plain_name(m):
    if m.group=='allies':
        text=value(m).lower()
        if 'regenerate' in text:return 'ally life regeneration' if 'life' in text else 'ally regeneration'
        if 'damage' in text:return 'ally damage'
        return 'ally bonus'
    return {'increased ES':'increased energy shield','flat ES':'energy shield',
            'physical':'physical damage','physical attack':'physical attack damage',
            'movement':'movement speed','cast':'cast speed','speed':'attack speed',
            'critical':'critical chance','element':'elemental damage'}.get(m.group,name(m))

def headline(r):
    """Explain a decision without changing the engine's eligibility or spending rules."""
    why=r.reasons[0]
    if not r.parsed or r.action in ('Review','Identify first','Excluded','Keep — Chance base'):
        return why
    if r.rarity=='Normal':
        if r.action=='Vendor':
            return f'Rank {r.rank} base. Save your crafting orbs for a better base.'
        if r.action=='Craft':
            return f'Rank {r.rank} base at item level {r.level}. Try one transmutation and check the first roll.'
        return why
    if not r.mods:return why
    if r.action=='Vendor':
        if 'lowest tier in its family' in why:return why
        if why.startswith('Base ') and r.rank in ('C','D','E'):
            return f'Rank {r.rank} base. The current rolls are too weak to justify an upgrade.'
        if (r.profile=='Defence' and r.rarity=='Rare' and
                sum(m.side=='Suffix' for m in r.mods)==r.limit and
                any(m.group=='life' and m.strong for m in r.mods) and
                any(tag(m.group)=='defence' and m.strong for m in r.mods) and
                not any(tag(m.group)=='resist' for m in r.mods)):
            return 'Strong life and defence, but all suffixes are full and none adds resistance.'
        if len(r.mods)==1:
            m=r.mods[0]
            if m.group=='allies' and r.cls=='Sceptres' and 'regenerate' in value(m).lower() and not m.strong:
                return 'The regeneration suffix alone is too weak. Look for extra Spirit or minion levels.'
            if not m.strong and m.tier_count!=1:
                return f'The {plain_name(m)} {m.side.lower()} is too weak to build around.'
            return f'{plain_name(m).capitalize()} alone does not justify crafting this base.'
        if r.rarity=='Rare':
            if all(m.tier and m.tier>=4 for m in r.mods):
                return 'Every roll is T4 or weaker. A repair would cost too much.'
            return 'Too few strong rolls work together to justify a repair.'
        if any(role=='Mismatch' for role,_ in roles(r)):
            return 'Cast speed does not improve the attack roll.'
        weak=next((m for m in r.mods if m.bottom or (m.tier or 0)>=4),None)
        if weak:return f'The {plain_name(weak)} {weak.side.lower()} is weak and would stay after upgrading.'
        return 'These rolls do not work well enough together to justify upgrading.'
    if r.equipped and r.equipped.high:
        if r.cls=='Amulets' and any(m.group=='spirit' for m in r.mods) and any(tag(m.group)=='levels' for m in r.mods):
            return 'Spirit and skill levels are hard to replace together. Check the price before crafting.'
        target=equipped.label(r.equipped.anchor) if r.equipped.anchor else plain_name(r.mods[0])
        return f'{target} is hard to replace. Check the price before changing this item.'
    if r.action=='Craft' and len(r.mods)==1:
        m=r.mods[0]
        slot='suffix' if m.side=='Prefix' else 'prefix'
        return f'Strong {plain_name(m)} {m.side.lower()}. Check the price before adding a {slot}.'
    if r.action=='Craft' and len(r.mods)==2:
        if r.verdict=='Budget candidate':return 'One roll is weaker. Set a small budget and stop if the next roll misses.'
        first,second=map(plain_name,r.mods)
        return f'{first[:1].upper()+first[1:]} and {second} work well together. Preserve both rolls.'
    if r.action=='Price-check' and r.rarity=='Rare' and not r.restricted:
        good=[m for m,(role,_) in zip(r.mods,roles(r)) if role in ('Exceptional','Strong','Combo') and m.useful]
        weak=[m for m in r.mods if m.bottom or (m.tier or 0)>=4]
        if len(good)>=3 and len(weak)==1:
            return f'{len(good)} strong rolls. Check the price before risking them to replace {plain_name(weak[0])}.'
    if re.fullmatch(r'T\d+ [\w ]+(, T\d+ [\w ]+)*\.?',why):
        return 'Compare similar items before spending. The strongest rolls may be worth selling as they are.'
    return _specific_reason(r)


def _specific_reason(r):
    why=r.reasons[0]
    pairs=list(zip(r.mods,roles(r)))
    if why.startswith('Stacked local'):
        return 'Local defences and three resistances work together.'
    if r.cls=='Amulets' and any(tag(m.group)=='levels' and m.useful and m.tier<=2 for m in r.mods):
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

