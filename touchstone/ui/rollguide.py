"""Quick references driven by the same exceptional-roll rules as the verdict."""
from touchstone.ui.typography import FONT
from touchstone.appraisal import equipped
from touchstone.appraisal.standouts import GUIDE, TYPES, canonical, matches, qualifies, CLASSES
from touchstone.ui import reading, card
from tkinter import font, PhotoImage
from collections import Counter
from math import isfinite

LIFE='+# to maximum Life'
FIRE='+#% to Fire Resistance'
SPEED='#% increased Attack Speed'
CAST='#% increased Cast Speed'
HIT='Adds # to # Physical Damage to Attacks'
PHYS='Adds # to # Physical Damage'
CRIT='#% increased Critical Hit Chance'
LEVELS='+# to Level of all Spell Skills'
PROJECTILE='+# to Level of all Projectile Skills'
PAIRS={
 'Bows':[('Projectile attacks',PHYS,PROJECTILE),('Physical damage','#% increased Physical Damage',
         'Bow Attacks have +#% Surpassing chance to fire an additional Projectile')],
 'Body Armours':[('Life',LIFE,FIRE),('Spirit','+# to Spirit','+#% to Chaos Resistance')],
 'Boots':[('Movement','#% increased Movement Speed',FIRE)],
 'Gloves':[('Weapon attacks',HIT,SPEED),('Melee',LIFE,'+# to Level of all Melee Skills')],
 'Amulets':[('Spellcaster','+# to Spirit',LEVELS),('Projectiles','+# to Spirit',PROJECTILE),
            ('Minions','+# to Spirit','+# to Level of all Minion Skills')],
 'Rings':[('Attack',HIT,'+#% to all Elemental Resistances'),('Caster','+# to maximum Mana',CAST),
          ('Survivability',LIFE,'+#% to all Elemental Resistances')],
 'Quivers':[('Bow attacks',HIT,SPEED),('Projectiles','#% increased Damage with Bow Skills',PROJECTILE)],
 'Sceptres':[('Minions','+# to Level of all Minion Skills','Allies in your Presence have #% increased Attack Speed'),
             ('Support','#% increased Spirit','Allies in your Presence have #% increased Cast Speed')],
 'Belts':[('Survivability',LIFE,FIRE)],
 'Caster':[('Spellcaster',LEVELS,CAST),('Critical spells','#% more Spell Damage','#% increased Critical Hit Chance for Spells')],
 'Foci':[('Spellcaster',LEVELS,CAST),('Energy shield','+# to maximum Energy Shield',FIRE)],
 'Block':[('Blocking','#% increased Block chance',FIRE)],
 'Bucklers':[('Evasion','+# to Evasion Rating','+#% to Cold Resistance')],
 'Martial':[('Physical attacks','#% increased Physical Damage',SPEED),('Critical hits',PHYS,CRIT)],
 'Traps':[('Critical hits',PHYS,CRIT)],
 'Charms':[('Sustain','Recover # Life when Used','#% Chance to gain a charge when you kill an enemy')],
 'Passive':[('Elemental critical hits','#% increased Elemental Damage','#% increased Critical Damage Bonus')],
 'Time-Lost Jewels':[('Passive skills','Upgrades Radius to Medium','#% increased Effect of Small Passive Skills in Radius')]}

def combinations(cls,key):
    if cls=='Helmets':
        rows=[]
        if not key or '_int' in key:rows.append(('Energy shield','+# to maximum Energy Shield',FIRE))
        if not key or '_dex' in key:rows.append(('Evasion','+# to Evasion Rating','Gain Deflection Rating equal to #% of Evasion Rating'))
        if not key or '_str' in key:rows.append(('Armour','+# to Armour','+#% of Armour also applies to Elemental Damage'))
        if len(rows)>1 and key:
            hybrid=' / '.join(r[1] for r in reversed(rows))
            return [(title,hybrid,suffix) for title,_,suffix in rows]
        return rows or [('Life',LIFE,FIRE)]
    if CLASSES[cls]=='Recovery' and cls!='Charms':
        resource='Mana' if cls=='Mana Flasks' else 'Life'
        return [(resource+' recovery','#% increased Amount Recovered','#% increased Charges gained')]
    return PAIRS[cls if cls in PAIRS else CLASSES[cls]]


