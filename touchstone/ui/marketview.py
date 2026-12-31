"""A frozen preview. Only Search starts a trade request."""
from touchstone.ui.typography import FONT
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk
import webbrowser
from touchstone.services import marketcheck as trade
from touchstone.appraisal.engine import RULES


def show(app):
    previous = getattr(app,'comparison',None)
    if previous and previous.win.winfo_exists():
        if previous.item is app.item or previous.busy:
            previous.win.lift()
            return
        previous.win.destroy()
    app.comparison = Comparison(app)


class Comparison:
    def __init__(self, app):
        self.item = item = app.item
        self.busy = False
        self.reply = queue.Queue()
        self.url = None
        bg, panel, gold, fg, dim, mint = app.market_colors
        w = self.win = tk.Toplevel(app.root,bg=bg,padx=18,pady=14)
        w.transient(app.root)
        w.title('Touchstone   /   Market Check')
        w.geometry(f'720x{min(740,w.winfo_screenheight()-90)}')
        w.minsize(580,510)
        w.bind('<Escape>',lambda _: w.destroy())
        font = (FONT,10)
        def row():
            f = tk.Frame(w,bg=bg)
            f.pack(fill='x',pady=4)
            return f
        def label(parent,text,color=dim):
            obj = tk.Label(parent,bg=bg,fg=color,font=font,text=text,anchor='w')
            obj.pack(side='left',padx=(0,7))
            return obj
        def field(parent,value,width=12):
            ent = tk.Entry(parent,bg=panel,fg=fg,insertbackground=fg,font=font,
                           width=width,relief='flat',highlightthickness=1,highlightbackground='#44525d')
            ent.insert(0,value)
            ent.pack(side='left',padx=(0,10),ipady=3,expand=width>15,fill='x')
            return ent
        label(row(),f'{item.base}    /    iLvl {item.level or "?"}',gold).configure(font=(FONT,15,'bold'))
        f = row()
        label(f,'League')
        self.league = field(f,RULES['league'],24)
        label(f,'Rarity')
        self.rarity = ttk.Combobox(f,values=('Normal','Magic','Rare'),width=8,state='readonly')
        self.rarity.set(item.rarity)
        self.rarity.pack(side='left',padx=(0,8))
        label(f,'Min iLvl')
        self.level = field(f,item.level if item.rarity!='Rare' and item.level else '',4)
        f = row()
        label(f,'Base')
        self.base = field(f,item.base,25)
        label(row(),'Match all checked rolls    •    Edit minimums or leave blank for any value.',fg)
        holder = tk.Frame(w,bg=panel)
        holder.pack(fill='x')
        rows = trade.options(item)
        canvas = tk.Canvas(holder,bg=panel,height=min(190,max(36,len(rows)*34)),highlightthickness=0)
        scroll = ttk.Scrollbar(holder,command=canvas.yview)
        scroll.pack(side='right',fill='y')
        canvas.pack(fill='x',expand=True)
        inner = tk.Frame(canvas,bg=panel)
        slot = canvas.create_window((0,0),window=inner,anchor='nw')
        canvas.configure(yscrollcommand=scroll.set)
        canvas.bind('<Configure>',lambda e: canvas.itemconfigure(slot,width=e.width))
        inner.bind('<Configure>',lambda e:canvas.configure(scrollregion=canvas.bbox('all')))
        self.filters = []
        preferred = ['Exceptional','Strong','Combo']
        chosen = sorted((i for i,(_,ids,_,role) in enumerate(rows) if ids and role in preferred),
                        key=lambda i:preferred.index(rows[i][-1]))[:3]
        if not rows:
            tk.Label(inner,text='Base and rarity only',fg=dim,bg=panel,font=font).pack(pady=5)
        for i,(text,ids,minimum,role) in enumerate(rows):
            f = tk.Frame(inner,bg=panel)
            f.pack(fill='x',pady=2,padx=6)
            on = tk.BooleanVar(w,i in chosen)
            if ids:
                ent = field(f,minimum,6)
                ent.pack_configure(side='right')
                caption = label(f,'min')
                caption.configure(bg=panel)
                caption.pack_configure(side='right')
                self.filters.append((on,ids,ent))
            else:
                tk.Label(f,text='Unmapped',bg=panel,fg=dim).pack(side='right')
            tk.Checkbutton(f,text=text,variable=on,anchor='w',bg=panel,activebackground=panel,
                           activeforeground=gold,selectcolor=bg,fg=mint if i in chosen else fg,
                           font=font,state='normal' if ids else 'disabled',disabledforeground=dim,
                           wraplength=420,justify='left').pack(fill='x')
        def wheel(e):
            if str(e.widget).startswith(str(holder)):
                canvas.yview_scroll(-1 if e.delta>0 else 1,'units')
        w.bind('<MouseWheel>',wheel)
        f = row()
        self.search = tk.Button(f,text='Search',command=self.start,bg=gold,fg=bg,
                                relief='flat',padx=18,pady=5,font=(*font,'bold'))
        self.search.pack(side='left',padx=(0,12))
        self.link = tk.Button(f,text='Open on trade ↗',state='disabled',bg=panel,fg=fg,relief='flat',
                              command=lambda:webbrowser.open(self.url),font=font)
        self.link.pack(side='right')
        self.status = label(f,'Preview only',dim)
        label(row(),'Unofficial trade search  •  No login sent  •  Up to 10 asking prices, not sales',dim).configure(font=(FONT,9))
        box = tk.Frame(w,bg=panel)
        box.pack(expand=True,fill='both')
        t = self.out = tk.Text(box,bg=panel,fg=fg,font=font,wrap='word',relief='flat',
                               padx=12,pady=8,height=4,width=30,spacing1=2)
        sb = ttk.Scrollbar(box,command=t.yview)
        sb.pack(side='right',fill='y')
        t.configure(yscrollcommand=sb.set)
        t.pack(expand=True,fill='both')
        t.tag_configure('price',foreground=gold,font=(FONT,12,'bold'),spacing1=10)
        t.tag_configure('meta',foreground=dim)
        t.insert('end','Check your league and filters, then press Search. Clipboard changes leave this preview unchanged.')
        t.configure(state='disabled')

    def display(self,message):
        self.out.configure(state='normal')
        self.out.delete('1.0','end')
        self.out.insert('end',message)
        self.out.configure(state='disabled')

    def start(self):
        if self.busy:
            return
        self.link.configure(state='disabled')
        self.status.configure(text='Preview')
        try:
            league = self.league.get().strip()
            active = [(ids,entry.get().strip()) for on,ids,entry in self.filters if on.get()]
            body = trade.query(self.base.get(),self.rarity.get(),self.level.get().strip(),active)
        except trade.TradeError as exc:
            self.display(str(exc))
            return
        self.busy = True
        self.search.configure(state='disabled')
        self.status.configure(text='Checking…')
        self.display('')
        self.summary = f"Last search    •    {league}  /  {self.rarity.get()} {self.base.get()}  /  {len(active)} rolls"
        def run():
            try:
                self.reply.put(trade.check(league,body))
            except trade.TradeError as exc:
                self.reply.put(str(exc))
            except Exception:
                self.reply.put('Market Check unavailable. No retry scheduled.')
        threading.Thread(target=run,daemon=True).start()
        self.win.after(70,self.finish)

    def finish(self):
        try:
            answer = self.reply.get_nowait()
        except queue.Empty:
            self.win.after(70,self.finish)
            return
        self.busy = False
        self.search.configure(state='normal')
        if isinstance(answer,str):
            self.status.configure(text='Search stopped')
            self.display(answer)
            return
        result, cached = answer
        self.url = result['url']
        self.link.configure(state='normal')
        stamp = time.strftime('%H:%M:%S',time.localtime(result['at']))
        self.status.configure(text=f"{result['total']} matches  •  {'Cached ' if cached else ''}{stamp}")
        self.display(self.summary+'\n')
        t = self.out
        t.configure(state='normal')
        if not result['rows']:
            t.insert('end','No priced listings in this sample. Try fewer rolls or lower minimums.')
        for rec in result['rows']:
            t.insert('end',rec['price']+'    ','price')
            t.insert('end',f"{rec['name']}   •   iLvl {rec['level']}   •   {rec['date']}"+
                     ('   •   Corrupted' if rec['corrupted'] else '')+'\n','meta')
            t.insert('end','\n'.join(rec['mods'])+'\n')
        t.configure(state='disabled')
