"""Use private fonts for this process only. No font installation or network."""
import ctypes
import sys
from tkinter import font

from touchstone.paths import FONT_DIR


def _load_family():
    if sys.platform != "win32":
        return "Segoe UI"
    register = ctypes.windll.gdi32.AddFontMemResourceEx
    register.argtypes = (ctypes.c_void_p, ctypes.c_ulong, ctypes.c_void_p,
                         ctypes.POINTER(ctypes.c_ulong))
    register.restype = ctypes.c_void_p
    # Windows copies the bytes and releases these private resources at process exit.
    for filename in ("Jost-400-Book.ttf", "Jost-700-Bold.ttf"):
        try:
            data = (FONT_DIR / filename).read_bytes()
        except OSError:
            return "Segoe UI"
        count = ctypes.c_ulong()
        if not register(data, len(data), None, ctypes.byref(count)):
            return "Segoe UI"
    return "Jost*"  # Family name embedded in the upstream desktop fonts.


FONT = _load_family()


def configure_fonts(root):
    for name in font.names(root):
        if name.startswith("Tk") and name != "TkFixedFont":
            font.nametofont(name, root=root).configure(family=FONT)

