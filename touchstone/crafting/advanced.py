"""Conservative one-operation planning. The player explicitly releases expendable rolls."""
import json, math, re
from dataclasses import dataclass
from pathlib import Path
from touchstone.appraisal.engine import appraise
from touchstone.services.prices import unit_cost
from touchstone.crafting.guide import identity, summary
from touchstone.appraisal.profiles import tag, DATA
from touchstone.ui.rolls import POOLS, key_for
from touchstone.appraisal.natural import effect
from touchstone.appraisal import equipped
from touchstone.crafting.plans import bone_family, worth_investing
from touchstone.crafting.advice import target

SIDES=('Prefix','Suffix')
ANNUL='Orb of Annulment'
CHAOS='Chaos Orb'
WHITTLE='Omen of Whittling'
FRACTURE='Fracturing Orb'
LIGHT='Omen of Light'
HYST='Essence of Hysteria'
BREACH='Essence of the Breach'
EXALT='Greater Exalted Orb'

def fixed(m):
    return 'Fractured' in m.states

def signature(m):
    return identity(m),tuple(sorted(m.states)),m.tier

def eligible(r):
    # Apply economics only at entry. A bad outcome must never strand a pinned plan.
    return compatible(r) and r.action in ('Craft','Price-check') and worth_investing(r)

def compatible(r):
    if not r or not r.parsed or r.rarity!='Rare' or r.limit!=3 or not r.profile or r.profile in ('Passive','Recovery'):
        return False
    if not r.mods or not all(m.side in SIDES and re.match(r'^\{ (?:\w+ )*'+m.side+r' Modifier\b',m.raw) for m in r.mods):
        return False
    if any(sum(m.side==side for m in r.mods)>3 for side in SIDES):
        return False
    if len(set(signature(m) for m in r.mods))!=len(r.mods):
        return False
    if set(r.states)-{'Fractured','Desecrated','Crafted'}:
        return False
    if any(not any(state in m.states for m in r.mods) for state in r.states):
        return False
    return all(not (fixed(m) and 'Desecrated' in m.states) for m in r.mods) and sum('Desecrated' in m.states for m in r.mods)<=1

def level(r,m):
    """Only trust a unique natural name, matching text and tier on the correct table."""
    if m.states or not m.tier or m.source!='game':
        return None
    name=re.search(r'"([^"]+)"',m.raw.splitlines()[0])
    if not name:
        return None
    table=POOLS.get(key_for(r),[])
    matches=[row for row in table if row[0]==m.side[0] and row[3]==name[1]]
    if len(matches)!=1:
        return None
    side,family,lvl,_,desc=matches[0]
    levels=sorted({x[2] for x in table if x[0]==side and x[1]==family and effect(x[4])==effect(desc)},reverse=True)
    def shape(s):
        return re.sub('[^a-z%]+','',s.lower())
    if lvl<=r.level and levels.index(lvl)+1==m.tier and shape(desc)==shape(identity(m)[1]):
        return lvl

def core(r,m):
    if r.equipped and r.equipped.high and equipped.effect(m) in r.equipped.match.split('|'):return True
    return bool(m.strong and (tag(m.group) in DATA['priorities'][r.profile] or
        (r.cls=='Gloves' and tag(m.group) in ('levels','critical'))))

def goal(r):
    if r.cls=='Gloves':
        return 'Melee • keep skill levels and critical chance or speed. Reserve a suffix for critical damage and prefixes for flat attack damage.'
    if r.cls=='Rings':
        return ('Caster • keep cast speed, mana and useful resistances.' if any(m.group=='cast' for m in r.mods)
                else 'Attack • keep complementary damage and resistances. Compare the cost of a second damage roll with another ring.')
    if r.cls=='Amulets':
        return 'Protect build-specific skill levels and enough Spirit for the reservation. Stop once both work unless an upgrade pays for the risk.'
    return 'Prefix goal • '+target(r,'Prefix')+'. Suffix goal • '+target(r,'Suffix')+'.'

def omen(side,kind):
    return 'Omen of '+('Sinistral' if side=='Prefix' else 'Dextral')+' '+kind

