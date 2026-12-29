"""Quick references driven by the same exceptional-roll rules as the verdict."""
from standouts import GUIDE,TYPES,canonical,matches,notes,qualifies,CLASSES
from profiles import DATA
from collections import Counter

PAIRS={
 'Bows':'% physical + flat physical  ·  add speed or crit',
 'Helmets':'Flat + increased energy shield  ·  add resistances',
 'Body Armours':'Flat + % defence  ·  life or Spirit + resistances',
 'Boots':'Movement speed + life or energy shield + resistances',
 'Gloves':'Flat attack damage + attack speed or crit',
 'Amulets':'Skill levels + Spirit  ·  add chaos resistance, attributes or rarity',
 'Rings':'Attack   /   flat damage + life or resistance\nCaster   /   cast speed + mana or life',
 'Quivers':'Projectile levels + flat damage + speed or crit damage',
 'Sceptres':'Minion levels + Spirit + ally damage or speed',
 'Belts':'Charm slots + life + resistances  ·  add flask utility',
 'Caster':'Spell levels + cast speed or matching spell damage',
 'Block':'Block + local defence + life or resistances',
 'Martial':'Flat + % physical damage  ·  add speed or crit',
 'Passive':'Two effects scaling the same skill or defence',
 'Recovery':'Recovery or effect + duration + charge efficiency'}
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
    app.expanded=set()
    for key,color,size,weight,top,bottom,bg in [
        ('class','#e6c286',15,'bold',10,5,'#10181b'),
        ('pair','#85e2c6',11,'bold',6,9,'#18312e'),
        ('section','#a5b6cb',9,'bold',9,4,'#10181b'),
        ('roll','#f0f3fa',11,'bold',7,1,'#1c282e'),
        ('prefix','#9dcaff',9,'normal',1,7,'#1c282e'),
        ('suffix','#c5b5ff',9,'normal',1,7,'#1c282e'),
        ('match','#85e2c6',11,'bold',7,1,'#203c39'),
        ('quiet','#b5c3d6',10,'normal',5,7,'#162025'),
        ('link','#e6c286',10,'bold',7,7,'#162025'),
        ('family','#f3d396',11,'bold',7,1,'#1c282e'),
        ('hint','#b3c5da',10,'normal',1,7,'#1c282e'),
        ('space','#0e1417',2,'normal',0,0,'#0e1417')]:
        t.tag_config('ref'+key,foreground=color,background=bg,font=('Segoe UI',size,weight),
                     spacing1=top,spacing3=bottom,lmargin1=13,lmargin2=13,rmargin=12)
    t.tag_config('refclass',font=('Georgia',16,'bold'),justify='center')
    t.tag_config('refpair',justify='center',spacing1=11,spacing3=11)
    t.tag_config('refsection',justify='center')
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
    t.insert('end',title+'\n',('ref'+style,'jump'))

def render(app,line):
    r=app.item
    current=canonical(r.cls) if r else None
    pick=app.roll_class.get()
    terms=app.roll_query.get().casefold().split()
    if pick=='Current item':
        pick=current if current in GUIDE else 'All types'
    types=TYPES if pick=='All types' else [pick]
    if current in types:
        types=[current]+[c for c in types if c!=current]
    found={rule:qualifies(r,m,rule) for m,rule in matches(r)}
    def toggle(cls):
        app.expanded.symmetric_difference_update([cls])
        app.plans.refresh()
    count=0
    for cls in types:
        if cls not in GUIDE:
            continue
        rules=GUIDE[cls]
        base,combo=notes(cls)
        pair=PAIRS[cls if cls in PAIRS else CLASSES[cls]]
        search=' '.join((cls,base,combo,pair,*[f'{x.name} {x.effect} {x.policy} {x.side} {x.unlock}' for x in rules])).casefold()
        if not all(t in search for t in terms):
            continue
        count+=1
        active=cls==current
        line(cls+('    ·    '+r.base+'    /    iLvl '+str(r.level) if active else ''),'refclass')
        line(pair,'refpair')
        if rules:
            line('EXCEPTIONAL   /   T1     ·     Minimum item level','refsection')
        else:
            line('Judge the combination. No single roll qualifies alone.','refquiet')
        for rule in sorted(rules,key=lambda x: not (active and found.get(x))):
            hit=active and rule in found
            locked=active and r.level and r.level<rule.unlock
            match=hit and found[rule]
            status='MATCH    ' if match else 'Above level    ' if locked else 'Needs support    ' if hit else ''
            effect=rule.effect.replace('(','').replace(')','')
            line(status+effect,'refmatch' if match else 'refquiet' if locked else 'refroll')
            line(f'{rule.side}   ·   {rule.name}   ·   iLvl {rule.unlock}+   ·   {rule.policy}','ref'+rule.side.lower())
            line(' ','refspace')
        if active and r.rarity in ('Magic','Rare') and app.roll_text(r):
            line(app.roll_text(r),'refquiet')
        opened=cls in app.expanded
        action(app,'−   Hide advice' if opened else '+   Base choice & when to stop',lambda c=cls:toggle(c))
        if opened:
            line(base,'refquiet')
            line(combo,'refquiet')
            if cls=='Bows':
                line('Ailment magnitude, leech and hybrid physical damage with accuracy cannot qualify alone.','refquiet')
            line(f"New rare repairs require an A or B base at iLvl {DATA['minimumCraftLevel']}+. Compare resale before spending.",'refquiet')
        line(' ','refspace')
    if not count:
        line('No matching class. Choose All types or clear the search.','refquiet')

def library(app,line,lib,rates):
    terms=app.query.get().casefold().split()
    family=app.category.get()
    def choose(c):
        app.category.set(c)
        app.populate()
    if family=='All families' and not terms:
        counts=Counter(c for c,d in lib.values())
        line('Crafting materials','refclass')
        for c in sorted(counts,key=lambda c:list(FAMILIES).index(c) if c in FAMILIES else 99):
            action(app,f'{c}    ·    {counts[c]}    ›',lambda k=c:choose(k),'family')
            action(app,FAMILIES.get(c,'Browse effects'),lambda k=c:choose(k),'hint')
            line(' ','refspace')
        return
    rows=sorted((c,n,d) for n,(c,d) in lib.items() if family in ('All families',c)
                and all(q in (n+' '+c+' '+d).casefold() for q in terms))
    if family!='All families':
        action(app,'‹   All families',lambda:choose('All families'))
    if not rows:
        line('No matches. Clear the search or change family.','refquiet')
    last=''
    for c,n,d in rows:
        if last!=c:
            line(c,'refclass')
            last=c
        line(n+(f'     ·     {rates[n]:.3g} ex' if n in rates else ''),'refroll')
        line(d,'refhint')
        line(' ','refspace')