FAMILIES={
 'Orbs':'Change rarity, add or remove rolls',
 'Omens':'Control the next craft',
 'Essences':'Target a modifier',
 'Catalysts':'Jewellery quality and weighting',
 'Abyss':'Desecrate and reveal',
 'Runes':'Socket bonuses',
 'Soul cores':'Socket effects by equipment',
 'Forgemarks':'Replace a modifier',
 'Finishing':'Quality and finishing touches',
 'Emotions':'Amulet enhancements',
 'Alloys':'Compare alloy effects',
 'Flux':'Compare flux effects'}

def setup(app):
    t=app.text
    guide_styles(app)
    app.expanded=set()
    for key,color,size,weight,top,bottom in [
        ('class',reading.INK,reading.SECTION_SIZE,'bold',14,10),
        ('roll',reading.INK,11,'bold',6,2),
        ('quiet',reading.MUTED,10,'normal',5,7),
        ('link',reading.GOLD,10,'bold',7,7),
        ('family',reading.GOLD,11,'bold',7,2),
        ('hint',reading.MUTED,10,'normal',1,10)]:
        t.tag_config('ref'+key,foreground=color,font=(FONT,size,weight),
                     spacing1=top,spacing3=bottom,spacing2=2,tabstyle='wordprocessor')
    t.tag_config('refclass',justify='center')
    t.tag_config('refprice',foreground=reading.MINT,font=(FONT,10,'bold'))
    t.tag_config('refmissing',foreground=reading.MUTED)
    t.tag_config('refdivide',font=(FONT,-2),spacing1=0,spacing3=0,background='#283538')
    t.tag_bind('jump','<Enter>',lambda e:t.configure(cursor='hand2'))
    t.tag_bind('jump','<Leave>',lambda e:t.configure(cursor='xterm'))
    t.tag_bind('jump','<Button-1>',lambda e:activate(app,t.index(f'@{e.x},{e.y}')))

def activate(app,index):
    command=app.links.get(index.split('.')[0])
    if command:
        command()

def action(app,title,command,style='link'):
    t=app.text
    idx=t.index('end-1c').split('.')[0]
    app.links[idx]=command
    t.insert('end',title+'\n',(style if style=='footlink' else 'ref'+style,'jump'))

def usage(cls,item,asc,terms,expanded):
    """Keep the current defence pool first. Other pools are opt-in."""
    keys=equipped.guide_keys(cls)
    active=equipped.pool_key(item)
    if active in keys:
        keys.remove(active)
        keys.insert(0,active)
        if not expanded:keys=[active]
    for key in keys:
        for table in (key,key+'@II') if expanded else (key,):
            entries=equipped.leaders(table,asc)
            if terms:
                entries=[x for x in entries if all(q in (equipped.pool_name(table)+' '+equipped.pair_label(x[0])+' '+x[0]+' '+asc).casefold() for q in terms)]
            if not entries:continue
            subset=list(entries[:5 if expanded else 2])
            anchor=next((x for x in entries if x[1]>=10 and any(equipped.hard(k) for k in x[0].split('|'))),None)
            if anchor and anchor not in subset:subset.append(anchor)
            yield table,subset
            if not expanded:return