@dataclass(frozen=True)
class Move:
    kind:str
    materials:tuple
    pool:tuple=()
    side:str=''
    note:str=''
    def cost(self,rates):
        vals=[unit_cost(n,rates) for n in self.materials]
        return sum(vals) if all(vals) else None

def moves(r):
    if not compatible(r):
        return []
    out=[]
    live=tuple(i for i,m in enumerate(r.mods) if not fixed(m))
    des=tuple(i for i in live if 'Desecrated' in r.mods[i].states)
    vacant=[s for s in SIDES if sum(m.side==s for m in r.mods)<3]
    if des:
        out.append(Move('Remove',(LIGHT,ANNUL),des,note='Only the desecrated roll. Check the cost of another reveal before committing.'))
    if live:
        if len(r.mods)>1:
            out.append(Move('Remove',(ANNUL,),live))
        out.append(Move('Replace',(CHAOS,),live,note='One random new modifier. Its family and side may change.'))
        levels=[level(r,r.mods[i]) for i in live]
        if len(live)>1 and all(levels):
            pool=tuple(i for i,l in zip(live,levels) if l==min(levels))
            out.append(Move('Whittle',(WHITTLE,CHAOS),pool,note='Lowest natural modifier level '+str(min(levels))+'. Verify levels in game. Ties can hit any listed roll.'))
    for side in SIDES:
        pool=tuple(i for i in live if r.mods[i].side==side)
        if not pool:
            continue
        if pool!=live:
            out.append(Move('Remove',(omen(side,'Annulment'),ANNUL),pool,side))
            out.append(Move('Replace',(omen(side,'Erasure'),CHAOS),pool,side,'Only removal is restricted to this side.'))
        if 'Crafted' not in r.states and not any('essence' in m.raw.lower() for m in r.mods):
            if r.cls=='Gloves' and r.level>=36 and (side=='Suffix' or 'Suffix' in vacant) and not any('critical damage' in m.raw.lower() for m in r.mods):
                out.append(Move('Essence',(omen(side,'Crystallisation'),HYST),pool,'Suffix','Confirm the crafted slot is free. Adds a suffix with 25–29% increased Critical Damage Bonus.'))
            if r.cls in ('Rings','Amulets') and r.level>=57 and (side=='Prefix' or 'Prefix' in vacant) and not any('maximum quality' in m.raw.lower() for m in r.mods):
                out.append(Move('Essence',(omen(side,'Crystallisation'),BREACH),pool,'Prefix','Confirm the crafted slot is free. Locks +20% maximum quality in a prefix. Reserve room for Spirit or life first. Catalysts cost extra.'))
    if not r.states and r.level>=65 and not any('essence' in m.raw.lower() for m in r.mods):
        names=('Auric Gold','Eternal Gold') if r.cls in ('Rings','Amulets') else ('Sanguine Iron','Sovereign Iron') if bone_family(r)=='Jawbone' else ('Incurable Hide','Undying Hide')
        for n,floor in zip(names,(35,50)):
            out.append(Move('Reforge',(n,),note=f'Mark only the selected roll. Confirm one mark at the Reforging Bench. The random result locks permanently. Modifier level floor {floor}. Copy after reforging.'))
    if not r.states and not any('essence' in m.raw.lower() for m in r.mods) and len(live)>=4 and any(core(r,m) and m.tier==1 for m in r.mods):
        out.append(Move('Fracture',(FRACTURE,),live,note='Random permanent lock. Start only if losing the fracture attempt is affordable. A miss can lock a bad roll.'))
    for side in vacant:
        force=len(vacant)>1
        out.append(Move('Add',((omen(side,'Exaltation'),) if force else ())+ (EXALT,),(),side,'Look for '+(equipped.guidance(r,side,False,35) or target(r,side))+'. Stop on a weak result.'))
        if not des:
            for grade in ('Preserved','Ancient'):
                out.append(Move('Reveal',((omen(side,'Necromancy'),) if force else ())+ (grade+' '+bone_family(r),),(),side,
                            ('Minimum modifier level 40. ' if grade=='Ancient' else '')+'Reveal at the Well of Souls. Copy after choosing. Look for '+target(r,side)+'.'))
        if r.cls in ('Rings','Amulets') and not any('Quality' in line for line in r.core):
            groups={m.group for m in r.mods}
            weights=[]
            if side=='Prefix':
                if 'life' not in groups:
                    weights.append(('Flesh','life'))
                if 'mana' not in groups:
                    weights.append(('Neural','mana'))
                if r.cls=='Rings' and 'cast' not in groups:
                    weights.append(('Reaver','attack'))
            else:
                if 'chaos' not in groups:
                    weights.append(("Chayula's",'chaos'))
                weights.append(('Adaptive','attributes'))
                if 'cast' not in groups and (r.cls=='Amulets' or not any(tag(g)=='hit' for g in groups)):
                    weights.append(('Sibilant','caster'))
            qty=40 if any('+20% to maximum quality' in identity(m)[1] for m in r.mods) else 20
            for catalyst,goalname in weights:
                stack=f'{qty} × {catalyst} Catalyst'
                materials=(stack,'Omen of Catalysing Exaltation')+((omen(side,'Exaltation'),) if force else ())+ (EXALT,)
                out.append(Move('Weight',materials,(),side,f'From zero quality only. Confirm the {qty}% cap. Quality is consumed to favour {goalname}. No guaranteed family. Check the open pool first.'))
    return out

