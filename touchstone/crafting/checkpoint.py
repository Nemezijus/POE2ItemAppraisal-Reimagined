"""Re-evaluate an observed goal after a verified step, without advancing the route."""
from dataclasses import dataclass,replace
from touchstone.appraisal import targets, equipped, evidence, natural
from touchstone.appraisal.affixes import bounds
from touchstone.services import marketcheck


def keys(option):
    return [key for key,_ in option[1]]


def selected_goal(item,index):
    options=targets.targets(item)
    return keys(options[min(max(index,0),len(options)-1)]) if options else None


def lines(item,option):
    existing={equipped.effect(m):m for m in item.mods}
    for key,(tier,_,_,desc) in option[1]:
        m=existing.get(key)
        side='Prefix' if key.startswith('P') else 'Suffix'
        if m:
            yield side,evidence.value(m).replace('\n',' / '),m.tier,True
        else:
            yield side,desc,tier,False


def target_text(item,option):
    out=[f'Target: Rare {item.base}',f'Item Class: {item.cls}',f'Item Level: {item.level}',
         'Observed modifier combination. New rolls show target ranges.']
    if option[0]:out.append(f'Requires replacing {option[0]} current modifier(s).')
    for side,text,tier,held in lines(item,option):
        out.append(f"{side} T{tier or '?'} ({'keep' if held else 'aim for'}): {text}")
    return '\n'.join(out)


def market_target(item,option):
    """Trade indexes hybrid lines separately and can combine repeated stats."""
    filters={}
    states={equipped.effect(m):m.states for m in item.mods}
    for (key,_),(side,text,tier,_) in zip(option[1],lines(item,option)):
        for part in text.split(' / '):
            shape=natural.effect(part)
            ids=marketcheck.stat_ids(item,shape,states.get(key,()))
            lows=[lo for lo,_ in bounds(part)]
            amount=sum(lows)/len(lows) if lows else None
            if shape in filters:
                old=filters[shape]
                total=float(old[2])+amount if amount is not None and old[2] else None
                label=old[0]+' + '+part
                filters[shape]=(label,ids,f'{total:g}' if total is not None else '','Strong',None,side[0])
            else:
                filters[shape]=(part,ids,f'{amount:g}' if amount is not None else '','Strong',tier,side[0])
    preview=replace(item,name='Six-affix target',rarity='Rare',mods=[],limit=3,equipped=None)
    return preview,(equipped.pool_key(item),list(filters.values()))


@dataclass
class Assessment:
    message:str
    options:list
    pivot:bool=False


def assess(session,warning,paused):
    if session.alert:return Assessment('Check the pasted item before spending.',[])
    current=session.current
    goal=session.choices.get('goal',[])
    options=targets.targets(current,goal)
    compatible=[o for o in options if not o[0]]
    changed=bool(goal and compatible and keys(compatible[0])!=goal)
    finished=session.index>=len(session.blocks)
    if finished or paused or warning:
        message='Stop here' if finished else 'Pause spending'
    elif changed:
        message='Pivot available'
    elif compatible:
        message='Continue' if session.index else 'Target fits'
    else:
        message='Check value'
    if compatible:
        if changed:
            previous={equipped.effect(m) for m in session.history[-2][0].mods} if session.index else set()
            added=[equipped.effect(m) for m in current.mods if equipped.effect(m) not in previous]
            lost=[k for k in goal if k not in keys(compatible[0])]
            swap=next(((k,other) for k in added for other in lost if k[0]==other[0]),None)
            reason=(f'Keep {equipped.label(swap[0])} instead of {equipped.label(swap[1])}.' if swap else
                    'Another observed combination keeps every current roll.')
        elif goal:
            reason='The affix types match. Check the tiers separately.'
        else:
            reason='An observed combination keeps every current roll.'
    elif options:
        reason='Matching examples require replacing a roll. Avoid speculative removal.'
    else:
        reason='No complete match in the sample. Compare the item as it stands.'
    if paused:
        reason='Review the last roll. A matching combination alone does not justify another attempt.'
    if finished and not paused and session.route=='Budget' and compatible:
        reason+=' Compare prices before switching to Premium.'
    return Assessment(message+'   /   '+reason,options,changed)