def style_pickers(style,*picks):
    # Put the chevron inside the field so hover and focus affect the whole control.
    bg='#1c272c'
    arrow=PhotoImage(master=picks[0],width=16,height=10)
    for i in range(5):
        for x in (2+i,10-i):
            arrow.put(reading.GOLD,to=(x,2+i,x+2,4+i))
    if 'Guide.downarrow' not in style.element_names():
        style.element_create('Guide.downarrow','image',arrow)
        picks[0]._root().guide_arrow=arrow
    style.layout('Guide.TCombobox',[('Combobox.field',{'sticky':'nswe','children':[
        ('Combobox.padding',{'sticky':'nswe','children':[
            ('Guide.downarrow',{'side':'right','sticky':'e'}),
            ('Combobox.textarea',{'sticky':'nswe'})]})]})])
    style.configure('Guide.TCombobox',padding=(9,6,6,6),background=bg,foreground=reading.INK,
                    fieldbackground=bg,bordercolor=bg,lightcolor=bg,darkcolor=bg)
    shades=[('focus','#293a40'),('active','#243339'),('readonly',bg)]
    style.map('Guide.TCombobox',fieldbackground=shades,background=shades,selectbackground=shades,
              darkcolor=shades,lightcolor=shades,bordercolor=shades,
              selectforeground=[('readonly',reading.INK)],foreground=[('readonly',reading.INK)])
    style.configure('Guide.Vertical.TScrollbar',background='#546568',troughcolor=card.INK,
                    bordercolor=card.INK,lightcolor=card.INK,darkcolor=card.INK,
                    arrowsize=11,arrowcolor=reading.MUTED)
    style.map('Guide.Vertical.TScrollbar',background=[('pressed',reading.GOLD),('active','#76898c')])
    for pick in picks:
        pick.configure(style='Guide.TCombobox',font=(FONT,10),width=16)
        pop=pick.tk.call('ttk::combobox::PopdownWindow',str(pick))
        pick.tk.call(pop+'.f.l','configure','-background',bg,'-foreground',reading.INK,
                     '-selectbackground','#34504e','-selectforeground',reading.INK,
                     '-font',(FONT,10),'-highlightthickness',0,'-borderwidth',0)
        pick.tk.call(pop+'.f.sb','configure','-style','Guide.Vertical.TScrollbar')

