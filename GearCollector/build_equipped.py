"""Build an anonymous aggregate from local collector profiles. No network."""
from collections import Counter,defaultdict
from itertools import product
from pathlib import Path
import json,gzip,re
import report
from touchstone.appraisal.natural import effect, families
def compile_stats(people,rows):
    groups=defaultdict(list)
    for row in rows:
        n,st,key,*rest=row
        groups[key+('@II' if st==2 else '')].append(row)
    result={'classes':sorted({a for a,s in people}),'pools':{},'characters':len(people)}
    for key,allrows in groups.items():
        g=[x for x in allrows if x[3]]
        if not g:continue
        den=Counter(people[n][0] for n in {x[0] for x in g})
        users=defaultdict(set);high=defaultdict(set);clean_high=defaultdict(set);plain=defaultdict(set);extra=defaultdict(Counter)
        bases=Counter();samples=Counter()
        for n,st,_,_,base,mods,mir,spec in g:
            bases[base]+=1
            effects={s+t:v for s,t,v,*_ in mods}
            pre=[k for k in effects if k.startswith('P')]
            suf=[k for k in effects if k.startswith('S')]
            for parts in [(k,) for k in effects]+list(product(pre,suf)):
                name='|'.join(parts)
                users[name].add(n)
                if max(effects[k] for k in parts)<=2:high[name].add(n)
                if not mir and not spec:
                    plain[name].add(n)
                    if n in high[name] and max(effects[k] for k in parts)<=2:clean_high[name].add(n)
                    samples[name]+=1
                    extra[name].update(set(effects)-set(parts))
        stats={}
        for name,ids in sorted(users.items()):
            ac=Counter(people[n][0] for n in ids)
            skills=Counter(people[n][1] for n in ids if people[n][1]!='Unlisted')
            top=sorted(skills.items(),key=lambda z:(-z[1],z[0]))
            stats[name]={'n':len(ids),'high':len(high[name]),'plain':len(plain[name]),'clean_high':len(clean_high[name]),'items':samples[name],
              'by':dict(sorted(ac.items())), 'skill':top[0] if top and top[0][1]>=5 else [],
              'extra':dict(sorted(((k,v) for k,v in extra[name].items() if v>=3),key=lambda z:(-z[1],z[0])))}
        result['pools'][key]={'den':dict(sorted(den.items())),'n':sum(den.values()),'stats':stats,
          'items':len(g),'total':len(allrows),'bases':dict(bases.most_common())}
    return result

from functools import lru_cache
@lru_cache(None)
def lookup(k):
 d=defaultdict(list)
 for (side,ids,shape),tiers in families(k).items():d[shape].append((side,ids,len({row[0] for row in tiers})))
 return d

def parse(i,k):
 lines=[a.strip() for a in i['body'].splitlines()]
 out=[]
 for j,s in enumerate(lines):
  if not re.fullmatch(r'T[1-9]\d?',s):continue
  if j and re.fullmatch(r'(?:[TC]\d+)(?:\+[TC]\d+)*',lines[j-1]):continue
  vals=[]
  for t in lines[j+1:j+4]:
   if re.fullmatch(r'[A-Z][\dA-Z+]*|\d+',t):break
   vals.append(t)
  tier=int(s[1:])
  if not vals:continue
  for size in range(len(vals),0,-1):
   pat=effect('\n'.join(vals[:size]))
   opts=lookup(k).get(pat)
   if opts:
    if len(opts)==1 and tier<=opts[0][2]:
     side,ids,maxT=opts[0]
     out.append([side,pat,tier,maxT,ids])
    break
 return out
def load_samples():
    people,rows,seen=[],[],set()
    for asc in report.CLASSES:
        for path in sorted((report.storage(asc)/'profiles').glob('*.json')):
            p=json.loads(path.read_bytes())
            if p['id'] in seen or p['ascendancy']!=asc or p['league']!='Conquerors of Wraeclast':
                raise ValueError('Invalid source profile in '+asc)
            seen.add(p['id'])
            n=len(people)
            people.append((asc,next(iter(p['skills']),'Unlisted')))
            for i in p['items']:
                slot=i['slot']
                setid=(i.get('set') or 3) if slot in ('Weapon','Offhand') else 0
                base=i['title'].splitlines()[-1].strip()
                if setid==3 or (slot=='Gloves' and base.endswith('Fists of Stone')):continue
                key=report.table(i)
                if key not in report.POOLS:
                    key=re.sub('^(Ezomyte|Vaal|Kalguuran)_','',key)
                    key={'Quarterstaffs':'Quarterstaves','Staffs':'Staves','Focuss':'Foci'}.get(key,key)
                rare=i['color']=='rgb(255, 255, 117)'
                mods=parse(i,key) if rare and not i.get('tierMissing') else []
                extra=bool(re.search('Can roll .*modifiers',i['body'],re.I))
                rows.append((n,setid,key,rare,base,mods,'Mirrored' in i['body'].splitlines(),extra))
    if not people:raise ValueError('No local gear samples')
    return people,rows

if __name__=='__main__':
    data=compile_stats(*load_samples())
    dest=Path(__file__).resolve().parents[1]/'data'/'equipped.json.gz'
    temp=dest.with_suffix('.tmp')
    temp.write_bytes(gzip.compress(json.dumps(data,separators=(',',':'),ensure_ascii=False).encode(),mtime=0))
    temp.replace(dest)
    print(data['characters'],'characters,',len(data['pools']),'pools')

