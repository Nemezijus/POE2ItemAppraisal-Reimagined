from touchstone.ui.typography import FONT
import tkinter as tk
from tkinter import font
import re
from touchstone.ui import rolls
from touchstone.appraisal import evidence
from touchstone.ui.popup import fleeting

GOLD='#e6c286'
BLUE='#97c6d6'
VIOLET='#c5b7dd'
DIM='#acb7bd'
INK='#0e1417'
PANEL='#192126'
TEXT='#f2f1e9'
MINT='#83d8bd'

# Role overrides can be set independently without changing the item layout.
ROLL_COLORS={'Prefix':'#b0c9ff','Suffix':'#c6b5fb','Unknown':DIM}
RANK_COLORS={'A':'#80e1bd','B':'#9ec9ff','C':'#dec08d','D':'#e59687','E':'#cb7776'}
TIER_MUTED='#78868e'

# Only explicitly marked affixes receive a tint. Item-wide flags stay in the header.
STATE_COLORS={'Desecrated':'#1c3829','Fractured':'#41371c','Sanctified':'#392c48','Crafted':'#1b3345'}

def state_color(states):
    return next((color for state,color in STATE_COLORS.items() if state in states),None)


def tint_rows(text,start,states):
    color=state_color(states)
    if color:
        name='affix'+color
        text.tag_config(name,background=color)
        text.tag_add(name,start,'end-1c')
        text.tag_raise(name)
        text.tag_raise('sel')


def edge_color(rarity):
    return {'Magic':'#7268ac','Rare':'#ad884b','Unique':'#a76842'}.get(rarity,'#617176')

def tier_parts(m):
    return (('~' if m.source!='game' and m.tier else '')+'T '+str(m.tier or '?'),
            f' /{m.tier_count}' if m.tier_count and m.tier else '')

RARITY_COLORS={'Rare':'#f1ce86','Magic':'#afa6fa','Unique':'#e0a16c','Normal':TEXT}
SINGULAR={'Body Armours':'Body Armour','Staves':'Staff','Quarterstaves':'Quarterstaff',
          'Foci':'Focus','Boots':'Boots','Gloves':'Gloves','Flasks':'Flask'}

def properties(r):
    for line in r.core:
        if re.match(r'^(Requires?|Requirements?|Level|Str|Dex|Int|Strength|Dexterity|Intelligence)\b',line,re.I):
            continue
        yield line.replace(' (augmented)','')

def intrinsic(r):
    implicit=[]
    extras=[]
    for raw in r.extras:
        value=re.sub(r'^\{[^}]*\}\n?','',raw)
        value=re.sub(r'\([\d.]+[-–—][\d.]+\)|\s*\(implicit\)','',value,flags=re.I)
        if 'implicit' in raw.lower():
            implicit.append(value)
        else:
            extras.append(value)
    return implicit,extras


HEADER_COLORS={'implicit':'#a8def1','extra':'#d7c498'}

def header_lines(r):
    yield 'class',SINGULAR.get(r.cls,r.cls.removesuffix('s'))
    for value in properties(r):yield 'property',value
    yield 'divider',''
    yield 'level',f'Item Level: {r.level or "?"}'
    yield 'divider',''
    implicit,extra=intrinsic(r)
    if not implicit:yield 'none','No implicit modifier'
    for text in implicit:yield 'implicit',text
    for text in extra:yield 'extra',text
    if r.states:yield 'state','  ·  '.join(r.states)

