"""Observed combinations only. Preserve modifier sources and separate weapon sets."""
import gzip
import json
from functools import lru_cache
from touchstone.appraisal import equipped as eq
from touchstone.appraisal.affixes import catalog
from touchstone.paths import DATA_DIR


class Rolls(list):
    def __init__(self, rows, count, secondary):
        super().__init__(rows)
        self.count=count
        self.secondary=secondary


@lru_cache(None)
def archive():
    try:
        with gzip.open(DATA_DIR/'targets.json.gz','rt',encoding='utf8') as f:
            data=json.load(f)
        if data.get('version')==2:
            return data['pools']
        return {k:[[n,False,[[key,[]] for key in keys]] for n,*keys in rows]
                for k,rows in data.items()}
    except (OSError,ValueError,EOFError,KeyError):
        return {}


@lru_cache(120)
def templates(pool):
    # A key set can have multiple observed crafting methods. Prefer primary-set
    # evidence, then the most common variant. Keep the provenance of that variant.
    out={}
    for count,secondary,rows in archive().get(pool,()):
        keys=tuple(k for k,_ in rows)
        score=(not secondary,count,-sum(bool(meta) for _,meta in rows))
        if keys not in out or score>out[keys][0]:
            out[keys]=(score,{k:tuple(meta) for k,meta in rows if meta})
    return out


def sources(item,goal):
    if not goal or not isinstance(goal,(list,tuple)) or not all(isinstance(k,str) for k in goal):return {}
    return templates(eq.pool_key(item)).get(tuple(goal),(None,{}))[1]


def special_rows(item,goal):
    have={eq.effect(m) for m in item.mods}
    return {k:v for k,v in sources(item,goal).items() if k not in have}


def advice(item,goal):
    result=[]
    for key,(kind,_,source,desc) in special_rows(item,goal).items():
        side='prefix' if key.startswith('P') else 'suffix'
        if kind=='D':
            if sum(m.side.lower()==side for m in item.mods)>=3:
                result.append(f'No open {side}. Do not desecrate a full item to chase this roll.')
            else:
                result.append(f'Leave a {side} for desecration. The Well may not offer this roll.')
        elif source.startswith('Perfect'):
            result.append(f'{source} on a rare replaces a random modifier. Stop if losing a keeper is unacceptable.')
        elif item.rarity=='Rare':
            result.append(f'{source} needs a magic base. Do not apply it to this rare.')
        elif source.endswith('the Infinite'):
            result.append(f'{source} rolls a random attribute. The desired one is not guaranteed.')
        else:
            result.append(f'{source} adds the {side} when upgrading magic to rare.')
    return result


def targets(item,preferred=None):
    pool=eq.pool_key(item)
    candidates=templates(pool)
    if not candidates or not item.level:return []
    current={eq.effect(m) for m in item.mods}
    fixed={eq.effect(m) for m in item.mods if 'Fractured' in m.states}
    valuable={eq.effect(m) for m in item.mods if m.tier and m.tier<=2 and (m.useful or eq.hard(eq.effect(m)))}
    available={key:next((row for row in rows if row[1]<=item.level),None)
               for key,rows in catalog(pool).items()}
    ranked=[]
    for keys,((primary,count,_),special) in candidates.items():
        selected=set(keys)
        if not fixed<=selected or (current and not current.intersection(selected)):continue
        if any(row[1]>item.level for row in special.values()):continue
        if any(not available.get(k) and k not in special for k in keys):continue
        if any(k not in current and (('Crafted' if v[0]=='C' else 'Desecrated') in item.states)
               for k,v in special.items()):continue
        missing=len(current-selected)
        score=(not missing,not missing and list(keys)==preferred,len(valuable & selected),
               len(current & selected),len(keys)==6,primary,count,-len(special),sum(eq.hard(k) for k in keys))
        ranked.append((score,missing,keys,special,count,primary))
    ranked.sort(key=lambda row:row[0],reverse=True)
    out=[]
    for _,missing,keys,special,count,primary in ranked:
        if len(keys)<6 and (missing or any(not gap and len(rs)==6 for gap,rs in out)):continue
        if missing and out and not out[0][0]:continue
        rows=Rolls([(k,special.get(k,available.get(k))) for k in keys],count,not primary)
        out.append((missing,rows))
        if len(out)==3:break
    return out

