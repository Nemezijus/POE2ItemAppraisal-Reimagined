"""Shared natural roll thresholds for appraisal, price checks and the Roll guide."""
from touchstone.paths import DATA_DIR
import json,re
from dataclasses import dataclass
from touchstone.appraisal.profiles import CLASSES, DATA

POOLS=json.loads((DATA_DIR/'pools.json').read_text(encoding='utf8'))
ALIASES={'Staffs':'Staves','Scepters':'Sceptres','Focuses':'Foci','Quarterstaffs':'Quarterstaves',
         'One Handed Maces':'One Hand Maces','Two Handed Maces':'Two Hand Maces'}
TYPES=sorted(set(CLASSES)-set(ALIASES))
BOTH='Magic + rare'
LOCK='Magic • rare if fractured'
BLUE='Magic only'

@dataclass(frozen=True)
class Rule:
    name:str
    side:str
    unlock:int
    effect:str
    policy:str
    def accepts(self,m):
        if m.side!=self.side:
            return False
        body=[line for line in m.raw.splitlines() if not line.startswith('{')]
        if len(body)!=1:
            return False
        actual=re.sub(r'\([\d.–—-]+\)|\s*\(fractured\)','',body[0].lower()).strip()
        pattern=self.effect.lower()
        # The two intervals on a flat damage roll must both match.
        parts=re.split(r'\((\d+)[–—-](\d+)\)',pattern)
        expr=re.escape(parts[0])
        bounds=[]
        for i in range(1,len(parts),3):
            bounds.append((int(parts[i]),int(parts[i+1])))
            expr+=r'(\d+)'+re.escape(parts[i+2])
        result=re.fullmatch(expr,actual)
        return bool(result and all(a<=int(x)<=b for x,(a,b) in zip(result.groups(),bounds)))

def build(cls):
    # Only use names from this class. Armour entries below are common to its variants.
    table=cls.replace(' ','_')
    if cls in ('Helmets','Body Armours','Boots','Gloves'):
        table+='_int'
    if cls=='Shields':
        table='Tower_Shields'
    rules=[]
    def include(policy,*names):
        for name in names:
            for side,_,lvl,n,desc in POOLS.get(table,[]):
                if n==name and not desc.startswith(('Flasks gain','Gain ')):
                    rules.append(Rule(n,'Prefix' if side=='P' else 'Suffix',lvl,desc,policy))
    if cls=='Bows':
        include(BOTH,'Merciless','of the Sniper','of Many')
    elif CLASSES[cls]=='Martial':
        include(LOCK,'Merciless','of War','of the Sniper','of Pyrotechnics')
    elif cls=='Gloves':
        include(BOTH,'of Dueling')
    elif cls=='Helmets':
        include(LOCK,'of the Despot')
    elif cls=='Body Armours':
        include(LOCK,"Queen's")
    elif cls=='Boots':
        include(LOCK,"Hellion's")
    elif CLASSES[cls]=='Block':
        include(BLUE,'Adamant')
    elif cls=='Belts':
        include(BLUE,'Fecund')
    elif cls=='Amulets':
        include(BOTH,"Countess'",'of the Sorcerer','of the Overseer','of Sabotage','of Battle','of the Sharpshooter')
    elif cls=='Rings':
        include(LOCK,'Flaring','Cremating','Entombing','Electrocuting')
    elif cls=='Wands':
        include(BOTH,"Sorceror's",'Immolating','Glacial','Storming','Annihilating','Desolating')
    elif cls=='Staves':
        include(BOTH,"Sorceror's",'Infernal',"Winter's",'Thunderous','Apocalyptic','Ravaging')
    elif cls=='Sceptres':
        include(BOTH,"Slavedriver's")
        include(LOCK,"King's")
    elif cls=='Foci':
        include(BOTH,"Mage's")
    elif cls=='Quivers':
        include(BOTH,'of the Archer')
        include(LOCK,'of Splintering')
    return tuple(rules)

GUIDE={cls:build(cls) for cls in TYPES}
def canonical(cls):
    return ALIASES.get(cls,cls)

def match(r,m):
    if m.tier!=1 or (m.source!='game' and not m.peak):
        return None
    return next((rule for rule in GUIDE.get(canonical(r.cls),()) if rule.accepts(m)),None)

def qualifies(r,m,rule):
    return bool(rule and r.level>=rule.unlock and (r.rarity=='Magic' or
        (r.rarity=='Rare' and m.source=='game' and (rule.policy==BOTH or rule.policy==LOCK and 'Fractured' in m.states))))

def priority(r,m):
    return qualifies(r,m,match(r,m))

def matches(r):
    if not r or not r.parsed or r.rarity not in ('Magic','Rare'):
        return []
    return [(m,rule) for m in r.mods if (rule:=match(r,m))]

