"""Equipment-specific checkpoints. Prices are direct trades from a single league hour."""
from touchstone.appraisal.profiles import tag, DATA
from touchstone.crafting.plans import bone_family
from touchstone.services import prices

def is_bone(name):
    return name.endswith((' Rib',' Jawbone',' Collarbone',' Cranium'))

def price(names,rates):
    return prices.estimate([(n,'') for n in names],rates)

def side_for(block):
    for name,_ in block:
        if 'Sinistral' in name:
            return 'Prefix'
        if 'Dextral' in name:
            return 'Suffix'
    return ''

def selected(steps,choices):
    out=[]
    for name,desc in steps:
        if not choices.get('catalysts',True) and (name.endswith(' Catalyst') or name=='Omen of Catalysing Exaltation'):
            continue
        if is_bone(name) and not name.endswith('Cranium'):
            grade=choices.get('bone','Preserved')
            if grade=='Altered' and not name.endswith('Collarbone'):
                grade='Preserved'
            name=grade+' '+name.split()[-1]
        out.append((name,desc))
    return out

def target(r,side):
    groups={m.group for m in r.mods}
    if side=='Suffix':
        if r.profile=='Martial' and {'speed','critical'}<=groups:
            return 'critical damage bonus or build-specific utility if offered'
        choices={
          'Rings':'chaos resistance, a missing elemental resistance or a useful attribute',
          'Amulets':'chaos resistance or Dexterity' if any(tag(g)=='levels' for g in groups) else 'skill levels for your build',
          'Belts':'chaos resistance, Strength or charm efficiency',
          'Boots':'a missing resistance or a required attribute',
          'Gloves':'attack speed, critical chance or resistance',
          'Quivers':'projectile skill levels, attack speed or critical damage'}
        return choices.get(r.cls,{'Caster':'cast speed or critical damage','Martial':'attack speed or critical chance',
            'Minions':'ally speed or minion life','Block':'block or a missing resistance'}.get(r.profile,'a missing resistance or rarity'))
    if r.cls=='Amulets':
        if 'spirit' not in groups:
            return 'Spirit first, then life or energy shield'
        return 'life, energy shield or rarity' if 'life' not in groups else 'energy shield or rarity'
    if r.cls=='Rings':
        if 'life' not in groups:
            return 'maximum life or a complementary damage roll' if 'cast' not in groups else 'maximum life or mana'
        return 'mana or rarity' if 'cast' in groups else 'a different attack damage type or rarity'
    if r.cls=='Belts':
        return 'flask charge generation or recovery' if 'life' in groups else 'life or flask utility'
    if r.recipe=='ES helmet' or r.base.endswith('Tiara'):
        if 'flat ES' not in groups:
            return 'flat energy shield'
        return 'increased energy shield' if 'increased ES' not in groups else 'hybrid energy shield'
    return {'Martial':'flat damage or scaling that improves displayed damage per second',
            'Caster':'spell damage or extra damage compatible with the starting spells',
            'Minions':'Spirit or ally damage','Projectile':'flat attack damage or projectile speed',
            'Block':'life or local defence','Attack gloves':'flat attack damage or life',
            'Mobility':'life or local defence' if 'movement' in groups else 'movement speed',
            'Passive':'a modifier that benefits the same skills'}.get(r.profile,'a missing defence family or life')

