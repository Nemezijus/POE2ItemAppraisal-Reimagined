import tkinter as tk
from tkinter import font
import re
from profiles import BASES
import rolls
import evidence
from popup import fleeting

GOLD='#e6c286'
BLUE='#97c6d6'
VIOLET='#c5b7dd'
DIM='#acb7bd'
INK='#0e1417'
PANEL='#192126'
TEXT='#f2f1e9'
MINT='#83d8bd'

class Card(tk.Canvas):
    def __init__(self,parent):
        super().__init__(parent,bg=INK,highlightthickness=0,height=100,width=100)
        self.fonts={}
        self.result=None
        self.hitboxes=[]
        self.details={}
        self.bind('<Button-1>',self.inspect)
        self.bind('<Motion>',lambda e:self.configure(cursor='hand2' if self.at(e) else ''))
        self.bind('<Button-3>',self.open_pool)
        self.bind('<Configure>',lambda e:self.draw())
        self.bind('<MouseWheel>',lambda e:self.yview_scroll(-int(e.delta/120)*3,'units'))
        self.configure(yscrollincrement=16)

    def at(self,event):
        x,y=self.canvasx(event.x),self.canvasy(event.y)
        return next((self.details[b] for b in self.find_overlapping(x,y,x,y) if b in self.details),None)

    def inspect(self,event):
        info=self.at(event)
        if not info:
            return
        m,role,reason=info
        win=tk.Toplevel(self,bg=INK)
        win.transient(self.winfo_toplevel())
        win.title('Touchstone   /   Roll details')
        body=tk.Text(win,bg=PANEL,fg=TEXT,width=45,height=12,padx=18,pady=14,wrap='word',font=('Segoe UI',11),relief='flat')
        body.pack(fill='both',expand=True)
        body.tag_config('head',foreground=evidence.COLORS[role],font=('Segoe UI',14,'bold'))
        body.insert('end',role+'    /    '+m.side+'    T'+str(m.tier or '?')+'\n\n','head')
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
            self.fonts[key]=font.Font(family='Georgia' if size>=17 else 'Segoe UI',size=-size,weight='bold' if bold else 'normal')
        obj=self.create_text(x,y,text=text,fill=c,font=self.fonts[key],width=width,
                             anchor='n' if center else 'nw',justify='center' if center else 'left')
        return self.bbox(obj)[3]+1

    def stone(self,x,y,r,edge,color):
        self.create_polygon(x-r,y,x,y-r,x+r,y,x,y+r,fill=INK,outline=edge)
        s=max(1,r-2)
        self.create_polygon(x-s,y,x,y-s,x+s,y,x,y+s,fill=edge)
        self.create_polygon(x-s,y,x,y-s,x+s,y,fill=color)

    def panel(self,x,y,w,h,fill=PANEL,border=''):
        obj=self.create_rectangle(x,y,x+w,y+h,fill=fill,outline=border)
        self.tag_lower(obj)
        return obj

    def show(self,r):
        self.result=r
        self.draw()
        self.yview_moveto(0)

    def draw(self):
        r=self.result
        if not r:
            return
        self.delete('all')
        self.hitboxes.clear()
        self.details.clear()
        roles={id(m):info for m,info in zip(r.mods,evidence.roles(r))}
        available=self.winfo_width()
        w=min(616,max(320,available-22))
        middle=w//2
        tint=GOLD if r.rarity=='Rare' else VIOLET if r.rarity=='Magic' else TEXT
        edge='#997645' if r.rarity=='Rare' else '#70699b' if r.rarity=='Magic' else '#697579'
        y=self.put(middle,21,r.name or r.base,tint,21,w-90,True,True)
        if r.name!=r.base:
            y=self.put(middle,y+1,r.base,tint,17,w-70,False,True)
        y=self.put(middle,y+6,f'{r.cls}     /     {r.rarity}     /     iLvl {r.level or "?"}',DIM,13,w-46,False,True)
        if r.states:
            y=self.put(middle,y+5,'    ·    '.join(r.states).upper(),GOLD,12,w-32,True,True)
        bottom=y+15
        self.panel(0,7,w,bottom-7,'#161c20',edge)
        for pos in (11,bottom-4):
            self.create_line(5,pos,w-5,pos,fill='#443b30')
            for off,rad in [(-14,2),(0,5),(14,2)]:
                self.stone(middle+off,pos,rad,edge,tint)
        for x,dx in [(0,1),(w,-1)]:
            for yy,dy in [(7,1),(bottom,-1)]:
                self.create_line(x+dx*3,yy+dy*22,x+dx*18,yy+dy*4,x+dx*47,yy+dy*4,fill=edge)
                self.create_line(x+dx*4,yy+dy*29,x+dx*4,yy+dy*4,x+dx*27,yy+dy*4,fill=edge)
            self.stone(x+dx*20,(bottom+7)//2,10,edge,tint)
        y=bottom+18

        unsure=[m for m in r.mods if not m.side]
        can_count=r.parsed and not unsure and all(sum(m.side==s for m in r.mods)<=r.limit for s in ('Prefix','Suffix'))
        if r.limit:
            cw=(w-12)//2
            cols=[]
            for x,side,color in [(0,'Prefix',BLUE),(cw+12,'Suffix',VIOLET)]:
                mods=[m for m in r.mods if m.side==side]
                cols.append((x,side,color,mods))
                self.stone(x+10,y+9,6,'#645a47',color)
                self.put(x+24,y,side.upper()+'ES    '+(str(len(mods))+' / '+str(r.limit) if can_count else '?'),color,13,cw-16,True)
                self.create_line(x,y+22,x+cw,y+22,fill=color)
            y+=30
            capacity=2 if r.profile=='Passive' else 1 if r.profile=='Recovery' else 3
            rows=max([r.limit,capacity]+[len(c[3]) for c in cols])
            height=66
            # Measure wrapped titles and values before placing a uniform grid.
            entries={}
            for x,side,color,mods in cols:
                for i,m in enumerate(mods):
                    role,reason=roles[id(m)]
                    accent=evidence.COLORS[role]
                    start=set(self.find_all())
                    self.create_polygon(x+7,20,x+24,4,x+41,20,x+24,36,fill='#101617',outline=accent)
                    self.put(x+24,11,'T'+str(m.tier or '?'),accent,12,30,True,True)
                    v=self.put(x+50,11,role.upper(),accent,12,cw-60,True)
                    v=self.put(x+12,v+10,evidence.value(m),TEXT,15,cw-24)
                    badges=list(m.states)
                    if m.source!='game':
                        badges.append('Estimated' if m.source=='range' else m.source)
                    if badges:
                        v=self.put(x+12,v+3,' · '.join(badges),GOLD,12,cw-22,True)
                    height=max(height,v+10)
                    entries[x,i]=set(self.find_all())-start
            self.slot_height=height
            for i in range(rows):
                for x,side,color,mods in cols:
                    if i<len(mods):
                        for obj in entries[x,i]:
                            self.move(obj,0,y)
                        fill='#182528' if x==0 else '#20232c'
                    else:
                        locked=i>=r.limit
                        msg=('Rare only' if locked else 'Slot uncertain' if not can_count else
                             'Empty '+side.lower() if r.restricted else '+   Open '+side.lower())
                        self.put(x+cw//2,y+height//2-10,msg,'#8997a9' if locked else DIM,13,cw-16,False,True)
                        fill='#10171a' if locked else '#141c20'
                    box=self.panel(x,y,cw,height,fill,'#3e4746')
                    self.hitboxes.append((box,side))
                    if i<len(mods):
                        m=mods[i]
                        role,reason=roles[id(m)]
                        self.details[box]=(m,role,reason)
                        self.create_line(x+cw-21,y+1,x+cw-1,y+1,x+cw-1,y+20,fill=evidence.COLORS[role])
                y+=height+8
        if unsure:
            y=self.put(middle,y+6,'UNASSIGNED   /   Copy with advanced descriptions',GOLD,12,w-20,True,True)
            for m in unsure:
                y=self.put(middle,y,'T'+str(m.tier or '?')+'   '+m.raw,TEXT,14,w-20,False,True)
        if r.limit:
            y=self.put(middle,y+4,'Click to inspect     /     Right-click for possible rolls',DIM,12,w-20,False,True)+8
        def group(title,lines,color=TEXT):
            nonlocal y
            if not lines:
                return
            y+=13
            self.create_line(32,y,middle-80,y,fill='#445062')
            self.create_line(middle+80,y,w-32,y,fill='#445062')
            y=self.put(middle,y-7,title,GOLD,11,w-32,True,True)+3
            for line in lines:
                y=self.put(middle,y,line,color,14,w-56,False,True)+1

        stats,req,sockets=[],[],[]
        for line in r.core:
            if line.startswith(('Requires','Requirements','Level:','Str:','Dex:','Int:')):
                req.append(line.removeprefix('Requires: ').removeprefix('Requirements: ').strip())
            elif line.startswith('Sockets:'):
                sockets.append(line)
            else:
                stats.append(line)
        group('PROPERTIES',stats)
        group('REQUIREMENTS',[x for x in req if x!='Requirements:'])
        group('SOCKETS',sockets,BLUE)
        effects={}
        for raw in r.extras:
            key='IMPLICIT' if re.search(r'implicit',raw,re.I) else 'ENHANCEMENT' if re.search(r'enhance|enchant|allocates',raw,re.I) else 'AUGMENTS'
            effects.setdefault(key,[]).append(re.sub(r'^\{[^}]*\}\n?','',raw))
        for key,lines in effects.items():
            group(key,lines,BLUE)
        if r.restricted:
            group('RESTRICTIONS',rolls.restrictions(r),GOLD)
        for t in r.info:
            if t.startswith('Missing'):
                y=self.put(middle,y+4,t,DIM,13,w-20,False,True)
        y=self.put(middle,y+10,'Filter '+BASES['version']+'    ·    T? = unverified or untiered',DIM,12,w-20,False,True)
        self.move('all',max(0,(available-w)//2),0)
        self.configure(scrollregion=(0,0,available,y+18))