def selected(r,release):
    for op in moves(r):
        if op.kind=='Reforge':
            if len(release)!=1:
                continue
            op=Move(op.kind,op.materials,tuple(release),note=op.note)
        yield op

def exposed(op,release):
    return set(op.pool)-release if op.kind!='Fracture' else set()

def check(old,new,op):
    if not compatible(new) or (old.cls,old.base,old.name,old.level)!=(new.cls,new.base,new.name,new.level):
        return 'Different item, incomplete copy or restricted state. Check Equipment and copy again.'
    before={signature(m):i for i,m in enumerate(old.mods)}
    after={signature(m):m for m in new.mods}
    lost={before[k] for k in before.keys()-after.keys()}
    gained=[after[k] for k in after.keys()-before.keys()]
    if len(new.extras)!=len(old.extras) or set(new.extras)!=set(old.extras):
        return 'Implicit or enhancement changed. Recheck the item and copy again.'
    if not lost and not gained:
        return 'No visible change. Do not repeat automatically. Verify the result in game.'
    if len(lost)!=int(bool(op.pool)) or not lost.issubset(op.pool) or len(gained)!=int(op.kind!='Remove'):
        return 'Unexpected changes. Stop spending. Check the affected rolls against the last accepted copy.'
    if not gained:
        return ''
    m=gained[0]
    if op.kind=='Fracture':
        orig=old.mods[next(iter(lost))]
        if not fixed(m) or identity(m)!=identity(orig) or m.tier!=orig.tier:
            return 'Expected exactly one unchanged roll to become fractured.'
    elif op.kind=='Reforge':
        if not fixed(m):
            return 'Finish the bench operation first. Expected one new fractured roll.'
    elif op.kind=='Essence':
        if op.materials[-1]==HYST:
            if fixed(m) or not re.search(r'2[5-9]% increased critical damage bonus',identity(m)[1]):
                return 'Expected the glove critical damage suffix.'
        elif not fixed(m) or '20% to maximum quality' not in identity(m)[1]:
            return 'Expected fractured maximum quality.'
    elif fixed(m) or 'Crafted' in m.states:
        return 'Unexpected locked or crafted modifier.'
    if ('Desecrated' in m.states)!=(op.kind=='Reveal'):
        return 'Check the desecrated modifier and copy after revealing.'
    if op.kind in ('Add','Reveal','Essence','Weight') and op.side!=m.side:
        return 'Wrong side. Stop and verify the result.'
    return ''

