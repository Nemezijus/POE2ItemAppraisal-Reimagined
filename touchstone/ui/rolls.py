"""Local natural modifier lookup. No network request when inspecting a drop."""
from touchstone.ui.typography import FONT
import json,re,tkinter as tk
from tkinter import ttk
from touchstone.crafting.plans import restrictions

from touchstone.appraisal.standouts import POOLS, ALIASES, GUIDE, canonical
PREF={
 'Defence':'maximum life|energy shield|resistance|spirit|deflection|armour also|level of|increased evasion|increased armour',
 'Block':'block|maximum life|resistance|defence|energy shield',
 'Mobility':'movement speed|maximum life|resistance|energy shield',
 'Attack gloves':'attack speed|physical damage to attacks|maximum life|resistance|critical hit',
 'Martial':'physical damage|level of|attack speed|critical hit|additional arrow',
 'Projectile':'projectile|physical damage|attack speed|critical hit',
 'Caster':'level of|spell damage|cast speed|critical hit|damage as extra',
 'Minions':'level of|spirit|allies|presence',
 'Utility':'maximum life|resistance|flask|strength',
 'Attack ring':'damage to attacks|maximum life|rarity|resistance|cast speed',
 'Skill amulet':'level of|spirit|chaos resistance|rarity|dexterity|cast speed',
 'Recovery':'charges|recovery|duration',
 'Passive':'critical|speed|maximum life|energy shield'
}

from touchstone.appraisal.natural import key_for, families, effect

def lookup(r,side):
    data=POOLS.get(key_for(r),[])
    used=set()
    occupied=set()
    for m in r.mods:
        if m.pool_ids:
            used.update(m.pool_ids)
            occupied.add((m.side[0],m.pool_ids,effect('\n'.join(x for x in m.raw.splitlines() if not x.startswith('{')))))
            continue
        name=re.search(r'"([^"]+)"',m.raw.splitlines()[0])
        if not name or not m.side:
            continue
        candidates={tuple(ids) for s,ids,level,n,_ in data if s==m.side[0] and n==name[1]}
        if len(candidates)==1:
            used.update(next(iter(candidates)))
            occupied.update((s,tuple(ids),effect(desc)) for s,ids,_,n,desc in data if s==m.side[0] and n==name[1])
    rows=[]
    for (s,ids,shape),values in families(key_for(r)).items():
        if s!=side[0]:
            continue
        allowed=[v for v in values if v[0]<=r.level]
        level,name,desc=(allowed or values[-1:])[0]
        wanted=bool(re.search(PREF.get(r.profile,'(?!)'),desc,re.I))
        status='Occupied' if (s,ids,shape) in occupied else 'Blocked' if used.intersection(ids) else 'Above level' if not allowed else 'Preferred' if wanted else 'Other'
        rows.append((status,level,desc,values,ids))
    order=['Preferred','Other','Occupied','Blocked','Above level']
    return sorted(rows,key=lambda x:(order.index(x[0]),x[2]))

