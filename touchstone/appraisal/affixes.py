"""Common natural roll brackets and listing annotations."""
from collections import defaultdict
from functools import lru_cache
import re
from touchstone.appraisal import natural

NUM=r'\d+(?:\.\d+)?'
INTERVAL=re.compile(rf'\(({NUM})[-–—]({NUM})\)|({NUM})')


def bounds(desc):
    return [(float(a or c),float(b or c)) for a,b,c in INTERVAL.findall(desc)]


@lru_cache(None)
def catalog(pool):
    out=defaultdict(list)
    for (side,ids,shape),rows in natural.families(pool).items():
        levels=sorted({level for level,_,_ in rows},reverse=True)
        for level,name,desc in rows:
            out[side+shape].append((levels.index(level)+1,level,name,desc))
    return dict(out)


@lru_cache(None)
def index(pool):
    rows=defaultdict(list)
    for key,tiers in catalog(pool).items():
        for tier,level,name,desc in tiers:
            for part in desc.split(' / '):
                rows[natural.effect(part)].append((key,tier,level,name,part))
    return rows


def annotate(pool,text,level,metadata=(),special=False):
    """Match by name and native side/tier when provided. Never align by array order."""
    rows=index(pool).get(natural.effect(text),())
    native=set()
    for name,tag in metadata:
        if not name:continue
        for key,tier,_,local,part in rows:
            if name.casefold().replace('’',"'")!=local.casefold().replace('’',"'"):continue
            if re.fullmatch('[PS][0-9]+',tag):
                if tag[0]!=key[0]:continue
                native.add((key[0],int(tag[1:]),part if int(tag[1:])==tier else ''))
            elif tag in ('','P','S') and (not tag or tag==key[0]):
                native.add((key[0],tier,part))
    if len(native)==1:
        side,tier,part=native.pop()
        confirmed=any(tag==side+str(tier) for _,tag in metadata)
        return side,('T ' if confirmed else '~T ')+str(tier),part
    sides={r[0][0] for r in rows}
    side=next(iter(sides)) if len(sides)==1 else '?'
    values=[float(v) for v in re.findall(NUM,text)]
    matches=set()
    if not special and values:
        for key,tier,unlock,_,part in rows:
            if str(level).isdigit() and unlock>int(level):continue
            limits=bounds(part)
            if len(limits)==len(values) and all(lo<=v<=hi for v,(lo,hi) in zip(values,limits)):
                matches.add((key[0],tier,part))
    if len(matches)==1:
        side,tier,part=matches.pop()
        return side,'~T '+str(tier),part
    return side,'T ?',''

def with_ranges(text,desc):
    if not desc:return text
    limits=iter(bounds(desc))
    def add(match):
        lo,hi=next(limits,(0,0))
        return match[0]+(f'({lo:g}–{hi:g})' if lo!=hi else '')
    return re.sub(NUM,add,text)
