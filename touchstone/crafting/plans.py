"""Conservative, single-attempt plans. Each branch ends at a reappraisal."""
from touchstone.appraisal import equipped, targets
import re
from touchstone.crafting import pivots
from touchstone.appraisal.standouts import priority as premium_roll, matches, qualifies
from touchstone.appraisal.profiles import DATA, tag, PAIRS

GOALS={
 'Defence':('life or a complementary local defence','resistance or a special defence suffix'),
 'Block':('life or local defence','block or resistance'),
 'Mobility':('movement speed or life','another resistance or attributes'),
 'Attack gloves':('flat attack damage or life','attack speed or resistance'),
 'Martial':('flat damage or physical scaling','attack speed or critical chance'),
 'Projectile':('flat attack damage','projectile levels or attack speed'),
 'Minions':('minion levels, spirit or ally damage','ally speed or minion life'),
 'Caster':('spell levels, spell damage or gain as extra','cast speed or critical chance'),
 'Utility':('life or flask utility','resistances or attributes'),
 'Skill amulet':('spirit, life or energy shield','skill levels, attributes or resistance'),
 'Attack ring':('flat attack damage or life','resistances or attributes'),
 'Recovery':('recovery or charge efficiency','duration or charge recovery'),
 'Passive':('a build-specific damage or defence roll','a matching speed or critical roll')
}


LOCKS={
 'Corrupted':'Corrupted • no ordinary crafting or Artificer’s Orb sockets. Special corruption currencies can risk the item.',
 'Mirrored':'Mirrored • ordinary modification is unavailable.',
 'Sanctified':'Sanctified • most crafting is blocked. Values can differ from natural ranges.',
 'Fractured':'Fractured • locked rolls cannot be changed or removed. Fracturing requires at least four fracturable rolls.',
 'Desecrated':'Desecrated • cannot desecrate again while present. This modifier cannot be fractured.',
 'Unrevealed':'Unrevealed • reveal at the Well of Souls and copy again.'
}

def restrictions(r):
    return [LOCKS.get(s,s+' • special rules. No automatic route.') for s in r.states]

def worth_investing(r):
    if r and r.recipe in (pivots.LAST,pivots.CHECK,pivots.STOP):
        return False
    if not r or r.rarity!='Rare' or r.profile not in DATA['priorities']:
        return False
    if r.rank not in DATA['preferredRanks'] or r.level<DATA['minimumCraftLevel']:
        return False
    return (any(premium_roll(r,m) for m in r.mods) or premium_combination(r)
            or bool(r.equipped and r.equipped.high and r.equipped.reliable and
                    len(r.equipped.rolls)>=3 and not r.restricted))

def premium_combination(r):
    high=[m for m in r.mods if m.strong and tag(m.group) in DATA['priorities'][r.profile]]
    tags={tag(m.group) for m in high}
    if r.cls=='Rings' and 'cast' in tags and 'hit' in tags:
        return False
    pairs=PAIRS.get(r.profile,[])
    if r.cls=='Rings':
        pairs=pairs+[('cast','mana'),('cast','life'),('hit','life')]
    if r.cls=='Gloves':
        pairs=[('hit','speed')]
    if r.profile=='Martial' and not tags & {'hit','physical','levels','projectiles'}:
        return False
    return len(high)>=3 and any(set(p)<=tags for p in pairs)

