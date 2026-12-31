from touchstone.paths import DATA_DIR
from touchstone.appraisal import equipped
from dataclasses import dataclass, field
import re
import json
from touchstone.appraisal import profiles
from touchstone.crafting import plans
from touchstone.appraisal import natural

RULES = json.loads((DATA_DIR/'rules.json').read_text(encoding='utf-8-sig'))
RES = {'fire','cold','lightning','chaos','all elemental'}
PATS = {
 'life':r'\+?\d+ to maximum life', 'stun':r'\+?\d+ to stun threshold',
 'thorns':r'\d+ to \d+ physical thorns damage',
 'regen':r'\d+(?:\.\d+)? life regeneration per second',
 'rarity':r'\d+% increased rarity of items found',
 'critical':r'\d+% increased critical (?:hit |strike )?chance',
 'minions':r'\+\d+ to level of all minion skills',
 'strength':r'\+\d+ to strength','dexterity':r'\+\d+ to dexterity',
 'fire scaling':r'\d+% increased fire damage',
 'elemental mitigation':r'\+?\d+% of armour also applies to elemental damage',
 'deflection':r'gain deflection rating equal to \d+% of evasion rating',
 'mixed defence':r'\d+% increased evasion(?: rating)? and energy shield'
}
for kind,label in [('ES','energy shield'),('armour','armour'),('evasion','evasion(?: rating)?')]:
    PATS['flat '+kind] = r'\+?\d+ to '+('maximum ' if kind=='ES' else '')+label
    PATS['increased '+kind] = r'\d+% increased '+label
for k in RES:
    PATS[k] = r'\+?\d+% to '+k+' resistances?'
for k in ('physical','cold','lightning','fire'):
    PATS[k+' attack'] = r'adds \d+ to \d+ '+k+' damage to attacks'

@dataclass
class Mod:
    side:str
    group:str
    tier:int
    raw:str
    source:str
    states:tuple=()
    peak:str=''
    tier_count:int=0
    pool_ids:tuple=()

    @property
    def tier_text(self):
        return natural.tier_text(self)

    @property
    def bottom(self):
        return self.tier_count>1 and self.tier==self.tier_count

    @property
    def strong(self):
        # A lone fixed tier carries no comparative quality signal.
        if self.tier_count==1:
            return False
        return self.tier==1 or (self.tier==2 and (not self.tier_count or self.tier_count>=4))

    @property
    def useful(self):
        return self.tier in (1,2,3) and not self.bottom


@dataclass
class Result:
    @property
    def action(self):
        if self.verdict in ('Keep','Consider augmenting','Keep base','Budget candidate'):
            return 'Craft'
        if self.verdict in ('Skip crafting','Vendor candidate'):
            return 'Vendor' if self.parsed and not self.restricted and (self.rarity=='Normal' or all(m.tier and m.group!='?' for m in self.mods)) else 'Review'
        return self.verdict

    cls:str=''
    name:str=''
    profile:str=''
    rank:str='?'
    economy:bool=False
    parsed:bool=False
    restricted:bool=False
    states:tuple=()
    limit:int=0
    core:list=field(default_factory=list)
    verdict:str='Review'
    base:str='Unknown item'
    rarity:str=''
    level:int=0
    recipe:str='No matching recipe'
    confidence:str='Low'
    reasons:list=field(default_factory=list)
    mods:list=field(default_factory=list)
    extras:list=field(default_factory=list)
    info:list=field(default_factory=list)
    equipped:object=field(default=None,repr=False,compare=False)
    steps:list=field(default_factory=list)
    def finish(self, verdict, *why):
        self.verdict=verdict
        self.reasons=list(why)
        return self

def status_text(text):
    # A quoted modifier name like "Sanctified" isn't a status marker.
    return re.sub(r'(?m)^Note:.*$|"[^"\n]*"', '', text)