def guide_styles(app):
    t=app.text
    reading.heading(t)
    def tag(key,size=11,color=reading.INK,bold=False,top=2,bottom=2,**opts):
        t.tag_config(key,font=(FONT,size,'bold' if bold else 'normal'),foreground=color,
                     spacing1=top,spacing3=bottom,spacing2=2,**opts)
    tag('guideTitle',16,reading.GOLD,True,12,4,justify='center')
    tag('guideSub',11,reading.INK,True,7,2)
    tag('guideBody',11,top=1,bottom=5)
    tag('guideScope',10,reading.MUTED,justify='center')
    tag('guideNote',10,reading.MUTED,top=3,bottom=6)
    tag('footlink',10,reading.GOLD,True,9,4)
    tag('rateTitle',reading.SECTION_SIZE,reading.GOLD,True,9,7,justify='center')
    tag('rateHeader',11,reading.INK,True,13,9,tabstyle='wordprocessor')
    tag('rateRow',10,reading.INK,False,4,4,tabstyle='wordprocessor')
    tag('guideBuild',10,reading.INK,False,0,13,tabs=('145p',))
    t.tag_config('guideCount',foreground=reading.INK,font=(FONT,10))
    tag('guideLabel',12,reading.INK,True,6,6,tabstyle='wordprocessor')
    tag('guideRow',11,top=4,bottom=5,tabstyle='wordprocessor')
    tag('guideName',15,bold=True,tabstyle='wordprocessor')
    tag('guideBase',13,justify='center')
    tag('guideRank',12,bold=True)
    tag('guideDivider',7,'#705d40',justify='center')
    for key in ('class','property','level','none','state','implicit','extra'):
        color=card.HEADER_COLORS.get(key,reading.MUTED if key in ('class','none') else reading.INK)
        tag('head'+key,11,color,key in ('class','level'),0,1,justify='center')
    tag('guideEffect',11,top=3,bottom=4,justify='center')
    for side,color in card.ROLL_COLORS.items():
        t.tag_config('guide'+side,foreground=color)
    t.tag_config('guidehit',font=(FONT,11,'bold'),underline=True)
    tag('buyName',14,card.RARITY_COLORS['Magic'],True,6,2,justify='center')
    tag('buyGap',9,top=6,bottom=6)
    tag('rowSide',9,reading.MUTED)
    tag('rowTier',10,reading.INK,True)
    tag('rowMax',9,card.TIER_MUTED)
    tag('rowText',11,top=1,bottom=3,tabstyle='wordprocessor')
    tag('targetTitle',12,reading.GOLD,True,12,4,justify='center')
    import tkinter as tk
    for style in ('guidePrefix','guideSuffix','guideUnknown','rowSide','rowTier','rowMax'):
        t.tag_raise(style,'rowText')
    # Draw only visible frames in the margins, keeping the underlying text selectable.
    frames=[]
    def track(first,last):
        app.scroll.set(first,last)
        visible=0
        if app.tab in ('Roll guide','Craft plans','Base Buying'):
            for tagname,rarity in [('itemFrame',None),('buyFrame','Magic'),('targetFrame','Rare')]:
                spans=t.tag_ranges(tagname)
                for a,b in zip(spans[::2],spans[1::2]):
                    start=t.dlineinfo(a)
                    end=t.dlineinfo(str(b)+' -1c')
                    if not end and t.compare('@0,0','>=',b):continue
                    if not start and t.compare('@0,0','<',a):continue
                    y=max(2,start[1]-7) if start else 2
                    bottom=end[1]+end[3]+7 if end else t.winfo_height()-2
                    if visible==len(frames):frames.append([tk.Frame(t,bd=0) for _ in range(4)])
                    edges=frames[visible]
                    visible+=1
                    for edge in edges:edge.configure(bg=card.edge_color(rarity) if rarity else app.guide_edge)
                    for edge,pos,shown in [(edges[0],y,start),(edges[1],bottom,end)]:
                        if shown:edge.place(bordermode='ignore',x=6,y=pos,relwidth=1,width=-12,height=1)
                        else:edge.place_forget()
                    for edge,x in zip(edges[2:],(6,t.winfo_width()-7)):
                        edge.place(bordermode='ignore',x=x,y=y,width=1,height=max(1,bottom-y))
        for edges in frames[visible:]:
            for edge in edges:edge.place_forget()

    t.configure(yscrollcommand=track)
    app.guide_width=590
    def resize(event):
        width=max(380,event.width-48)
        if (app.tab in ('Roll guide','Crafting library','Rates','Base Buying') or
            (app.tab=='Craft plans' and not app.session)) and app.guide_width!=width:
            app.guide_width=width
            pos=t.index('@0,0')
            app.populate()
            t.yview(pos)
    t.bind('<Configure>',resize,add='+')

def wrap(value,measure,width):
    result=['']
    for word in value.split():
        trial=(result[-1]+' '+word).strip()
        if result[-1] and measure(trial)>width:result.append(word)
        else:result[-1]=trial
    return result