def rare(r):
    """Screen finished combinations before considering the rank of the starting base."""
    mods=r.mods
    r.steps=[]
    if not mods or any(sum(m.side==s for m in mods)>r.limit for s in ('Prefix','Suffix')) or any(m.tier and m.tier>15 for m in mods):
        return r.finish('Review','Incomplete or conflicting affix groups.','Copy the item with advanced descriptions.')
    targets=DATA['priorities'][r.profile]
    hits=[m for m in mods if tag(m.group) in targets]
    good=[m for m in hits if m.useful]
    high=[m for m in good if m.strong]
    tags=[tag(m.group) for m in hits]
    top={tag(m.group) for m in high}
    families={tag(m.group) for m in good}
    strong_pair=any(set(p)<=families for p in PAIRS.get(r.profile,[]))
    standout=next((m.peak for m in mods if m.peak),'')
    extra_rarity=any('rarity of items' in x.lower() for x in r.extras)
    full_info=all(m.tier and m.side and m.group!='?' for m in mods)
    r.confidence='High' if full_info and all(m.source=='game' for m in mods) else 'Medium'
    def check(message):
        return r.finish('Price-check',message,'Compare as-is before investing.' if not r.restricted else 'Compare as-is. Respect locked modifiers and item restrictions.')
    prized=next((m for m in mods if premium_roll(r,m)),None)
    checkpoint=pivots.checkpoint(r)
    if checkpoint:
        r.recipe=checkpoint
        if checkpoint==pivots.LAST:
            return r.finish('Budget candidate','Three strong rolls, one weak damage prefix and one prefix open.',
                            'Check the cost of one final targeted prefix. Never annul the original damage roll.')
        if checkpoint==pivots.STOP:
            return r.finish('Vendor','All prefixes full. Two T4 or weaker damage rolls limit the weapon.',
                            'Stop here. Leave the suffix open. Skip repairs and low-value listings.')
        return check('A strong damage prefix survived. Compare actual weapon DPS before selling. Leave the last suffix open.')
    if r.cls=='Amulets':
        skill=next((m for m in good if m.tier<=2 and tag(m.group)=='levels'),None)
        if skill and ('spirit' in tags or (len(top & {'attribute','resist','critical','cast'})>=2 and (extra_rarity or 'rarity' in tags or 'chaos' in [m.group for m in high]))):
            parts=[re.sub(r'\([\d.–-]+\)','',m.raw.splitlines()[-1]) for m in hits if tag(m.group) in ('levels','spirit','attribute','rarity') or m.group=='chaos']
            if extra_rarity:
                parts.append('rarity enhancement')
            return check('  ·  '.join(parts))
    if prized:
        return check('Standout roll • '+prized.raw.splitlines()[-1])
    if r.profile=='Defence' and tags.count('resist')>=3 and tags.count('defence')>=2 and any(tag(m.group)=='defence' for m in good):
        return check('Stacked local defences with three resistances. Compare total defence.')
    if standout or premium_combination(r) or (len(good)>=4 and len(high)>=2 and strong_pair):
        return check((', '.join('T'+str(m.tier)+' '+m.group for m in good) or standout)+' • strong finished combination.')
    if any(r.level<rule.unlock for _,rule in matches(r)):
        return r.finish('Review','The modifier appears below its natural item level.','Check special sources before spending.')
    if any(not m.side or not m.tier or (m.group=='?' and m.tier<=2) for m in mods):
        return r.finish('Review','Missing tier, uncertain side or unidentified high-tier roll.','Verify the item before selling. No repair suggested.')
    if r.restricted and (set(r.states)-{'Corrupted','Mirrored','Sanctified','Fractured','Desecrated','Crafted'} or any('Fractured' in m.states and m.tier<=2 for m in mods)):
        return r.finish('Review','Verify the special modifier before selling.','No repair suggested.')
    if r.cls=='Bows' and len([m for m in mods if m.side=='Prefix'])>=2 and all(m.tier>=4 for m in mods if m.side=='Prefix'):
        return r.finish('Vendor','All bow prefixes are T4 or weaker.','No standout bow roll. Skip repairs and price checks.')
    if all(m.tier>=4 for m in mods):
        return r.finish('Vendor',f'All {len(mods)} rolls are T4 or weaker.','No standout roll. Skip trade searches and repairs.')
    if r.profile=='Attack gloves' and 'speed' not in families and 'hit' not in top:
        return r.finish('Vendor','No strong attack damage and speed pairing.','An open prefix or isolated defensive roll does not justify a trade check.')
    bottom=next((m for m in mods if m.bottom and m.tier<=3),None)
    if bottom:
        return r.finish('Vendor',f'{bottom.tier_text} {bottom.group} is the lowest tier in its family.',
                        'Too few strong rolls work together. Skip repairs and price checks.')
    return r.finish('Vendor','Too few high-tier rolls work together for this profile.','Skip low-value listings. Consider salvage.')


