"""Dismiss an inspection when focus leaves its entire window."""
import tkinter as tk

def fleeting(win,first):
    owner=win.master.winfo_toplevel()
    old=getattr(owner,'inspection',None)
    if old and old.winfo_exists() and old!=win:
        old.destroy()
    owner.inspection=win
    def check():
        try:
            focus=win.focus_displayof()
            if not focus or focus.winfo_toplevel()!=win:
                win.destroy()
        except (tk.TclError,KeyError):
            pass
    def leaving(event):
        if win.winfo_exists():
            win.after_idle(check)
    win.bind('<FocusOut>',leaving,add='+')
    win.bind('<Escape>',lambda e:win.destroy())
    first.focus_set()
    return win

