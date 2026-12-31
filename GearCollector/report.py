"""Build a local, offline report of same-item prefix/suffix co-occurrence."""
from pathlib import Path
from collections import Counter, defaultdict
from html import escape as h
import json, os, re, sys, webbrowser
from types import SimpleNamespace
ROOT = Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
from touchstone.appraisal.natural import effect, families, key_for
from touchstone.appraisal.standouts import POOLS

DATA = Path(os.environ['LOCALAPPDATA'])/'Touchstone'
CLASSES = (ROOT/'classes.txt').read_text(encoding='utf-8-sig').splitlines()
def storage(asc):
    if asc not in CLASSES: raise ValueError('Unknown ascendancy')
    return DATA/asc if asc=='Infiltrator' else DATA/'Gear'/asc
SLOTS = dict(Helm='Helmets',BodyArmour='Body Armours',Boots='Boots',Gloves='Gloves',
             Belt='Belts',Ring='Rings',Ring2='Rings',Amulet='Amulets')
def table(item):
    lines=item['body'].splitlines()
    base=item['title'].splitlines()[-1]
    kind=lines[len(item['title'].splitlines())].strip()
    cls=SLOTS.get(item['slot'])
    if not cls:
        cls={'Quarterstaff':'Quarterstaves','Staff':'Staves','Focus':'Foci',
             'One Handed Sword':'One Hand Swords','Two Handed Sword':'Two Hand Swords'}.get(kind,kind+'s')
    return key_for(SimpleNamespace(cls=cls,base=base,profile='',core=lines))

def rolls(item,key):
    lines=[x.strip() for x in item['body'].splitlines()]
    result={'P':[], 'S':[]}
    for i,label in enumerate(lines[:-1]):
        if not re.fullmatch(r'T[1-9]\d?',label): continue
        if i and re.fullmatch(r'[TC]\d+',lines[i-1]):continue  # merged stats
        tier=int(label[1:])
        values=lines[i+1:i+4]
        for j,t in enumerate(values):
            if re.fullmatch(r'[A-Z]\d*',t):values=values[:j];break
        for size in range(len(values),0,-1):
            pattern=effect('\n'.join(values[:size]))
            candidates=[(side,ids,shape) for (side,ids,shape),tiers in families(key).items()
                        if shape==pattern and tier<=len(tiers)]
            if len(candidates)==1:
                side,ids,shape=candidates[0]
                result[side].append((ids,shape,tier))
            if candidates:break
    return result

def stonefist(item):
    base=item['title'].splitlines()[-1].strip()
    return item.get('specialPool')=='Fists of Stone' or (
        item['slot']=='Gloves' and re.search(r'(?:^|\s)Fists of Stone$',base,re.I)
        and re.search(r'^[PS][ \t]*\r?$',item['body'],re.M))

