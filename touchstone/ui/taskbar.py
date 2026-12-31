"""Give the Windows taskbar its own relaunch command for this Python-hosted app."""
import ctypes as c
from contextlib import contextmanager
from pathlib import Path
import sys
from uuid import UUID

from touchstone.paths import PROJECT

APP_ID = 'Touchstone.Reimagined'
PKEY = UUID('9f4c2855-9f79-4b39-a8d0-e1d42de1d5f3').bytes_le
IID_STORE = UUID('886d8eeb-8cf2-4446-8d02-cdba1dbdcf99').bytes_le


class Variant(c.Structure):
    # PROPVARIANT with space for the largest union member on x86 and x64.
    _fields_ = [('vt', c.c_ushort), ('reserved', c.c_ushort*3),
                ('value', c.c_wchar_p), ('padding', c.c_void_p)]


@contextmanager
def window_store(hwnd):
    store = c.c_void_p()
    shell = c.OleDLL('shell32')
    shell.SHGetPropertyStoreForWindow(c.c_void_p(hwnd), IID_STORE, c.byref(store))
    table = c.cast(store, c.POINTER(c.POINTER(c.c_void_p))).contents
    try:
        yield store, table
    finally:
        c.WINFUNCTYPE(c.c_ulong,c.c_void_p)(table[2])(store)  # IUnknown.Release


def properties():
    pythonw = Path(sys.executable).with_name('pythonw.exe')
    host = pythonw if pythonw.is_file() else Path(sys.executable)
    # Set relaunch properties before PKEY_AppUserModel_ID.
    return {2: f'"{host}" "{PROJECT / "app.py"}"',
            3: str(PROJECT / 'assets' / 'touchstone.ico')+',0',
            4: 'Touchstone Reimagined', 5: APP_ID}


def configure(hwnd, clear=False):
    with window_store(hwnd) as (store,table):
        set_value = c.WINFUNCTYPE(c.HRESULT,c.c_void_p,c.c_void_p,c.POINTER(Variant))(table[6])
        for number,text in properties().items():
            key = PKEY + number.to_bytes(4,'little')
            value = Variant() if clear else Variant(vt=31,value=text)  # VT_EMPTY / VT_LPWSTR
            set_value(store,key,c.byref(value))


def attach(root):
    # Tk exposes a child HWND. The shell uses the enclosing top-level frame.
    def update(event):
        if event.widget is not root:
            return
        try:
            configure(int(root.wm_frame(),0),clear=event.type.name=='Destroy')
        except OSError:
            pass  # Shell integration is optional on restricted Windows desktops.
    root.bind('<Map>',update,add='+')
    root.bind('<Destroy>',update,add='+')