def checkpoint(start,current,m,block):
    group=m.group
    key=tag(group)
    good=m.useful
    final=is_bone(block[-1][0])
    if start.cls=='Rings' and key=='hit' and start.recipe=='Caster ring':
        return 'Pause. Attack damage misses the caster target. Do not risk losing mana or life to remove it.'
    if final:
        if start.cls=='Amulets' and group=='spirit':
            return 'Spirit landed. Check whether it enables the intended skill reservation. Keep a useful breakpoint even below T1.'
        if start.cls=='Rings' and group=='life' and good:
            return 'Useful life finish. Stop and compare the finished ring before replacing quality.'
        if good and key in DATA['priorities'].get(start.profile,[]):
            return 'Useful finish. Compare the completed item before committing to quality or sockets.'
        return 'Stop. The reveal is uncertain or weak. Open Bad roll for the cost of a targeted retry.'
    if m.side=='Prefix' and m.strong and m.source=='game' and len(current.mods)==4:
        original={x.group for x in start.mods}
        if (start.cls=='Rings' and start.recipe!='Caster ring' and group.endswith(' attack')
            and group not in original and any(g.endswith(' attack') for g in original)):
            return 'Pivot to two damage types. Protect both attack prefixes. Compare as-is, or try a life reveal now and leave the last suffix open.'
        if (start.cls=='Amulets' and group in ('flat ES','increased ES') and 'spirit' in original
            and any(tag(g)=='levels' for g in original)):
            return 'Pivot to energy shield. Keep Spirit and skill levels. Consider a suffix reveal for chaos resistance or attributes and leave one prefix open.'
    if any(n.endswith(' Catalyst') for n,_ in block):
        if group=='life' and good:
            return 'Life landed. The catalyst quality was consumed. Compare the four-roll item before funding another step.'
        if group=='life':
            return 'Pause. This life roll occupies the family. More Flesh Catalysts cannot add a second flat life roll.'
        return 'Pause. Life missed. Do not buy another catalyst stack automatically. Check whether the roll serves this build.'
    if start.cls=='Amulets' and group=='spirit':
        return 'Spirit landed. Check the reservation breakpoint first. Do not chase a higher tier if this already enables the build.'
    if start.cls=='Amulets' and m.side=='Prefix' and 'spirit' not in {x.group for x in current.mods}:
        return 'Pause. Spirit is still missing. Reserve the last prefix for it only if the existing rolls justify the cost.'
    if start.cls=='Rings' and group=='life' and not good:
        return 'Weak life occupies the family. Stop unless the other rolls already justify the ring.'
    if start.cls=='Amulets' and key=='levels':
        return 'Keep the skill roll only if its family fits the build. Compare the same skill and Spirit breakpoint before spending.'
    if start.profile=='Martial' and key in ('physical','hit','speed','critical') and good:
        return 'Check the new damage per second and damage type. Stop if a comparable finished weapon costs less than this one plus the remaining plan.'
    if start.profile=='Mobility' and group=='movement' and not good:
        return 'Weak movement speed blocks the faster family. Stop and compare another base.'
    if key=='resist' and good:
        return 'Useful resistance. Check the combined resistances against comparable pieces before buying the next group.'
    return None

def bone_hint(r,name,side):
    if name.startswith('Altered'):
        return 'A chance at otherworldly choices. Use only for a specific effect. No guaranteed Spirit or life.'
    if name.startswith('Preserved'):
        return 'No extra minimum modifier level. Prefer this when the last roll is optional.'
    if name.startswith('Ancient'):
        extra=''
        if side=='Prefix':
            if r.cls=='Amulets' and not any(m.group=='spirit' for m in r.mods):
                extra=' Ordinary Spirit tiers above that floor start at +43. A Spirit choice is not guaranteed.'
            elif r.cls=='Rings' and not any(m.group=='life' for m in r.mods):
                extra=' Ordinary flat life tiers above that floor start at +100. Life may never appear.'
            elif r.base.endswith('Tiara') and not any(m.group=='flat ES' for m in r.mods):
                extra=' Ordinary flat energy shield tiers above that floor start at +42. The family must be open and offered.'
        return 'Minimum modifier level 40. This does not guarantee a particular tier.'+extra
    return 'For a rare jewel only. Check the reveal before choosing.'

