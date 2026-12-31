import sys
import unittest


@unittest.skipUnless(sys.platform=='win32','Windows taskbar')
class TaskbarTests(unittest.TestCase):
    def test_pinned_window_properties(self):
        import ctypes as c
        from touchstone.ui import app,taskbar
        root=app.create_root()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        root.update()
        hwnd=int(root.wm_frame(),0)
        self.assertEqual(hwnd,c.windll.user32.GetAncestor(root.winfo_id(),2))
        with taskbar.window_store(hwnd) as (store,table):
            get=c.WINFUNCTYPE(c.HRESULT,c.c_void_p,c.c_void_p,c.POINTER(taskbar.Variant))(table[5])
            for number,expected in taskbar.properties().items():
                value=taskbar.Variant()
                get(store,taskbar.PKEY+number.to_bytes(4,'little'),c.byref(value))
                try:
                    self.assertEqual(value.value,expected)
                finally:
                    c.windll.ole32.PropVariantClear(c.byref(value))
