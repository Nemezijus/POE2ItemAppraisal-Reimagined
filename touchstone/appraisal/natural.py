"""Natural affix families shared by the item parser and the possible-rolls window."""
from collections import defaultdict
from functools import lru_cache
import re
from touchstone.appraisal.standouts import POOLS, canonical


def key_for(r):
    cls = canonical(r.cls)
    if cls=='Flasks' and r.base.endswith(('Life Flask','Mana Flask')):
        return 'Life_Flasks' if r.base.endswith('Life Flask') else 'Mana_Flasks'
    if r.profile == 'Passive':
        return r.base.replace(' ', '_')
    if cls == 'Shields':
        for kind in ('Tower Shield', 'Crest Shield', 'Buckler', 'Targe'):
            if r.base.endswith(kind):
                return kind.replace(' ', '_')+'s'
    key = cls.replace(' ', '_')
    if cls in ('Helmets','Gloves','Body Armours','Boots'):
        parts = [code for stat,code in [('Armour','str'),('Evasion Rating','dex'),('Energy Shield','int')]
                 if any(line.startswith(stat+':') for line in r.core)]
        if not parts:
            parts = [code for code in ('str','dex','int') if re.search(r'\b'+code+r'\b',' '.join(r.core),re.I)]
        if not parts and r.base.endswith('Tiara'):
            parts = ['int']
        if parts:
            key += '_'+'_'.join(parts)
    return key


def effect(text):
    text = text.casefold().replace('’',"'").replace('\n',' / ')
    text = re.sub(r'\s*\((?:fractured|desecrated|sanctified|crafted)\)', '', text)
    # A range can be a database placeholder or a parenthesis after the actual roll.
    text = re.sub(r'(?<=\d)\([\d.]+[-–—][\d.]+\)', '', text)
    text = re.sub(r'\([\d.]+[-–—][\d.]+\)|\d+(?:\.\d+)?', '#', text)
    text = text.replace('+#','#').replace('loads an additional bolt','loads # additional bolts')
    return ' '.join(text.split())


@lru_cache(maxsize=80)
def families(key):
    # Exclusion IDs alone combine e.g. +all spells and +fire spells.
    groups = defaultdict(list)
    for side,ids,level,name,desc in POOLS.get(key,()):
        groups[side,tuple(ids),effect(desc)].append((level,name,desc))
    return {k:sorted(set(rows),reverse=True) for k,rows in groups.items()}


def identify(r,m):
    header, *body = m.raw.splitlines()
    if not header.startswith('{'):
        body.insert(0,header)
        header = ''
    named = re.search(r'"([^"]+)"',header)
    name = named[1].casefold().replace('’',"'") if named else ''
    pattern = effect('\n'.join(body))
    key = key_for(r)
    keys = [key]
    if key in ('Helmets','Gloves','Boots','Body_Armours'):
        keys = [k for k in POOLS if k.startswith(key+'_')]
    elif key == 'Shields':
        keys = ['Tower_Shields','Crest_Shields','Bucklers','Targes']
    found = set()
    for table in keys:
        for (side,ids,shape),rows in families(table).items():
            if shape != pattern or (header and m.side and side != m.side[0]):
                continue
            levels = sorted({row[0] for row in rows}, reverse=True)
            for level,n,desc in rows:
                if named and n.casefold().replace('’',"'") != name:
                    continue
                rank = levels.index(level)+1
                if m.tier and rank != m.tier:
                    continue
                found.add((side,ids,len(levels)))
    if len(found) != 1:
        return
    side,ids,count = found.pop()
    m.side = 'Prefix' if side=='P' else 'Suffix'
    m.pool_ids = ids
    m.tier_count = count
    # Keep specific build tags where available. Database recognition alone
    # does not make an effect desirable or qualify it for a rescue.
    if m.group == '?':
        m.group = re.sub(r'(?<=[a-z])(?=[A-Z])',' ',ids[0]).lower()


def tier_text(m):
    return 'T'+str(m.tier or '?')+(f'/{m.tier_count}' if m.tier_count and m.tier else '')

