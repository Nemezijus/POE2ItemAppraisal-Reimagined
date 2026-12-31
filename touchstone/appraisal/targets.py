"""Local examples use co-occurring affix families, not six independent popularity lists."""
import gzip
import json
from functools import lru_cache
from touchstone.appraisal import equipped as eq
from touchstone.appraisal.affixes import catalog
from touchstone.paths import DATA_DIR


@lru_cache(None)
def archive():
    try:
        with gzip.open(DATA_DIR/'targets.json.gz','rt',encoding='utf8') as f:
            return json.load(f)
    except (OSError,ValueError,EOFError):
        return {}


def targets(item,preferred=None):
    pool=eq.pool_key(item)
    candidates=archive().get(pool,())
    if not candidates or not item.level:return []
    current={eq.effect(m) for m in item.mods}
    fixed={eq.effect(m) for m in item.mods if 'Fractured' in m.states}
    valuable={eq.effect(m) for m in item.mods if m.tier and m.tier<=2 and (m.useful or eq.hard(eq.effect(m)))}
    available={key:next((row for row in rows if row[1]<=item.level),None)
               for key,rows in catalog(pool).items()}
    ranked=[]
    for count,*keys in candidates:
        selected=set(keys)
        if not fixed<=selected or not all(available.get(k) for k in keys):continue
        if current and not current.intersection(selected):continue
        score=(not bool(current-selected),keys==preferred and not bool(current-selected),len(valuable & selected),len(current & selected),count,sum(eq.hard(k) for k in keys))
        ranked.append((score,keys))
    ranked.sort(key=lambda row:row[0],reverse=True)
    return [(len(current-set(keys)),[(k,available[k]) for k in keys]) for _,keys in ranked[:3]]

