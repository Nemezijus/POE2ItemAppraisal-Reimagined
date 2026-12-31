from touchstone.paths import DATA_DIR
import json,re
from touchstone.appraisal import ranking
DATA=json.loads((DATA_DIR/'equipment.json').read_text(encoding='utf-8-sig'))
BASES=ranking.load()
CLASSES={cls:profile for profile,classes in DATA['profiles'].items() for cls in classes}
ALL=sorted(set(BASES['ranks'])|set(BASES['economy']),key=len,reverse=True)

def identify(r,name):
    stripped=re.sub(r'^Runeforged ','',name)
    if r.rarity=='Magic':
        stripped=next((x for x in ALL if re.search(r'(?:^| )'+re.escape(x)+r'(?: of .*|$)',stripped)),stripped)
    r.base=stripped
    r.rank=BASES['ranks'].get(stripped,'?')
    for minimum,rank in BASES['economy'].get(stripped,[]):
        if r.level>=minimum and r.rarity in ('Normal','Magic') and (r.rank=='?' or rank<r.rank):
            r.rank=rank
            r.economy=True
            break
    r.profile=CLASSES.get(r.cls,'')
    r.recipe=r.profile or 'Outside profiles'
    r.limit=1 if r.rarity=='Magic' else 2 if r.profile=='Passive' else 3 if r.rarity=='Rare' else 0

def more(plain,cls):
    if CLASSES.get(cls)=='Minions' and plain.startswith('allies in your presence'):
        return 'allies','Prefix' if ' deal ' in plain else 'Suffix'
    for pattern,g,side in [
        (r'leech(?:es)? [\d.]+% of physical (?:attack )?damage as (?:life|mana)$','leech','Suffix'),
        (r'increased magnitude of damaging ailments you inflict$','ailment magnitude','Suffix'),
        (r'(?:increased (?:flammability magnitude|freeze buildup|chance to shock|chance to ignite))$','ailment utility','Suffix'),
        (r'reduced attribute requirements$','requirements','Suffix'),
        (r'(?:gain|grants) \d+ life per enemy hit(?: with attacks)?$','life on hit',''),
        (r'increased mana regeneration rate$','mana regeneration','Suffix'),
        (r'to maximum (?:fire|cold|lightning|chaos) resistance$','maximum resistance','Suffix'),
        (r'causes \d+% increased stun buildup','stun buildup','Suffix'),
        (r'gain \d+ (?:mana|life) per enemy killed','on-kill recovery','Suffix'),
        (r'adds \d+ to \d+ cold damage$','added cold','Prefix'),
        (r'increased movement speed','movement','Prefix'),
        (r'(?:to|increased) spirit$','spirit','Prefix'),
        (r'level of all projectile skills','projectile levels','Suffix'),
        (r'(?:to )?level of .*skills?','levels','Prefix' if CLASSES.get(cls)=='Caster' else 'Suffix'),
        (r'(?:to intelligence|to all attributes|to strength and|to dexterity and)','attribute','Suffix'),
        (r'to maximum mana','mana','Prefix'),
        (r'increased attack speed','speed','Suffix'),
        (r'increased cast speed','cast','Suffix'),
        (r'increased physical damage','physical','Prefix'),
        (r'adds .*physical damage$','added physical','Prefix'),
        (r'adds .*damage to spells','spell','Prefix'),
        (r'adds .*damage','hit','Prefix'),
        (r'(?:increased|more) spell damage','spell','Prefix'),
        (r'critical (?:hit |strike )?(?:damage|chance|bonus|multiplier)','critical','Suffix'),
        (r'increased (?:fire|cold|lightning|chaos|elemental) damage','element','Prefix'),
        (r'to accuracy rating','accuracy',''),
        (r'gain .*damage as','gain',''),
        (r'block chance|chance to block','block',''),
        (r'projectile|additional arrows?','projectiles',''),
        (r'minion','minions',''),
        (r'allies','allies',''),
        (r'trap','trap',''),
        (r'charm','charm',''),
        (r'flask','flask',''),
        (r'charges?','charges',''),
        (r'duration','duration',''),
        (r'recover|amount recovered','recovery',''),
        (r'immun|removes ','utility',''),
        (r'increased .*damage','damage',''),
        (r'increased .*?(?:armour|energy shield|evasion rating)','defence','Prefix')
    ]:
        if re.search(pattern,plain):
            return g,side if CLASSES.get(cls) not in ('Passive','Recovery') else ''
    return '?',''