def judge(r):
    if not r or not r.profile or r.restricted or not r.parsed or r.rarity not in ('Magic','Rare'):
        return r
    mods=r.mods
    found=matches(r)
    if found and all(m.source=='game' for m,_ in found) and len(mods)<=2 and all(m.side for m in mods) and len({m.side for m in mods})==len(mods):
        m,rule=found[0]
        if not qualifies(r,m,rule):
            return r.finish('Review','Check the item level against the natural roll.','Verify the modifier source before spending.')
        if r.rank not in DATA['preferredRanks'] or r.level<DATA['minimumCraftLevel']:
            return r.finish('Price-check',rule.name+' • top natural roll.','Below the crafting cutoff. Compare the base as-is.')
        if len(mods)==1:
            slot='prefix' if m.side=='Suffix' else 'suffix'
            return r.finish('Consider augmenting',rule.name+' • exceptional '+m.side.lower()+' with an open '+slot+'.','Compare the base before adding a roll. Stop if the pair misses.')
        if any(not x.useful or x.group=='?' for x in mods):
            return r.finish('Price-check',rule.name+' • strong roll with a weak or uncertain companion.','Upgrading would keep both rolls. Check the base as-is.')
    peak=next((m.peak for m in mods if m.peak),'')
    if peak and r.rarity=='Magic':
        if len(mods)==1 and r.rank in DATA['preferredRanks']:
            r.confidence='High' if mods[0].source=='game' else 'Medium'
            slot='prefix' if mods[0].side=='Suffix' else 'suffix'
            return r.finish('Consider augmenting',peak+' • top natural roll with an open '+slot+'.',
                            'Price-check the blue base before rolling. Keep the skill levels.')
        if r.verdict not in ('Keep','Budget candidate') or r.rank not in DATA['preferredRanks']:
            r.steps=[]
            return r.finish('Price-check',peak+' • top natural roll.','Check resale before investing in this combination.')
    if r.cls=='Amulets' and any(tag(m.group)=='levels' and m.raw.splitlines()[-1].startswith(('+4 ','+5 ')) for m in mods):
        return r.finish('Price-check','Skill levels exceed the ordinary +3 amulet range.','Verify the special roll before spending.')
    if not mods or any(not m.side or not m.tier or m.tier>15 or m.group=='?' for m in mods):
        return r
    if any(sum(m.side==side for m in mods)>r.limit for side in ('Prefix','Suffix')):
        return r
    if r.profile in ('Recovery','Passive'):
        return r
    if r.verdict=='Vendor candidate':
        r.verdict='Vendor'
    if r.rank=='?':
        return r
    if pivots.qualifies(r):
        r.recipe=pivots.RECIPE
        return r.finish('Keep','Elemental damage and critical chance pair with guaranteed attack speed.',
                        'Use Greater Essence of Haste. Reassess after the first damage prefix.')
    weak=max(mods,key=lambda m:m.tier)
    groups={m.group for m in mods}
    tags={tag(m.group) for m in mods}
    if r.profile=='Martial' and 'stun buildup' in groups and 'element' in tags and any(m.group=='element' and m.tier==1 for m in mods):
        return r.finish('Price-check','T1 elemental attack damage with stun buildup.','Niche pair. Skip crafting unless the build specifically uses stun.')
    if r.profile=='Martial' and 'on-kill recovery' in groups and any(m.tier>=4 and tag(m.group)=='hit' for m in mods):
        r.steps=[]
        dmg=next(m for m in mods if tag(m.group)=='hit')
        return r.finish('Vendor',f'T{dmg.tier} {dmg.group} damage paired with on-kill recovery.',
                        'Skip the upgrade. Look for stronger damage with attack speed or critical chance.')
    if r.cls=='Rings' and 'cast' in tags and tags & {'hit','accuracy','speed'}:
        r.steps=[]
        return r.finish('Vendor',f'T{weak.tier} {weak.group} • attack and caster rolls pull in different directions.',
                        'Skip the upgrade. Pair cast speed with mana or life, or attack damage with resistance.')
    if weak.tier>=5:
        r.steps=[]
        if any(m.tier==1 and tag(m.group) in ('levels','movement','spirit','projectiles') for m in mods):
            return r.finish('Price-check','A standout T1 roll may sell despite the weak companion.','Skip crafting. Compare the item as-is.')
        return r.finish('Vendor',f'T{weak.tier} {weak.group} occupies the {weak.side.lower()}.',
                        'An upgrade would keep that roll. '+(r.reasons[0] if 'blocks' in r.reasons[0] else 'Start with a stronger base.'))
    if r.rank in DATA['preferredRanks'] and r.level>=DATA['minimumCraftLevel'] and len(mods)==2 and all(m.strong for m in mods):
        if r.cls=='Rings' and 'cast' in tags and tags & {'mana','life'}:
            r.recipe='Caster ring'
            return r.finish('Keep','Cast speed complements a strong resource prefix.','Target a resistance next.')
        if r.profile=='Caster' and 'levels' in tags and 'cast' in tags:
            return r.finish('Keep','Spell levels and cast speed work together.','Target spell damage next.')
    if found and r.action=='Vendor':
        return r.finish('Price-check',found[0][1].name+' • worthwhile base, weak pairing.','Compare the item as-is before spending.')
    if r.verdict=='Review' and r.rank!='?':
        if any(m.tier==1 and m.strong and tag(m.group) in DATA['priorities'][r.profile] for m in mods) and len(mods)==2:
            return r.finish('Price-check','One T1 roll stands out, but the pair misses this recipe.','Skip further spending. Check niche buyers.')
        return r.finish('Vendor',', '.join(f'T{m.tier} {m.group}' for m in mods)+'.','Below the combination target for '+r.recipe.lower()+'.')
    return r

