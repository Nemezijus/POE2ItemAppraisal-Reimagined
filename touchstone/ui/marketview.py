"""Manual market search. The source item stays fixed until the window is reopened."""
from touchstone.ui.typography import FONT
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk
import webbrowser
from touchstone.services import marketcheck as trade
from touchstone.appraisal.engine import RULES
from touchstone.appraisal import affixes, equipped, evidence, natural
from tkinter import font as tkfont
from touchstone.ui import card, reading, rollguide
from touchstone.ui.icons import Icons


def show(app,item=None,preset=None,auto=True):
    item=item or app.item
    previous=getattr(app,'comparison',None)
    if previous and previous.win.winfo_exists():
        if (previous.item is item and previous.preset==preset) or previous.busy:
            previous.win.lift()
            return
        previous.win.destroy()
    app.comparison=Comparison(app,item,preset)
    if auto and preset and app.comparison.search["state"]=="normal":app.comparison.start()


BG=card.INK
FG=reading.INK
DIM=reading.MUTED
GOLD=reading.GOLD
FONT10=(FONT,10)


def label(parent,text,color=FG,size=10,bold=False,**options):
    return tk.Label(parent,bg=BG,fg=color,text=text,font=(FONT,size,'bold' if bold else 'normal'),**options)


def field(parent,value,width=6):
    ent=tk.Entry(parent,bg='#1c272c',fg=FG,insertbackground=FG,font=FONT10,
                 width=width,relief='flat',bd=4,justify='center')
    ent.insert(0,value)
    return ent