def modifier(header, lines, cls, level, quality):
    states=tuple(dict.fromkeys(x.title() for x in re.findall(r'\b(fractured|desecrated|sanctified|crafted)\b',status_text(header)+' '+' '.join(lines),re.I)))
    plain=re.sub(r'\s*\((?:fractured|desecrated|sanctified)\)','',lines[0].lower())
    plain=re.sub(r'\([\d.]+[-–—][\d.]+\)','',plain)
    group=next((k for k,p in PATS.items() if re.fullmatch(p,plain)), '?')
    guessed=''
    if group=='?':
        group,guessed=profiles.more(plain,cls)
    peak=''
    skill=re.fullmatch(r'\+(\d+) to level of all (minion|melee|projectile|spell|trap) skills',plain)
    if skill and cls=='Amulets':
        group,guessed=skill[2]+' levels','Suffix'
        if int(skill[1])==3 and level>=75:
            peak='+3 '+skill[2]+' skills'
    if skill and cls in ('Sceptres','Scepters') and skill[2]=='minion' and int(skill[1])==4 and level>=78:
        peak='+4 minion skills'
    if len(lines)>1:
        other=lines[1].lower()
        if len(lines)==2 and group=='accuracy' and 'increased light radius' in other:
            group='accuracy and light radius'
        elif len(lines)==2 and group=='mana regeneration' and 'increased light radius' in other:
            group='mana regeneration and light radius'
        elif len(lines)==2 and group=='spell' and 'to maximum mana' in other:
            group='hybrid spell and mana'
        elif len(lines)==2 and group in ('flat armour','flat evasion') and re.search(r'to (?:evasion rating|maximum energy shield)$',other):
            group='mixed flat defence'
        elif len(lines)==2 and re.fullmatch(r'\d+% increased (?:armour|evasion(?: rating)?|energy shield) and (?:armour|evasion(?: rating)?|energy shield)',plain) and 'maximum life' in lines[1].lower():
            group='hybrid defence and life'
        elif len(lines)==2 and (group.startswith('increased ') or group=='mixed defence') and re.fullmatch(
                r'\+?[\d().–—-]+ to (?:maximum life|stun threshold|maximum mana)',lines[1].lower()):
            group=group.replace('increased','hybrid')
        else:
            group='hybrid physical' if group=='physical' and 'accuracy' in lines[1].lower() else '?'
    side='Prefix' if 'Prefix' in header else 'Suffix' if 'Suffix' in header else ''
    if not side and group!='?' and group not in PATS:
        side=guessed
    elif not side and group!='?' and profiles.CLASSES.get(cls) not in ('Passive','Recovery'):
        if group in RES | {'stun','regen','critical','strength','dexterity','minions','deflection','elemental mitigation'}:
            side='Suffix'
        elif group!='rarity':
            side='Prefix'
    match=re.search(r'Tier:\s*(\d+)',header)
    if not header and group=='minions' and profiles.CLASSES.get(cls)=='Minions':
        side='Prefix'
    tier=int(match[1]) if match else None
    source='game' if tier else 'unknown'
    nums=[int(x) for x in re.findall(r'\d+',plain)]
    key='element' if group in RES-{'all elemental','chaos'} else group
    if not tier and nums and not (cls in ('Rings','Amulets','Belts') and quality):
        if cls=='Amulets' and group=='rarity' and nums==[19] and level>=47 and not header:
            side,tier,source='Prefix',1,'range'
        available={'Helmets':['flat ES','increased ES','element','chaos'],
                   'Amulets':['chaos','element'],'Boots':['element'],'Gloves':['element'],'Belts':['element'],
                   'Rings':['element'],'Body Armours':['element','increased armour','increased evasion','deflection','elemental mitigation']}.get(cls,[])
        for i,(lo,hi,ilvl) in enumerate(profiles.DATA['ranges'].get(cls,{}).get(group,[]),1):
            if lo<=nums[0]<=hi and level>=ilvl:
                tier,source=i,'range'
        if key in available:
            for i,(lo,hi,ilvl) in enumerate(RULES['ranges'][key],1):
                if group in RULES['elementUnlocks']:
                    ilvl=RULES['elementUnlocks'][group][i-1]
                if lo<=nums[0]<=hi and level>=ilvl:
                    tier,source=i,'range'
        if cls=='Rings' and group=='physical attack':
            hits=[i for i,(a,b,c,d,l) in enumerate(RULES['ringPhysical'],1)
                  if level>=l and a<=nums[0]<=b and c<=nums[1]<=d]
            if len(hits)>1:
                source='ambiguous T1/T2'
            elif hits==[1]:
                tier,source=1,'range'
    if peak and not tier and not quality and not states:
        tier,source=1,'range'
    return Mod(side,group,tier,'\n'.join(filter(None,[header,*lines])),source,states,peak if tier==1 else '')

def appraise(raw):
    r=parse(raw)
    if r is None:
        return None
    if r.rarity=='Rare' and r.parsed and r.profile and r.profile not in ('Passive','Recovery'):
        plans.rare(r)
    else:
        plans.judge(profiles.score(r,any(r.cls==x[0] and r.base in x[3] for x in RULES['recipes'])))
    return r if r.recipe in (plans.pivots.STOP,plans.pivots.LAST,plans.pivots.CHECK) else equipped.apply(r)