def upgrade(r,goal=None):
    groups={m.group for m in r.mods}
    tags={tag(g) for g in groups}
    if r.profile in ('Defence','Utility','Skill amulet','Attack ring','Block','Mobility','Attack gloves'):
        for g,n in [('fire','Insulation'),('cold','Thawing'),('lightning','Grounding')]:
            key='S#% to '+g+' resistance'
            if g in groups or (goal and key not in goal):
                continue
            desc=f'Guaranteed T3 {g} resistance (+31–35%).'
            if goal:
                from touchstone.appraisal.affixes import catalog
                rows=catalog(equipped.pool_key(r)).get(key,())
                tier=next((t for t,level,_,_ in rows if level<=r.level),None)
                if tier and tier<3:
                    desc+=f' Skip this path if you need the T{tier} target.'
            return 'Greater Essence of '+n,1,desc
    if r.profile=='Caster' and 'spell' not in tags:
        return 'Greater Essence of Sorcery',0,'Add spell damage while preserving the original pair.'
    if r.profile=='Martial' and r.cls not in ('Traps','Talismans') and 'physical attack' not in groups and 'added physical' not in groups and 'hit' not in groups:
        return 'Greater Essence of Abrasion',0,'Add flat physical damage. Check the resulting physical DPS.'
    if r.profile=='Minions' and not any(m.side=='Prefix' and m.group=='allies' for m in r.mods):
        return 'Greater Essence of Command',0,'Add ally damage. Verify two prefixes before proceeding.'
    return 'Perfect Regal Orb',0,'Use only with the active Coronation omen. Check the prefix and stop on a miss.'

def bone_family(r):
    if r.cls in ('Amulets','Rings','Belts'):
        return 'Collarbone'
    if r.profile in ('Martial','Projectile','Minions') or r.cls in ('Wands','Staves','Staffs'):
        return 'Jawbone'
    if r.profile=='Passive':
        return 'Cranium'
    return 'Rib'

def source_routes(r,goal):
    """Stop at a verifiable checkpoint instead of promising a random replacement."""
    special=targets.special_rows(r,goal)
    if not special:return None
    if r.rarity=='Rare':
        if len(r.mods)==5 and len(special)==1 and next(iter(special.values()))[0]=='D':
            step=[('Preserved '+bone_family(r),'Reveal the open slot at the Well of Souls. Stop if the target is absent.')]
            return {'Budget':step,'Premium':step}
        # A rare cannot receive a magic upgrade. Do not prescribe an ordinary
        # exalt or a random replacement to force a special-only roll.
        return {}
    if r.rarity!='Magic' or len(r.mods)!=2:return None
    for key,(kind,_,source,desc) in special.items():
        if source.startswith('Greater') and not source.endswith('the Infinite'):
            first=[(source,'Upgrade once for '+desc+'. Paste the rare and compare before spending more.')]
            if len(special)==1:
                return first,0 if key.startswith('P') else 1
            return {'Budget':first,'Premium':first}
    existing={equipped.effect(m) for m in r.mods}
    natural=[equipped.label(k) for k in goal if k.startswith('P') and k not in existing and k not in special]
    if not natural:return {}
    def roll(grade):
        return [('Omen of Sinistral Coronation','Force a prefix while preserving the original pair.'),
                (grade+' Regal Orb','Look for '+' or '.join(natural)+'. Stop and compare before any special craft.')]
    return {name:roll(grade) for name,grade in [('Budget','Greater'),('Premium','Perfect')]}


