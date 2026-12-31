"""Rebuild anonymous six-affix templates from the local Gear Collector archive."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import json
from build_equipped import load_samples


def collect(rows):
    pools=defaultdict(Counter)
    for _,weapon_set,key,rare,_,mods,mirrored,special in rows:
        if not rare or mirrored or special or weapon_set==2 or len(mods)!=6:
            continue
        if sorted(m[0] for m in mods)!=list('PPPSSS'):
            continue
        combo=tuple(sorted(side+shape for side,shape,*_ in mods))
        if len(set(combo))==6:
            pools[key][combo]+=1
    return {key:[[count,*combo] for combo,count in counts.most_common()]
            for key,counts in pools.items()}


if __name__=='__main__':
    people,rows=load_samples()
    result=collect(rows)
    dest=Path(__file__).resolve().parents[1]/'data'/'targets.json.gz'
    dest.write_bytes(gzip.compress(json.dumps(result,separators=(',',':')).encode(),mtime=0))
    print(len(people),'characters,',len(result),'pools,',sum(x[0] for p in result.values() for x in p),'items')

