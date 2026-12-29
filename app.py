import tkinter as tk
from tkinter import ttk, filedialog
import ctypes, threading, queue, time, sys, json
from engine import appraise, SAMPLES, RULES
from plans import routes,premium_combination
import standouts,rollguide,evidence
from popup import fleeting
from guide import Session
from advanced import Advanced,eligible
from planview import PlanView
import prices
from card import Card
LIB=json.loads((prices.ROOT/'library.json').read_text(encoding='utf8'))
DEMOS=SAMPLES+(prices.ROOT/'examples.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')

TOPAZ=(prices.ROOT/'topaz.txt').read_text(encoding='utf-8-sig')
WAND='''Item Class: Wands
Rarity: Magic
Withered Wand
--------
Item Level: 82
--------
{ Prefix Modifier (Tier: 1) }
+3 to Level of all Spell Skills
{ Suffix Modifier (Tier: 1) }
29% increased Cast Speed'''
SPECIAL=(prices.ROOT/'special.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
DROPS=(prices.ROOT/'drops.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
CRAFT=(prices.ROOT/"craft_examples.txt").read_text(encoding="utf-8-sig").strip().split("\n\n")
JEWELLERY=(prices.ROOT/'jewellery.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
RARES=(prices.ROOT/'advanced.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')
BOW=(prices.ROOT/'bowcase.txt').read_text(encoding='utf-8-sig').strip()
MERCILESS='''Item Class: Bows
Rarity: Magic
Merciless Warmonger Bow
--------
Item Level: 82
--------
{ Prefix Modifier "Merciless" (Tier: 1) — Damage, Physical, Attack }
177(170-179)% increased Physical Damage'''
SWORD=(prices.ROOT/'sword.txt').read_text(encoding='utf-8-sig').strip()
EXAMPLES=DEMOS[:3]+[SPECIAL[0],DEMOS[4],TOPAZ,WAND,SPECIAL[1],SPECIAL[2]]+DROPS+CRAFT+JEWELLERY+RARES+[BOW,MERCILESS,SWORD]
def market(data):
    h=data.get('hour')
    return 'GGG  /  '+RULES['league']+'  /  '+(stamp(h)+'–'+time.strftime('%H:%M',time.localtime(h+3600))+' local' if h else 'no snapshot')

BG='#0e1417'
PANEL='#192126'
GOLD='#e6c286'
FG='#f0eee7'
DIM='#a9b5b7'
MINT='#83d8bd'
RED='#ffa38b'
BLUE='#9dbfcf'
FONT='Segoe UI'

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
        self.root=root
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
        sigil.create_text(75,80,text='TOUCHSTONE',font=('Georgia',12,'bold'),fill=GOLD)
        self.tabs={}
        for key in ('Equipment','Craft plans','Roll guide','Crafting library','Rates'):
            b=tk.Button(rail,text=key,bg='#151d22',fg=FG,activebackground='#30363a',activeforeground=GOLD,
                        anchor='w',font=(FONT,10,'bold'),relief='flat',bd=0,padx=12,pady=10,cursor='hand2',
                        command=lambda k=key:self.select(k))
            b.pack(fill='x',pady=2)
            self.tabs[key]=b
        self.rate_label=self.tabs['Rates']
        tk.Frame(rail,bg='#443e33',height=1).pack(fill='x',pady=14)
        box=tk.Frame(root,bg=BG,padx=20,pady=14)
        box.pack(fill='both',expand=True)
        self.feed=tk.Label(box,text=market(self.snapshot),font=(FONT,9),fg=DIM,bg=BG,anchor='w')
        bar=row(box,pady=2)
        self.section=tk.Label(bar,text='Equipment',font=('Georgia',15),bg=BG,fg=GOLD)
        self.section.pack(side='left',padx=4)
        self.pinbtn=button(bar,'Pin',self.toggle_pin,True)
        self.pastebtn=button(bar,'Paste item',self.paste,True)
        self.pastebtn.configure(bg=GOLD,fg=BG)
        self.watchbtn=button(bar,'Watch clipboard',self.toggle,True)
        def utility(text,cmd):
            b=tk.Button(rail,text=text,bg='#151d22',fg=DIM,activebackground='#293638',activeforeground=GOLD,
                        anchor='w',font=(FONT,10),relief='flat',bd=0,padx=12,pady=8,command=cmd,cursor='hand2')
            b.pack(fill='x',pady=1)
            return b

        menu=tk.Menu(bar,tearoff=False,bg=PANEL,fg=FG)
        for i,k in enumerate(['Jacket','Plate','Tiara','Storm Locket • ilvl 81','Maelstrom Guardian • mock ilvl','Topaz Ring','Caster wand • demo','Fang Talisman','Minion amulet • demo','Blood Claw','Bramble Hand','Tempest Rosary','Flying Spear','Ancestral Tiara • ilvl 81','Attack ring • demo','Skill amulet • demo','Fractured gloves • repair','Rare ring • whittling','Golem Thirst • vendor','Merciless bow • exceptional','Molten Shortsword • adaptive']):
            menu.add_command(label=k,command=lambda n=i:self.show(EXAMPLES[n],True))
        demo=utility('Examples   ›',lambda:menu.tk_popup(demo.winfo_rootx()+demo.winfo_width(),demo.winfo_rooty()))
        copy_menu=tk.Menu(bar,tearoff=False,bg=PANEL,fg=FG)
        for k in ['View','Verdict','Item']:
            copy_menu.add_command(label='Copy '+k.lower(),command=lambda name=k:self.copy(name))
        copy_menu.add_command(label='Select text…',command=self.selectable)
        cb=utility('Copy   ›',lambda:copy_menu.tk_popup(cb.winfo_rootx()+cb.winfo_width(),cb.winfo_rooty()))
        self.card=row(box,PANEL,pady=6)
        self.stripe=tk.Frame(self.card,bg=GOLD,width=4)
        self.stripe.pack(side='left',fill='y')
        inner=row(self.card,PANEL,padx=15,pady=9)
        top=row(inner,PANEL)
        self.more=button(top,'Details',self.explain,True)
        self.more.configure(state='disabled')
        self.badge=tk.Label(top,text='OFFLINE READY',font=(FONT,9,'bold'),bg='#303a39',fg=BLUE,padx=10,pady=5)
        self.badge.pack(side='right',padx=6)
        self.title=label(top,'Ready to appraise',GOLD,17,True)
        self.title.configure(font=('Georgia',18,'bold'))
        self.brief=label(inner,'Copy an item in game, then paste here or enable Watch clipboard.',FG,10)
        self.brief.configure(height=2,anchor='nw')
        self.summary=[]
        inner.bind('<Configure>',lambda e:self.brief.configure(wraplength=max(280,e.width-10)))
        self.nav=tk.Frame(box,bg='#463e32',height=1)
        self.nav.pack(fill='x',pady=8)
        self.status=tk.Label(root,bg='#33464a',fg=FG,font=(FONT,10),padx=14,pady=8,wraplength=440)
        self.toast_id=None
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
        self.family=tk.OptionMenu(self.tools,self.category,'All families',*sorted({c for c,d in LIB.values()}),command=lambda *_:self.populate())
        self.family.config(bg='#263336',fg=FG,relief='flat',highlightthickness=0,activebackground=GOLD)
        self.family['menu'].config(bg=PANEL,fg=FG)
        self.find=tk.Label(self.tools,text='Search',fg=DIM,bg=BG)
        self.roll_class=tk.StringVar(value='All types')
        self.roll_query=tk.StringVar()
        self.roll_query.trace_add('write',lambda *_: self.populate() if self.tab=='Roll guide' else None)
        self.roll_entry=tk.Entry(self.tools,textvariable=self.roll_query,bg=PANEL,fg=FG,insertbackground=FG,relief='flat',font=(FONT,11),width=16)
        self.roll_pick=ttk.Combobox(self.tools,textvariable=self.roll_class,state='readonly',width=19,height=14,values=['Current item','All types',*standouts.TYPES])
        self.roll_pick.bind('<<ComboboxSelected>>',lambda _:self.populate())
        self.roll_clear=tk.Button(self.tools,text='All types',command=self.clear_rolls,bg='#263336',fg=FG,bd=0,padx=10,pady=4)
        self.refresh=tk.Button(self.tools,text='Refresh rates',command=self.update,bg=GOLD,fg=BG,relief='flat',padx=12,pady=5)
        self.feedback=tk.Label(self.tools,text='',bg=BG,fg=DIM,wraplength=420,justify='left')
        area=self.area=tk.Frame(box,bg=PANEL)
        area.pack(fill='both',expand=True,pady=4)
        style=ttk.Style(root)
        style.theme_use('clam')
        style.configure('Slate.Vertical.TScrollbar',background='#62563f',troughcolor=BG,bordercolor=BG,
                        lightcolor=BG,darkcolor=BG,arrowcolor=BLUE,width=9,arrowsize=8)
        style.map('Slate.Vertical.TScrollbar',background=[('active','#697f97'),('pressed',GOLD)])
        scroll=ttk.Scrollbar(area,style='Slate.Vertical.TScrollbar')
        self.scroll=scroll
        self.sheet=Card(area)
        self.sheet.configure(yscrollcommand=scroll.set)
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
        self.text.tag_config('route',font=('Georgia',15,'bold'),foreground=GOLD)
        self.plans=PlanView(self,LIB)
        rollguide.setup(self)
        self.text.tag_config('price',foreground=BLUE,font=('Consolas',10),spacing3=6)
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
        self.pinbtn.config(text='Unpin' if self.pin else 'Pin')

    def toggle(self):
        self.watch=not self.watch
        self.seq=ctypes.windll.user32.GetClipboardSequenceNumber()
        self.watchbtn.config(text='●  Watching' if self.watch else 'Watch clipboard',fg=MINT if self.watch else FG)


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
        if self.tab=='Equipment' and self.item:
            return self.output('Verdict')+'\n\n'+self.raw
        return self.text.get('1.0','end-1c')

    def copy(self,kind):
        data=self.output(kind)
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
        bar=row(w,padx=12,pady=10)
        button(bar,'Copy verdict',lambda:self.copy('Verdict'),True)
        def go(tab):
            w.destroy()
            self.select(tab)
        button(bar,'Roll guide',lambda:go('Roll guide'))
        if self.session or routes(r) or eligible(r):
            button(bar,'Craft plans',lambda:go('Craft plans'))
        t=tk.Text(w,bg=PANEL,fg=FG,width=58,height=22,wrap='word',font=(FONT,10),padx=18,pady=14,relief='flat',spacing3=6)
        scroll=ttk.Scrollbar(w,style='Slate.Vertical.TScrollbar',command=t.yview)
        scroll.pack(side='right',fill='y')
        t.configure(yscrollcommand=scroll.set)
        t.pack(fill='both',expand=True)
        t.tag_config('title',foreground=self.title['fg'],font=(FONT,16,'bold'))
        t.tag_config('muted',foreground=DIM)
        t.tag_config('guide',foreground=GOLD,spacing1=7)
        t.insert('end',self.title['text']+'\n','title')
        t.insert('end',r.cls+'    /    '+self.summary[0]+'\n','muted')
        for line in self.summary[1:]:
            t.insert('end',line+'\n')
        hint=self.roll_text(r)
        if hint:
            t.insert('end',hint+'\n','guide')
        if r.restricted:
            from rolls import restrictions
            for line in restrictions(r):
                t.insert('end',line+'\n','guide')
        for m,(role,reason) in zip(r.mods,evidence.roles(r)):
            t.tag_config(role,foreground=evidence.COLORS[role],font=(FONT,10,'bold'),spacing1=9)
            t.insert('end',role+'    /    T'+str(m.tier or '?')+'    '+evidence.value(m)+'\n',role)
            t.insert('end',reason+'\n','muted')
        t.config(state='disabled')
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
        self.session=Session(self.item,self.raw,route,self.plans.choices)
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
        s=self.session
        self.item,self.raw,index,change,note=s.history[-1]
        self.sync_roll_guide()
        self.title.config(text='Craft   /   '+s.route,fg=MINT)
        self.badge.config(text=f'{index} TRACKED' if isinstance(s,Advanced) else f'{index} OF {len(s.blocks)}',fg=MINT)
        self.stripe.config(bg=MINT)
        self.summary=[s.origin.base+f'    /    iLvl {s.origin.level}    /    Pinned until ended or closed',
                      s.headline(),'Check the item before continuing.' if s.alert else note]
        self.brief.config(text=s.headline(),fg=RED if s.alert else FG)
        self.select('Craft plans')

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
            if not isinstance(self.session,Advanced):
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
        color={'Craft':MINT,'Vendor':RED,'Price-check':BLUE}.get(r.action,GOLD)
        self.stripe.config(bg=color)
        self.title.config(text=r.action,fg=color)
        self.badge.config(text=('DEMO   ·   ' if demo else '')+'BASE  '+r.rank+('  /  ECONOMY' if r.economy else ''),fg=color)
        self.summary=[('EXAMPLE    /    ' if demo else '')+r.base+f'    /    iLvl {r.level or "?"}    /    '+r.recipe+'    /    '+r.confidence+' confidence',*r.reasons]
        self.brief.config(text=evidence.headline(r),fg=FG)
        self.select('Equipment')

    def roll_text(self,r):
        return standouts.label(r,r.rarity=='Rare' and r.profile in standouts.DATA['priorities'] and premium_combination(r))
    def sync_roll_guide(self):
        self.more.configure(state='normal')
        self.roll_class.set('Current item' if standouts.canonical(self.item.cls) in standouts.GUIDE else 'All types')
        self.roll_query.set('')
    def open_rolls(self):
        self.roll_class.set('Current item')
        self.roll_query.set('')
        self.select('Roll guide')
    def clear_rolls(self):
        self.roll_class.set('All types')
        self.roll_query.set('')
    def select(self,tab):
        self.plans.hide()
        self.status.place_forget()
        self.tab=tab
        self.section.configure(text=tab)
        for k,b in self.tabs.items():
            b.configure(text=('◆  ' if k==tab else '    ')+k,bg='#343127' if k==tab else '#151d22',fg=GOLD if k==tab else DIM)
        self.pastebtn.configure(text='Paste update' if self.session else 'Paste item')
        if tab!='Equipment' or not self.item:
            self.card.pack_forget()
        elif not self.card.winfo_manager():
            self.card.pack(fill='x',pady=(10,0),before=self.nav)
        self.feed.pack_forget()
        if tab=='Rates':
            self.feed.pack(fill='x',before=self.area)
        self.tools.pack_forget()
        for w in self.tools.winfo_children():
            w.pack_forget()
        if tab in ('Rates','Crafting library','Craft plans','Roll guide'):
            self.tools.pack(fill='x',before=self.area,pady=5)
            if tab=='Craft plans':
                self.plan_tools()
            elif tab=='Roll guide':
                self.roll_pick.pack(side='left',padx=4)
                self.roll_clear.pack(side='right',padx=4)
                self.find.pack(side='left',padx=6)
                self.roll_entry.pack(side='left',fill='x',expand=True,ipady=6,padx=4)
            elif tab=='Rates':
                self.refresh.pack(side='right')
                self.feedback.pack(side='left')
            else:
                self.find.pack(side='left',padx=6)
                self.family.pack(side='right',padx=4)
                self.entry.pack(side='left',fill='x',expand=True,ipady=6,padx=6)
                self.entry.focus_set()
        if tab=='Equipment' and self.item:
            self.text.pack_forget()
            self.sheet.pack(fill='both',expand=True)
            self.scroll.configure(command=self.sheet.yview)
            self.sheet.show(self.item)
            return
        self.sheet.pack_forget()
        self.text.pack(fill='both',expand=True)
        self.scroll.configure(command=self.text.yview)
        self.populate()

    def populate(self):
        tab=self.tab
        t=self.text
        t.config(state='normal')
        self.plans.clear()
        self.links={}
        t.config(cursor='xterm')
        t.delete('1.0','end')
        def line(s,tag=''):
            t.insert('end',s+'\n',tag)
        r=self.item
        rates=self.snapshot.get('rates',{})
        stale=time.time()-self.snapshot.get('hour',0)>10800
        if stale and tab in ('Rates','Craft plans'):
            line('Old or unavailable rates. Verify prices before spending.','stop')
        if tab=='Rates':
            line('Exchange   /   Exalted Orbs per unit','route')
            line('GGG completed trades • local time • refreshed at launch and hourly. The same hour uses cached data.','sub')
            line('Material                             Ex/unit      Units traded','price')
            for k in prices.NAMES[1:]:
                val=f'{rates[k]:.4g}' if k in rates else '—'
                vol=self.snapshot.get('volumes',{}).get(k)
                count=f'{vol:,}' if vol else '—'
                line(f'{k:<35} {val:>8}    {count:>12}','price')
        elif tab=='Roll guide':
            rollguide.render(self,line)
        elif tab=='Crafting library':
            if stale and (self.query.get().strip() or self.category.get()!='All families'):
                line('Cached prices may be outdated.','stop')
            rollguide.library(self,line,LIB,rates)
        elif tab=='Craft plans':
            self.plans.render()
        else:
            line('Appraise your first drop','refclass')
            line('Hover over an item in game and press Ctrl+C.','refpair')
            line('Paste it here with Ctrl+V or enable Watch clipboard.','refquiet')
            line('TRY A SAMPLE','refsection')
            for idx,desc in [(13,'Ancestral Tiara     /     Plan a craft'),(3,'Storm Locket     /     Inspect a skill combination'),(18,'Warmonger Bow     /     Spot a weak rare')]:
                rollguide.action(self,desc,lambda i=idx:self.show(EXAMPLES[i],True),'family')
                line(' ','refspace')
        t.config(state='disabled')
        t.yview_moveto(0)

if __name__=='__main__':
    root=tk.Tk()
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
