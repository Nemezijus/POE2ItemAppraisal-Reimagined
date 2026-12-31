"""Rebuild anonymous target combinations and a coverage report. No network."""
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
import gzip
import json
import re
from build_equipped import report, lookup, effect
from touchstone.appraisal.affixes import bounds

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT/'GearCollector'/'target_sources.tsv'
TAG = re.compile(r'(?:[TC]\d+|[A-Z])')
EXTRA = re.compile(r'Can roll .*modifiers|[+-]\d+ (?:Prefix|Suffix) Modifiers? allowed',re.I)


def samples():
    seen=set()
    for asc in report.CLASSES:
        for path in sorted((report.storage(asc)/'profiles').glob('*.json')):
            p=json.loads(path.read_bytes())
            if p['id'] in seen or p['ascendancy']!=asc or p['league']!='Conquerors of Wraeclast':
                raise ValueError('Invalid source profile in '+asc)
            seen.add(p['id'])
            for item in p['items']:
                if item['color']!='rgb(255, 255, 117)':
                    continue
                pool=report.table(item)
                if pool not in report.POOLS:
                    pool=re.sub('^(Ezomyte|Vaal|Kalguuran)_','',pool)
                    pool={'Quarterstaffs':'Quarterstaves','Staffs':'Staves','Focuss':'Foci'}.get(pool,pool)
                st=(item.get('set') or 3) if item['slot'] in ('Weapon','Offhand') else 0
                yield pool,st,item['title'].splitlines()[-1],item['body'],item.get('tierMissing',False)
    if not seen:
        raise ValueError('No local gear samples')


def rules(rows):
    out=defaultdict(set)
    for pool,side,level,source,desc in rows:
        kind='D' if source=='Desecration' else 'C'
        out[pool,kind,effect(desc)].add((side,int(level),source,desc))
    return out


def read_rules():
    return rules(line.split('\t') for line in RULES.read_text(encoding='utf-8-sig').splitlines()
                 if line and not line.startswith('#'))


def candidates(pool,tag,text,refs):
    shape=effect(text)
    if tag.startswith('T') or tag in ('P','S'):
        for side,ids,tiers in lookup(pool).get(shape,()):
            if (tag==side or (tag.startswith('T') and 1<=int(tag[1:])<=tiers)):
                yield side+shape,ids,()
        return
    matches=refs.get((pool,tag[0],shape),())
    if not matches:return
    if len(matches)>1:
        nums=bounds(text)
        matches={row for row in matches if len(bounds(row[3]))==len(nums)
                 and all(min(a,b)<=x<=max(a,b) for (a,b),(x,_) in zip(bounds(row[3]),nums))}
    if len(matches)!=1:return
    side,level,source,desc=next(iter(matches))
    families=[ids for s,ids,_ in lookup(pool).get(shape,()) if s==side]
    ids=tuple(sorted({i for group in families for i in group}))
    yield side+shape,ids,(tag[0],level,source,desc)


def parse_rolls(pool,body,refs):
    lines=[x.strip() for x in body.splitlines()]
    result=[]
    for j,tag in enumerate(lines):
        if not re.fullmatch(r'T\d+|C\d+|D|P|S',tag):continue
        if j and re.fullmatch(r'(?:[TC]\d+)(?:\+[TC]\d+)*',lines[j-1]):continue
        parts=[]
        for t in lines[j+1:j+4]:
            if TAG.fullmatch(t) or re.fullmatch(r'[TC]\d+(?:\+[TC]\d+)+',t):break
            parts.append(t)
        for size in range(len(parts),0,-1):
            found=list(candidates(pool,tag,' / '.join(parts[:size]),refs))
            if found:
                result.append(found)
                break
    return result


def resolve(groups):
    # A two-sided stat such as rarity needs a unique assignment of all six slots.
    if len(groups) not in (5,6):return
    solutions=set()
    for rolls in product(*groups):
        keys=[key for key,_,_ in rolls]
        ids=[i for _,group,_ in rolls for i in group]
        if len(set(keys))!=len(keys) or len(set(ids))!=len(ids):continue
        if max(Counter(k[0] for k in keys).values())>3:continue
        if max(Counter(meta[0] for _,_,meta in rolls if meta).values(),default=0)>1:continue
        solutions.add(tuple(sorted((key,meta) for key,_,meta in rolls)))
        if len(solutions)>1:return
    return next(iter(solutions),None)


