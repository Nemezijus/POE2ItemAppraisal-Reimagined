from touchstone.ui.typography import FONT, configure_fonts
from touchstone.paths import DATA_DIR, PROJECT
from touchstone.appraisal import equipped
import tkinter as tk
from tkinter import ttk, filedialog
import ctypes, threading, queue, time, sys, json
from touchstone.appraisal.engine import appraise, RULES
from touchstone.crafting.plans import routes, premium_combination
from touchstone.appraisal import standouts
from touchstone.ui import rollguide, buying
from touchstone.appraisal import evidence
from touchstone.ui.popup import fleeting
from touchstone.crafting.guide import Session
from touchstone.crafting.advanced import Advanced, eligible
from touchstone.ui.planview import PlanView
from touchstone.services import prices
from touchstone.crafting import pivots
from touchstone.ui import marketview
from touchstone.services import craftofexile
from touchstone.ui.card import Card
from touchstone.ui.icons import Icons
from touchstone.ui.showcase import CASES

LIB=json.loads((DATA_DIR/'library.json').read_text(encoding='utf8'))
EXAMPLES=[raw for _,raw in CASES]

def market(data):
    h=data.get('hour')
    return 'GGG  /  '+RULES['league']+'  /  '+(stamp(h)+'–'+time.strftime('%H:%M',time.localtime(h+3600))+' local' if h else 'no snapshot')

BG='#0e1417'
TOOL='#1c272c'
PANEL='#192126'
GOLD='#e6c286'
FG='#f0eee7'
DIM='#a9b5b7'
MINT='#83d8bd'
RED='#ffa38b'
BLUE='#9dbfcf'

def label(frame,text='',color=FG,size=10,bold=False,**kw):
    w=tk.Label(frame,text=text,fg=color,bg=frame['bg'],font=(FONT,size,'bold' if bold else 'normal'),
               anchor='w',justify='left',**kw)
    w.pack(fill='x',pady=2)
    return w

def row(parent,bg=BG,**kw):
    w=tk.Frame(parent,bg=bg)
    w.pack(fill='x',**kw)
    return w

def button(parent,title,fn,right=False):
    w=tk.Button(parent,text=title,command=fn,bg='#263336',fg=FG,activebackground=GOLD,
                activeforeground=BG,font=(FONT,10,'bold'),relief='flat',bd=0,padx=10,pady=6,cursor='hand2')
    w.pack(side='right' if right else 'left',padx=2)
    return w

def stamp(t):
    return time.strftime('%d %b %Y %H:%M',time.localtime(t)) if t else 'no snapshot'

