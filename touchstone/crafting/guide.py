"""A pinned plan is advanced only by observable, compatible item changes."""
from collections import Counter
import re
import json
from pathlib import Path
from touchstone.appraisal.engine import appraise
from touchstone.appraisal import targets, equipped
from touchstone.services import prices
from touchstone.crafting import pivots
from touchstone.appraisal.profiles import tag, DATA
from touchstone.crafting.plans import routes, bone_family
from touchstone.crafting.advice import selected, is_bone, side_for, checkpoint

DAMAGE={'Insulation':'fire','Grounding':'lightning','Thawing':'cold'}

def batches(steps):
    out=[]
    pending=[]
    for name,desc in steps:
        pending.append((name,desc))
        if not (name.startswith('Omen of ') or name.endswith('Catalyst')):
            out.append(pending)
            pending=[]
    if pending:
        out.append(pending)
    return out

def value(names,rates):
    return prices.estimate([(n,'') for n in names],rates)

def identity(m):
    body='\n'.join(x for x in m.raw.splitlines() if not x.startswith('{'))
    return m.side,re.sub(r'\([\d.]+[-–—][\d.]+\)','',body).lower().strip()

def added(before,after):
    retained=Counter(identity(m) for m in before.mods)
    changes=[]
    for m in after.mods:
        key=identity(m)
        if retained[key]:
            retained[key]-=1
        else:
            changes.append(m)
    return None if any(retained.values()) else changes

def summary(m):
    return (f'T{m.tier}  ' if m.tier else '')+' / '.join(x for x in m.raw.splitlines() if not x.startswith('{'))

def group_title(block):
    n=block[-1][0]
    if is_bone(n):
        return 'Desecrate and reveal'
    if n.startswith('Greater Essence'):
        return 'Secure a guaranteed roll'
    if any(k.endswith(' Catalyst') for k,_ in block):
        return 'Favour maximum life'
    if len(block)>1:
        return 'Target a '+('suffix' if any('Dextral' in k for k,_ in block) else 'prefix')
    if 'Exalted' in n:
        return 'Fill the remaining side'
    return n