class Card(tk.Canvas):
    def __init__(self,parent,icons=None):
        self.icons=icons
        super().__init__(parent,bg=INK,highlightthickness=0,height=100,width=100)
        self.fonts={}
        self.result=None
        self.samples=[]
        self.tiles=[]
        self.focused=0
        self.palette=ROLL_COLORS.copy()
        self.images=[]
        self.bind('<Key>',self.key)
        self.bind('<FocusIn>',lambda e:self.highlight())
        self.bind('<FocusOut>',lambda e:self.highlight())
        self.bind('<Leave>',lambda e:self.highlight())
        self.hitboxes=[]
        self.details={}
        self.bind('<Button-1>',self.inspect)
        self.bind('<Motion>',self.motion)
        self.bind('<Button-3>',self.open_pool)
        self.bind('<Configure>',lambda e:self.draw())
        self.bind('<MouseWheel>',lambda e:self.yview_scroll(-int(e.delta/120)*3,'units'))
        self.configure(yscrollincrement=16)

    def at(self,event):
        x,y=self.canvasx(event.x),self.canvasy(event.y)
        return next((self.details[b] for b in self.find_overlapping(x,y,x,y) if b in self.details),None)

    def inspect(self,event):
        if self.samples:
            idx=self.tile_at(event)
            if idx is not None:self.choose(self.samples[idx][1])
            return
        info=self.at(event)
        if not info:
            return
        m,role,reason=info
        win=tk.Toplevel(self,bg=INK)
        win.transient(self.winfo_toplevel())
        win.title('Touchstone   /   Roll details')
        body=tk.Text(win,bg=PANEL,fg=TEXT,width=45,height=12,padx=18,pady=14,wrap='word',font=(FONT,11),relief='flat')
        body.pack(fill='both',expand=True)
        body.tag_config('head',foreground=evidence.COLORS[role],font=(FONT,14,'bold'))
        body.insert('end',role+'    /    '+m.side+'    '+m.tier_text+'\n\n','head')
        body.insert('end',reason+'\n\n'+m.raw+'\n\nSource  ·  '+m.source)
        body.configure(state='disabled')
        return fleeting(win,body)

    def open_pool(self,event):
        x,y=self.canvasx(event.x),self.canvasy(event.y)
        for box,side in self.hitboxes:
            left,top,right,bottom=self.coords(box)
            if left<=x<=right and top<=y<=bottom:
                return rolls.window(self,self.result,side)

    def put(self,x,y,text,c=TEXT,size=13,width=0,bold=False,center=False):
        key=(size,bold)
        if key not in self.fonts:
            self.fonts[key]=font.Font(family=FONT,size=-size,weight='bold' if bold else 'normal')
        obj=self.create_text(x,y,text=text,fill=c,font=self.fonts[key],width=width,
                             anchor='n' if center else 'nw',justify='center' if center else 'left')
        return self.bbox(obj)[3]+1

    def gallery(self,samples,choose):
        self.result=None
        self.samples=samples
        self.choose=choose
        self.configure(takefocus=True)
        self.draw()
        self.yview_moveto(0)

    def show(self,r):
        self.samples=[]
        self.result=r
        self.configure(takefocus=False,cursor='')
        self.draw()
        self.yview_moveto(0)

    def tile_at(self,event):
        x,y=self.canvasx(event.x),self.canvasy(event.y)
        for i,(rect,_) in enumerate(self.tiles):
            left,top,right,bottom=self.coords(rect)
            if left<=x<=right and top<=y<=bottom:
                return i

    def highlight(self,hover=None):
        for i,(rect,edge) in enumerate(self.tiles):
            active=i==hover or (hover is None and self.tk.call('focus')==str(self) and self.focused==i)
            self.itemconfigure(rect,outline=TEXT if active else edge)

    def motion(self,event):
        idx=self.tile_at(event)
        self.highlight(idx)
        self.configure(cursor='hand2' if idx is not None or self.at(event) else '')

    def key(self,event):
        if not self.tiles:return
        if event.keysym in ('Return','space'):
            self.choose(self.samples[self.focused][1])
            return 'break'
        offset={'Left':-1,'Right':1,'Up':-2,'Down':2}.get(event.keysym)
        if offset:
            self.focused=max(0,min(self.focused+offset,len(self.tiles)-1))
            self.yview_moveto(0 if self.focused<2 else 1)
            self.highlight()
            return 'break'

    def draw(self):
        if not self.result and not self.samples:return
        self.delete('all')
        self.hitboxes.clear()
        self.details.clear()
        self.tiles.clear()
        self.images.clear()
        available=max(300,self.winfo_width())
        if self.samples:
            gap=16
            width=min(370,(available-gap-8)//2)
            left=(available-width*2-gap)//2
            y=self.put(available//2,0,'Examples',GOLD,21,available-8,True,True)+12
            for index in (0,2):
                row=[]
                for col,(r,_) in enumerate(self.samples[index:index+2]):
                    x=left+col*(width+gap)
                    rect,end=self.item_box(r,x,y,width,True)
                    self.tiles.append((rect,self.itemcget(rect,'outline')))
                    row.append((rect,end))
                y=max(end for _,end in row)
                for rect,_ in row:
                    self.coords(rect,*self.coords(rect)[:3],y)
                y+=gap
            self.highlight()
        else:
            width=min(598,available-12)
            _,y=self.item_box(self.result,(available-width)//2,3,width,False)
            y+=3
        self.configure(scrollregion=(0,0,available,y))

    def item_box(self,r,x,top,width,compact):
        """Draw the same stack for an inspected item and each gallery preview."""
        mid=x+width//2
        tint=RARITY_COLORS.get(r.rarity,TEXT)
        edge=edge_color(r.rarity)
        rect=self.create_rectangle(x,top,x+width,top+1,outline=edge,fill=INK)
        short=not compact and self.winfo_height()<420
        y=top+(8 if compact or short else 14)
        body=14 if compact or short else 17
        pad=4 if short else 6 if compact else 10
        def center(text,color=TEXT,size=body,bold=False,inset=10):
            nonlocal y
            y=self.put(mid,y,text,color,size,width-inset*2,bold,True)

        def divider():
            nonlocal y
            y+=pad
            half=int(width*.29)
            self.create_line(mid-half,y,mid+half,y,fill='#433d32')
            self.create_line(mid-half//2,y,mid+half//2,y,fill='#7c6747')
            y+=pad

        image=None
        if self.icons and not compact and r.rarity in ('Magic','Rare','Normal'):
            image=self.icons.photo(r.base,44 if short else 56,self.winfo_ismapped)
        name_y=y
        rank=r.rank or '?'
        self.put(x+width-(17 if compact else 23),top+(8 if compact else 11),
                 rank,RANK_COLORS.get(rank,DIM),14 if compact else 17,30,True,True)
        inset=(55 if short else 70) if image else (30 if compact else 44)
        center(r.name or r.base,tint,16 if compact else 18 if short else 23,True,inset)
        if r.name and r.name!=r.base:
            center(r.base,tint,15 if compact else 16 if short else 20,False,inset)
        if image:
            self.images.append(image)
            y=max(y,name_y+(44 if short else 55))
            self.create_image(x+(29 if short else 37),(name_y+y)//2,image=image)
        y+=pad
        for kind,text in header_lines(r):
            if kind=='divider':divider()
            elif kind=='class':center(text,DIM,13 if compact or short else 16,True)
            elif kind=='property':center(text,size=13 if short else body)
            elif kind=='level':center(text,TEXT,body,True)
            elif kind=='none':center(text,DIM,body-1)
            elif kind=='state':center(text,GOLD,body-1,True)
            else:center(text,HEADER_COLORS[kind])

        assigned=all(m.side in ('Prefix','Suffix') for m in r.mods)
        roles=evidence.roles(r)
        if r.mods or (r.limit and r.parsed and not compact):
            divider()
        for side in ('Prefix','Suffix','Unknown'):
            entries=[(m,role) for m,role in zip(r.mods,roles)
                     if (m.side if m.side in ('Prefix','Suffix') else 'Unknown')==side]
            if side!='Unknown' and not compact and assigned and r.parsed:
                entries.extend([(None,None)]*max(0,r.limit-len(entries)))
            if not entries:continue
            if side!='Prefix':y+=3
            for i,(m,info) in enumerate(entries):
                start=y
                label=side if side!='Unknown' else 'Check'
                color=self.palette.get(info[0],self.palette[side]) if info else DIM
                if compact:
                    if m:
                        center(evidence.value(m),color,body)
                        if state_color(m.states):
                            shade=self.create_rectangle(x+2,start,x+width-2,y,fill=state_color(m.states),outline='')
                            self.tag_lower(shade)
                            self.tag_lower(rect)
                    continue
                margin=68 if width>=420 else 54
                if i==0:
                    self.put(x+10,y+3,label,DIM,13,margin-8,True)
                if m:
                    center(evidence.value(m),color,body,False,margin)
                    current,maximum=tier_parts(m)
                    split=x+width-margin//2
                    self.create_text(split,start+3,text=current,font=(FONT,-13,'bold'),fill=TEXT,anchor='ne')
                    self.create_text(split,start+3,text=maximum,font=(FONT,-12),fill=TIER_MUTED,anchor='nw')
                    if m.states:center(' · '.join(m.states),GOLD,13)
                else:
                    center('+   Open '+side.lower(),DIM,body-2)
                y+=4 if short else 3
                shade=state_color(m.states) if m else None
                box=self.create_rectangle(x+2,start,x+width-2,y,fill=shade or INK,outline='')
                self.tag_lower(box)
                self.tag_lower(rect)
                if side!='Unknown':self.hitboxes.append((box,side))
                if m:self.details[box]=(m,*info)
        if r.restricted and not compact:
            divider()
            for msg in rolls.restrictions(r):
                center(msg,GOLD,14)
        bottom=y+(9 if compact else 14)
        self.coords(rect,x,top,x+width,bottom)
        return rect,bottom