def label(r,combo=False):
    if not r or not r.parsed or r.rarity not in ('Magic','Rare') or r.profile in ('Passive','Recovery') or not r.profile:
        return ''
    found=matches(r)
    accepted=[rule for m,rule in found if qualifies(r,m,rule)]
    if accepted:
        values=[re.sub(r'\([\d.–—-]+\)','',m.raw.splitlines()[-1]) for m,rule in found if rule in accepted]
        prefix='Exceptional   /   '+'   ·   '.join(values)
        if any(m.source!='game' for m,rule in found if rule in accepted):
            return prefix+'   ·   inferred, verify tier'

        if r.restricted and set(r.states)-{'Fractured','Crafted','Desecrated'}:
            return prefix+'   ·   special state, no plan'
        if r.rank not in DATA['preferredRanks'] or r.level<DATA['minimumCraftLevel']:
            return prefix+'   ·   outside preferred bases or level'
        if r.rarity=='Rare' and any('Fractured' not in m.states for m,rule in found if rule in accepted):
            return prefix+'   ·   protect before removal'
        return prefix
    if any(m.source!='game' for m,rule in found):
        return 'Possible exceptional roll   /   verify with advanced descriptions'
    if combo:
        return 'Strong combination   /   3+ relevant T1–T2 rolls'
    if found:
        m,rule=found[0]
        if r.level<rule.unlock:
            return 'Check '+rule.name+'   /   below its natural item level'
        return rule.name+'   /   '+('requires a fracture for solo rescue' if rule.policy==LOCK else 'needs support on a rare')
    if r.action=='Review':
        return 'No confirmed exception   /   check uncertain modifiers'
    if r.cls=='Bows' and r.action=='Vendor':
        if r.level<81:
            return 'No exception   /   bow targets start at iLvl 81. This base is iLvl '+str(r.level)+'.'
        return 'No exception   /   look for Merciless, +4 projectile skills or T1 extra projectile chance.'
    if r.rarity=='Magic':
        return 'No exceptional roll   /   ordinary magic base rules'
    return 'No exceptional roll   /   '+('evaluate the finished combination' if r.action=='Price-check' else 'skip rare repairs')

NOTES={
'Bows':('Prioritise Merciless for a physical bow. The hybrid physical damage and accuracy prefix is separate.','Pair % physical with flat physical, then speed or critical chance. +4 levels and extra projectiles suit specific builds. Price-check before rebuilding weak prefixes.'),
'Helmets':('Keep minion levels for a summoner. On an energy shield base, look for a strong local defence prefix.','Flat and increased energy shield with resistances. For minions, combine levels with useful defences.'),
'Body Armours':('Spirit is valuable when it enables a reservation. Check the base defence first.','Stack flat and percentage defence with life or Spirit and multiple resistances.'),
'Boots':('Start with 35% movement speed. A weak companion stays on upgrade.','Movement speed with life or energy shield and useful resistances. Compare buying finished boots.'),
'Gloves':('Melee levels suit melee builds. For attack gloves, look for high flat damage and speed.','Protect +2 melee first. Pair attack speed or critical chance with flat damage. An isolated defensive T1 is insufficient.'),
'Amulets':('Keep levels for the intended skills. Check whether Spirit enables an extra reservation.','Pair levels with Spirit, then chaos resistance, attributes, cast speed or rarity. A useful Spirit breakpoint can beat a higher tier.'),
'Rings':('Separate flat attack damage from caster builds. Prefer damage with resistance, or mana with cast speed.','Protect fractured damage before adding a second damage type. Look for life and resistances. Avoid paying to mix attack and cast rolls.'),
'Quivers':('Check the build. +1 projectile is accessible early and can be cheap to replace.','Pair projectile levels with flat damage, attack speed or critical damage. Compare a clean base before any removal.'),
'Sceptres':('Start with minion levels or Spirit for allies.','Pair levels with Spirit and ally damage or speed. Personal attack bonuses do little for minions.'),
'Belts':('Check charm slots on the base, then life and resistances.','Life with chaos or elemental resistances and flask utility. No single rare rescue exception.'),
'Caster':('Match typed spell levels to the build. Generic spell levels are more flexible.','Combine levels with more spell damage, cast speed or compatible extra damage. On a focus compare energy shield too.'),
'Block':('Pair block with resistance or a complementary defence.','Block with local defence, life and resistances. No single rare rescue exception.'),
'Martial':('Check the damage type and skill family first. Compare physical damage per second.','Pair flat and percentage physical damage with speed or critical chance. Keep skill levels only if the intended build scales them.'),
'Recovery':('Compare recovery, duration and charge use for the intended encounter.','No single-roll exception or guided repair. Check the effect and charges together.'),
'Passive':('Look for two effects that scale the same skill or defence.','No single-roll exception. Check radius and passive interactions for time-lost jewels.')}
def notes(cls):
    return NOTES.get(cls) or NOTES[CLASSES[cls]]