def warning(r):
    if r.cls=='Amulets':
        return 'Protect skill levels and Spirit. A useful reservation breakpoint can matter more than tier.'
    if r.cls=='Rings':
        return 'Protect cast speed and mana. Avoid attack modifiers.' if r.recipe=='Caster ring' else 'Protect flat attack damage and resistances. Compare the ring as-is before spending on quality.'
    if r.cls=='Belts':
        return 'Check the implicit charm slots first. A better implicit can be cheaper than repairing this belt.'
    return {'Martial':'Compare weapon damage per second before paying for another roll.',
        'Caster':'Protect spell levels. Another level roll cannot simply be added to the same family.',
        'Mobility':'Protect movement speed. Weak movement speed blocks an upgrade in the same family.',
        'Attack gloves':'Keep attack damage paired with speed. One isolated high tier is a poor reason to repair.',
        'Block':'Keep block and the main defence together. Avoid risking both for one slot.',
        'Projectile':'Protect projectile levels and damage. Compare attack speed against an alternative quiver.',
        'Minions':'Protect minion levels and Spirit. Personal attack rolls do not help your allies.',
        'Passive':'Protect two effects that work together. Tier floors do not help basic jewels.'
        }.get(r.profile,'Protect the starting rolls. Compare usable defence before paying for another attempt.')

def remedies(r,block,side,rates):
    name=block[-1][0]
    yield warning(r)
    if is_bone(name):
        yield 'Before revealing, activate Omen of Abyssal Echoes for one reroll of the choices. Extra cost ≈ '+price(['Omen of Abyssal Echoes'],rates)+'. It does not improve the tier floor.'
        retry=['Omen of Light','Orb of Annulment']+[k for k,_ in block]
        yield 'After choosing, stop by default. A targeted retry costs ≈ '+price(retry,rates)+'. Only consider it on an eligible rare with exactly one revealed desecrated modifier.'
        yield '1. Activate Omen of Light. Confirm the effect, then use one Orb of Annulment. Never use the orb alone for this repair.'
        yield '2. Copy the item. Confirm the desecrated roll alone was removed and the slot is open. Repeat this group only if the upside covers another miss.'
        return
    if 'Transmutation' in name or 'Augmentation' in name:
        yield 'Stop on a weak or unrelated roll. Compare a replacement magic pair before upgrading. An upgrade retains the miss.'
        return
    if name.startswith('Greater Essence'):
        yield 'Check the guaranteed roll. If the value is low, keep it or sell as-is. Another Greater Essence cannot upgrade the same rare again.'
        yield 'A Divine Orb changes values within their ranges and can worsen your original rolls. It cannot raise an affix tier.'
        return
    if any(k.endswith(' Catalyst') for k,_ in block):
        yield 'The Exalted Orb consumes the quality with Omen of Catalysing Exaltation. More quality will not replace a weak life roll.'
        yield 'If life missed completely, leave a prefix for the reveal. Reapply final quality only after deciding to keep the item.'
    if side and r.profile!='Passive':
        removal='Omen of Sinistral Annulment' if side=='Prefix' else 'Omen of Dextral Annulment'
        yield 'Prefer stopping. '+removal+' followed by Orb of Annulment removes a random '+side.lower()+'. It can delete a valuable original roll.'
        yield 'Removal alone ≈ '+price([removal,'Orb of Annulment'],rates)+'. Repeating this group adds ≈ '+prices.estimate(block,rates)+'. Neither guarantees recovery.'
    if r.profile!='Passive' and side:
        slots={a:3-sum(m.side==a for m in r.mods)-int(a==side) for a in ('Prefix','Suffix')}
        if not any(n>0 for n in slots.values()):
            yield 'The item would be full. No room for desecration. Keep or sell as-is.'
        else:
            free=next(a for a,n in slots.items() if n>0)
            yield 'If the '+free.lower()+' is still open, look for '+target(r,free)+'. Check occupied families before spending.'
    yield 'A failed ordinary roll is not a desecrated one. Omen of Light cannot target it.'