class Session:
    def __init__(self,r,raw,route,choices=None):
        self.origin=r
        self.choices=dict(choices or {})
        self.choices.setdefault('source_aware',True)
        self.early=None
        self.route=route
        self.history=[(r,raw,0,'Starting item','Copy the changed item after each numbered group. No copy needed between letters.')]
        self.alert=''
        self.adaptive=r.recipe==pivots.RECIPE
        self.reserve=False
        self.rebuild()

    @property
    def focus(self):
        if self.adaptive and self.index>=2:
            roll=added(self.history[1][0],self.history[2][0])
            return pivots.family(roll[0]) if roll else ''
        return ''

    def reserve_prefix(self,enable):
        if self.route!='Premium' or self.alert or self.early or self.index!=2 or not self.focus:
            raise ValueError('This checkpoint cannot change the final side.')
        self.reserve=enable
        self.rebuild()

    @property
    def last_try(self):
        return self.origin.recipe==pivots.LAST or (
            self.adaptive and self.index>=2 and self.history[2][0].recipe==pivots.LAST)

    def rebuild(self):
        paths=pivots.routes(self.origin,self.focus,self.reserve) if self.adaptive else routes(self.origin,self.choices.get('opening_goal'),legacy=not self.choices['source_aware'])
        if self.adaptive and self.last_try:
            paths={k:paths['Budget']+pivots.ATTEMPT for k in paths}
        self.helmet=(self.origin.recipe=='ES helmet' and len(self.origin.steps)==5
                     and len(paths.get('Premium',()))==5 and paths[self.route][0][0].startswith('Greater Essence'))
        self.options={name:selected(steps,self.choices) for name,steps in paths.items()}
        self.blocks=batches(self.options[self.route])
        if self.early:
            at,side=self.early
            name=self.choices.get('bone','Preserved')+' '+bone_family(self.origin)
            omen='Omen of '+('Sinistral' if side=='Prefix' else 'Dextral')+' Necromancy'
            self.blocks=self.blocks[:at]+[[(omen,'Activate to force the '+side.lower()+' before desecrating.'),
                                          (name,'Use once, then reveal at the Well of Souls. Stop after choosing.')]]
            self.options[self.route]=[step for block in self.blocks for step in block]

    def branch(self,side):
        if self.adaptive or self.last_try:
            raise ValueError('Use the dedicated weapon choices.')
        if side is None and self.early and self.index==self.early[0]:
            self.early=None
        elif (side in ('Prefix','Suffix') and self.route=='Premium' and self.current.rarity=='Rare'
              and not self.alert and not self.current.restricted and not self.early
              and self.current.limit==3 and len(self.current.mods) in (3,4)
              and all(sum(m.side==s for m in self.current.mods)<3 for s in ('Prefix','Suffix'))):
            self.early=(self.index,side)
        else:
            raise ValueError('This checkpoint does not allow early desecration.')
        self.rebuild()

    def save(self,path):
        data=dict(version=2,reserve=self.reserve,route=self.route,choices=self.choices,early=self.early,items=[record[1] for record in self.history])
        Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')

    @classmethod
    def load(cls,path):
        if Path(path).stat().st_size>2000000:
            raise ValueError()
        data=json.loads(Path(path).read_text(encoding='utf-8-sig'))
        items=data['items']
        if data['version'] not in (1,2,3) or not isinstance(items,list) or not 1<=len(items)<=200:
            raise ValueError()
        if any(not isinstance(raw,str) or len(raw)>50000 for raw in items):
            raise ValueError()
        if data['version']==3:
            from touchstone.crafting.advanced import Advanced
            return Advanced.restore(data)
        choices=data.get('choices',{})
        if not isinstance(choices,dict) or not isinstance(choices.get('catalysts',True),bool) or choices.get('bone','Preserved') not in ('Preserved','Ancient','Altered'):
            raise ValueError()
        choices.setdefault('source_aware',False)
        goal=choices.get('opening_goal')
        if goal is not None and (not isinstance(goal,list) or len(goal)!=6 or not all(isinstance(k,str) for k in goal)):
            raise ValueError()
        s=cls(appraise(items[0]),items[0],data['route'],choices)
        reserve=data.get('reserve',False)
        if type(reserve)!=bool:
            raise ValueError()
        early=data.get('early')
        if early is not None and (not isinstance(early,list) or len(early)!=2 or type(early[0]) is not int or not 0<=early[0]<len(items) or early[1] not in ('Prefix','Suffix')):
            raise ValueError()
        if early and s.index==early[0]:
            s.branch(early[1])
        for raw in items[1:]:
            if not s.accept(appraise(raw),raw):
                raise ValueError()
            if reserve and s.index==2 and not s.reserve:
                s.reserve_prefix(True)
            if early and s.index==early[0] and not s.early:
                s.branch(early[1])
        if reserve!=s.reserve:
            raise ValueError()
        return s

    @property
    def current(self):
        return self.history[-1][0]

    @property
    def index(self):
        return self.history[-1][2]

    def undo(self):
        if len(self.history)>1:
            self.history.pop()
        if self.adaptive:
            if self.index<2:
                self.reserve=False
            self.rebuild()
        if self.early and self.index<self.early[0]:
            self.early=None
            self.rebuild()
        self.alert=''

    def switch(self):
        if self.last_try:
            return
        if self.early:
            self.alert='Return to the original finish before switching.'
            return
        other='Premium' if self.route=='Budget' else 'Budget'
        old=self.blocks
        new=batches(self.options[other])
        def materials(blocks):
            return [[name for name,_ in group] for group in blocks[:self.index]]
        if materials(old)!=materials(new):
            self.alert='The routes differ before this checkpoint. Keep the current route.'
            return
        self.route=other
        self.reserve=False
        self.rebuild()
        self.alert=''

    def reject(self,msg):
        self.alert=msg
        return False

    def accept(self,r,raw):
        old=self.current
        start=self.origin
        if not r or (r.cls,r.base,r.level)!=(start.cls,start.base,start.level):
            return self.reject('Different base or item level. Ignored. The pinned plan is unchanged.')
        if any(s not in ('Desecrated','Unrevealed','Crafted') for s in r.states):
            return self.reject('Stop • special item state detected. No further spending. Check the item in game.')
        if 'Unrevealed' in r.states or 'unrevealed' in raw.lower():
            return self.reject('Reveal at the Well of Souls first. Do not apply a second bone. Copy again after choosing.')
        if not r.parsed or not r.mods or any(not m.side for m in r.mods):
            return self.reject('Cannot verify the slots. Recopy with advanced descriptions. Do not repeat the last step.')
        if any(sum(m.side==s for m in r.mods)>r.limit for s in ('Prefix','Suffix')):
            return self.reject('Slot count conflict. Stop and verify the roll groups.')
        if old.rarity=='Rare' and old.name!=r.name:
            return self.reject('Different rare name. Pinned item unchanged.')
        delta=added(old,r)
        if delta==[]:
            return self.reject('Same affixes. No progress recorded. Copy after completing the whole group.')
        if self.index and is_bone(self.blocks[self.index-1][-1][0]) and len(r.mods)==len(old.mods)-1 and r.rarity=='Rare':
            removed=added(r,old)
            if removed and len(removed)==1 and 'Desecrated' in removed[0].states and not r.states:
                return self.record(r,raw,self.index-1,'Desecrated roll removed','Verify the remaining modifiers and open slot before paying for another reveal.')
        if self.index>=len(self.blocks):
            return self.reject('Route complete. Switch to Premium if compatible, or end the plan before starting another.')
        if delta is None or len(delta)!=1:
            return self.reject('Expected one new roll with all previous rolls retained. Stop and check the item. The plan stays pinned.')
        m=delta[0]
        block=self.blocks[self.index]
        orb=block[-1][0]
        expected='Magic' if 'Transmutation' in orb or 'Augmentation' in orb else 'Rare'
        if r.rarity!=expected:
            return self.reject('Unexpected rarity. No progress recorded.')
        if 'Crafted' in m.states and not orb.startswith('Greater Essence'):
            return self.reject('Unexpected crafted modifier. Check the result.')
        if 'Desecrated' in r.states and not is_bone(orb):
            return self.reject('Unexpected desecration. Do not continue the ordinary route.')
        if is_bone(orb) and 'Desecrated' not in m.states:
            return self.reject('Expected a revealed desecrated modifier. Verify it and copy again before spending.')
        side=next(('Prefix' if 'Sinistral' in k else 'Suffix' for k,_ in block if 'Sinistral' in k or 'Dextral' in k),None)
        if side and side!=m.side:
            return self.reject('Wrong side rolled. Stop. The locked plan no longer matches the item.')
        for key,(_,_,source,_) in targets.special_rows(start,self.choices.get('opening_goal') if self.choices['source_aware'] else None).items():
            if orb==source and equipped.effect(m)!=key:
                return self.reject('The added modifier does not match the selected essence. Verify the item before continuing.')
        element=DAMAGE.get(orb.split()[-1])
        if element and (m.group!=element or m.side!='Suffix'):
            return self.reject('Expected '+element+' resistance. Check the result before continuing.')
        if self.helmet and not self.early:
            expected_side=['Suffix','Suffix','Prefix','Prefix'][self.index]
            if m.side!=expected_side:
                return self.reject('Unexpected slot for this helmet route. Do not use the next currency.')
        if self.adaptive and orb==pivots.HASTE and not pivots.valid_speed(start,m):
            return self.reject('Expected the guaranteed attack speed suffix. Check the copied weapon before continuing.')
        if self.adaptive and self.index==3 and m.side!='Suffix':
            return self.reject('Expected a suffix on the finished weapon.')
        if self.last_try:
            if r.recipe==pivots.STOP:
                note='Vendor. Two weak damage prefixes and no prefix left. Skip the suffix and all repairs.'
            elif r.recipe==pivots.CHECK or pivots.family(m):
                note='Price-check. A strong damage roll landed. Compare actual DPS as-is before spending more.'
            else:
                note='Pause. Final attempt used. Verify the result before selling. Do not spend on a suffix.'
        elif self.adaptive and r.recipe==pivots.LAST:
            note='One last prefix is possible. Check the cost first. No annulments or suffix spending.'
        elif self.adaptive and not is_bone(orb):
            note=pivots.evaluate(self.index,m,self.focus,self.reserve)
        elif element and not m.useful:
            note='Pause. This resistance is low or uncertain. Check the three-roll item before funding another step.'
        elif element:
            note='Resistance secured. Compare the three-roll item before spending more.'
        elif self.helmet and not self.early:
            note=self.helmet_note(m,r)
        elif (specific:=checkpoint(start,r,m,block)):
            note=specific
        elif tag(m.group) in DATA['priorities'].get(start.profile,[]) and m.useful:
            note='Useful roll for the selected profile. Compare its value as-is before spending more.'
        elif orb.startswith('Greater Essence'):
            note='Check the guaranteed roll and slot in Equipment before continuing.'
        else:
            note='Pause. This roll is weak or unverified. Keep the original pair and avoid random removal.'
        return self.record(r,raw,self.index+1,summary(m),note)

    def helmet_note(self,m,r):
        if self.index==1:
            if m.group in ('fire','cold','lightning','chaos','rarity','minions','critical') and m.useful:
                return 'Useful third suffix. All suffixes are full. The next Exalt must be a prefix.'
            return 'Pause. Third suffix is weak or uncertain. Do not annul a resistance by accident. Continue only if a good ES prefix justifies both remaining steps.'
        has={x.group for x in r.mods}
        target='flat ES' if 'flat ES' not in has else 'increased ES' if 'increased ES' not in has else 'hybrid ES'
        if self.index==2:
            if m.group in ('flat ES','increased ES','hybrid ES') and m.useful:
                return 'Strong ES prefix. You can stop here or use the final prefix for '+target+'.'
            if m.group in ('flat ES','increased ES'):
                return 'Weak ES roll blocks a stronger roll of the same family. Prefer stopping. Only consider '+target+' if the resulting ES would still be useful.'
            return 'Miss or uncertain roll. Keep it rather than risk the original prefix. One prefix remains for a Rib targeting '+target+'.'
        if m.group in ('flat ES','increased ES','hybrid ES') and m.useful:
            return 'Useful finish. Stop and compare the completed helmet before quality or sockets.'
        return 'Stop. Check final ES and resale as-is. The targeted retry in Bad roll is expensive and can miss again.'

    def record(self,r,raw,index,change,note):
        self.history.append((r,raw,index,change,note))
        if self.adaptive:
            self.rebuild()
        self.alert=''
        return True

    def headline(self):
        if self.alert:
            return self.alert
        if self.last_try:
            return self.history[-1][-1] if self.index==len(self.blocks) else 'One last prefix only. Check the current price in Craft plans.'
        if self.index==len(self.blocks):
            return 'Route complete. Check the result before any further spending.'
        if self.history[-1][-1].startswith(('Pause','Miss','Weak')):
            return 'Pause   /   Check the cost before step '+str(self.index+1)
        return 'Next  ·  '+str(self.index+1)+'   '+group_title(self.blocks[self.index])

