from touchstone.paths import DATA_DIR
from pathlib import Path
import json,re

FILTER=Path.home()/'Documents/My Games/Path of Exile 2/Shadow 1.0 starter.filter'
def extract(text):
    ranks={}
    economy={}
    for block in re.split(r'(?m)^Show #',text)[1:]:
        head=block.splitlines()[0]
        rows=block.split('\n\n')[0]
        bases=re.search(r'(?m)^\s*BaseType == (.+)$',rows)
        if not bases:
            continue
        names=re.findall(r'"([^"]+)"',bases[1])
        rr=re.search(r'\$type->rr(?:->jewelleryeg)? \$tier->t([1-5])(?:_|\s)',head)
        if rr:
            for n in names:
                ranks.setdefault(n,'ABCDE'[int(rr[1])-1])
        if 'normalcraft->economy' in head:
            level=re.search(r'ItemLevel >= (\d+)',rows)
            if level:
                for n in names:
                    economy.setdefault(n,[]).append([int(level[1]),'A' if 't1 ' in head else 'B'])
    return dict(ranks=ranks,economy=economy,version=re.search(r'# VERSION:\s*(\S+)',text)[1])

def load():
    try:
        data=extract(FILTER.read_text(encoding='utf-8-sig'))
        if len(data['ranks'])>100 and 'Amber Amulet' in data['ranks']:
            return data
    except (OSError,ValueError,TypeError):
        pass
    return json.loads((DATA_DIR/'bases.json').read_text(encoding='utf-8-sig'))

if __name__=='__main__':
    data=extract(FILTER.read_text(encoding='utf-8-sig'))
    (DATA_DIR/'bases.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    from collections import Counter
    print(Counter(data['ranks'].values()))
    for b in ['Amber Amulet','Hardleather Coat','Ancestral Tiara','Gold Ring','Ornate Plate','Warlord Cuirass','Ruby Ring','Rambler Jacket']:
        print(b,data['ranks'].get(b))
