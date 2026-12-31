"""Selectable card typography shared by Roll guide and decision details."""
from touchstone.ui.typography import FONT
from touchstone.appraisal import equipped as eq
from touchstone.appraisal import evidence

INK='#edf2ef'
MUTED='#b2c2c6'
GOLD='#ebc78e'
MINT='#86e1c4'
DANGER='#ffad98'
SECTION_SIZE=15

def heading(t):
    t.tag_config('section',foreground=INK,font=(FONT,SECTION_SIZE,'bold'),
                 justify='center',spacing1=27,spacing3=9)

def popular_pairs(sig):
    """Keep actual supported prefix/suffix matches, ranked by distinct wearers."""
    if not sig:
        return []
    pool=sig.pool
    pairs=[]
    for a in sig.rolls:
        if not a.startswith('P'):continue
        for b in sig.rolls:
            if not b.startswith('S'):continue
            key=a+'|'+b
            stat=pool['stats'].get(key)
            if stat and eq.supported(pool,stat):
                pairs.append((key,stat))
    return sorted(pairs,key=lambda row:-row[1]['n'])


def build_fit(pool,stat):
    # Compare shares of rare wearers in this slot, suppressing small samples.
    rows=[(name,n,pool['den'][name]) for name,n in stat['by'].items()
          if n>=10 and pool['den'].get(name,0)>=20]
    return sorted(rows,key=lambda x:(-x[1]/x[2],-x[1],x[0]))