class Advanced:
    route='Advanced'
    def __init__(self,r,raw):
        if not compatible(r):
            raise ValueError('Unsupported rare')
        self.origin=r
        self.history=[(r,raw,0,'Original','Keep every roll by default. Mark only rolls you are willing to lose.')]
        self.release=set()
        self.pending=None
        self.log=[]
        self.alert=''
        self.limit=None
        self.panel='Repair'
    @property
    def current(self):
        return self.history[-1][0]
    @property
    def index(self):
        return len(self.log)
    @property
    def spent(self):
        return sum(entry['cost'] for entry in self.log)
    def headline(self):
        if self.alert:
            return self.alert
        if self.pending:
            return 'Waiting for one update • '+self.pending[0].kind
        return 'Advanced   /   '+self.current.name
    def mark(self,i):
        if self.pending or type(i)!=int or not 0<=i<len(self.current.mods) or fixed(self.current.mods[i]):
            raise ValueError()
        self.release.symmetric_difference_update([i])
    def arm(self,op,cost):
        if self.pending or self.alert or op not in selected(self.current,self.release) or exposed(op,self.release):
            raise ValueError()
        if type(cost) not in (int,float) or not math.isfinite(cost) or cost<=0 or (self.limit and self.spent+cost>self.limit):
            raise ValueError()
        self.pending=(op,cost)
        self.alert=''
    def accept(self,r,raw):
        if not self.pending:
            if compatible(r) and r.name==self.current.name and r.base==self.current.base and r.level==self.current.level and {signature(m) for m in r.mods}=={signature(m) for m in self.current.mods}:
                self.alert=''
                return False
            self.alert='Copy ignored. Recopy the last accepted item or end the plan to reappraise.'
            return False
        op,cost=self.pending
        self.alert=check(self.current,r,op)
        if self.alert:
            return False
        old=self.current
        lost=[m for m in old.mods if signature(m) not in {signature(x) for x in r.mods}]
        added=[m for m in r.mods if signature(m) not in {signature(x) for x in old.mods}]
        change='  →  '.join(summary(m) for m in lost+added)
        note='Slot opened. Compare a refill against selling as-is. Recheck all remaining modifiers.'
        if added:
            if op.kind=='Fracture':
                note='Fracture recorded. Stop if your intended roll is still exposed. Never strip an unprotected target.'
            elif fixed(added[0]):
                note='Permanent result. Stop if this modifier makes the intended combination impossible.'
            elif core(r,added[0]):
                note='Strong roll for this profile. Keep it if it fits. Check the item price before another attempt.'
            else:
                note='Pause. Weak or uncertain result. All rolls are marked Keep again. Compare replacement cost before retrying.'
        self.log.append(dict(materials=list(op.materials),release=sorted(self.release),cost=cost))
        self.history.append((r,raw,self.index,change,note))
        self.release.clear()
        self.pending=None
        self.panel='Finish' if op.kind=='Remove' else 'Repair'
        return True
    def undo(self):
        if not self.pending and self.alert:
            self.alert=''
            return
        if not self.pending and self.log:
            self.log.pop()
            self.history.pop()
        self.pending=None
        self.release.clear()
        self.alert=''
    def save(self,path):
        log=self.log.copy()
        if self.pending:
            op,cost=self.pending
            log.append(dict(materials=list(op.materials),release=sorted(self.release),cost=cost))
        Path(path).write_text(json.dumps(dict(version=3,items=[h[1] for h in self.history],log=log,limit=self.limit,release=sorted(self.release))),encoding='utf8')
    @classmethod
    def restore(cls,data):
        items,log=data['items'],data['log']
        if not isinstance(log,list) or len(log) not in (len(items)-1,len(items)):
            raise ValueError()
        s=cls(appraise(items[0]),items[0])
        for i,rec in enumerate(log):
            for j in rec['release']:
                s.mark(j)
            op=next((a for a in selected(s.current,s.release) if list(a.materials)==rec['materials']),None)
            if not op:
                raise ValueError()
            s.arm(op,rec['cost'])
            if i+1<len(items) and not s.accept(appraise(items[i+1]),items[i+1]):
                raise ValueError()
        if not s.pending:
            for j in data['release']:
                s.mark(j)
        cap=data['limit']
        if cap is not None and (type(cap) not in (float,int) or not math.isfinite(cap) or cap<=0):
            raise ValueError()
        s.limit=cap
        return s

