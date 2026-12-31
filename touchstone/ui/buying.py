"""Magic base presets. Rendering this tab never contacts trade."""
from functools import lru_cache
from dataclasses import replace
from touchstone.appraisal import profiles, equipped, natural
from touchstone.appraisal.engine import Result
from touchstone.appraisal.affixes import catalog, bounds
from touchstone.services import marketcheck
from touchstone.ui import rollguide, marketview, card

CATEGORIES=('Weapons','Armour','Jewellery')
WEAPONS=('Bows','Crossbows','One_Hand_Swords','Two_Hand_Swords','Spears','Quarterstaves',
         'One_Hand_Maces','Two_Hand_Maces','Daggers','Talismans','Wands','Staves','Sceptres','Quivers')
ARMOUR=('Helmets_int','Helmets_dex','Helmets_str','Body_Armours_int','Body_Armours_dex','Body_Armours_str',
        'Boots_int','Boots_dex','Boots_str','Boots_dex_int','Gloves_dex','Gloves_str','Gloves_int',
        'Tower_Shields','Crest_Shields','Foci')
POOLS=dict(zip(CATEGORIES,(WEAPONS,ARMOUR,('Amulets','Rings','Belts'))))


@lru_cache(None)
def presets(category):
    results=[]
    for pool in POOLS[category]:
        evidence=equipped.POOLS.get(pool,{})
        bases=[b for b in evidence.get('bases',{}) if profiles.BASES['ranks'].get(b) in ('A','B')]
        if not bases:continue
        base=min(bases,key=lambda b:profiles.BASES['ranks'][b])
        cls=pool.split('_str')[0].split('_dex')[0].split('_int')[0].replace('_',' ')
        item=Result(base=base,cls=cls,level=80,profile=profiles.CLASSES[cls],rarity='Magic',
                    rank=profiles.BASES['ranks'][base])
        pairs=rollguide.combinations(cls,pool)
        if pool=='Helmets_int':
            pairs=[('Energy shield','#% increased Energy Shield',rollguide.FIRE),*pairs]
        if pool in ('Crossbows','Bows'):
            pairs=[('Projectiles','#% increased Physical Damage',rollguide.PROJECTILE),*pairs]
        if pool=='One_Hand_Swords':
            pairs=[('Elemental attacks','#% increased Elemental Damage with Attacks',rollguide.CRIT),*pairs]
        if pool in ('One_Hand_Maces','Two_Hand_Maces'):
            pairs=[('Melee',rollguide.PHYS,'+# to Level of all Melee Skills'),*pairs]
        if pool=='Wands':
            pairs=[('Lightning','+# to Level of all Lightning Spell Skills',rollguide.CAST),*pairs]
        for title,prefix,suffix in pairs:
            filters=[]
            keys=['P'+natural.effect(prefix),'S'+natural.effect(suffix)]
            for key in keys:
                rows=catalog(pool).get(key)
                if not rows:break
                # Preserve maximum skill levels. Other anchors allow the top two tiers.
                rank=1 if key[1:].startswith('# to level') else min(2,rows[-1][0])
                tier,unlock,_,desc=next(row for row in rows if row[0]==rank)
                ids=[v for v in marketcheck.stat_ids(item,key[1:]) if v.startswith('explicit.')]
                lows=[v for v,_ in bounds(desc)]
                if not ids or not lows:break
                minimum=f'{sum(lows)/len(lows):g}'
                filters.append((desc,ids,minimum,'Strong',tier,unlock))
            if len(filters)!=2:continue
            itemlevel=max(80,*(row[-1] for row in filters))
            sample=replace(item,level=itemlevel)
            stat=evidence.get('stats',{}).get('|'.join(keys),{})
            results.append((sample,title,pool,filters,stat.get('n',0)))
    return sorted(results,key=lambda x:-x[-1])


def render(app,line):
    t=app.text
    t.configure(bg=card.INK)
    width=app.guide_width=max(380,t.winfo_width()-48) if t.winfo_width()>1 else app.guide_width
    category=app.buy_category.get()
    entries=presets(category)
    kinds=['All types',*sorted({entry[0].cls for entry in entries})]
    app.type_picker.configure(values=kinds)
    if app.buy_type.get() not in kinds:app.buy_type.set('All types')
    line('Magic bases   /   '+category,'section')
    line('Reference brackets below. Searches use minimum values and include higher rolls.','guideScope')
    for item,title,pool,filters,n in entries:
        if app.buy_type.get() not in ('All types',item.cls):continue
        line(' ','buyGap')
        start=t.index('end-1c')
        app.icons.inline(t,item.base,32,'buyName')
        line(item.base,'buyName')
        line(f'{title}     Base {item.rank}     Item level {item.level}+','guideScope')
        for side,(desc,_,_,_,tier,_) in zip(('Prefix','Suffix'),filters):
            rollguide.affix_line(t,width,side,desc,f'T {tier}')
        if n:line(f'{n} characters wore this pair on rare gear','guideScope')
        def search(item=item,pool=pool,filters=filters):
            marketview.show(app,item,(pool,filters))
        rollguide.action(app,'Search trade ↗',search,'footlink')
        t.tag_add('buyFrame',start,'end-1c')
    if not presets(category):line('No base data available.','guideNote')