class App:
    def __init__(self,root):
        configure_fonts(root)
        self.root=root
        self.icons=Icons(root)
        root.title('Touchstone   /   Reimagined')
        root.configure(bg=BG)
        root.geometry('910x'+str(min(1080,root.winfo_screenheight()-95)))
        root.minsize(746,620)
        self.watch=self.busy=self.pin=False
        self.last=0
        self.mail=queue.Queue()
        self.snapshot=prices.read(prices.CACHE)
        self.notice=''
        self.item=self.session=None
        self.raw=''
        self.tab='Equipment'
        rail=tk.Frame(root,bg='#151d22',padx=9,pady=14)
        rail.pack(side='left',fill='y')
        tk.Frame(root,bg='#423c30',width=1).pack(side='left',fill='y')
        sigil=tk.Canvas(rail,width=150,height=95,background='#151d22',highlightthickness=0)
        sigil.pack(pady=(0,16))
        for radius,color in [(26,'#605039'),(20,'#c7a466')]:
            sigil.create_oval(75-radius,32-radius,75+radius,32+radius,outline=color)
        for cx in (16,134):
            sigil.create_line(cx,32,75,32,fill='#806c49')
            sigil.create_polygon(cx,29,cx+3,32,cx,35,cx-3,32,fill=GOLD)
        sigil.create_polygon(75,1,93,32,75,63,57,32,outline=GOLD,fill='#142428',width=2)
        sigil.create_polygon(75,10,75,51,63,32,fill='#477673')
        sigil.create_polygon(75,10,87,32,75,29,fill='#bce6cf')
        sigil.create_polygon(75,29,87,32,75,51,fill='#6da99f')
        sigil.create_text(75,80,text='TOUCHSTONE',font=(FONT,12,'bold'),fill=GOLD)
        self.tabs={}
        for key in ('Equipment','Craft plans','Roll guide','Crafting library','Rates','Base Buying'):
            b=tk.Button(rail,text=key,bg='#151d22',fg=FG,activebackground='#30363a',activeforeground=GOLD,
                        anchor='w',font=(FONT,10,'bold'),relief='flat',bd=0,padx=12,pady=8,cursor='hand2',
                        command=lambda k=key:self.select(k))
            b.pack(fill='x',pady=2)
            self.tabs[key]=b
        self.rate_label=self.tabs['Rates']
        tk.Frame(rail,bg='#443e33',height=1).pack(fill='x',pady=14)
        box=tk.Frame(root,bg=BG,padx=20,pady=14)
        box.pack(fill='both',expand=True)
        self.feed=tk.Label(box,text=market(self.snapshot),font=(FONT,9),fg=DIM,bg=BG,anchor='w')
        bar=row(box)
        def control(title, command):
            b=tk.Button(bar,text=title,command=command,font=(FONT,10,'bold'),
                        relief='flat',bd=0,highlightthickness=0,padx=0,pady=7,
                        fg=FG,bg=TOOL,activebackground='#2a3a40',activeforeground=MINT,
                        cursor='hand2',width=16,height=1)
            b.pack(side='left',padx=(0,5))
            return b
        self.watchbtn=control('Watch clipboard',self.toggle)
        self.pastebtn=control('Paste item',self.paste)
        self.pinbtn=control('Pin',self.toggle_pin)
        self.section=tk.Label(box,text='Equipment',font=(FONT,23,'bold'),bg=BG,fg=GOLD)
        self.section.pack(fill='x',pady=(7,8))
        self.nav=tk.Frame(box,bg='#6f5c40',height=3)
        self.nav.pack(fill='x')
        area=self.area=tk.Frame(box,bg=BG)
        area.pack(fill='both',expand=True)
        self.header=tk.Frame(area,bg=BG)
        self.empty=tk.Frame(self.header,bg=BG)
        self.empty_title=tk.Label(self.empty,text='No item selected',font=(FONT,16,'bold'),fg=FG,bg=BG)
        self.empty_title.pack(pady=(0,4))
        self.instructions='Hover over an item in game, press Ctrl+C, then paste here or enable Watch clipboard.'
        hint=tk.Label(self.empty,text=self.instructions,font=(FONT,11),fg=DIM,bg=BG,justify='center')
        hint.pack(fill='x')
        self.empty.bind('<Configure>',lambda e:hint.configure(wraplength=max(200,e.width-24)))
        self.examples=[(appraise(EXAMPLES[i]),EXAMPLES[i]) for i in (5,4,7,9)]
        def utility(text,cmd):
            b=tk.Button(rail,text=text,bg='#151d22',fg=DIM,activebackground='#293638',activeforeground=GOLD,
                        anchor='w',font=(FONT,10),relief='flat',bd=0,padx=12,pady=8,command=cmd,cursor='hand2')
            b.pack(fill='x',pady=1)
            return b

        menu=tk.Menu(bar,tearoff=False,bg=PANEL,fg=FG)
        for i,(k,raw) in enumerate(CASES):
            if i and raw.splitlines()[1]!=CASES[i-1][1].splitlines()[1]:
                menu.add_separator()
            menu.add_command(label=k,command=lambda sample=raw:self.show(sample,True))
        demo=utility('Examples   ›',lambda:menu.tk_popup(demo.winfo_rootx()+demo.winfo_width(),demo.winfo_rooty()))
        self.market_colors=(BG,PANEL,GOLD,FG,DIM,MINT)
        self.market_button=utility('Market Check',lambda:marketview.show(self))
        self.market_button.configure(state='disabled',fg=MINT)
        self.coe_button=utility('Craft of Exile ↗',lambda:craftofexile.open_item(self))
        self.coe_button.configure(state='disabled',fg=GOLD)
        copy_menu=tk.Menu(bar,tearoff=False,bg=PANEL,fg=FG)
        for k in ['View','Verdict','Item']:
            copy_menu.add_command(label='Copy '+k.lower(),command=lambda name=k:self.copy(name))
        self.copy_menu=copy_menu
        copy_menu.add_command(label='Copy both',state='disabled',command=lambda:self.copy('Source and target',self.combined))
        copy_menu.add_command(label='Select text…',command=self.selectable)
        cb=utility('Copy   ›',lambda:copy_menu.tk_popup(cb.winfo_rootx()+cb.winfo_width(),cb.winfo_rooty()))
        self.card=tk.Frame(self.header,bg=BG)
        self.stripe=tk.Frame(self.card,bg=GOLD,width=4)
        self.stripe.pack(side='left',fill='y')
        inner=row(self.card,BG,padx=15,pady=3)
        top=row(inner,BG)
        self.badge=tk.Label(top,text='OFFLINE READY',font=(FONT,9,'bold'),bg='#303a39',fg=BLUE,padx=10,pady=5)
        self.title=label(top,'Ready to appraise',GOLD,17,True)
        self.title.configure(font=(FONT,20,'bold'))
        self.brief=label(inner,'Copy an item in game, then paste here or enable Watch clipboard.',FG,10)
        self.brief.configure(anchor='nw')
        actions=row(inner,BG)
        self.more=tk.Button(actions,text='See why',command=self.explain,bg=BG,fg=GOLD,
                            font=(FONT,10,'underline'),activebackground=BG,activeforeground=MINT,
                            relief='flat',bd=0,highlightthickness=0,cursor='hand2',padx=0,pady=1)
        self.more.pack(side='left')
        self.quick_market=tk.Button(actions,text='Market Check',command=self.market_button.invoke,
            bg=BG,fg=BLUE,font=(FONT,10,'underline'),activebackground=BG,activeforeground=MINT,
            relief='flat',bd=0,highlightthickness=0,cursor='hand2',padx=0,pady=1)
        self.summary=[]
        inner.bind('<Configure>',lambda e:self.brief.configure(wraplength=max(280,e.width-10)))
        self.status=tk.Label(root,bg='#33464a',fg=FG,font=(FONT,10),padx=14,pady=8,wraplength=440)
        self.toast_id=None
        self.status.bind('<Destroy>', lambda _: self.toast_id and self.root.after_cancel(self.toast_id))
        for label_widget in (self.title,self.brief):
            label_widget.configure(cursor='hand2')
            label_widget.bind('<Button-1>',lambda e:self.copy('Verdict'))
        self.tools=tk.Frame(box,bg=BG)
        self.planbar=tk.Frame(self.tools,bg=BG)
        self.query=tk.StringVar()
        self.query.trace_add('write',lambda *_:self.populate() if self.tab=='Crafting library' else None)
        self.entry=tk.Entry(self.tools,textvariable=self.query,bg=PANEL,fg=FG,insertbackground=FG,
                            relief='flat',font=(FONT,11),width=18)
        self.category=tk.StringVar(value='All families')
        self.family=ttk.Combobox(self.tools,textvariable=self.category,state='readonly',
                                values=['All families',*sorted({c for c,d in LIB.values()})])
        self.family.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.library_sort=ttk.Combobox(self.tools,state='readonly',values=rollguide.SORTS)
        self.rates_sort=ttk.Combobox(self.tools,state='readonly',values=rollguide.SORTS)
        for picker in (self.library_sort,self.rates_sort):
            picker.current(0)
            picker.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.find=tk.Label(self.tools,text='Search',fg=DIM,bg=BG)
        self.roll_class=tk.StringVar(value='All types')
        self.ascendancy=tk.StringVar(value=equipped.ALL)
        self.asc_pick=ttk.Combobox(self.tools,textvariable=self.ascendancy,state='readonly',width=17,height=15,
                                   values=[equipped.ALL,*equipped.DB['classes']])
        self.asc_pick.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.roll_query=tk.StringVar()
        self.roll_query.trace_add('write',lambda *_: self.populate() if self.tab=='Roll guide' else None)
        self.roll_entry=tk.Entry(self.tools,textvariable=self.roll_query,bg=PANEL,fg=FG,insertbackground=FG,relief='flat',font=(FONT,11),width=16)
        self.roll_pick=ttk.Combobox(self.tools,textvariable=self.roll_class,state='readonly',width=19,height=14,values=['Current item','All types',*standouts.TYPES])
        self.roll_pick.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.buy_category=tk.StringVar(value=buying.CATEGORIES[0])
        self.buy_picker=ttk.Combobox(self.tools,textvariable=self.buy_category,state='readonly',values=buying.CATEGORIES)
        self.buy_type=tk.StringVar(value='All types')
        self.type_picker=ttk.Combobox(self.tools,textvariable=self.buy_type,state='readonly',height=12)
        self.type_picker.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.buy_picker.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.roll_clear=tk.Button(self.tools,text='All types',command=self.clear_rolls,bg='#263336',fg=FG,bd=0,padx=10,pady=4)
        self.refresh=tk.Button(self.tools,text='Refresh rates',command=self.update,bg=GOLD,fg=BG,relief='flat',padx=12,pady=5)
        self.feedback=tk.Label(self.tools,text='',bg=BG,fg=DIM,wraplength=420,justify='left')
        style=ttk.Style(root)
        style.theme_use('clam')
        rollguide.style_pickers(style,self.roll_pick,self.asc_pick,self.family,self.library_sort,self.rates_sort,self.buy_picker,self.type_picker)
        self.roll_clear.config(text='Reset',cursor='hand2')
        self.roll_search=tk.Label(self.tools,text='Search',fg=DIM,bg=BG)
        style.configure('Slate.Vertical.TScrollbar',background='#62563f',troughcolor=BG,bordercolor=BG,
                        lightcolor=BG,darkcolor=BG,arrowcolor=BLUE,width=9,arrowsize=8)
        style.map('Slate.Vertical.TScrollbar',background=[('active','#697f97'),('pressed',GOLD)])
        scroll=ttk.Scrollbar(area,style='Slate.Vertical.TScrollbar')
        self.scroll=scroll
        self.sheet=Card(area,self.icons)
        self.sheet.configure(yscrollcommand=self.equipment_scroll)
        scroll.pack(side='right',fill='y')
        self.text=tk.Text(area,bg=PANEL,fg=FG,wrap='word',font=(FONT,10),padx=20,pady=15,
                          relief='flat',spacing3=4,height=4,width=20,yscrollcommand=scroll.set)
        self.text.pack(fill='both',expand=True)
        self.text.bind('<Control-a>',lambda e:(self.text.tag_add('sel','1.0','end-1c'),'break')[1])
        scroll.config(command=self.text.yview)
        for tag,color in [('heading',GOLD),('sub',DIM),('value',BLUE)]:
            self.text.tag_config(tag,foreground=color,font=(FONT,10,'bold' if tag=='heading' else 'normal'))
        self.text.tag_config('route',foreground=MINT,font=(FONT,13,'bold'),spacing1=9,spacing3=8)
        self.text.tag_config('stop',foreground=RED,font=(FONT,10,'bold'),spacing3=10)
        for tag,color,size,bold,top,bottom in [('rghead',GOLD,10,'bold',9,2),('rgstat',FG,11,'normal',1,5),('rgpolicy',DIM,9,'normal',0,7),('rgmatch',MINT,10,'bold',9,2)]:
            self.text.tag_config(tag,foreground=color,font=(FONT,size,bold),spacing1=top,spacing3=bottom,lmargin1=12,lmargin2=12,rmargin=12)
        self.text.tag_config('route',font=(FONT,15,'bold'),foreground=GOLD)
        self.plans=PlanView(self,LIB)
        rollguide.setup(self)
        root.bind('<Control-v>',lambda e:self.paste() if e.widget not in (self.entry,self.roll_entry) and e.widget.winfo_toplevel()==root else None)
        self.select('Equipment')
        if '--smoke' not in sys.argv:
            self.update()
            self.poll()

    def toast(self,message):
        if self.toast_id:
            self.root.after_cancel(self.toast_id)
        self.status.configure(text=message)
        self.status.place(relx=.5,rely=.96,anchor='s')
        self.status.lift()
        self.toast_id=self.root.after(3400,self.status.place_forget)

    def toggle_pin(self):
        self.pin=not self.pin
        self.root.attributes('-topmost',self.pin)
        self.pinbtn.config(text='Pinned' if self.pin else 'Pin',fg=MINT if self.pin else FG,bg='#18332f' if self.pin else TOOL)

    def toggle(self):
        self.watch=not self.watch
        self.seq=ctypes.windll.user32.GetClipboardSequenceNumber()
        self.watchbtn.config(text='Watching' if self.watch else 'Watch clipboard',fg=MINT if self.watch else FG,bg='#18332f' if self.watch else TOOL)


    def paste(self,automatic=False):
        try:
            raw=self.root.clipboard_get()
        except (tk.TclError,UnicodeError):
            if not automatic:
                self.toast('No readable text in clipboard.')
            return False
        if len(raw)<50000 and raw.lstrip('\ufeff \r\n\t').startswith('Item Class:'):
            self.show(raw)
        elif not automatic:
            self.toast('Copy one English item beginning with Item Class.')
        return True

    def poll(self):
        if self.watch:
            seq=ctypes.windll.user32.GetClipboardSequenceNumber()
            if seq!=self.seq:
                if not ctypes.windll.user32.IsClipboardFormatAvailable(13) or self.paste(True):
                    self.seq=seq
        if not self.mail.empty():
            result=self.mail.get()
            self.busy=False
            if isinstance(result,dict):
                self.snapshot=result
                self.notice='Latest completed hour loaded.'
            else:
                self.notice='Update failed. Kept cached rates. '+result
            self.refresh.config(state='normal')
            self.feed.config(text=market(self.snapshot)+('   •   Offline' if not isinstance(result,dict) else ''))
            self.feedback.config(text=self.notice)
            self.final_badge()
            if self.tab=='Craft plans':
                self.plans.refresh()
            elif self.tab=='Crafting library':
                self.plans.refresh()
            elif self.tab=='Rates':
                self.populate()
        if '--smoke' not in sys.argv and time.time()-self.last>=3600:
            self.update()
        self.root.after(350,self.poll)

    def update(self):
        if self.busy:
            return
        if time.time()-self.last<60:
            self.feedback.config(text='Already checked this minute. GGG publishes hourly.')
            return
        self.last=time.time()
        self.busy=True
        self.refresh.config(state='disabled')
        self.feedback.config(text='Checking the last completed hour…')
        def worker():
            try:
                self.mail.put(prices.refresh())
            except Exception as exc:
                self.mail.put(str(exc)[:65])
        threading.Thread(target=worker,daemon=True).start()

    def output(self,kind):
        if kind=='Item':
            return self.raw
        if kind=='Verdict':
            return '\n'.join(filter(None,[self.title.cget('text'),*self.summary,self.roll_text(self.item) if self.item else '']))
        if self.tab=='Equipment' and not self.item:
            return self.instructions+'\n\n'+'\n\n'.join(raw for _,raw in self.examples)
        if self.tab=='Equipment' and self.item:
            return self.output('Verdict')+'\n\n'+self.raw
        return self.text.get('1.0','end-1c')

    def copy(self,kind,data=None):
        if data is None:data=self.output(kind)
        if not data:
            self.toast('No item to copy yet.')
            return
        self.root.clipboard_clear()
        self.root.clipboard_append(data)
        self.seq=ctypes.windll.user32.GetClipboardSequenceNumber()
        self.toast('Copied '+kind.lower())

    def explain(self):
        r=self.item
        w=tk.Toplevel(self.root,bg=BG)
        w.transient(self.root)
        w.title('Touchstone   /   Decision details')
        w.geometry(f"640x{min(720,self.root.winfo_screenheight()-100)}")
        w.minsize(470,360)
        bar=tk.Frame(w,bg=BG)
        bar.pack(side='bottom',fill='x',padx=16,pady=10)
        button(bar,'Copy verdict',lambda:self.copy('Verdict'),True)
        def go(tab):
            w.destroy()
            self.select(tab)
        button(bar,'Roll guide',lambda:go('Roll guide'))
        if self.session or routes(r) or eligible(r):
            button(bar,'Craft plans',lambda:go('Craft plans'))
        t=tk.Text(w,bg=BG,fg=FG,width=78,height=30,wrap='word',font=(FONT,10),padx=18,pady=14,relief='flat',spacing3=6)
        scroll=ttk.Scrollbar(w,style='Slate.Vertical.TScrollbar',command=t.yview)
        scroll.pack(side='right',fill='y')
        t.configure(yscrollcommand=scroll.set)
        t.pack(fill='both',expand=True)
        from touchstone.ui import reading
        reading.details(self,t)
        return fleeting(w,t)

    def selectable(self):
        w=tk.Toplevel(self.root,bg=BG)
        w.title('Touchstone   /   Select text and press Ctrl+C')
        w.transient(self.root)
        t=tk.Text(w,bg=PANEL,fg=FG,wrap='word',font=(FONT,11),width=68,height=25,padx=16,pady=14,
                  selectbackground='#476483',selectforeground=FG)
        t.pack(fill='both',expand=True)
        t.insert('end',self.output('View'))
        t.config(state='disabled')
        t.focus_set()
        w.bind('<Escape>',lambda e:w.destroy())

    def pin_route(self,route):
        if route=='Advanced' and eligible(self.item):
            self.session=Advanced(self.item,self.raw)
            self.session.limit=self.plans.limit
            self.session_view()
            return
        if not self.item or route not in routes(self.item):
            return
        self.plans.open.clear()
        from touchstone.crafting.checkpoint import selected_goal
        choices=dict(self.plans.choices)
        goal=selected_goal(self.item,self.plans.reference)
        if goal:
            choices['goal']=goal
            if self.item.rarity in ('Magic','Rare'):choices['opening_goal']=goal
        if route not in routes(self.item,choices.get('opening_goal')):
            return
        self.session=Session(self.item,self.raw,route,choices)
        self.session_view()

    def save_route(self):
        path=filedialog.asksaveasfilename(parent=self.root,title='Save local crafting checkpoints',
            defaultextension='.json',initialfile='Touchstone craft.json',filetypes=[('Craft checkpoints','*.json')])
        if path:
            try:
                self.session.save(path)
                self.toast('Saved item text and checkpoints locally. Save again after further changes.')
            except OSError as exc:
                self.toast('Could not save • '+str(exc))

    def load_route(self):
        path=filedialog.askopenfilename(parent=self.root,title='Resume a saved craft',filetypes=[('Craft checkpoints','*.json')])
        if path:
            try:
                self.session=Session.load(path)
                self.plans.reset()
                self.session_view()
            except (OSError,ValueError,TypeError,KeyError,AttributeError,IndexError):
                self.toast('Cannot verify this saved plan. Load a matching Touchstone checkpoint file.')

    def session_view(self):
        self.plans.open.clear()
        self.plans.reference=0
        s=self.session
        self.item,self.raw,index,change,note=s.history[-1]
        self.sync_roll_guide()
        self.title.config(text='Craft   /   '+s.route,fg=MINT)
        self.badge.pack(side='right',padx=6)
        self.badge.config(text=f'{index} TRACKED' if isinstance(s,Advanced) else f'{index} OF {len(s.blocks)}',fg=MINT)
        self.stripe.config(bg=MINT)
        self.summary=[s.origin.base+f'    /    iLvl {s.origin.level}    /    Pinned until ended or closed',
                      s.headline(),'Check the item before continuing.' if s.alert else note]
        if self.item.equipped and self.item.equipped.high and not s.alert:
            self.badge.config(text='HIGH VALUE  ·  '+self.badge.cget('text'),fg=GOLD)
        self.brief.config(text=s.headline(),fg=RED if s.alert else FG)
        self.final_badge()
        self.select('Craft plans')

    def final_badge(self):
        r=self.item
        s=self.session
        if not r or (s and (not isinstance(s,Session) or not s.last_try or s.alert)):
            return
        if r.recipe==pivots.LAST:
            ok,reason=pivots.budget(self.snapshot,self.plans.limit,time.time())
            label,color=('Last try',GOLD) if ok else ('Hold',RED)
        elif r.recipe in (pivots.STOP,pivots.CHECK):
            label,color=r.action,RED if r.recipe==pivots.STOP else BLUE
            reason=r.reasons[0]
        else:
            return
        self.title.configure(text=label,fg=color)
        if label=='Price-check':self.quick_market.pack(side='left',padx=18)
        else:self.quick_market.pack_forget()
        self.stripe.configure(bg=color)
        self.badge.configure(fg=color)
        self.brief.configure(text=reason,fg=FG)
        if r.recipe==pivots.LAST:
            self.summary=[self.summary[0],r.reasons[0],reason]

    def session_action(self,action):
        s=self.session
        if action=='End':
            self.session=None
            self.show(self.raw)
            return
        if action=='Undo':
            s.undo()
        elif action=='Switch':
            s.switch()
        self.session_view()

    def plan_tools(self):
        for w in self.planbar.winfo_children():
            w.destroy()
        self.planbar.pack(fill='x')
        if self.session:
            button(self.planbar,'Save…',self.save_route)
            if not isinstance(self.session,Advanced) or not (self.session.pending or self.session.alert):
                button(self.planbar,'Undo update',lambda:self.session_action('Undo'))
            if not isinstance(self.session,Advanced) and not self.session.last_try:
                button(self.planbar,'Switch route',lambda:self.session_action('Switch'))
            button(self.planbar,'End plan',lambda:self.session_action('End'),True)
        else:
            button(self.planbar,'Resume saved plan…',self.load_route,True)
            if routes(self.item) or eligible(self.item):
                self.budgetbtn=button(self.planbar,self.plans.cap_label(),self.plans.ceiling)

    def show(self,raw,demo=False):
        r=appraise(raw)
        if not r:
            return
        if self.session:
            if demo:
                self.toast('End the pinned route before loading another example.')
                return
            self.session.accept(r,raw)
            self.session_view()
            return
        self.plans.reset()
        self.item,self.raw=r,raw
        self.sync_roll_guide()
        color={'Keep — Chance base':MINT,'Craft':MINT,'Vendor':RED,'Price-check':BLUE}.get(r.action,GOLD)
        self.stripe.config(bg=color)
        self.title.config(text=r.action,fg=color)
        if r.action=='Price-check':self.quick_market.pack(side='left',padx=18)
        self.badge.pack_forget()
        reason=r.reasons[0] if r.recipe in (pivots.STOP,pivots.CHECK,pivots.LAST) else evidence.headline(r)
        self.summary=[r.base+f'    /    iLvl {r.level or "?"}    /    '+r.recipe+'    /    '+r.confidence+' confidence',reason,*r.reasons[1:]]
        sig=r.equipped
        if sig and sig.high:
            badge='HIGH VALUE' if r.rarity=='Rare' else 'HIGH VALUE BASE'
            self.badge.config(text=badge,fg=GOLD)
            self.badge.pack(side='right',padx=6)
        self.brief.config(text=reason,fg=FG)
        self.final_badge()
        self.select('Equipment')

    def roll_text(self,r):
        if r.action=='Keep — Chance base':
            return ''
        rule=standouts.label(r,r.rarity=='Rare' and r.profile in standouts.DATA['priorities'] and premium_combination(r))
        if not r.equipped:return rule
        return '\n'.join(filter(None,[r.equipped.details(r),rule if 'No exceptional' not in rule else '']))
    def sync_roll_guide(self):
        self.quick_market.pack_forget()
        self.more.configure(state='normal')
        self.coe_button.configure(state='normal' if self.item.parsed and self.item.rarity in ('Magic','Normal','Rare') else 'disabled')
        self.market_button.configure(state='normal' if self.item.base and self.item.rarity in ('Magic','Normal','Rare') else 'disabled')
        self.roll_class.set('Current item' if standouts.canonical(self.item.cls) in standouts.GUIDE else 'All types')
        self.roll_query.set('')
    def open_rolls(self):
        self.roll_class.set('Current item')
        self.roll_query.set('')
        self.select('Roll guide')
    def clear_rolls(self):
        self.ascendancy.set(equipped.ALL)
        self.roll_class.set('All types')
        self.roll_query.set('')
    def select(self,tab):
        self.plans.hide()
        self.copy_menu.entryconfigure('Copy both',state='disabled')
        self.status.place_forget()
        self.tab=tab
        self.section.configure(text=tab)
        for k,b in self.tabs.items():
            b.configure(text=('◆  ' if k==tab else '    ')+k,bg='#343127' if k==tab else '#151d22',fg=GOLD if k==tab else DIM)
        self.pastebtn.configure(text='Paste result' if self.session else 'Paste item')
        self.card.pack_forget()
        self.empty.pack_forget()
        self.header.place_forget()
        self.sheet.place_forget()
        self.scroll.place_forget()
        self.scroll.pack_forget()
        self.feed.pack_forget()
        if tab=='Rates':
            self.feed.pack(fill='x',before=self.area)
        self.tools.pack_forget()
        for w in self.tools.winfo_children():
            w.pack_forget()
        if tab in ('Rates','Crafting library','Craft plans','Roll guide','Base Buying'):
            self.tools.pack(fill='x',before=self.area,pady=5)
            if tab=='Craft plans':
                self.plan_tools()
            elif tab=='Roll guide':
                self.roll_pick.pack(side='left',padx=4)
                self.roll_clear.pack(side='right',padx=4)
                self.asc_pick.pack(side='left',padx=3)
                self.roll_search.pack(side='left',padx=(8,2))
                self.roll_entry.pack(side='left',fill='x',expand=True,ipady=6,padx=4)
            elif tab=='Base Buying':
                self.buy_picker.pack(side='left',padx=4)
                self.type_picker.pack(side='left',padx=4)
            elif tab=='Rates':
                self.rates_sort.pack(side='left',padx=4)
                self.refresh.pack(side='right')
                self.feedback.pack(side='left',padx=6,fill='x',expand=True)
            else:
                self.find.pack(side='left',padx=6)
                self.family.pack(side='right',padx=4)
                self.entry.pack(side='left',fill='x',expand=True,ipady=6,padx=6)
                self.entry.focus_set()
        if tab=='Equipment':
            self.text.pack_forget()
            self.icons.clear()
            self.header.place(x=0,y=0,relwidth=1,relheight=1/3)
            (self.card if self.item else self.empty).pack(fill='x',pady=(10 if self.item else 16,0))
            self.sheet.place(x=0,rely=1/3,relheight=2/3,relwidth=1,width=-10)
            self.scroll.configure(command=self.sheet.yview)
            if self.item:
                self.sheet.show(self.item)
            else:
                self.sheet.gallery(self.examples,lambda raw:self.show(raw,True))
            return
        # Repacking only the scrollbar leaves it below an already packed Text.
        self.text.pack_forget()
        self.scroll.pack(side='right',fill='y')
        self.text.pack(fill='both',expand=True)
        self.scroll.configure(command=self.text.yview)
        self.populate()

    def equipment_scroll(self,first,last):
        if self.tab!='Equipment':
            return
        if float(first)<=0 and float(last)>=1:
            if self.scroll.winfo_manager():self.scroll.place_forget()
        else:
            if not self.scroll.winfo_manager():
                self.scroll.place(relx=1,rely=1/3,anchor='ne',relheight=2/3)
            self.scroll.set(first,last)

    def populate(self):
        if self.tab=='Equipment':
            return
        tab=self.tab
        self.icons.clear()
        t=self.text
        t.config(state='normal')
        self.plans.clear()
        self.combined=''
        self.copy_menu.entryconfigure('Copy both',state='disabled')
        self.links={}
        t.config(cursor='xterm')
        t.delete('1.0','end')
        def line(s,tag=''):
            t.insert('end',s+'\n',tag)
        r=self.item
        rates=self.snapshot.get('rates',{})
        stale=time.time()-self.snapshot.get('hour',0)>10800
        if tab=='Craft plans' and not self.session and r and r.parsed:
            rollguide.overview(self.plans,r)
        if tab=='Craft plans' and not self.session and r and (routes(r) or eligible(r)):
            line('Possible Crafting Paths','section')
        if stale and tab in ('Rates','Craft plans'):
            line('Old or unavailable rates. Verify prices before spending.','stop')
        if tab=='Rates':
            rollguide.exchange(self,line,prices.NAMES[1:],rates)
        elif tab=='Base Buying':
            buying.render(self,line)
        elif tab=='Roll guide':
            rollguide.render(self,line)
        elif tab=='Crafting library':
            expanded=bool(self.query.get().strip() or self.category.get()!='All families')
            if expanded and not self.library_sort.winfo_manager():
                self.library_sort.pack(side='right',before=self.family,padx=4)
            elif not expanded:
                self.library_sort.pack_forget()
            if stale and expanded:
                line('Cached prices may be outdated.','stop')
            rollguide.library(self,line,LIB,rates)
        elif tab=='Craft plans':
            self.plans.render()
        t.config(state='disabled')
        t.yview_moveto(0)

def create_root():
    if sys.platform=='win32':
        # Set the process identity before Tk creates any native windows.
        from touchstone.ui import taskbar
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(taskbar.APP_ID)
    root=tk.Tk()
    if sys.platform=='win32':
        icon=PROJECT/'assets'/'touchstone.ico'
        if icon.is_file():
            root.iconbitmap(default=str(icon))
            root.iconbitmap(str(icon))
        taskbar.attach(root)
    return root

def main():
    root=create_root()
    if '--smoke' in sys.argv:
        root.withdraw()
    app=App(root)
    if '--smoke' in sys.argv:
        for sample in EXAMPLES:
            app.show(sample,True)
            for tab in app.tabs:
                app.select(tab)
                root.update_idletasks()
        app.select('Crafting library')
        app.query.set('sinistral exaltation')
        assert 'Omen of Sinistral Exaltation' in app.text.get('1.0','end')
        print('Rendered',len(EXAMPLES),'items, all tabs and library search')
        root.destroy()
    else:
        root.mainloop()
