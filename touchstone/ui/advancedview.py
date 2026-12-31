"""Advanced uses the same selectable text, tooltips and controls as the other plans."""
from touchstone.appraisal import equipped
from tkinter.simpledialog import askfloat
from touchstone.crafting.advanced import selected, exposed, fixed, level, summary, core, SIDES, ANNUL, EXALT, omen, goal
from touchstone.crafting.plans import bone_family
from touchstone.services import prices

def money(amount,rates):
    if amount is None:
        return 'Price unavailable'
    div=rates.get('Divine Orb')
    chaos=rates.get('Chaos Orb')
    return f'{amount:,.2f} ex'+(f'  /  {amount/chaos:.2f} chaos' if chaos else '')+(f'  /  {amount/div:.2f} div' if div else '')

def draw(v,s):
    r=s.current
    line,buttons,rates=v.line,v.buttons,v.rates
    def cash(n):
        return money(n,rates)
    def total(items):
        return prices.estimate([(n,'') for n in items],rates)
    def budget():
        n=askfloat('Advanced • total limit','Maximum total in Exalted Orbs, including tracked steps.\nUse the smaller of spare funds and likely resale upside.\nEnter 0 for no limit.',initialvalue=s.limit or 0,minvalue=0,parent=v.app.root)
        if n is not None and n<1e12:
            s.limit=n or None
            v.app.populate()
    def panel(name):
        v.open.clear()
        s.panel=name
        v.app.populate()
        if name!='History':
            v.t.update_idletasks()
            v.t.yview('options')
    def mark(i):
        s.mark(i)
        v.refresh()
    def arm(op):
        s.arm(op,op.cost(rates))
        v.app.session_view()
    def names(pool):
        return '   •   '.join(labels[i]+' '+summary(r.mods[i]) for i in sorted(pool))
    labels={}
    for side in SIDES:
        ids=[i for i,m in enumerate(r.mods) if m.side==side]
        labels.update({i:side[0]+str(j) for j,i in enumerate(ids,1)})
    left=s.limit-s.spent if s.limit else None
    line('Advanced    /    '+r.base+'    ·    '+str(len(r.mods))+' of 6 rolls','route')
    line('Tracked   '+cash(s.spent)+(f'    ·    {left:,.2f} ex left' if left is not None else '    ·    No cap'),'value')
    if s.alert:
        line(s.alert,'stop')
    elif not s.pending:
        equipped.plan_line(v,r,s.history[-2][0] if s.index else None)
        if r.equipped and r.equipped.high:
            line('Preserve '+equipped.label(r.equipped.anchor)+' · compare before removing rolls.','caution')
    if s.index:
        line('Last   /   '+s.history[-1][3],'detail')
        if not s.pending:
            line(s.history[-1][-1],'caution' if s.history[-1][-1].startswith(('Pause','Permanent','Fracture')) else 'body')
    if s.pending:
        op,cost=s.pending
        line('UP NEXT    /    ONE OPERATION','kicker')
        line(op.kind+('   ·   '+op.side if op.side else ''),'hero')
        line(cash(cost),'money')
        if op.pool:
            line(('May lock   ' if op.kind=='Fracture' else 'May lose   ')+names(op.pool),'caution')
        if op.note:
            line(op.note,'body')
        if s.alert:
            line('Paused. Do not spend again. Recopy the result or end the plan and inspect separately.','caution')
            buttons([('Cancel selection',lambda:v.app.session_action('Undo'))])
            return
        for i,k in enumerate(op.materials,1):
            line(f'{i:02}   '+('Activate ' if k.startswith('Omen') else 'Use ')+k,'material')
        line('Copy once after the operation. Keep any selected omen active until you use the currency. Cancel only if you have not spent it.','detail')
        buttons([('Cancel selection',lambda:v.app.session_action('Undo'))])
        return
    if s.alert:
        buttons([('Dismiss unrelated copy',lambda:v.app.session_action('Undo'))])
        return
    buttons([('Set total limit' if not s.limit else 'Change limit',budget),('History   '+str(s.index),lambda:panel('History'))])
    if s.panel=='History':
        buttons([('Back to rolls',lambda:panel('Repair'))])
        for i,rec in enumerate(s.log,1):
            line(f'{i:02}   '+cash(rec['cost']),'step')
            line(' → '.join(rec['materials']),'material')
            line(s.history[i][3])
        line('Only confirmed changes count. Repeated identical outcomes, untracked attempts and purchases are excluded. Undo changes local history only.','detail')
        return
    if r.action=='Vendor' or not any(core(r,m) for m in r.mods):
        line('Stop by default. This item lacks a convincing combination for the profile. Compare another base first.','caution')
    elif not s.index:
        line(goal(r),'detail')
    if left is not None and left<=0:
        line('Stop. Spending limit reached.','stop')
    if not s.release and r.action!='Vendor' and any(not fixed(m) and m.tier and m.tier>=4 and m.group!='spirit' for m in r.mods):
        buttons([v.fold('suggest','Compare weak rolls','Hide comparisons')])
    if not s.release and r.action!='Vendor' and 'suggest' in v.open:
        for i,m in enumerate(r.mods):
            if fixed(m) or not m.tier or m.tier<4 or m.group=='spirit':
                continue
            candidates=[o for o in selected(r,{i}) if o.pool==(i,) and o.kind in ('Remove','Whittle','Replace','Essence','Reforge') and o.cost(rates)]
            if candidates:
                line(f'{labels[i]}   ·   {summary(m)}','step')
                for tab,kinds in [('Repair',('Remove','Whittle')),('Replace',('Replace','Essence','Reforge'))]:
                    best=min((o for o in candidates if o.kind in kinds),key=lambda o:o.cost(rates),default=None)
                    if not best:
                        continue
                    line(tab+'   /   '+' → '.join(best.materials)+'   ≈   '+total(best.materials),'material')
                    line({'Remove':'Removal only. Allow for a refill.','Reforge':'Random result locks permanently. Compare a new base first.',
                          'Essence':best.note}.get(best.kind,'Random replacement. Check modifier levels and eligible rolls first.'),'detail')
            else:
                line(labels[i]+'   ·   No priced isolated removal or replacement. Keep as-is.','detail')
    line('Release only rolls you can lose. Keep filters options. Only fractures lock rolls in game.','sub')
    for side in SIDES:
        ids=[i for i,m in enumerate(r.mods) if m.side==side]
        line(side.upper()+'ES     '+str(len(ids))+' / 3','step')
        for i in ids:
            m=r.mods[i]
            lvl=level(r,m)
            state='LOCKED' if fixed(m) else 'RELEASE' if i in s.release else 'KEEP'
            extra=' · '.join(st for st in m.states if st!='Fractured')
            msg=f'{labels[i]}   {state}    {summary(m)}'+('   ·   '+extra if extra else '')+(f'   ·   level {lvl}' if lvl else '')
            line(msg,'caution' if i in s.release else 'green' if fixed(m) else 'body')
        actions=[(('Keep ' if i in s.release else 'Release ')+labels[i],lambda i=i:mark(i)) for i in ids if not fixed(r.mods[i])]
        if actions:
            buttons(actions)
    v.t.mark_set('options','end-1c')
    v.t.mark_gravity('options','left')
    buttons([(('• ' if s.panel==k else '')+k,lambda k=k:panel(k)) for k in (('Repair','Replace','Finish','Catalysts','Fracture') if r.cls in ('Rings','Amulets') else ('Repair','Replace','Finish','Fracture'))])
    if any(core(r,r.mods[i]) for i in s.release):
        line('A high-tier roll is released. Restore Keep if you need it for this build.','caution')
    groups={'Repair':['Remove','Whittle'],'Replace':['Replace','Essence','Reforge'],'Finish':['Add','Reveal'],'Catalysts':['Weight'],'Fracture':['Fracture']}
    ops=[o for o in selected(r,s.release) if o.kind in groups[s.panel]]
    allowed=[o for o in ops if not exposed(o,s.release)]
    blocked=[o for o in ops if exposed(o,s.release)]
    if s.panel=='Repair':
        if not s.release:
            line('Release a roll above to compare removal costs. Replace includes Chaos Orbs, essences and single Forgemarks.','detail')
        if not any(o.kind=='Whittle' for o in ops):
            line('Omen of Whittling withheld. Need at least two removable rolls with verified natural levels. Tier alone is insufficient.','detail')
        if len(s.release)>1 and all(fixed(m) or i in s.release for i,m in enumerate(r.mods)) and any(fixed(m) for m in r.mods):
            line(f'Strip to fractures   /   {len(s.release)} × Orb of Annulment   ·   '+total([ANNUL]*len(s.release)),'material')
            line('Use one at a time. Stop if a remaining roll becomes worth keeping. Leave a removable roll if you plan to use a Chaos Orb.','body')
    if s.panel=='Replace':
        line('Only released rolls may be lost. One release enables a single Forgemark on eligible unfractured gear. Confirm crafted capacity in game before any essence.','detail')
    if s.panel=='Fracture':
        line('Fracturing is random. Compare buying the desired fracture first. The orb can permanently lock an unwanted roll.','caution')
    if not ops:
        line({'Repair':'Nothing eligible to remove.','Replace':'No eligible replacement. Add a roll before trying to replace one.','Catalysts':'Requires an open slot and zero starting quality. Existing quality can change copied values.','Finish':'All slots full. Review Repair first.','Fracture':'Requires an ordinary rare with at least four eligible rolls and a strong T1 target. Existing special states are excluded.'}[s.panel],'detail')
    for op in sorted(allowed,key=lambda x:x.cost(rates) or float('inf')):
        cost=op.cost(rates)
        line(' ','gap')
        line(' ','divider')
        line(op.kind+('   /   '+op.side if op.side else '')+'    ·    '+cash(cost),'step')
        line('  →  '.join(op.materials),'material')
        if op.kind=='Fracture':
            line('All '+str(len(op.pool))+' rolls can lock. No target selection.','caution')
        elif op.pool:
            line(('Only candidate   ' if len(op.pool)==1 else 'Random among released rolls   ')+names(op.pool),'green' if op.kind!='Whittle' else 'caution')
        if op.note:
            line(op.note)
        detail=('cost',op.kind,op.materials,op.side)
        actions=[]
        if op.kind in ('Reveal','Remove','Replace','Whittle'):
            actions.append(v.fold(detail,'Cost breakdown','Hide costs'))
        if detail in v.open and op.kind=='Reveal':
            line('Optional before revealing   /   Omen of Abyssal Echoes gives one reroll of the choices. Extra cost   '+total(['Omen of Abyssal Echoes'])+'. Excluded from tracked spend.','detail')
        if op.kind=='Remove':
            side=r.mods[op.pool[0]].side
            if all(r.mods[i].side==side for i in op.pool):
                other=SIDES[1-SIDES.index(side)]
                force=sum(m.side==other for m in r.mods)<3
                refill=([omen(side,'Exaltation')] if force else [])+[EXALT]
                line('Removal + one same-side refill   ≈   '+total(list(op.materials)+refill),'detail')
                refill_cost=prices.unit_cost(EXALT,rates)
                if force:
                    side_cost=prices.unit_cost(omen(side,'Exaltation'),rates)
                    refill_cost=refill_cost+side_cost if refill_cost and side_cost else None
                if left is not None and cost and refill_cost and cost<=left<cost+refill_cost:
                    line('Stop if you need that refill. This cap covers removal alone.','caution')
                if detail in v.open:
                    line('Then '+' → '.join(refill)+'. New roll is random. Stop if the extra value cannot cover both steps.','body')
                if detail in v.open and ('Desecrated' not in r.states or all('Desecrated' in r.mods[i].states for i in op.pool)):
                    reveal=([omen(side,'Necromancy')] if force else [])+['Preserved '+bone_family(r)]
                    line('Removal + same-side reveal   ≈   '+total(list(op.materials)+reveal),'detail')
        if detail in v.open and op.kind in ('Replace','Whittle') and cost:
            if left is not None:
                line(f'At most {max(0,int(left//cost))} attempts at this price before any finishing costs.','detail')
            line('5 attempts   '+cash(5*cost)+'    ·    20 attempts   '+cash(20*cost),'detail')
            line('Scenario only. Check eligibility after every change. Stop on a useful result or before exhausting your cap.','body')
        if not cost:
            line('Stop. Missing hourly price. Refresh Rates before tracking.','caution')
        elif left is not None and cost>left:
            line(f'Stop. This attempt exceeds the limit by {cost-left:,.2f} ex.','caution')
        else:
            actions.insert(0,('Track this step',lambda op=op:arm(op)))
        if actions:
            buttons(actions)
    if blocked:
        line(f'{len(blocked)} blocked   /   Keep rolls exposed','step')
        buttons([v.fold('blocked','Show risks','Hide risks')])
    if blocked and 'blocked' in v.open:
        for op in blocked:
            line(' → '.join(op.materials)+'    ·    '+total(op.materials),'material')
            line('Could lose   '+names(exposed(op,s.release)),'caution')
    line('Estimates use exchange averages. Check a comparable finished item before spending. The app cannot detect active omens or control the game.','sub')