def routes(r,goal=None,*,legacy=False):
    if r and r.recipe==pivots.LAST:
        return {'Budget':pivots.ATTEMPT}
    if r and r.recipe in (pivots.CHECK,pivots.STOP):
        return {}
    if not r or r.restricted or not r.parsed or r.profile not in GOALS or r.rank in ('C','D','E'):
        return {}
    if r.verdict not in ('Keep','Consider augmenting','Keep base','Budget candidate','Price-check'):
        return {}
    if r.rarity=='Rare' and r.profile!='Passive' and not worth_investing(r):
        return {}
    if r.profile=='Passive' and r.base in ('Ruby','Sapphire','Emerald') and r.verdict=='Price-check':
        if any(m.group=='?' or not m.side for m in r.mods):
            return {}
        start=[]
        if r.rarity=='Magic' and len(r.mods)==2:
            start=[('Omen of Sinistral Coronation','Only if a prefix supports the build. Verify the omen is active.'),('Regal Orb','Add a prefix. Stop if it misses.')]
        elif r.rarity!='Rare' or len(r.mods)!=3:
            return {}
        return {'Budget':start+[('Exalted Orb','Fill the last slot at random. Jewel rolls have no tier ladder.')],
                'Premium':start+[('Preserved Cranium','Only on a three-roll rare with strong synergy. Desecrate and reveal at the Well of Souls. Skip if no fourth effect would justify the price.')]}
    if r.profile in ('Recovery','Passive'):
        return {}
    target=list(GOALS[r.profile])
    if r.recipe=='Caster ring':
        target[0]='mana or life'
    if r.recipe=='ES helmet':
        target[0]='a missing ES family'
    groups={m.group for m in r.mods}
    if r.profile=='Mobility' and 'movement' in groups:
        target[0]='life or local defence'
    if r.profile=='Caster' and any(tag(g)=='levels' for g in groups):
        target[0]='spell damage or gain as extra'
    if r.profile=='Minions':
        target[0]='increased spirit' if 'minions' in groups else 'minion levels'
    if r.profile=='Martial' and 'physical' in groups:
        target[0]='flat damage or hybrid physical damage'
    def two(a,b):
        return {'Budget':a,'Premium':b}
    if r.rarity=='Normal':
        if r.mods:
            return {}
        action='Start with one roll. Keep only a useful T1–T2. Look for '+target[0]+' or '+target[1]+'.'
        return two([('Orb of Transmutation',action)],[('Perfect Orb of Transmutation','Level 70+ pool. '+action)])
    if not r.mods or any(not m.side or m.group=='?' or not m.tier for m in r.mods):
        return {}
    slots=[sum(m.side==side for m in r.mods) for side in ('Prefix','Suffix')]
    if max(slots)>r.limit:
        return {}
    source_plan=source_routes(r,goal) if goal and not legacy else None
    if r.rarity=='Rare' and isinstance(source_plan,dict):
        return source_plan
    if r.rarity=='Magic':
        if r.verdict=='Price-check' or r.level<70:
            return {}
        if len(r.mods)==1:
            side=slots.index(0)
            suggestion=equipped.guidance(r,['Prefix','Suffix'][side])
            if suggestion:target[side]=suggestion.split(' · ',1)[1]
            msg='Fill the open '+['prefix','suffix'][side]+'. Aim for '+target[side]+'. Stop if the pair misses.'
            perfect=equipped.guidance(r,['Prefix','Suffix'][side],False,70)
            advice='Aim for '+perfect+'.' if perfect else 'Check for a strong compatible partner. Stop on a miss.'
            return two([('Orb of Augmentation',msg)],[('Perfect Orb of Augmentation','Level 70+ pool. '+advice)])
        if slots!=[1,1]:
            return {}
        if r.recipe==pivots.RECIPE:
            return pivots.routes(r)
        if isinstance(source_plan,dict):return source_plan
        if source_plan:
            first,side=source_plan
            name,desc=first[0]
        else:
            name,side,desc=upgrade(r,goal)
        premium=[(name,desc)]
        if name=='Perfect Regal Orb':
            premium.insert(0,('Omen of Sinistral Coronation','Target a prefix. Confirm activation before using the Regal Orb.'))
        budget=premium.copy()
        if name=='Perfect Regal Orb':
            budget[-1]=('Greater Regal Orb','Target a prefix with the active omen. Stop unless it supports the starting pair.')
        if side is None:
            premium.append(('Greater Exalted Orb','Only after a useful upgrade. Both sides are open. Look for '+target[0]+' or '+target[1]+'. Stop on a weak result.'))
            return two(budget,premium)
        slots[side]+=1
        if r.recipe=='ES helmet' and len(r.steps)==5 and side==1:
            return two(budget,premium+r.steps[1:])
    elif r.rarity=='Rare':
        if r.level<50 or max(slots)>3 or sum(slots)>=6 or len(r.mods)<3 or len([m for m in r.mods if m.strong and tag(m.group) in DATA['priorities'][r.profile]])<3:
            return {}
        budget=[]
        premium=[]
    else:
        return {}
    if sum(slots)==5:
        side=slots.index(2)
        slot=['prefix','suffix'][side]
        return two([('Greater Exalted Orb','Only the last '+slot+' is open. Skip if a random result would spoil the sale.')],
                   [('Preserved '+bone_family(r),'Use the open '+slot+' for one reveal.')])
    side=0 if slots[0]<3 else 1
    if r.cls=='Amulets' and 'spirit' in groups:
        target[0]='life, energy shield or rarity'
    if r.cls=='Amulets' and any(tag(g)=='levels' for g in groups):
        target[1]='chaos resistance or a useful attribute'
    if r.profile=='Caster' and slots[1]<3 and slots[0]>=2:
        side=1
        target[1]='critical chance or critical damage'
    if r.cls=='Amulets' and side==0 and 'spirit' not in groups:
        target[0]='Spirit. Keep high life or energy shield if it fits'
    elif r.cls in ('Rings','Amulets') and side==0 and 'life' not in groups and (not goal or 'P# to maximum life' in goal) and not any('Quality' in s for s in r.core):
        premium.extend([('20 × Flesh Catalyst','Only from zero quality on the rare. Budget for 20 units. Stop at 20% life quality.'),
                        ('Omen of Catalysing Exaltation','Activate before using the Exalted Orb. It consumes quality to favour life without guaranteeing it.')])
        target[0]='maximum life'
    elif 'life' in groups and side==0:
        target[0]={'Attack ring':'mana' if r.recipe=='Caster ring' else 'flat attack damage',
                   'Skill amulet':'spirit or energy shield','Utility':'flask utility',
                   'Attack gloves':'flat attack damage'}.get(r.profile,'a complementary defence')
    if not goal and not any(n.endswith(' Catalyst') for n,_ in premium) and r.recipe!='ES helmet':
        suggestion=equipped.guidance(r,['Prefix','Suffix'][side],True,50 if r.rarity=='Rare' else 35)
        if suggestion:target[side]=suggestion.split(' · ',1)[1]
    if goal:
        held={equipped.effect(m) for m in r.mods}
        if source_plan:
            held.update(targets.special_rows(r,goal))
        for index,letter in enumerate('PS'):
            desired=[equipped.label(k) for k in goal if k.startswith(letter) and k not in held]
            if desired:
                target[index]=' or '.join(desired)
    if all(v<3 for v in slots):
        premium.append((['Omen of Sinistral Exaltation','Omen of Dextral Exaltation'][side],
                        'Activate immediately before the orb to force a '+['prefix','suffix'][side]+'.'))
    premium.append(('Greater Exalted Orb' if r.rarity=='Magic' else 'Perfect Exalted Orb',
                    ('Look for ' if goal else 'Aim for ')+target[side]+'. Copy after the roll.'))
    if not budget:
        budget=[step for step in premium[:-1] if step[0] in ('Omen of Sinistral Exaltation','Omen of Dextral Exaltation')]
        budget.append(('Greater Exalted Orb','Only with the correct side forced by full slots or the omen. Aim for '+target[side]+'.'))
    slots[side]+=1
    if sum(slots)==4:
        # Leave one prefix for the reveal when possible.
        use=1 if slots[1]<3 else 0
        if max(slots)<3:
            premium.append((['Omen of Sinistral Exaltation','Omen of Dextral Exaltation'][use],
                            'Activate before the orb to reserve the last prefix for the reveal.'))
        premium.append(('Greater Exalted Orb','Only after a useful fourth roll. Look for '+target[use]+'.'))
        slots[use]+=1
    if sum(slots)==5:
        remaining=['prefix','suffix'][slots.index(2)]
        premium.append(('Preserved '+bone_family(r),'Only with one open '+remaining+' and no desecration. Reveal at the Well of Souls.'))
    return two(budget,premium)