def tag(g):
    if g in ('base local defences and defence percent','defences percent and stun threshold',
             'base local defences and mana'):
        return 'defence'
    if g=='local increased spirit and mana':
        return 'spirit'
    if g=='flask recovery amount':
        return 'recovery'
    if g=='hybrid spell and mana':
        return 'spell'
    if g=='hybrid physical':
        return 'physical'
    if g in ('fire','cold','lightning','chaos','all elemental'):
        return 'resist'
    if g in ('strength','dexterity','intelligence'):
        return 'attribute'
    if g.endswith(' levels'):
        return 'levels'
    if g.endswith(' attack') or g in ('added physical','added cold'):
        return 'hit'
    if g=='fire scaling':
        return 'element'
    if g.startswith(('increased armour','increased ES','increased evasion','flat ','hybrid ','mixed ')):
        return 'defence'
    return g

def score(r,legacy):
    if not r.profile or not r.level or r.level>100 or r.verdict in ('Identify first','Excluded') or r.restricted:
        return r
    if r.cls=='Belts' and r.rarity=='Normal' and r.parsed and not r.mods:
        target={'Heavy Belt':'Headhunter','Utility Belt':'Mageblood'}.get(r.base)
        r.recipe=target or 'Omen of the Ancients'
        r.confidence='High'
        why=(f'Sell it white or use an Orb of Chance for a shot at {target}.'
             if target else 'Sell it white or use Omen of the Ancients with an Orb of Chance for a random unique belt.')
        return r.finish('Keep — Chance base',why,
                        'Avoid transmutation. Chancing requires normal rarity.'+
                        (' A plain Orb of Chance can destroy the belt.' if target else ''))
    allowed=r.rank in DATA['preferredRanks']
    low=r.rank in 'CDE'
    if r.rarity=='Normal':
        if low:
            return r.finish('Skip crafting','Base '+r.rank+' falls below your A/B cutoff.','Check sockets or salvage before vendoring.')
        if allowed and r.level>=DATA['minimumCraftLevel']:
            r.confidence='Medium'
            return r.finish('Keep base','Preferred crafting base with no explicit rolls.','Compare plain bases at this item level before upgrading.')
        return r.finish('Review','Unranked or below your endgame level target.','Check base properties and sockets.')
    if r.rarity not in ('Magic','Rare') or not r.mods or not r.parsed:
        return r
    if len(r.mods)>2*r.limit or any(sum(m.side==s for m in r.mods)>r.limit for s in ('Prefix','Suffix')):
        return r.finish('Review','Slot counts conflict with this rarity.','Copy advanced descriptions to verify hybrid rolls.')
    if legacy and r.verdict!='Review' and not low:
        return r
    targets=DATA['priorities'][r.profile]
    hits=[m for m in r.mods if tag(m.group) in targets]
    strong=[m for m in hits if m.strong]
    tags=[tag(m.group) for m in hits]
    pairs=PAIRS
    pair=next((a+' + '+b for a,b in pairs.get(r.profile,[]) if a in tags and b in tags),'')
    desc=', '.join(dict.fromkeys(('T'+str(m.tier)+' ' if m.tier else '')+m.group for m in hits))
    if tags.count('resist')>=3 and 'defence' in tags:
        desc='Three resistances alongside '+', '.join(m.group for m in hits if tag(m.group)=='defence')+'.'
    r.confidence='Medium' if hits else 'Low'
    rare=r.rarity=='Rare'
    safe=all(m.side and m.group!='?' and m.tier and 0<m.tier<16 for m in r.mods)
    if rare and (len(strong)>=3 or (pair and len(strong)>=2) or
                 (pair and len(hits)>=4 and (strong or tags.count('resist')>=3)) or
                 ('levels' in tags and 'spirit' in tags and len(hits)>=3)):
        r.steps=[]
        return r.finish('Price-check',desc,'Compare as-is • '+(pair or 'multiple strong rolls')+'. Check finished gear before spending.')
    if low:
        r.steps=[]
        if len(strong)==2 and pair:
            return r.finish('Price-check',desc,'Skip new crafting on base '+r.rank+'. Check existing rolls for resale.')
        return r.finish('Skip crafting','Base '+r.rank+' falls below your A/B cutoff.', 'Uncertain rolls. Verify advanced descriptions.' if not safe else 'Skip repairs. Check sockets and salvage.')
    if legacy and r.verdict=='Review' and not rare:
        return r
    if r.profile in ('Passive','Recovery') and (pair or len(strong)>=2 or len(hits)>=3):
        return r.finish('Price-check',desc,'Compare matching effects before using or selling.')
    if not rare and safe and allowed and r.level>=DATA['minimumCraftLevel'] and r.profile not in ('Recovery','Passive'):
        if len(r.mods)==1 and strong:
            slot='suffix' if r.mods[0].side=='Prefix' else 'prefix'
            r.steps=[('Orb of Augmentation','Add one random '+slot+'. Copy again to check the pair.')]
            return r.finish('Consider augmenting',desc,'Open '+slot+'. Check the base price first.')
        if len(strong)==2 and pair:
            r.steps=[('Regal Orb','Upgrade to rare with one random modifier. Stop and reappraise. Compare targeted options first.')]
            return r.finish('Keep',desc,'Useful pair • '+pair+'. Price-check before the optional budget upgrade.')
        if len(hits)==2 and pair and all(m.useful for m in hits) and strong:
            return r.finish('Budget candidate',desc,'Compare the pair with stronger alternatives first.')
    if rare and safe and len(r.mods)>=4 and all(m.tier>=5 and m.source=='game' for m in r.mods) and not pair:
        return r.finish('Vendor candidate','All identified rolls are T5 or weaker.','No preferred combination. Check niche uses or salvage.')
    if strong or (pair and len(hits)>=2 and not safe):
        return r.finish('Price-check' if rare and strong and pair else 'Review',desc,
                        'Check '+(pair or 'the best roll')+' against similar items. Verify unknown tiers before spending.')
    if legacy:
        return r
    return r.finish('Review',desc or 'No clear match for this profile.',
                    'Look for '+', '.join(targets[:3])+'. Use advanced descriptions for tier and slot details.')

PAIRS={
      'Mobility':[('movement','resist'),('movement','life'),('movement','defence')],
      'Skill amulet':[('levels','spirit'),('levels','critical'),('levels','cast')],
      'Caster':[('levels','cast'),('levels','spell'),('spell','cast'),('levels','gain')],
      'Minions':[('minions','allies'),('spirit','allies'),('spirit','minions'),('levels','allies')],
      'Martial':[('physical','hit'),('physical','speed'),('hit','speed'),('levels','speed'),('speed','critical')],
      'Projectile':[('levels','hit'),('hit','speed'),('levels','projectiles')],
      'Attack gloves':[('hit','speed'),('life','resist')],
      'Block':[('block','defence'),('block','life')],
      'Attack ring':[('hit','resist'),('hit','attribute'),('life','resist')],
      'Utility':[('life','resist'),('resist','attribute')],
      'Defence':[('defence','resist'),('life','resist'),('defence','deflection'),('defence','elemental mitigation')],
      'Passive':[('critical','speed'),('spell','cast')],
      'Recovery':[('charges','duration'),('charges','recovery')]
    }