def window(parent,r,side):
    dark='#0e1417'
    panel='#192126'
    gold='#e6c286'
    mint='#83d8bd'
    dim='#a9b5b7'
    fg='#edf1f8'
    w=tk.Toplevel(parent,bg=dark,padx=22,pady=14)
    w.transient(parent.winfo_toplevel())
    w.title('Touchstone   /   '+side+' pool')
    w.geometry('676x'+str(min(764,w.winfo_screenheight()-120)))
    w.minsize(530,420)
    def label(msg,color=fg,size=10,bold=False):
        a=tk.Label(w,text=msg,fg=color,bg=dark,anchor='w',justify='left',font=(FONT,size,'bold' if bold else 'normal'))
        a.pack(fill='x',pady=3)
        a.bind('<Configure>',lambda e:a.configure(wraplength=max(350,e.width-6)))
    from touchstone.ui.popup import fleeting
    from collections import Counter
    label(r.base+'    /    '+side+'es',gold,15,True)
    key=key_for(r)
    count=sum(m.side==side for m in r.mods)
    rows=lookup(r,side)
    exceptional={(rule.unlock,rule.name,rule.effect):rule.policy for rule in GUIDE.get(canonical(r.cls),()) if rule.side==side}
    def policy(row):
        _,level,desc,values,_=row
        return next((exceptional[v] for v in values if v[0]==level and v[2]==desc and v in exceptional),'')
    rows.sort(key=lambda row:(row[0] in ('Occupied','Blocked','Above level'),not bool(policy(row))))
    label(f'iLvl {r.level}    ·    {count}/{r.limit} filled    ·    '+key.replace('_',' '),dim,9)
    if count>=r.limit:
        label('Side full. Compare replacements only.',gold)
    if r.restricted:
        label(' '.join(restrictions(r)),gold,9)
    if r.profile=='Recovery':
        label('Reference only. Spawn eligibility is unverified.',gold)
    if not rows:
        label('No matching pool. Include defences and requirements when copying.')
        return fleeting(w,w)
    bar=tk.Frame(w,bg=dark)
    bar.pack(fill='x',pady=6)
    query=tk.StringVar(w)
    expand=tk.BooleanVar(w)
    tk.Label(bar,text='Search',bg=dark,fg=dim).pack(side='left',padx=6)
    tk.Checkbutton(bar,text='All levels',variable=expand,bg=dark,fg=fg,selectcolor=panel,activebackground=dark,activeforeground=gold).pack(side='right',padx=7)
    ent=tk.Entry(bar,textvariable=query,relief='flat',bg=panel,fg=fg,insertbackground=fg,font=(FONT,11))
    ent.pack(fill='x',expand=True,ipady=6)
    tabs=tk.Frame(w,bg=dark)
    tabs.pack(fill='x',pady=5)
    colors={'Preferred':mint,'Other':'#97c6d6','Occupied':gold,'Blocked':dim,'Above level':'#ffb399'}
    filters={}
    selected=tk.StringVar(w,value='All')
    for key in ['All',*colors]:
        b=tk.Button(tabs,relief='flat',bd=0,pady=6,padx=2,cursor='hand2',font=(FONT,9,'bold'),
                    command=lambda k=key:selected.set(k))
        b.pack(side='left',expand=True,fill='x',padx=1)
        filters[key]=b
    label('Blocked rolls share a group with an occupied roll. Click to see all tiers.',dim,9)
    scroll=ttk.Scrollbar(w,style='Slate.Vertical.TScrollbar')
    scroll.pack(side='right',fill='y')
    t=tk.Text(w,bg=dark,fg=fg,wrap='word',relief='flat',font=(FONT,10),width=36,padx=3,pady=5,yscrollcommand=scroll.set)
    t.pack(fill='both',expand=True)
    scroll.config(command=t.yview)
    for k,color in colors.items():
        t.tag_config(k,foreground=color,background=panel,font=(FONT,9,'bold'),spacing1=2,spacing3=8,lmargin1=12,lmargin2=12)
    t.tag_config('effect',background=panel,font=(FONT,11,'bold'),spacing1=9,spacing3=2,lmargin1=12,lmargin2=12,rmargin=8)
    t.tag_config('muted',foreground=dim,lmargin1=16,lmargin2=16,spacing3=6)
    t.tag_config('range',foreground=fg,lmargin1=16,lmargin2=16,spacing3=6)
    t.tag_config('special',foreground=gold,background=panel,font=(FONT,9,'bold'),spacing1=7,lmargin1=12)
    t.tag_config('gap',font=(FONT,3))
    opened=set()
    index={}
    def render(*_,keep=False):
        pos=t.index('@0,0')
        index.clear()
        t.config(state='normal')
        t.delete('1.0','end')
        words=query.get().casefold().split()
        hits=[row for row in rows if all(word in (str(row)+(' exceptional '+policy(row) if policy(row) else '')).casefold() for word in words)]
        counts=Counter(row[0] for row in hits)
        for k,b in filters.items():
            color=colors.get(k,fg)
            b.configure(text=k+' '+str(len(hits) if k=='All' else counts[k]),fg=dark if selected.get()==k else color,
                        bg=color if selected.get()==k else panel)
        for status,level,desc,values,ids in hits:
            if selected.get() not in ('All',status):
                continue
            token=(ids,values[0])
            show=expand.get() or token in opened
            levels=sorted({v[0] for v in values},reverse=True)
            name=next(n for l,n,d in values if l==level and d==desc)
            special=exceptional.get((level,name,desc))
            start=int(t.index('end-1c').split('.')[0])
            if special:
                t.insert('end','◆   Exceptional   /   '+special+'\n',('special','toggle'))
            t.insert('end',('−   ' if show else '+   ')+desc+'\n',('effect','toggle'))
            t.insert('end',f'{status}    ·    iLvl {level}+    ·    {name}    ·    {len(levels)} tier{"s" if len(levels)>1 else ""}\n',(status,'toggle'))
            for i in range(start,int(t.index('end-1c').split('.')[0])):
                index[i]=token
            if show:
                for l,n,d in values:
                    t.insert('end',f'T{levels.index(l)+1}    iLvl {l}   {n}   ·   {d}'+('   [locked]' if l>r.level else '')+'\n','muted' if l>r.level else 'range')
            t.insert('end',' \n','gap')
        if not index:
            t.insert('end','No matches. Choose All or clear the search.')
        t.config(state='disabled')
        t.yview(pos if keep else '1.0')
    def toggle(e):
        ids=index.get(int(t.index(f'@{e.x},{e.y}').split('.')[0]))
        if ids and not expand.get():
            opened.symmetric_difference_update([ids])
            render(keep=True)
    t.tag_bind('toggle','<Button-1>',toggle)
    t.tag_bind('toggle','<Enter>',lambda e:t.configure(cursor='hand2'))
    t.tag_bind('toggle','<Leave>',lambda e:t.configure(cursor='xterm'))
    for v in (query,expand,selected):
        v.trace_add('write',render)
    render()
    return fleeting(w,ent)