def collect(rows,refs):
    counts=defaultdict(Counter)
    audit=defaultdict(Counter)
    for pool,st,base,body,missing in rows:
        log=audit[pool]
        log['rare']+=1
        if st==2:log['secondary']+=1
        if (missing or st==3 or pool not in report.POOLS or base.endswith('Fists of Stone')
                or 'Mirrored' in body.splitlines() or EXTRA.search(body)):
            log['excluded']+=1
            continue
        combo=resolve(parse_rolls(pool,body,refs))
        if not combo:
            log['unresolved']+=1
            continue
        kinds={meta[0] for _,meta in combo if meta}
        log['full' if len(combo)==6 else 'partial']+=1
        for kind in kinds:log[kind]+=1
        counts[pool][(st==2,combo)]+=1
    pools={k:[[n,second,combo] for (second,combo),n in sorted(c.items(),key=lambda x:(-x[1],x[0]))]
           for k,c in counts.items()}
    return {'version':2,'pools':pools,'audit':audit}


def coverage(data):
    lines=['# Crafting target coverage','',
           'Counts are rare items in the Conquerors of Wraeclast archive, not sales or unique builds. '
           'Each defence combination has its own pool. Set II is counted separately from main weapons.','',
           'Full means three identified prefixes and three identified suffixes. Partial means five identified rolls. '
           'Crafted and Well count items with at least one matched source among the full and partial examples. '
           'These columns overlap. Excluded includes mirrors, extra pools, extra slots and missing metadata. '
           'Unresolved includes ambiguous sides, incompatible rolls and fewer than five matches.','',
           '| Pool | Rares | Full | Partial | Crafted | Well | Excluded | Unresolved |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    audit=data['audit']
    for k,c in sorted(audit.items())+[('Total',sum(audit.values(),Counter()))]:
        cells=[c.get(f,0) for f in ('rare','full','partial','C','D','excluded','unresolved')]
        lines.append('| '+k.replace('_',' ')+' | '+' | '.join(map(str,cells))+' |')
    lines+=['','## Most frequent matched sources on complete items','',
           'Counts below separate secondary weapons. The source is a way to obtain the observed effect. '
           'The tooltip cannot establish the exact currency the owner used. Low counts are examples only.','',
           '| Equipment | Complete items | Most frequent essence match | Most frequent Well effect |',
           '|---|---:|---|---|']
    for k,entries in sorted(data['pools'].items()):
        for secondary in (False,True):
            n=0
            stats={'C':Counter(),'D':Counter()}
            for count,second,combo in entries:
                if secondary!=second or len(combo)!=6:continue
                n+=count
                for _,meta in combo:
                    if meta:
                        kind,level,source,desc=meta
                        stats[kind][source if kind=='C' else desc]+=count
            if not n:continue
            columns=[]
            for counts in stats.values():
                columns.append(' / '.join(f'{name} ({num})' for name,num in counts.most_common(1)) or '—')
            title=k.replace('_',' ')+(' (set II)' if secondary else '')
            lines.append(f'| {title} | {n} | '+ ' | '.join(columns)+' |')
    lines+=['','## Reading the targets','',
           'Natural ranges use the copied item level. A special range comes from a matched source, before quality or other scaling. '
           'Values on kept rolls stay unchanged. A frequently worn combination is not proof every stat was intentional. '
           'Examples retain incidental rolls and cannot establish prices or the expected cost of finishing a craft.','',
           'The collector records equipped item descriptions. It does not record crafting history. '
           'Only observed pool and effect matches from the [essence catalogue](https://poe2db.tw/us/Essence) '
           'and [desecrated modifiers](https://poe2db.tw/us/Desecrated_Modifiers) enter the special source table. '
           'See also [Perfect Essence of Battle](https://poe2db.tw/us/Perfect_Essence_of_Battle).']
    return '\n'.join(lines)+'\n'


def write(data):
    dest=ROOT/'data'/'targets.json.gz'
    blob=json.dumps(data,sort_keys=True,separators=(',',':')).encode()
    tmp=dest.with_suffix('.tmp')
    tmp.write_bytes(gzip.compress(blob,mtime=0))
    tmp.replace(dest)
    (ROOT/"docs"/"CraftingTargets.md").write_text(coverage(data),encoding="utf8")
    print(len(data['pools']),'pools',sum(data['audit'].values(),Counter()))


if __name__=='__main__':
    write(collect(samples(),read_rules()))