def details(app,t):
    from tkinter import font
    from touchstone.ui.card import ROLL_COLORS, tier_parts, TIER_MUTED, tint_rows
    from touchstone.ui.icons import Icons
    from touchstone.ui.rolls import restrictions

    r=app.item
    title=app.title['text']
    reason=app.brief['text']
    summary=app.summary[:]
    pinned=bool(app.session)
    vendor=title=='Vendor'
    sig=r.equipped
    pairs=popular_pairs(sig)
    icons=Icons(t.winfo_toplevel())
    icons.enabled=app.icons.enabled
    t.icons=icons
    t.configure(bg=app.root['bg'],selectbackground='#405264',spacing3=0,padx=22)
    def tag(name,size,colour=INK,bold=False,above=0,below=0,**options):
        t.tag_config(name,foreground=colour,font=(FONT,size,'bold' if bold else 'normal'),
                     spacing1=above,spacing3=below,spacing2=2,**options)
    tag('verdict',20,app.title['fg'],True,0,2,justify='center')
    heading(t)
    tag('reason',12,INK,True,13,4,justify='center')
    tag('combo',11,GOLD,True,9,5)
    tag('comment',11,INK,False,0,4,justify='center')
    tag('warning',10,DANGER,False,3,3)
    tag('disclose',10,GOLD,True,9,2)
    tag('context',10,MUTED,False,3,6)
    tag('buildhead',11,INK,True,7,3)
    tag('build',10,INK,True,3,3,tabs=('161p',))
    tag('count',10,MINT)
    tag('small',9,MUTED,False,0,6,lmargin1=70,lmargin2=70)
    tag('roll',11,INK,False,3,4,tabstyle='wordprocessor')
    tag('side',9,MUTED)
    tag('tier',10,INK,True)
    tag('max',9,TIER_MUTED)
    t.tag_config('valuable',background='#323022',font=(FONT,11,'bold'))
    t.tag_config('weak',background='#302126')
    for side,color in ROLL_COLORS.items():
        tag(side,11,color)
    metric=font.Font(t,font=(FONT,11,'bold'))
    opened=False
    width=0
    def line(msg,style):
        if msg:t.insert('end',msg+'\n',style)

    def affix(m,role):
        start=t.index('end-1c')
        style=m.side or 'Unknown'
        accent=()
        if role in ('Low tier','Mismatch','Off target'):
            accent=('weak',)
        elif role=='Exceptional' or (eq.hard(eq.effect(m)) and m.useful):
            accent=('valuable',)
        current,maximum=tier_parts(m)
        first=True
        for part in evidence.value(m).splitlines():
            # Wrap within the centre column so long and hybrid stats keep their tier.
            lines=['']
            for word in part.split():
                proposed=(lines[-1]+' '+word).strip()
                if lines[-1] and metric.measure(proposed)>max(120,width-177):
                    lines.append(word)
                else:lines[-1]=proposed
            for value in lines:
                t.insert('end',(m.side or 'Check') if first else '',('roll','side')+accent)
                t.insert('end','\t'+value,('roll',style)+accent)
                if first:
                    t.insert('end','\t'+current,('roll','tier')+accent)
                    t.insert('end',maximum,('roll','max')+accent)
                t.insert('end','\n',('roll',)+accent)
                first=False
        tint_rows(t,start,m.states)

    def draw():
        pos=t.index('@0,0')
        icons.clear()
        t.configure(state='normal')
        t.delete('1.0','end')
        t.tag_config('roll',tabs=(width//2,'center',width-59,'left'))
        line(title,'verdict')
        line('Reasoning','reason')
        line(reason,'comment')
        if pinned or r.action in ('Review','Identify first','Keep — Chance base','Excluded'):
            for msg in dict.fromkeys(summary[2:]):
                if msg!=reason:line(msg,'context')
        if r.restricted:
            for msg in restrictions(r):line(msg,'warning')
        if not vendor and r.mods:
            rows=sorted(zip(r.mods,evidence.roles(r)),key=lambda row:row[0].side!='Prefix')
            roles={id(m):role for m,(role,_) in rows}
            line('Rolls on this item','section')
            for m,(role,note) in rows:
                affix(m,role)
                if opened:
                    if role=='Combo' and sig and note==sig.brief():
                        note='Often worn together with the other roll in the combination below.'
                    if m.states:note=' · '.join(m.states)+'   '+note
                    line(note,'small')
            line('−   Hide roll notes' if opened else '+   Why these rolls matter','disclose')
            if pairs:
                line('Popular combinations','section')
                for i,(key,x) in enumerate(pairs[:5 if opened else 2]):
                    line(f'Combination {i+1}','combo')
                    for k in key.split('|'):
                        m=sig.rolls[k]
                        affix(m,roles[id(m)])
                    line(f"{x['n']:,} of {sig.pool['n']:,} rare wearers had both modifiers.",'context')
                    if opened:
                        line(f"Both T1–2 on {x['high']:,}   ·   {x['plain']:,} without mirrors or extra pools",'context')
                        if x.get('skill'):
                            line(f"Most common first skill   {x['skill'][0]} ({x['skill'][1]})",'context')
                    fits=build_fit(sig.pool,x)
                    if fits:
                        line('Builds that use it','buildhead')
                        for name,n,total in fits[:6 if opened else 3]:
                            icons.inline(t,'Ascendancy/'+name,24,'build')
                            t.insert('end',name,'build')
                            t.insert('end',f'\t{n}/{total}   ({n/total:.0%})\n',('build','count'))
                    elif opened:
                        line('Too few wearers to rank individual ascendancies.','context')
            if sig and opened:
                line(f"{sig.pool['bases'].get(r.base,0)} of {sig.pool['items']} rare items in this group used this base.",'context')
        t.configure(state='disabled')
        t.yview(pos)

    def toggle(event):
        nonlocal opened
        opened=not opened
        draw()
        return 'break'

    def resize(event):
        nonlocal width
        available=max(360,event.width-48)
        if available!=width:
            width=available
            draw()
    t.tag_bind('disclose','<Enter>',lambda e:t.configure(cursor='hand2'))
    t.tag_bind('disclose','<Leave>',lambda e:t.configure(cursor='xterm'))
    t.tag_bind('disclose','<Button-1>',toggle)
    t.bind('<Configure>',resize,add='+')
    width=592
    draw()