def parse(raw):
    text='\n'.join(x.strip().strip('\\').strip() for x in raw.strip().lstrip('\ufeff').splitlines())
    r=Result()
    if not text.startswith('Item Class:'):
        return None
    def review(msg):
        return r.finish('Review',msg,'Check advanced item text before spending or selling.')
    blocks=re.split(r'\n-{4,}\n',text)
    head=blocks[0].splitlines()
    if len(head)<3 or not head[1].startswith('Rarity:') or text.count('Item Class:')!=1:
        return review('Paste one complete English item.')
    r.cls=cls=head[0][11:].strip()
    r.rarity=head[1][7:].strip()
    name=head[-1]
    r.name=head[2] if len(head)>3 else name
    # Quality can decorate the display name but never changes the base.
    if r.rarity in ('Normal','Magic') and name.startswith('Superior ') and re.search(r'^Quality.*:',text,re.M):
        name=name.removeprefix('Superior ')
    matches=[(entry,b) for entry in RULES['recipes'] for b in entry[3]
             if cls==entry[0] and (b==name or (r.rarity=='Magic' and re.search(r'(?:^| )'+re.escape(b)+r'(?: of .+)?$',name)))]
    r.base=matches[0][1] if matches else name
    level=re.search(r'^Item Level:\s*(\d+)$',text,re.M)
    r.level=int(level[1]) if level else 0
    profiles.identify(r,name)
    if matches:
        r.base=matches[0][1]
    if r.rarity=='Unique':
        return r.finish('Excluded','Unique item.','Use a unique price checker.')
    r.core=[l for l in text.split('Item Level:')[0].splitlines()[len(head):] if l and not l.startswith('----')]
    if r.profile=='Martial':
        speed=re.search(r'^Attacks per Second: ([\d.]+)',text,re.M|re.I)
        damage=re.search(r'^Physical Damage: (\d+)\s*[-–—]\s*(\d+)',text,re.M)
        if speed and damage and re.fullmatch(r'\d+(?:\.\d+)?',speed[1]):
            dps=(int(damage[1])+int(damage[2]))*.5*float(speed[1])
            r.core.append(f'Physical DPS ≈ {dps:.1f}')
    r.info=re.findall(r'^(?:Quality[^:]*|Sockets|Armour|Evasion Rating|Energy Shield):.*$',text,re.M)
    if re.search('^Unidentified$',text,re.M):
        return r.finish('Identify first','Affixes are hidden.','Identify and copy again.')
    if not 1<=r.level<=100:
        return review('Missing or invalid item level.')
    status=status_text(text[level.end():])
    flags=re.findall(r'\b(?:Mirrored|Fractured|Desecrated|Sanctified|Synthesised|Split|Unmodifiable|Forgemark|Bloodmarked|Talismanised|Vaal Implicit|Abyssal|Crafted)\b',status,re.I)
    # Corrupted Blood in a modifier describes an effect, not the item's status.
    if re.search(r'^(?:Corrupted(?: Item)?$|\{\s*(?:Corrupted\b|Corruption Enhancement\b))|\(corrupted\)$',
                 status,re.I|re.M):
        flags.append('Corrupted')
    flags.extend(re.findall(r'\b(?:Unrevealed|Bloodmark|Runeforged|Hallowed|Duplicated|Soulbound)\b',status,re.I))
    r.states=tuple(dict.fromkeys(x.title() for x in flags))
    r.restricted=bool(flags)
    after=re.sub(r'(?m)^(?:Corrupted|Mirrored|Fractured|Sanctified|Split|Unmodifiable|Equipped|Note: .*|Right click .*|Place into .*|Can only .*|Used when .*|Can be traded.*)$','',text[level.end():].strip())
    r.core.extend(re.findall(r'^Grants? Skill: .+$',after,re.M))
    after=re.sub(r'^Grants? Skill: .+$','',after,flags=re.M)
    quality=bool(re.search(r'^Quality.*[1-9]',text,re.M))
    for block in re.split(r'^-{4,}$',after,flags=re.M):
        lines=[l for l in block.splitlines() if l and not re.fullmatch(r'(?:Fractured|Desecrated|Sanctified|Corrupted|Mirrored)(?: Item)?',l,re.I)]
        while lines:
            first=lines.pop(0)
            header=first if first.startswith('{') else ''
            body=[] if header else [first]
            if header:
                while lines and not lines[0].startswith('{'):
                    body.append(lines.pop(0))
            if re.search(r'\((implicit|rune|socket|enchant|scourge)\)|^\{ (?:(?:Corruption|Corrupted|Sanctified) )?(Implicit|Rune|Socket|Enchant|Enhancement|Augment)|^Allocates ',first,re.I):
                r.extras.append('\n'.join([first]+(body if header else [])))
                continue
            if not body or (header and not re.match(r'^\{ (?:(?:Fractured|Desecrated|Sanctified|Crafted) )*(Prefix|Suffix) Modifier.*\}$',header)):
                return review('Unrecognised modifier header or missing roll.')
            r.mods.append(modifier(header,body,cls,r.level,quality))
    for mod in r.mods:
        natural.identify(r,mod)
        if 'BaseLocalDefencesAndDefencePercent' in mod.pool_ids:
            mod.group='mixed flat and increased defence'
    r.parsed=True
    if flags:
        return review('Special item • '+', '.join(dict.fromkeys(flags)))
    if r.rarity=='Rare':
        return r
    if not matches or r.rarity!='Magic':
        return review('This base or rarity is outside the current rules.')
    (_,r.recipe,preferred,_,prefix,suffix),_=matches[0]
    groups={m.group for m in r.mods}
    p=sum(m.side=='Prefix' for m in r.mods)
    s=sum(m.side=='Suffix' for m in r.mods)
    limit=1
    r.info.append(f'Preferred ilvl {preferred}+   •   Prefixes {p}/{limit}   •   Suffixes {s}/{limit}')
    r.info.append('Missing prefix options: '+', '.join(g for g in prefix if g not in groups))
    if cls=='Body Armours' and suffix[0]!='resists' and suffix[0] not in groups:
        r.info.append('Missing explicit '+suffix[0])
    if not r.mods or '?' in groups or p+s!=len(r.mods) or max(p,s)>limit or len(groups)!=len(r.mods):
        return review('Unknown family, missing affix or uncertain slot count.')
    if any(not m.tier or m.tier>15 for m in r.mods):
        return review('Uncertain tier • '+', '.join(m.group+' ('+m.source+')' for m in r.mods if not m.tier))
    if r.level<preferred:
        return review(f'Below the preferred ilvl {preferred} for this recipe.')
    r.confidence='Medium' if any(m.source!='game' for m in r.mods) else 'High'
    def useful(m):
        return m.group in (prefix if m.side=='Prefix' else suffix) or (m.group in RES and m.side=='Suffix')
    good=[m for m in r.mods if useful(m) and m.useful]
    strong=[m for m in good if m.strong]
    summary=', '.join(f'T{m.tier} {m.group}' for m in r.mods)
    weak=[m.group for m in r.mods if useful(m) and not m.useful]
    block='Weak '+', '.join(weak)+' blocks a stronger roll in the same family.' if weak else 'Off-target rolls occupy crafting slots.'
    if len(groups)==1:
        if strong:
            slot='suffix' if p else 'prefix'
            r.steps=[('Orb of Augmentation',f'Fill the open {slot} at random. Copy again before upgrading.')]
            return r.finish('Consider augmenting',summary,f'Open {slot}. Recheck after one roll.')
        return review(summary+' • one open slot.')
    if not good and all(m.tier>=4 or m.group in {'regen','thorns','stun'} for m in r.mods) and all(useful(m) or m.group in {'regen','thorns','stun'} for m in r.mods):
        return r.finish('Vendor candidate',summary,block)
    if len(good)<2 or not strong or min(m.tier for m in good)+max(m.tier for m in good)>4:
        if len(good)==2:
            block='Both rolls fit, but the pair falls below the budget target.'
        return r.finish('Review',summary+'. '+block,'Compare against a two-roll base before investing.')
    element,essence=next((k,v) for k,v in RULES['essences'].items() if k not in groups)
    r.steps=[(essence,f'Upgrade to rare with {element} resistance. Verify 1 prefix and 2 suffixes.')]
    if cls=='Helmets':
        target='flat ES' if 'flat ES' not in groups else 'increased ES'
        r.steps.extend([
            ('Omen of Dextral Exaltation','Activate before the next orb to target the final suffix.'),
            ('Greater Exalted Orb','With the omen active, fill suffix three. Prefer a missing resistance or rarity. Recheck before the next orb.'),
            ('Greater Exalted Orb',f'Only with three suffixes filled. This forces a prefix without another omen. Look for {target}.'),
            ('Preserved Rib',f'Only at two prefixes, three suffixes and no desecration. Reveal at the Well of Souls. Prefer {target} if free, otherwise hybrid ES. Copy after choosing.')])
    else:
        r.steps.append(('Exalted Orb','Optional budget roll. Both sides are open. Stop and reappraise before further investment.'))
    premium={'physical attack','all elemental'}<=groups or {'increased armour','elemental mitigation'}<=groups or {'increased evasion','deflection'}<=groups
    return r.finish('Keep' if len(strong)==2 and min(m.tier for m in strong)==1 else 'Budget candidate',
                    summary+(' • preferred pair' if premium else ' • both slots useful'),
                    'Price-check first. Choose a target before upgrading.')