class Comparison:
    def __init__(self,app,item=None,preset=None):
        self.item=item=item or app.item
        self.preset=preset
        self.pool=preset[0] if preset else equipped.pool_key(item)
        self.busy=False
        self.reply=queue.Queue()
        self.url=None
        self.timer=None
        self.poll=None
        w=self.win=tk.Toplevel(app.root,bg=BG)
        w.transient(app.root)
        w.title('Touchstone   /   Market Search')
        w.geometry(f'790x{min(900,w.winfo_screenheight()-90)}')
        w.minsize(690,480)
        w.bind('<Escape>',lambda _: w.destroy())
        w.bind('<Destroy>',self.dispose,add='+')
        self.icons=Icons(w)
        self.icons.enabled=app.icons.enabled
        canvas=self.canvas=tk.Canvas(w,bg=BG,highlightthickness=0,yscrollincrement=12)
        sb=ttk.Scrollbar(w,style='Slate.Vertical.TScrollbar',command=canvas.yview)
        sb.pack(side='right',fill='y')
        def scroll(first,last):
            sb.set(first,last)
            if float(first)<=0 and float(last)>=1:
                sb.pack_forget()
            elif not sb.winfo_manager():
                sb.pack(side='right',fill='y',before=canvas)
        canvas.configure(yscrollcommand=scroll)
        canvas.pack(fill='both',expand=True)
        page=self.page=tk.Frame(canvas,bg=BG,padx=22,pady=14)
        slot=canvas.create_window(0,0,window=page,anchor='nw')
        canvas.bind('<Configure>',lambda e:canvas.itemconfigure(slot,width=e.width))
        page.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        w.bind('<MouseWheel>',self.wheel)
        label(page,'Market Search',GOLD,20,True).pack(pady=(0,14))
        top=tk.Frame(page,bg=BG)
        top.pack(fill='x')
        top.columnconfigure(0,weight=1)
        frame=tk.Frame(top,bg=BG,highlightthickness=1,highlightbackground=card.edge_color(item.rarity),padx=9,pady=8)
        frame.grid(row=0,column=0,rowspan=3,sticky='nsew',padx=(0,16))
        tint=card.RARITY_COLORS.get(item.rarity,FG)
        photo=self.icons.photo(item.base,40,frame.winfo_ismapped)
        if photo:
            frame.photo=photo
            label(frame,'',image=photo).pack(side='left')
        title=label(frame,item.name or item.base,tint,13,True,wraplength=224)
        title.pack(fill='x')
        frame.bind('<Configure>',lambda e:title.config(wraplength=max(110,e.width-(73 if photo else 26))))
        if item.name and item.name!=item.base:
            label(frame,item.base,tint,11,wraplength=210).pack()
        label(frame,f'Item Level: {item.level or "?"}',DIM).pack()
        self.league=tk.StringVar(w,RULES['league'])
        self.rarity=ttk.Combobox(top,values=('Normal','Magic','Rare'),state='readonly')
        rollguide.style_pickers(ttk.Style(w),self.rarity)
        self.rarity.configure(width=8)
        self.rarity.set(item.rarity)
        self.level=field(top,item.level if item.rarity!='Rare' and item.level else '',5)
        self.base=field(top,item.base,23)
        self.base.config(justify='left')
        for i,name in enumerate(('League','Base','Rarity')):
            label(top,name,DIM).grid(row=i,column=1,sticky='w',padx=(0,8))
        label(top,self.league.get(),bold=True,anchor='w').grid(row=0,column=2,columnspan=3,sticky='ew')
        self.base.grid(row=1,column=2,columnspan=3,sticky='ew',pady=4)
        self.rarity.grid(row=2,column=2,sticky='w')
        self.any_ring=tk.BooleanVar(w,False)
        if item.cls=='Rings':
            tk.Checkbutton(top,text='Any ring',variable=self.any_ring,bg=BG,activebackground=BG,
                           fg=FG,activeforeground=FG,selectcolor='#243739',font=FONT10,
                           cursor='hand2',command=lambda:self.base.config(
                               state='disabled' if self.any_ring.get() else 'normal')
                           ).grid(row=1,column=3,columnspan=2,sticky='w',padx=(8,0))
        label(top,'Min iLvl',DIM).grid(row=2,column=3,padx=(12,5))
        self.level.grid(row=2,column=4,sticky='ew')
        table=tk.Frame(page,bg=BG)
        table.pack(fill='x',pady=(15,4))
        table.columnconfigure(0,weight=1)
        self.filters=[]
        self.original={}
        rows=[f[:4] for f in preset[1]] if preset else trade.options(item)
        details=[]
        shades=[]
        if preset:
            details=[(row[5] if row[5] in ('P','S') else ('P' if i==0 else 'S'),
                      {'C':'Craft','D':'Desecr.'}.get(row[4],f'T {row[4]}' if row[4] else 'Mixed')) for i,row in enumerate(preset[1])]
        else:
            for mod in item.mods:
                for part in evidence.value(mod).splitlines():
                    if part.strip():
                        details.append(((mod.side or '?')[:1],card.tier_parts(mod)[0]))
                        shades.append(card.state_color(mod.states))
        preferred=['Exceptional','Strong','Combo']
        chosen=sorted((i for i,(_,ids,_,role) in enumerate(rows) if ids and role in preferred),
                      key=lambda i:preferred.index(rows[i][-1]))[:3]
        if preset and item.rarity=='Rare':
            chosen=[i for i,row in enumerate(rows) if row[1]]

        if rows:
            header=tk.Frame(table,bg=BG)
            header.grid(row=0,column=0,sticky='w',padx=4)
            label(header,'Affixes',DIM,10,True).pack(side='left')
            self.toggle_all=tk.Button(header,command=self.toggle_affixes,width=11,
                    bg='#243438',fg=FG,activebackground='#324951',activeforeground=FG,
                    relief='flat',bd=0,pady=2,cursor='hand2',font=(FONT,10,'bold'))
            for i,text in enumerate(('Tier','Min','Max'),1):
                label(table,text,DIM,10,True).grid(row=0,column=i,padx=4)
        for i,(text,ids,minimum,role) in enumerate(rows):
            side,tier=details[i]
            side_name={'P':'Prefix','S':'Suffix'}.get(side,'Unknown')
            if not preset and side in ('P','S') and tier.startswith('T'):
                shape=natural.effect(text)
                brackets={part for key,rank,_,_,part in affixes.index(self.pool).get(shape,())
                          if key[0]==side and str(rank)==tier[1:].strip()}
                if len(brackets)==1:text_display=affixes.with_ranges(text,brackets.pop())
                else:text_display=text
            else:text_display=text
            label(table,tier,FG,10,True).grid(row=i+1,column=1,padx=6)
            key,values=trade.stat(text)
            if preset:values=()
            self.original[key]=values if key not in self.original else None
            on=tk.BooleanVar(w,i in chosen)
            bg=BG if preset else shades[i] or BG
            check=tk.Checkbutton(table,text=text_display,variable=on,anchor='w',bg=bg,activebackground=bg,
                   activeforeground=FG,selectcolor='#243739',fg=card.ROLL_COLORS[side_name],font=(FONT,11),
                   state='normal' if ids else 'disabled',disabledforeground=DIM,
                   wraplength=415,justify='left',highlightthickness=0)
            check.grid(row=i+1,column=0,sticky='ew',pady=2,padx=(60,0))
            label(table,side_name,DIM,9).grid(row=i+1,column=0,sticky='w')
            canvas.bind('<Configure>',lambda e,c=check:c.configure(wraplength=max(160,e.width-355)),add='+')
            if ids:
                low=field(table,minimum)
                high=field(table,'')
                low.grid(row=i+1,column=2,padx=4,pady=2)
                high.grid(row=i+1,column=3,padx=4,pady=2)
                self.filters.append((on,ids,low,high))
            else:
                label(table,'Unmapped',DIM).grid(row=i+1,column=2,columnspan=2)
        self.scope=label(page,'',DIM,wraplength=550)
        if self.filters:
            self.toggle_all.pack(side='left',padx=(12,0))
            self.scope.pack()
            for on,*_ in self.filters:
                on.trace_add('write',self.update_scope)
            self.update_scope()
        self.search=tk.Button(page,text='Search',command=self.start,bg=GOLD,fg=BG,
                 disabledforeground='#605544',width=19,pady=5,relief='flat',cursor='hand2',font=(FONT,11,'bold'))
        self.search.pack(pady=(11,22))
        self.heading=label(page,'Results',FG,reading.SECTION_SIZE,True)
        self.heading.pack()
        self.status=label(page,'',DIM,wraplength=560)
        self.status.pack(pady=(2,6))
        self.link=tk.Button(page,text='Open on trade ↗',bg='#243438',fg=FG,relief='flat',padx=14,pady=5,
                          command=lambda:webbrowser.open(self.url),cursor='hand2',font=(FONT,10,'bold'))
        self.legend=label(page,'~T estimated from the roll range     T ? unresolved',DIM,9)
        self.results=tk.Frame(page,bg=BG)
        self.results.pack(fill='x')
        self.out=None
        self.countdown()

    def dispose(self,event):
        if event.widget is self.win:
            for job in (self.timer,self.poll):
                if job:self.win.after_cancel(job)

    def wheel(self,e):
        if e.widget!=self.rarity:
            self.canvas.yview_scroll(-int(e.delta/120)*4,'units')
        return 'break'

    def toggle_affixes(self):
        select=not all(on.get() for on,*_ in self.filters)
        for on,*_ in self.filters:
            if on.get()!=select:
                on.set(select)

    def update_scope(self,*_):
        ids=[keys for on,keys,_,_ in self.filters if on.get()]
        self.toggle_all.config(text='Deselect all' if len(ids)==len(self.filters) else 'Select all')
        if trade.compact_search(ids):
            sources={keys[0].partition('.')[0] for keys in ids}
            text=('Standard explicit rolls only' if sources=={'explicit'} else
                  'Matching roll sources: '+', '.join(sorted(sources)))
            self.scope.config(text=text+'. Uncheck affixes to include more variants.')
        else:
            self.scope.config(text='Uncheck affixes to broaden the search.' if ids else 'Searching by item details only.')

    def countdown(self):
        if self.timer:
            self.win.after_cancel(self.timer)
            self.timer=None
        seconds=trade.remaining()
        self.search.config(text=f'Search in {seconds}s' if seconds else 'Search',
                           state='disabled' if seconds or self.busy else 'normal')
        if seconds:self.timer=self.win.after(1000,self.countdown)

    def start(self):
        if self.busy:return
        try:
            league=self.league.get()
            active=[(ids,lo.get().strip(),hi.get().strip()) for on,ids,lo,hi in self.filters if on.get()]
            self.base_name='Any ring' if self.any_ring.get() else self.base.get().strip()
            self.kind=self.rarity.get()
            body=trade.query(self.base_name,self.kind,self.level.get().strip(),active,any_ring=self.any_ring.get())
        except trade.TradeError as exc:
            self.clear()
            self.failure(exc)
            return
        self.clear()
        self.busy=True
        self.search.config(state='disabled',text='Searching…')
        self.status.config(text='Checking listings…',fg=DIM)
        def run():
            try:self.reply.put(trade.check(league,body))
            except trade.TradeError as exc:self.reply.put(exc)
            except Exception:self.reply.put(trade.TradeError('Market search unavailable','Touchstone could not process this search. Try again later.'))
        threading.Thread(target=run,daemon=True).start()
        self.poll=self.win.after(70,self.finish)

    def clear(self):
        self.legend.pack_forget()
        self.link.pack_forget()
        for widget in self.results.winfo_children():widget.destroy()
        self.url=self.out=None

    def finish(self):
        self.poll=None
        try:answer=self.reply.get_nowait()
        except queue.Empty:
            self.poll=self.win.after(70,self.finish)
            return
        self.busy=False
        self.countdown()
        if isinstance(answer,trade.TradeError):
            self.failure(answer)
            return
        result,cached=answer
        self.url=result['url']
        self.link.pack(before=self.results,pady=(0,12))
        stamp=time.strftime('%H:%M:%S',time.localtime(result['at']))
        rows=result['rows']
        total=result['total']
        self.status.config(fg=DIM,text=f"{total:,} {'match' if total==1 else 'matches'}     {len(rows)} asking prices shown     {'Cached ' if cached else ''}{stamp}")
        if total == 0:
            self.status.config(fg=FG,text='No matches' + (f'     Cached {stamp}' if cached else ''))
            label(self.results,'Search succeeded. Try lowering a minimum or unchecking an affix.',DIM,wraplength=510).pack()
        elif not rows:
            label(self.results,'Matches found, but the sample has no available asking prices.',DIM,wraplength=510).pack()
        if rows:self.legend.pack(before=self.results,pady=(0,8))
        for rec in rows:self.listing(rec)
        self.reveal()

    def failure(self,exc):
        self.status.config(text=exc.heading,fg=GOLD)
        if exc.hint:
            label(self.results,exc.hint,FG,wraplength=510).pack(pady=(0,8))
        if exc.url:
            self.url=exc.url
            self.link.pack(before=self.results,pady=(0,12))
        self.reveal()

    def reveal(self):
        self.win.update_idletasks()
        if self.status.cget("text"):
            self.canvas.yview_moveto(max(0,self.heading.winfo_y()-12)/max(1,self.page.winfo_height()))

    def listing(self,rec):
        frame=tk.Frame(self.results,bg=BG,highlightthickness=1,highlightbackground=card.edge_color(self.kind))
        frame.pack(fill='x',pady=(0,13))
        t=tk.Text(frame,bg=BG,fg=FG,wrap='word',font=FONT10,padx=12,pady=9,
                  highlightthickness=0,bd=0,width=1,height=1,cursor='xterm',selectbackground='#405264')
        if self.out is None:self.out=t
        t.pack(fill='x')
        t.bind('<MouseWheel>',self.wheel)
        def tag(key,size,color,bold=False,below=0):
            t.tag_config(key,font=(FONT,size,'bold' if bold else 'normal'),foreground=color,
                         justify='center',spacing3=below)
        tint=card.RARITY_COLORS.get(self.kind,FG)
        tag('price',12,GOLD,True,2)
        tag('name',13,tint,True)
        tag('base',11,tint)
        tag('meta',10,DIM,False,6)
        tag('mod',11,FG,False,2)
        for marker,color in [('↑',reading.MINT),('↓',reading.DANGER),('=',DIM),('—',DIM)]:
            tag(marker,11,color,True,2)
        def line(value,style):
            if t.compare('end-1c','>','1.0'):t.insert('end','\n',style)
            t.insert('end',value,style)
        line(rec['price'],'price')
        name=trade.clean(rec['name'])
        base=rec.get('base') or self.base_name
        line(name or base,'name')
        if base and base not in name and name:line(base,'base')
        date=rec['date'] or 'unknown'
        line(f"Item Level: {rec['level']}     Listed {date}"+('     Corrupted' if rec['corrupted'] else ''),'meta')
        t.tag_config('statline',justify='left',tabstyle='wordprocessor',spacing1=2,spacing3=3)
        tag('side',9,DIM)
        tag('tier',10,FG,True)
        for side,color in card.ROLL_COLORS.items():tag(side,11,color)
        for style in ('Prefix','Suffix','Unknown','side','tier','↑','↓','=','—'):
            t.tag_config(style,justify='left')
        pool=self.pool
        basekey=rec.get('base') or self.base_name
        if basekey!=self.item.base:
            pools=[k for k,p in equipped.POOLS.items() if '@' not in k and basekey in p['bases']]
            pool=pools[0] if len(pools)==1 else ''
        annotated=[]
        states=rec.get('states',[])
        for n,raw in enumerate(rec['mods']):
            text=trade.clean(raw)
            side,tier,desc=affixes.annotate(pool,text,rec['level'],rec.get('metadata',()),rec.get('scaled'))
            annotated.append((side,tier,text,desc,states[n] if n<len(states) else ""))
        def draw_stats(width):
            t.configure(state='normal')
            t.delete('statstart','end-1c')
            t.tag_config('statline',tabs=(width//2,'center',width-43,'left'))
            metric=tkfont.Font(t,font=(FONT,11))
            for side,tier,text,desc,state in sorted(annotated,key=lambda r:'PS?'.index(r[0])):
                kind={'P':'Prefix','S':'Suffix'}.get(side,'Unknown')
                marker=trade.compare(text,self.original) if not self.preset else ''
                shown=affixes.with_ranges(text,desc)
                for i,part in enumerate(rollguide.wrap(shown,metric.measure,max(140,width-162))):
                    t.insert('end','\n','statline')
                    start=t.index('end-1c')
                    if not i:t.insert('end',kind,('statline','side'))
                    t.insert('end','\t','statline')
                    if not i and marker:t.insert('end',marker+'  ',('statline',marker))
                    t.insert('end',part,('statline',kind))
                    if not i:t.insert('end','\t'+tier,('statline','tier'))
                    card.tint_rows(t,start,(state,))
            t.configure(state='disabled')
        t.mark_set('statstart','end-1c')
        t.mark_gravity('statstart','left')
        draw_stats(620)
        t.configure(state='disabled')
        # Size each selectable card to the wrapped text, leaving one scrollbar for the page.
        from tkinter import font
        unit=font.Font(t,font=FONT10).metrics('linespace')
        def fit(event):
            if getattr(t,'last_width',0)!=event.width:
                t.last_width=event.width
                draw_stats(event.width-28)
            pixels=t.tk.call(t._w,'count','-update','-ypixels','1.0','end')
            height=max(1,(int(pixels)+unit-1)//unit)
            if int(t['height'])!=height:t.configure(height=height)
        t.bind('<Configure>',fit)