def item_heading(app,line,item,width):
    t=app.text
    start=t.index('end-1c')
    tint=card.RARITY_COLORS.get(item.rarity,reading.INK)
    t.tag_config('guideName',foreground=tint,tabs=(width//2,'center',width-23,'left'))
    t.tag_config('guideBase',foreground=tint)
    t.tag_config('guideRank',foreground=card.RANK_COLORS.get(item.rank,reading.MUTED))
    if item.rarity in ('Magic','Normal','Rare'):
        app.icons.inline(t,item.base,38,'guideName')
    metric=font.Font(t,font=(FONT,15,'bold'))
    for i,row in enumerate(wrap(item.name or item.base,metric.measure,width-120)):
        t.insert('end','\t'+row,'guideName')
        if not i:t.insert('end','\t'+(item.rank or '?'),('guideName','guideRank'))
        t.insert('end','\n','guideName')
    if item.name and item.name!=item.base:line(item.base,'guideBase')
    for kind,value in card.header_lines(item):
        if kind=='divider':line('─'*24,'guideDivider')
        else:line(value,'head'+kind)
    app.guide_edge=card.edge_color(item.rarity)
    t.tag_add('itemFrame',start,'end-1c')

def pair_table(app,line,key,entries,asc,extra,metric,width):
    from itertools import zip_longest
    pool=equipped.POOLS[key]
    t=app.text
    numbers=max(metric.measure('9999/9999')+14,font.Font(t,font=(FONT,12,'bold')).measure('Both T1–2')+8)
    labelwidth=(width-2*numbers)//2
    t.tag_config('guideBuild',tabs=(max(labelwidth,metric.measure('Master at Arms')+60),))
    stops=(labelwidth,2*labelwidth,2*labelwidth+numbers)
    for tag in ('guideRow','guideLabel'):t.tag_config(tag,tabs=stops)
    line('Prefix\tSuffix\tWearers\t'+('Both T1–2' if asc==equipped.ALL else 'Share'),'guideLabel')
    limited=False
    for pair,n,total in entries:
        x=pool['stats'][pair]
        reliable=n>=10 and total>=20 and equipped.supported(pool,x)
        limited|=not reliable
        last=str(x['high']) if asc==equipped.ALL else f'{n/total:.0%}'
        columns=[wrap(equipped.label(k),metric.measure,labelwidth-12) for k in pair.split('|')]
        for i,(left,right) in enumerate(zip_longest(*columns,fillvalue='')):
            t.insert('end',left,('guideRow','guidePrefix'))
            t.insert('end','\t'+right,('guideRow','guideSuffix'))
            if i==0:t.insert('end',f'\t{n}/{total}\t{last}'+(' *' if not reliable else ''),'guideRow')
            t.insert('end','\n','guideRow')
        if extra and asc==equipped.ALL:
            fit=equipped.top_ascendancy(pool,x)
            if fit:
                name,used,wearers=fit
                app.icons.inline(t,'Ascendancy/'+name,24,'guideBuild')
                t.insert('end',name,'guideBuild')
                t.insert('end',f'\t{used}/{wearers}   ({used/wearers:.0%})\n',('guideBuild','guideCount'))
    if limited:line('* Limited evidence','guideNote')

def render(app,line):
    app.text.configure(bg=card.INK)
    r=app.item
    current=canonical(r.cls) if r else None
    pick=app.roll_class.get()
    terms=app.roll_query.get().casefold().split()
    if pick=='Current item':
        pick=current if current in GUIDE else 'All types'
    types=TYPES if pick=='All types' else [pick]
    if current in types:types=[current]+[c for c in types if c!=current]
    found={rule:qualifies(r,m,rule) for m,rule in matches(r)}
    def toggle(cls):
        app.expanded.symmetric_difference_update([cls])
        app.plans.refresh()
    count=0
    asc=app.ascendancy.get()
    t=app.text
    width=app.guide_width=max(380,t.winfo_width()-48) if t.winfo_width()>1 else app.guide_width
    metric=font.Font(t,font=(FONT,11))
    if not equipped.POOLS:line('Local usage data unavailable. Showing built-in rules.','guideNote')
    for cls in types:
        if cls not in GUIDE:continue
        item=r if current==cls else None
        opened=cls in app.expanded
        combos=combinations(cls,equipped.pool_key(item))
        rules=GUIDE[cls]
        key=equipped.pool_key(item)
        pair=' '.join(word for combo in combos for word in combo)
        search=' '.join((cls,pair,item.base if item else '',*[f'{x.name} {x.effect} {x.side}' for x in rules])).casefold()
        missing=[q for q in terms if q not in search]
        data=list(usage(cls,item,asc,missing,opened or bool(terms)))
        if missing and not data:continue
        count+=1
        if item:item_heading(app,line,item,width)
        else:line(cls,'guideTitle')
        if item and item.action=='Keep — Chance base':
            line(item.action,'section')
            line(item.reasons[0],'guideBody')
            continue
        line('Best combinations for '+cls.lower(),'section')
        line('General targets for this gear type, independent of the rolls on your item.','guideScope')
        for subtitle,prefix,suffix in combos:
            line(subtitle,'guideSub')
            line(prefix,('guideEffect','guidePrefix'))
            line(suffix,('guideEffect','guideSuffix'))
        if data:
            line('Popular across all classes' if asc==equipped.ALL else 'Popular with '+asc,'section')
            action(app,'−   Show less' if opened else '+   More pairs',lambda c=cls:toggle(c),'footlink')
            if opened:
                line('Wearers with both rolls on one item / all wearers of this rare gear type','guideNote')
            for table,rows in data:
                pool=equipped.POOLS[table]
                if table!=key and equipped.pool_name(table)!=cls:line(equipped.pool_name(table).replace(' · ','    '),'guideSub')
                pair_table(app,line,table,rows,asc,opened,metric,width)
                if opened and asc==equipped.ALL and pool['bases']:
                    top=next(iter(pool['bases']))
                    line(f"Rare items   {pool['items']}/{pool['total']}        Top base   {top} ×{pool['bases'][top]}",'guideNote')
            if opened:action(app,'−   Show less',lambda c=cls:toggle(c),'footlink')
        elif asc!=equipped.ALL:line('No matching pairs in this sample.','guideNote')
        if rules:line('Exceptional Tier 1 rolls','section')
        for rule in sorted(rules,key=lambda x:not (item and found.get(x))):
            tags=('guideEffect','guide'+rule.side)
            if item and found.get(rule):tags+=('guidehit',)
            line(rule.effect.replace('(','').replace(')',''),tags)
    if not count:line('No matches. Choose All types or clear the search.','guideNote')



SORTS=('Name A–Z','Name Z–A','Value low to high','Value high to low')

def sorted_names(names,rates,order):
    """Compare raw exalt prices before display conversion, keeping unknowns last."""
    names=sorted(names,key=str.casefold,reverse=order==SORTS[1])
    if order not in SORTS[2:]:return names
    def key(name):
        rate=rates.get(name)
        if not rate or not isfinite(rate) or rate<0:return (1,0)
        return (0,-rate if order==SORTS[3] else rate)
    return sorted(names,key=key)

def exchange(app,line,names,rates):
    t=app.text
    width=app.guide_width=max(380,t.winfo_width()-48) if t.winfo_width()>1 else app.guide_width
    last=width-4
    price=last-max(116,font.Font(t,font=(FONT,11,'bold')).measure('Units traded')+22)
    for tag in ('rateHeader','rateRow'):
        t.tag_config(tag,tabs=(price,'right',last,'right'))
    line('Exchange   /   Exalted Orbs per unit','rateTitle')
    line('Completed trades from GGG, updated hourly.','guideNote')
    line('Material\tEx per unit\tUnits traded','rateHeader')
    metric=font.Font(t,font=(FONT,10))
    for name in sorted_names(names,rates,app.rates_sort.get()):
        value=f'{rates[name]:.4g}' if rates.get(name) else '—'
        volume=app.snapshot.get('volumes',{}).get(name)
        count=f'{volume:,}' if volume else '—'
        rows=wrap(name,metric.measure,price-32-max(88,metric.measure(value)+12))
        app.icons.inline(t,name,22,'rateRow')
        line(f'{rows[0]}\t{value}\t{count}','rateRow')
        for rest in rows[1:]:line(rest,'rateRow')

def library_price(name,rates):
    """Rates are in exalts. Prefer the largest unit that still buys at least one."""
    value=rates.get(name)
    if not value or not isfinite(value) or value<0:return '—'
    units=[(1,'ex')]
    for currency,label in [('Chaos Orb','chaos'),('Divine Orb','div')]:
        rate=rates.get(currency)
        if rate and isfinite(rate) and rate>0:
            units.append((rate,label))
    scale,label=max((u for u in units if u[0]<=value),default=min(units))
    amount=value/scale
    return f'{amount:,.3f} {label}' if amount>=.001 else f'<0.001 {label}'

def library(app,line,lib,rates):
    t=app.text
    t.configure(bg=card.INK)
    width=app.guide_width=max(380,t.winfo_width()-48) if t.winfo_width()>1 else app.guide_width
    for tag in ('refroll','reffamily'):
        t.tag_config(tag,tabs=(width-3,'right'))
    metric=font.Font(t,font=(FONT,11,'bold'))
    terms=app.query.get().casefold().split()
    family=app.category.get()
    def choose(c):
        app.category.set(c)
        app.populate()
    if family=='All families' and not terms:
        counts=Counter(c for c,d in lib.values())
        line('Crafting materials','refclass')
        for c in sorted(counts,key=lambda c:list(FAMILIES).index(c) if c in FAMILIES else 99):
            action(app,f'{c}\t{counts[c]}   ›',lambda k=c:choose(k),'family')
            action(app,FAMILIES.get(c,'Browse effects'),lambda k=c:choose(k),'hint')
            line(' ','refdivide')
        return
    matches=(n for n,(c,d) in lib.items() if family in ('All families',c)
             and all(q in (n+' '+c+' '+d).casefold() for q in terms))
    rows=sorted_names(matches,rates,app.library_sort.get())
    if family!='All families':
        action(app,'‹   All families',lambda:choose('All families'))
    if not rows:
        line('No matches. Clear the search or change family.','refquiet')
    else:line(family if family!='All families' else 'Search results','refclass')
    for n in rows:
        c,d=lib[n]
        price=library_price(n,rates)
        lines=wrap(n,metric.measure,width-46-max(118,metric.measure(price)+12))
        app.icons.inline(t,n,32,'refroll')
        t.insert('end',lines[0],'refroll')
        t.insert('end','\t'+price+'\n',('refroll','refmissing' if price=='—' else 'refprice'))
        for rest in lines[1:]:line(rest,'refroll')
        line(d,'refhint')
        line(' ','refdivide')


def affix_line(t,width,side,description,tier='',maximum='',states=()):
    start=t.index('end-1c')
    metric=font.Font(t,font=(FONT,11))
    t.tag_config('rowText',tabs=(width//2,'center',width-59,'left'))
    first=True
    for part in description.split(' / '):
        for text in wrap(part,metric.measure,width-158):
            if first:t.insert('end',side,('rowText','rowSide'))
            t.insert('end','\t'+text,('rowText','guide'+side if tier else 'rowSide'))
            if first and tier:
                t.insert('end','\t'+tier,('rowText','rowTier'))
                t.insert('end',maximum,('rowText','rowMax'))
            t.insert('end','\n','rowText')
            first=False
    card.tint_rows(t,start,states)


def overview(view,r):
    from touchstone.appraisal import evidence, targets
    t=view.t
    app=view.app
    width=app.guide_width=max(380,t.winfo_width()-48) if t.winfo_width()>1 else app.guide_width
    def line(text,style):t.insert('end',text+'\n',style)
    market=app.market_button.invoke if app.market_button['state']=='normal' else None
    view.buttons([('Market Check',market),('Copy Source',lambda:app.copy('Item'))],align='right')
    start=t.index('end-1c')
    item_heading(app,line,r,width)
    line('─'*24,'guideDivider')
    for side in ('Prefix','Suffix','Unknown'):
        mods=[m for m in r.mods if (m.side or 'Unknown')==side]
        for m in mods:affix_line(t,width,side,evidence.value(m).replace('\n',' / '),*card.tier_parts(m),states=m.states)
        if side!='Unknown' and r.parsed and all(m.side in ('Prefix','Suffix') for m in r.mods):
            slots=3 if r.limit<=3 and r.profile not in ('Passive','Recovery') else r.limit
            for pos in range(len(mods),slots):
                after=pos>=r.limit and r.rarity!='Rare'
                affix_line(t,width,side,'Open '+side.lower()+(' after upgrade' if after else ''))
    t.tag_add('itemFrame',start,'end-1c')
    line(' ','buyGap')
    locked=set(r.states)-{'Fractured','Crafted','Desecrated'}
    options=[] if locked or r.profile in ('Passive','Recovery') or r.action in ('Vendor','Keep — Chance base','Excluded','Identify first') else targets.targets(r)
    if not options:
        if not locked and r.action in ('Craft','Price-check') and r.profile not in ('Passive','Recovery'):
            line('No compatible five- or six-roll example in the archive.','guideScope')
        return
    target_view(view,r,options)


def target_view(view,r,options):
    from touchstone.appraisal import evidence
    from touchstone.crafting import checkpoint
    from touchstone.ui import marketview
    t=view.t
    app=view.app
    width=max(380,t.winfo_width()-48) if t.winfo_width()>1 else app.guide_width
    def line(text,style):t.insert('end',text+'\n',style)
    if not options:
        line('No matching six-affix reference in the sample.','guideScope')
        return
    idx=min(max(view.reference,0),len(options)-1)
    option=options[idx]
    missing,rolls=option
    def cycle(delta):
        view.reference=idx+delta
        view.refresh()
    def market():
        preview,preset=checkpoint.market_target(r,option)
        marketview.show(app,preview,preset,auto=False)
    data=checkpoint.target_text(r,option)
    app.combined='Source item\n'+app.raw.strip()+'\n\n'+data
    app.copy_menu.entryconfigure('Copy both',state='normal')
    actions=[('Market Check',market),('Copy Target',lambda:app.copy('Target',data))]
    view.buttons(actions,align='right')
    start=t.index('end-1c')
    t.tag_config('targetTitle',justify='left',tabs=(width//2,'center',width-4,'right'),
                 tabstyle='wordprocessor',spacing1=4,spacing3=6)
    prev=view.control('←',lambda:cycle(-1),True) if idx else view.control('←',None,True)
    nxt=view.control('→',lambda:cycle(1),True) if idx+1<len(options) else view.control('→',None,True)
    t.window_create('end',window=prev,align='center')
    t.insert('end','\t')
    app.icons.inline(t,r.base,38,'targetTitle')
    heading='Six-affix target' if len(rolls)==6 else 'Five-roll reference'
    t.insert('end',f'{heading}   {idx+1} / {len(options)}\t')
    t.window_create('end',window=nxt,align='center')
    t.insert('end','\n')
    t.tag_add('targetTitle',start,'end-1c')
    line(checkpoint.provenance(rolls)+'    Natural ranges at this item level','guideScope')
    if len(rolls)<6:line('Sixth affix unknown. Reference only.','guideScope')
    if missing:line(f'Reference only. Requires replacing {missing} existing '+('roll.' if missing==1 else 'rolls.'),'guideScope')
    held={equipped.effect(m):m for m in r.mods}
    for key,(tier,_,source,desc) in rolls:
        side='Prefix' if key.startswith('P') else 'Suffix'
        if key in held:
            m=held[key]
            affix_line(t,width,side,evidence.value(m).replace('\n',' / '),*card.tier_parts(m),states=m.states)
        elif tier in ('C','D'):
            state='Crafted' if tier=='C' else 'Desecrated'
            affix_line(t,width,side,desc,'Craft' if tier=='C' else 'Well',states=(state,))
        else:
            affix_line(t,width,side,desc,f'T {tier}')
    if not missing:
        for note in checkpoint.targets.advice(r,checkpoint.keys(option)):
            line(note,'guideScope')
    t.tag_add('targetFrame',start,'end-1c')
    line(' ','gap')