def render(store):
    asc=store.name
    checked=0
    second=0
    skills=Counter()
    counts=Counter()
    pairs=Counter()
    quality=Counter()
    samples=defaultdict(set)
    recent=[]
    profiles=sorted((store/'profiles').glob('*.json'),key=lambda f:f.stat().st_mtime,reverse=True)
    total=rare=matched=partial=missing=special=0
    for f in profiles:
        p=json.loads(f.read_text(encoding='utf-8-sig'))
        if p['ascendancy']!=asc or p['league']!='Conquerors of Wraeclast': raise ValueError('Wrong sample')
        checked+=int(bool(p.get('setsChecked')))
        second+=int(any(i.get('set')==2 for i in p['items']))
        skills.update(p['skills'][:1])
        flagged=any(i.get('tierMissing') and not stonefist(i) for i in p['items'])
        partial+=int(flagged)
        seen=set()
        high=set()
        types=set()
        rows=[]
        for item in p['items']:
            total+=1
            group=''
            if item['slot'] in ('Weapon','Offhand'):
                group={1:' · I',2:' · II'}.get(item.get('set'),' · Unverified')
            title=h(item['slot']+group+' · '+item['title'].splitlines()[-1])
            if item['color']!='rgb(255, 255, 117)':
                rows.append(f'<details><summary>{title}</summary><pre>{h(item["body"])}</pre></details>')
                continue
            rare+=1
            if stonefist(item):
                special+=1
                rows.append(f'<details><summary>{title} · Ascendancy gear</summary><pre>{h(item["body"])}</pre></details>')
                continue
            if item.get('tierMissing'):
                missing+=1
                rows.append(f'<details><summary>{title} · Missing tiers</summary><pre>{h(item["body"])}</pre></details>')
                continue
            key=table(item)
            base=item['title'].splitlines()[-1]
            mods=rolls(item,key)
            n=0
            if key in POOLS:types.add(key+group)
            for pids,pre,pt in mods['P']:
                for sids,suf,st in mods['S']:
                    if set(pids)&set(sids):continue
                    pair=(key+group,pre,suf)
                    seen.add(pair)
                    samples[pair].add(base)
                    if pt<=2 and st<=2:high.add(pair)
                    n+=1
            matched+=int(n>0)
            rows.append(f'<details><summary>{title} · {n} pairs</summary><pre>{h(item["body"])}</pre></details>')
        counts.update(types)
        pairs.update(seen)
        quality.update(high)
        recent.append(f'<details><summary>{"Partial · " if flagged else ""}Level {int(p["level"])} · {h(", ".join(p["skills"]) or "Skills unavailable")} · {len(rows)} items</summary>{"".join(rows)}</details>')
    page="""<!doctype html><meta charset=utf-8><title>Touchstone · CLASSNAME</title>
<style>body{background:#101820;color:#dce7ed;font:16px/1.5 Segoe UI,sans-serif;max-width:1080px;margin:4% auto;padding:0 24px}h1,summary{color:#efc785}b,th{color:#85dfbd}p,small{color:#adbdcc}table{width:100%;border-collapse:collapse;text-align:left}td,th{padding:10px;border-bottom:1px solid #334453}th{position:sticky;top:0;background:#15222e}td:nth-child(2){color:#a7cdff}td:nth-child(3){color:#d5c3ff}details{background:#182431;padding:8px 14px;margin:6px}summary{cursor:pointer}pre{white-space:pre-wrap}input{padding:9px;background:#1a2934;color:white;border:1px solid #425768;font:inherit;width:45%}</style>
<small>TOUCHSTONE &nbsp; / &nbsp; CONQUERORS OF WRAECLAST</small><h1>CLASSNAME · Equipment</h1>""".replace("CLASSNAME",h(asc))
    page+=f'<b>{len(profiles)} / 100 characters &nbsp; · &nbsp; {total} slots &nbsp; · &nbsp; {rare} rares &nbsp; · &nbsp; {matched} rares with matched pairs</b>'
    page+=f'<p>Both sets checked on {checked} profiles · {second} with set II equipment · {len(profiles)-checked} older profiles with unverified weapons</p>'
    if special:
        page+=f'<p>Fists of Stone · {special} saved separately from ordinary glove statistics. Expand profiles to inspect their modifiers.</p>'
    if partial:
        page+=f'<p><strong>{partial} partial profiles · {missing} rares without tiers excluded from pair statistics.</strong> Use Repair on the leaderboard to revisit them.</p>'
    if skills:
        page+='<p>First listed skill · '+' · '.join(f'{h(k)} ({v})' for k,v in skills.most_common(6))+'</p>'
    page+='<p>One vote per character per pair. The denominator counts characters with a rare in that equipment pool and set. Only unambiguous tier-labelled matches count. T1–2 means both rolls display T1 or T2. Equipped together does not prove a magic starting pair or a sale.</p>'
    page+='<details><summary>Inspect saved profiles · most recent first</summary>'+''.join(recent)+'</details>'
    page+='<h2>Observed pairs</h2><input placeholder="Filter by item or effect" oninput="for(let r of document.querySelectorAll(\'tbody tr\'))r.hidden=!r.textContent.toLowerCase().includes(this.value.toLowerCase())"><table><thead><tr><th>Pool / base</th><th>Prefix</th><th>Suffix</th><th>Characters</th><th>T1–2</th></tr></thead><tbody>'
    for pair,n in sorted(pairs.items(),key=lambda x:(-x[1],-quality[x[0]],x[0])):
        key,pre,suf=pair
        page+=f'<tr><td>{h(key.replace("_"," "))}<br><small>{h(", ".join(sorted(samples[pair])))}</small></td><td>{h(pre)}</td><td>{h(suf)}</td><td>{n} / {counts[key]}</td><td>{quality[pair]}</td></tr>'
    return page+'</tbody></table>'

if __name__=='__main__':
    asc=next((x for x in sys.argv[1:] if x!='--check'),'Infiltrator')
    store=storage(asc)
    out=store/'Equipment.html'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(render(store),encoding='utf8')
    if '--check' not in sys.argv:webbrowser.open(out.as_uri())

