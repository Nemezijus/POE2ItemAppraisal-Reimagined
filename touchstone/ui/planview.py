"""Selectable plan cards, inline decisions and local currency help."""
from touchstone.ui.typography import FONT
from touchstone.appraisal import equipped
import re
import tkinter as tk
from touchstone.crafting.advice import remedies, is_bone, selected, target, side_for, price, bone_hint
from touchstone.crafting.guide import batches, group_title
from touchstone.crafting.advanced import Advanced, eligible
from touchstone.ui import advancedview
from touchstone.crafting.plans import routes, bone_family
from touchstone.services import prices
from touchstone.crafting import pivots, checkpoint
from touchstone.ui import rollguide
import time

BG='#0e1417'
PANEL='#1a2429'
GOLD='#e6c286'
BLUE='#9dbfcf'
RED='#ffad94'
DIM='#b1c1d4'
MINT='#83d8bd'

class PlanView:
    def __init__(self,app,library):
        self.app=app
        self.t=t=app.text
        self.library=library
        self.open=set()
        self.choices={}
        self.reference=0
        self.tip=self.timer=self.hover=None
        self.widgets=[]
        self.limit=None
        self.materials=re.compile(r'(?<!\w)(?:'+'|'.join(re.escape(k) for k in sorted(library,key=len,reverse=True))+r')(?!\w)')
        for k,fg,size,weight,top,bottom in [('hero','#f5f7fc',15,'bold',8,3),('money',MINT,12,'bold',4,4),('kicker',GOLD,9,'bold',8,1),('step',GOLD,11,'bold',12,7),('material',BLUE,10,'bold',6,2),
                 ('body','#e8eef6',10,'normal',0,6),('detail',DIM,10,'normal',4,7),
                 ('caution',RED,10,'normal',7,7),('green',MINT,10,'bold',6,7)]:
            t.tag_config('cv'+k,background=PANEL,foreground=fg,font=(FONT,size,weight),
                         spacing1=top,spacing3=bottom,lmargin1=14,lmargin2=14,rmargin=12)
        t.tag_config('cvhero',font=(FONT,17,'bold'))
        t.tag_config('cvmoney',font=(FONT,13,'bold'))
        t.tag_config('gap',font=(FONT,5),spacing1=3,spacing3=3,background=BG)
        t.tag_config('divider',background='#50728b',font=(FONT,2),spacing1=0,spacing3=0)
        t.bind('<Motion>',self.motion)
        t.bind('<Leave>',self.hide)
        t.bind('<MouseWheel>',self.hide,add='+')

    def reset(self):
        self.open.clear()
        self.choices={}
        self.reference=0
        self.limit=None

    def clear(self):
        self.hide()
        for w in self.widgets:
            w.destroy()
        self.widgets.clear()
        self.t.configure(bg=BG if self.app.tab=='Craft plans' else '#192126')

    def hide(self,*_):
        if self.timer:
            self.t.after_cancel(self.timer)
        if self.tip:
            self.tip.destroy()
        self.tip=self.timer=self.hover=None

    def motion(self,event):
        t=self.t
        pos=t.index(f'@{event.x},{event.y}')
        raw=t.get(pos+' linestart',pos+' lineend')
        offset=len(t.get(pos+' linestart',pos))
        match=next((m[0] for m in self.materials.finditer(raw) if m.start()<=offset<m.end()),None)
        if self.hover==match:
            return
        self.hide()
        if match:
            self.hover=match
            self.timer=t.after(320,self.tooltip,match,event.x_root,event.y_root)

    def tooltip(self,name,x,y):
        self.timer=None
        top=self.tip=tk.Toplevel(self.t)
        top.withdraw()
        top.overrideredirect(True)
        top.attributes('-topmost',True)
        top.configure(bg='#5b748e')
        info=self.library[name][1]
        rate=self.rates.get(name)
        msg=name+('    ·    '+format(rate,'.3g')+' ex each' if rate else '')+'\n'+info
        tk.Label(top,text=msg,wraplength=310,bg='#243245',fg='#f7f0dc',justify='left',padx=14,pady=10,font=(FONT,10)).pack(padx=1,pady=1)
        top.update_idletasks()
        if x+top.winfo_reqwidth()+14>self.t.winfo_screenwidth():
            x-=top.winfo_reqwidth()+20
        if y+top.winfo_reqheight()+26>self.t.winfo_screenheight():
            y-=top.winfo_reqheight()+36
        top.geometry(f'+{max(0,x+12)}+{max(0,y+18)}')
        top.deiconify()

    @property
    def rates(self):
        return self.app.snapshot.get('rates',{})

    def line(self,text,style='body'):
        tag='cv'+style if style not in ('gap','divider','route','sub','value','stop') else style
        if style in ('material','money'):
            matches=self.materials.finditer(text) if style=='material' else re.finditer(r'\b\d[\d.,]* (ex|chaos|div)\b',text)
            start=0
            for match in matches:
                currency={'ex':'Exalted Orb','chaos':'Chaos Orb','div':'Divine Orb'}
                name=match[0] if style=='material' else currency[match[1]]
                self.t.insert('end',text[start:match.start()],tag)
                self.app.icons.inline(self.t,name,28 if style=='material' else 20,tag)
                start=match.start()
            text=text[start:]
        self.t.insert('end',text+'\n',tag)

    def control(self,title,fn,arrow=False):
        primary=title.startswith(('Start ','Track this','✓ ','• '))
        b=tk.Button(self.t,text=title,bg=MINT if primary else '#293a3e',
                    fg=BG if primary else RED if title.startswith('Bad roll') else BLUE,
                    activebackground=GOLD,activeforeground=BG,disabledforeground='#536367',
                    font=('Segoe UI',13,'bold') if arrow else (FONT,9,'bold'),
                    state='normal' if fn else 'disabled',relief='flat',bd=0,padx=10,
                    pady=2 if arrow else 5,cursor='hand2' if fn else 'arrow',command=fn)
        if not fn:b.configure(bg='#162024')
        b.bind('<MouseWheel>',lambda e:self.t.yview_scroll(-int(e.delta/120)*3,'units'))
        self.widgets.append(b)
        return b

    def buttons(self,actions,align=None):
        t=self.t
        start=t.index('end-1c')
        for title,fn in actions:
            t.window_create('end',window=self.control(title,fn),padx=4,pady=3)
        t.insert('end','\n')
        style='cvdetail'
        if align:
            style='actions_'+align
            t.tag_config(style,justify=align,spacing1=3,spacing3=12 if align=='right' else 3)
        t.tag_add(style,start,'end-1c')

    def refresh(self):
        t=self.t
        pos=t.index('@0,0')
        self.app.populate()
        t.update_idletasks()
        t.yview(pos)

    def toggle(self,key):
        self.open.symmetric_difference_update([key])
        if key=='last' and 'last' in self.open:
            s=self.app.session
            self.open.add((s.route,s.index))
        self.refresh()

    def choose(self,key,val):
        s=self.app.session
        if s:
            s.choices[key]=val
            s.rebuild()
        else:
            self.choices[key]=val
        self.refresh()

    def change_side(self):
        s=self.app.session
        s.reserve_prefix(not s.reserve)
        self.app.session_view()

    def branch(self,side):
        s=self.app.session
        if not s:
            return
        try:
            s.branch(side)
        except ValueError:
            return
        self.open.clear()
        self.app.session_view()

    def ceiling(self):
        from tkinter.simpledialog import askfloat
        number=askfloat('Remaining spend','Maximum additional spend in Exalted Orbs (0 clears it).\nUse the lower of your spare budget and realistic resale upside.',
                        minvalue=0,initialvalue=self.limit or 0,parent=self.app.root)
        if number is not None:
            self.limit=number or None
            self.app.final_badge()
            if not self.app.session:
                self.app.budgetbtn.configure(text=self.cap_label())
            self.refresh()

    def cap_label(self):
        return f'Limit   {self.limit:,.2f} ex   ·   Change' if self.limit else 'Set remaining budget…'

    def warning(self,steps):
        amounts=[prices.unit_cost(name,self.rates) for name,_ in steps]
        if not all(amounts):
            return 'Pause. Check missing prices in Rates before spending.'
        if self.limit and sum(amounts)>self.limit:
            return f'Over your remaining limit by {sum(amounts)-self.limit:,.2f} ex. Stop or choose a cheaper route.'
        return ''

    def paused(self,s):
        if (s.index and s.choices.get('goal')!=s.choices.get('opening_goal')
                and checkpoint.targets.special_rows(s.current,s.choices.get('goal'))):
            return True
        return bool(s.alert or (s.index and s.history[-1][-1].startswith(('Miss','Weak','Pause','Stop')) and not (s.early and s.index==s.early[0])))

    def fold(self,key,label,close='Collapse'):
        return (close if key in self.open else label,lambda:self.toggle(key))

    def last_prefix(self,r,s=None):
        self.line(r.base+'    /    iLvl '+str(r.level),'route')
        if s and s.alert:
            self.line('Paused   ·   Check the copied item','hero')
            self.line(s.alert,'caution')
            self.line('Do not spend again. Check the last accepted copy.','body')
        elif r.recipe in (pivots.STOP,pivots.CHECK) or (s and s.index==len(s.blocks)):
            verdict={pivots.STOP:'Vendor',pivots.CHECK:'Price-check'}.get(r.recipe,'Review')
            self.line('Stop   ·   '+verdict,'hero')
            self.line(r.reasons[0] if verdict!='Review' else s.history[-1][-1],'caution' if verdict=='Vendor' else 'body')
            self.line('Leave the last suffix open. No removal or further crafting.','detail')
        else:
            allowed,msg=pivots.budget(self.app.snapshot,self.limit,time.time())
            self.line('One last prefix' if allowed else 'Hold spending','hero')
            self.line(msg,'money' if allowed else 'caution')
            self.line('Elemental damage, critical chance and attack speed are strong. One weak prefix leaves room for one more damage roll.','body')
            self.line('Target   ·   '+pivots.last_goal(r),'material')
            if allowed:
                for i,(name,desc) in enumerate(pivots.ATTEMPT):
                    self.line(f'{chr(65+i)}    {name}    ·    {self.rates[name]:,.2f} ex','material')
                    self.line(desc,'body')
            self.line('Second weak damage roll → vendor. Strong damage → compare DPS as-is. Never annul the original pair.','caution')
            self.line('Limit is the lowest of 30 ex, 0.1 div and your remaining budget.','detail')
            if s:
                self.buttons([(self.cap_label(),self.ceiling)])
            elif allowed:
                self.buttons([('Start final attempt',lambda:self.app.pin_route('Budget'))])
        if s and s.index:
            done=[step for b in s.blocks[:s.index] for step in b]
            self.line('Completed steps at current prices    '+prices.estimate(done,self.rates),'detail')
            self.buttons([self.fold('history','Copy history','Hide history')])
            if 'history' in self.open:
                for _,_,step,result,_ in s.history[1:]:
                    self.line(f'{step:02}    {result}','detail')


    def render(self):
        app=self.app
        s=app.session
        if isinstance(s,Advanced):
            return advancedview.draw(self,s)
        r=s.origin if s else app.item
        if s and s.last_try:
            return self.last_prefix(s.current,s)
        if not s and r and r.recipe in (pivots.LAST,pivots.STOP,pivots.CHECK):
            return self.last_prefix(r)
        if s:
            self.follow(s,r)
        else:
            self.preview_goal=checkpoint.selected_goal(r,self.reference) if r and r.rarity in ('Magic','Rare') else None
            opts=routes(r,self.preview_goal)
            if not opts and r.action!='Vendor' and self.preview_goal and checkpoint.targets.special_rows(r,self.preview_goal) and not eligible(r):
                self.line('Stop and compare prices before any replacement. No safe direct upgrade.','caution')
                return
            if not opts and not eligible(r):
                self.line('No spend recommended' if r else 'Copy an item first','route')
                self.line(self.app.brief['text'] if r and r.action=='Vendor' else r.reasons[-1] if r else 'Try the magic amulet or the endgame bow.','sub')
                return
            if r.equipped and r.equipped.high:
                self.line('Price-check first · preserve '+equipped.label(r.equipped.anchor)+'.','caution')
            if r.recipe==pivots.RECIPE:
                self.line('Elemental damage   /   Physical pivot','hero')
                self.line('Copy after Haste and again after the first prefix. Strong physical damage can change the route. One weak prefix may qualify for a capped final try.','detail')
                ceiling=pivots.ceiling(r)
                if ceiling:
                    self.line('Best natural ranges at this level','kicker')
                    self.line(ceiling,'material')
            if eligible(r):
                self.line('Advanced   ·   Inspect a rare','hero')
                self.line('Choose rolls to protect. Compare the cost and risks of one change at a time.','body')
                self.buttons([('Start Advanced',lambda:app.pin_route('Advanced'))])
                self.line(' ','gap')
            for title,raw in opts.items():
                steps=selected(raw,self.choices)
                blocks=batches(steps)
                key=('full',title)
                self.line(' ','divider')
                self.line(title+'    ·    '+str(len(blocks))+(' step' if len(blocks)==1 else ' steps'),'hero')
                self.line(prices.estimate(steps,self.rates),'money')
                self.line('First    '+ '  →  '.join(n for n,_ in blocks[0]),'material')
                if blocks[0][-1][1].startswith('Guaranteed T3'):
                    self.line(blocks[0][-1][1],'caution')
                warning=self.warning(steps)
                tip='Stop after the first result and reassess.' if len(blocks)==1 else 'Finish with '+blocks[-1][-1][0]+'. Stop earlier on a weak roll.'
                if self.preview_goal and len(blocks)==1 and checkpoint.targets.special_rows(r,self.preview_goal):
                    tip='Opening cost only. Reappraise the rare before further spending.'
                if r.recipe==pivots.RECIPE:
                    tip='Stop after the first new prefix. Switch to Premium on a good hit.' if title=='Budget' else 'Two targeted prefixes, then an optional suffix reveal. Reassess after each copy.'
                self.line(warning or tip,'caution' if warning else 'detail')
                self.buttons([('Start '+title,lambda k=title:app.pin_route(k)),self.fold(key,'Full plan','Hide plan')])
                if key in self.open:
                    for i,b in enumerate(blocks,1):
                        self.step(r,title,b,i,len(blocks))
                self.line(' ','gap')
        self.line('One attempt at exchange averages. Base, retries, repairs and finishing cost extra. Hover over currency for help.','sub')

    def follow(self,s,r):
        app=self.app
        i,total=s.index,len(s.blocks)
        title=s.route
        full=('full',title)
        _,_,_,change,note=s.history[-1]
        remaining=[step for b in s.blocks[i:] for step in b]
        warning=self.warning(remaining)
        paused=self.paused(s)
        self.line(f'{r.base}    /    {title}    ·    {i} of {total} complete','route')
        result=checkpoint.assess(s,warning,paused)
        if i and not s.alert:
            caution=warning or paused or not remaining or result.message.startswith('Check value')
            self.line(result.message,'caution' if caution else 'green')
        source_notes=checkpoint.targets.advice(s.current,s.choices.get('goal'))
        if not s.alert and source_notes:
            if i and paused and s.choices.get('goal')!=s.choices.get('opening_goal'):
                self.line('Special target selected. Reappraise the current rare before spending on the new goal.','caution')
            for note_text in source_notes:self.line(note_text,'caution')
        if not source_notes and not s.adaptive and not s.alert:
            next_block=s.blocks[i] if remaining else []
            side=side_for(next_block)
            free=bool(remaining and not paused and not warning and
                      not any(n.startswith('Greater Essence') or n.endswith(' Catalyst') or is_bone(n) for n,_ in next_block))
            orb=next_block[-1][0] if next_block else ''
            floor=70 if orb=='Perfect Orb of Augmentation' else 50 if orb.startswith('Perfect') else 35 if orb.startswith('Greater') else 0
            equipped.plan_line(self,s.current,s.history[-2][0] if i else None,side,free,floor)
        if s.adaptive and not s.alert:
            if s.focus and i==2:
                self.line(pivots.direction(s.focus),'green')
            if i:
                spent=[entry for b in s.blocks[:i] for entry in b]
                self.line('Completed steps at current prices    '+prices.estimate(spent,self.rates),'detail')
        if s.alert:
            self.line('Paused   ·   Check the copied item','hero')
            self.line(s.alert,'caution')
            self.line('Do not spend again. Copy the correct item or end the plan.','body')
        elif paused or not remaining:
            self.line('Stop here' if not remaining else 'Pause   ·   Review the last roll','hero')
            self.line(change,'material')
            self.line(note,'caution' if paused else 'body')
            if remaining:
                self.line('Remaining   '+prices.estimate(remaining,self.rates),'detail')
            elif title=='Budget' and not result.options:
                self.line('Compare selling as-is before switching to Premium.','detail')
        else:
            block=s.blocks[i]
            self.line(('CHECK COST' if warning else 'UP NEXT')+f'    /    STEP {i+1:02}','kicker')
            goal=group_title(block)
            if s.adaptive:
                if i==1:
                    goal='Roll a damage prefix'
                elif i==2:
                    goal='Keep the last prefix open' if s.reserve else 'Target '+pivots.goal(s.focus)
                elif i==3:
                    goal='Optional suffix reveal'
            self.line(goal,'hero')
            self.line('  →  '.join(n for n,_ in block),'material')
            self.line('This step    '+prices.estimate(block,self.rates),'money' if not warning else 'detail')
            if i+1<total:
                self.line('Remaining including this step    '+prices.estimate(remaining,self.rates),'detail')
            if not warning:
                self.line('Stop if the remaining cost outweighs the gain over selling now.','caution')
            if i:
                self.line('Last roll    '+change,'material')
                if s.adaptive and s.reserve and i==2:
                    self.line('Try for critical damage bonus or utility. Stop after the suffix, leaving the last prefix free.','detail')
                elif not (s.early and i==s.early[0]):
                    self.line(note,'green' if note.startswith('Pivot') else 'detail')
        if warning:
            self.line(warning,'caution')
        controls=[self.fold(full,'Full plan','Focus view'),(self.cap_label(),self.ceiling)]
        if s.early and s.index==s.early[0]:
            controls.append(('Restore full route',lambda:self.branch(None)))
        elif i and not s.alert and not paused and full not in self.open:
            controls.append(self.fold('last','Bad roll on last step','Hide last step'))
        if (not source_notes and not s.adaptive and note.startswith('Pivot') and title=='Premium' and not s.alert
            and not s.early and not s.current.restricted and len(s.current.mods)==4
            and all(sum(m.side==side for m in s.current.mods)==2 for side in ('Prefix','Suffix'))):
            side='Prefix' if r.cls=='Rings' else 'Suffix'
            hand='Sinistral' if side=='Prefix' else 'Dextral'
            materials=['Omen of '+hand+' Necromancy',s.choices.get('bone','Preserved')+' Collarbone']
            self.buttons([('Finish with '+side.lower()+' reveal   '+price(materials,self.rates).split('   /')[0],lambda:self.branch(side))])
        if (not source_notes and not s.adaptive and not s.alert and i and title=='Premium' and not s.early
            and not s.current.restricted and not s.helmet and not note.startswith('Pivot')
            and s.current.rarity=='Rare' and len(s.current.mods) in (3,4)
            and all(sum(m.side==side for m in s.current.mods)<3 for side in ('Prefix','Suffix'))
            and equipped.pivot(s.history[-2][0],s.current) and not paused and remaining):
            options=s.current.equipped.targets(s.current)
            if options:
                side='Prefix' if options[0][1].startswith('P') else 'Suffix'
                hand='Sinistral' if side=='Prefix' else 'Dextral'
                from touchstone.crafting.plans import bone_family
                materials=['Omen of '+hand+' Necromancy',s.choices.get('bone','Preserved')+' '+bone_family(s.current)]
                if materials[1].startswith('Altered ') and not materials[1].endswith('Collarbone'):
                    materials[1]='Preserved '+bone_family(s.current)
                caution=self.warning([(n,'') for n in materials])
                if caution:self.line('Optional '+side.lower()+' reveal · '+caution,'caution')
                self.buttons([('Pivot · finish by '+side.lower()+' reveal   '+price(materials,self.rates).split('   /')[0],lambda k=side:self.branch(k))])
        if s.adaptive and s.focus and i==2 and not s.alert and title=='Premium':
            alternate=pivots.routes(r,s.focus,not s.reserve)['Premium'][3:5]
            label='Return to prefix' if s.reserve else 'Keep prefix open · roll suffix'
            self.buttons([(label+'    '+prices.estimate(alternate,self.rates).split('   /')[0],self.change_side)])
        self.buttons(controls)
        if not s.alert:
            if not i:self.line('Copy the item after each numbered step, then paste the result here.','detail')
            if result.options:
                label='View alternative' if result.pivot else 'View target'
                controls=[('Paste result',app.paste),self.fold('goals',label,'Hide target')]
                if 'goals' in self.open:
                    option=result.options[min(max(self.reference,0),len(result.options)-1)]
                    if (not option[0] and len(option[1])==6 and checkpoint.keys(option)!=s.choices.get('goal')
                            and (s.index or s.route in routes(s.origin,checkpoint.keys(option)))):
                        def adopt():
                            s.choices['goal']=checkpoint.keys(option)
                            if s.index==0 and s.origin.rarity in ('Magic','Rare'):
                                s.choices['source_aware']=True
                                s.choices['opening_goal']=s.choices['goal']
                                s.rebuild()
                            self.reference=0
                            self.refresh()
                        controls.append(('Use target',adopt))
                controls.append(('Check current price',app.market_button.invoke))
                self.buttons(controls,align='left')
                if 'goals' in self.open:
                    rollguide.target_view(self,s.current,result.options)
            else:
                self.buttons([('Paste result',app.paste),('Check current price',app.market_button.invoke)],align='left')

        if full in self.open:
            self.line('Route reference   ·   Do not repeat completed steps.','sub')
            for j,b in enumerate(s.blocks,1):
                self.step(r,title,b,j,total)
        elif warning and not paused and not s.alert and 'last' not in self.open:
            self.line('Open Full plan to check materials and adjust available options.','sub')
        elif not s.alert:
            if i and (paused or 'last' in self.open):
                self.step(r,title,s.blocks[i-1],i,total)
            elif remaining:
                self.step(r,title,s.blocks[i],i+1,total)
        if len(s.history)>1:
            self.buttons([self.fold('history',f'Copy history   ({len(s.history)-1})','Hide history')])
            if 'history' in self.open:
                for _,_,step,result,_ in s.history[1:]:
                    self.line(f'{step:02}    {result}','detail')


    def step(self,r,title,block,i,count):
        s=self.app.session
        done=bool(s and i<=s.index)
        current=bool(s and i==s.index+1 and not s.alert and not self.paused(s) and not self.warning([a for b in s.blocks[s.index:] for a in b]))
        mark='DONE   ' if done else 'NEXT   ' if current else ''
        key=(title,i)
        name=block[-1][0]
        bone=is_bone(name)
        state=s.current if s else r
        before=state
        if done:
            before=next((x[0] for x in reversed(s.history) if x[2]==i-1),r)
        side=side_for(block)
        if not side and (done or current or i==1):
            if sum(m.side=='Suffix' for m in before.mods)==before.limit:
                side='Prefix'
            elif sum(m.side=='Prefix' for m in before.mods)==before.limit:
                side='Suffix'
        if not side and r.recipe=='ES helmet' and i==3:
            side='Prefix'
        if not side and name.startswith('Greater Essence'):
            goal=s.choices.get('opening_goal') if s else self.preview_goal
            matching=next((k for k,v in checkpoint.targets.special_rows(r,goal).items() if v[2]==name),'')
            side='Suffix' if name.split()[-1] in ('Insulation','Thawing','Grounding','Haste') else 'Prefix'
            if matching:side='Suffix' if matching.startswith('S') else 'Prefix'
        if not side and bone:
            side='Suffix' if 'open suffix' in block[-1][1] else 'Prefix'
        if i==1:self.line(' ','gap')
        self.line(' ','divider')
        if not current or ('full',title) in self.open:
            self.line(f'{mark}{i:02}    {group_title(block)}    ·    '+prices.estimate(block,self.rates).split('   /')[0],'step')
        if done and (('full',title) in self.open or i!=s.index):
            result=next((x[3] for x in reversed(s.history) if x[2]==i),'')
            self.line(result,'caution' if s.index==i and s.history[-1][-1].startswith(('Pause','Miss','Weak','Stop')) else 'green')
        for j,(n,d) in enumerate(block):
            amount=prices.unit_cost(n,self.rates)
            cost=f'{amount:,.2f} ex' if amount else 'unpriced'
            number=f'{i}{chr(97+j)}   ' if len(block)>1 else ''
            self.line(number+n+'     ·     '+cost,'material')
            if not done:
                if is_bone(n):
                    d='Check the open slot and absence of desecration. Reveal at the Well of Souls.'
                if current and not s.adaptive and not bone and 'Exalted Orb' in n and not any(x.endswith(' Catalyst') for x,_ in block):
                    observed=equipped.guidance(before,side,False,50 if n.startswith('Perfect') else 35)
                    if observed and d.startswith('Aim for '):
                        d='Look for '+observed+'. Copy after the roll.'
                self.line(d,'body')
        if bone and not done:
            wanted='critical damage bonus or build-specific utility if offered' if r.recipe==pivots.RECIPE else target(before,side)
            self.line(side+'   /   Look for '+wanted+'.','green')
            if current and not s.adaptive and s.early:
                desired=equipped.guidance(before,side)
                if desired:self.line('Build fit if offered  ·  '+desired,'detail')
            self.line(bone_hint(before,name,side),'detail')
            self.line('For a second set of choices, check Bad roll before revealing.','detail')
            if not name.endswith('Cranium'):
                family=bone_family(r)
                variants=['Preserved','Ancient']+(['Altered'] if family=='Collarbone' else [])
                self.buttons([(('✓ ' if name.startswith(grade) else '')+grade+'  '+(format(self.rates[grade+' '+family],',.1f')+' ex' if grade+' '+family in self.rates else '?'),
                               lambda g=grade:self.choose('bone',g)) for grade in variants])
                if name.startswith('Preserved'):
                    self.line('Ancient '+family+' removes rolls below modifier level 40. Compare the premium before switching.','detail')
        if title=='Premium' and not done:
            opening=s.choices.get('opening_goal') if s else self.preview_goal
            full=batches(routes(r,opening,legacy=bool(s and not s.choices.get('source_aware'))).get('Premium',[]))
            if i<=len(full) and any(n.endswith(' Catalyst') for n,_ in full[i-1]) and not (s and s.early):
                active=any(n.endswith(' Catalyst') for n,_ in block)
                self.buttons([('Skip catalysts' if active else 'Include life catalysts',lambda v=not active:self.choose('catalysts',v))])
                self.line('Quality is consumed. Skip the stack if the likely improvement is worth less than this step.' if active else 'Only the prefix side is controlled. No extra weighting for life.','detail')
        if done and s.index==i and s.history[-1][-1].startswith(('Miss','Weak','Pause','Stop')):
            if ('seen',key) not in self.open:
                self.open.update([key,('seen',key)])
        actions=[('Hide advice' if key in self.open else 'Bad roll',lambda k=key:self.toggle(k))]
        if i==count and title=='Budget' and not done:
            self.line('Stop after this group. Compare as-is before spending more.','detail')
        self.buttons(actions)
        if key in self.open:
            if done and s.index>i:
                self.line('Past checkpoint. Never repeat this step on the current item.','caution')
            for msg in remedies(before,block,side,self.rates):
                self.line(msg,'caution' if msg.startswith(('Prefer stopping','After choosing')) else 'body')
            if s and not s.adaptive and done and s.index==i and s.route=='Premium' and not s.alert and not s.early and not state.restricted and state.limit==3 and len(state.mods) in (3,4) and all(sum(m.side==a for m in state.mods)<3 for a in ('Prefix','Suffix')):
                fam=bone_family(r)
                chosen=s.choices.get('bone','Preserved')+' '+fam
                self.line('Alternative • leave other slots empty. Choose one side, reveal once and stop. This replaces the remaining groups.','detail')
                for side,word in [('Prefix','Sinistral'),('Suffix','Dextral')]:
                    omen='Omen of '+word+' Necromancy'
                    self.line(omen+' then '+chosen+'   ≈   '+price([omen,chosen],self.rates),'material')
                self.buttons([('Finish with prefix',lambda:self.branch('Prefix')),('Finish with suffix',lambda:self.branch('Suffix'))])
        self.line(' ','gap')

