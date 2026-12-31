"""Lazy icons. Network and resizing stay off Tk's event thread."""
from collections import OrderedDict
import math
import os
import queue
import sys
import threading
import time
import tkinter as tk
from urllib.error import HTTPError

from touchstone.services import icons


class Icons:
    def __init__(self, root):
        self.root = root
        self.enabled = '--smoke' not in sys.argv
        self.online = os.getenv('TOUCHSTONE_OFFLINE_ICONS') != '1'
        self.slots = {}
        self.photos = OrderedDict()
        self.failures = {}
        self.paused = 0
        self.pending = False
        self.results = queue.Queue()
        self.timer = None
        root.bind('<Destroy>', self.close, add='+')

    def close(self, event):
        if event.widget == self.root and self.timer:
            self.root.after_cancel(self.timer)
            self.timer = None

    def clear(self):
        self.slots.clear()

    def photo(self, name, size, visible):
        url = icons.lookup(name)
        if not url or not self.enabled:
            return None
        key = (url,size)
        if key in self.photos:
            self.photos.move_to_end(key)
            return self.photos[key]
        if key in self.slots:
            photo, checks = self.slots[key]
            checks.append(visible)
            return photo
        photo = tk.PhotoImage(master=self.root,width=size,height=size)
        self.slots[key] = (photo,[visible])
        self.schedule(40)
        return photo

    def inline(self, text, name, size, tag):
        start = text.index('end-1c')
        def visible():
            return text.winfo_ismapped() and text.bbox(start) is not None
        photo = self.photo(name,size,visible)
        if photo:
            text.image_create('end',image=photo,padx=5,align='center')
            text.tag_add(tag,start,'end-1c')

    def schedule(self, ms):
        if self.timer is None:
            self.timer = self.root.after(ms,self.tick)

    def fetch(self, key):
        url,size = key
        try:
            data = icons.load(url,fetch=icons.download if self.online else None)
            self.results.put((key,icons.resize(data,size) if data else None,0))
        except HTTPError as exc:
            pause = 0
            if exc.code in (429,503):
                delay = (exc.headers or {}).get('Retry-After','')
                pause = max(60,int(delay)) if delay.isdecimal() else 300
            self.results.put((key,None,pause))
        except Exception:
            self.results.put((key,None,0))

    def tick(self):
        self.timer = None
        now = time.monotonic()
        if self.pending:
            if self.results.empty():
                self.schedule(50)
                return
            key,data,pause = self.results.get_nowait()
            self.pending = False
            self.paused = now + pause
            if not data:
                self.failures[key[0]] = now+300
            elif key in self.slots:
                photo,_ = self.slots.pop(key)
                try:
                    src = tk.PhotoImage(master=self.root,data=data,format='png')
                    size = key[1]
                    factor = max(1,math.ceil(max(src.width(),src.height())/size))
                    if factor>1:
                        src = src.subsample(factor)
                    photo.tk.call(str(photo),'copy',str(src),'-to',
                                  (size-src.width())//2,(size-src.height())//2)
                    self.photos[key] = photo
                    if len(self.photos)>200:
                        # Keep a reference while a widget still displays this image.
                        for old in list(self.photos):
                            if not self.root.tk.call('image','inuse',str(self.photos[old])):
                                del self.photos[old]
                                if len(self.photos)<=200:break
                except tk.TclError:
                    self.failures[key[0]] = now+300
            self.schedule(120)
            return
        for key,(_,checks) in self.slots.items():
            if now < self.failures.get(key[0],0) or not any(check() for check in checks):
                continue
            if now < self.paused and not any(p.exists() for p in icons.cached_paths(key[0])):
                continue
            self.pending = True
            threading.Thread(target=self.fetch,args=(key,),daemon=True).start()
            self.schedule(50)
            return
        if self.slots:
            self.schedule(350)

