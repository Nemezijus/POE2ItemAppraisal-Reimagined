from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
from touchstone.ui.app import App
from tests.items import RARES

class Reading(TestCase):
    def setUp(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        root.geometry('746x640')
        with patch('sys.argv',['app.py','--smoke']):
            self.a=App(root)

    def test_defence(self):
        a=self.a
        a.show("""Item Class: Helmets
Rarity: Magic
Freebooter Cap of Flexure
--------
Evasion Rating: 234
--------
Item Level: 80
--------
{ Suffix Modifier "of Flexure" (Tier: 1) }
Gain Deflection Rating equal to 22(21-23)% of Evasion Rating""")
        a.open_rolls()
        guide=a.output('View')
        self.assertIn('Deflection',guide)
        self.assertNotIn('energy shield',guide.lower())
        self.assertNotIn('Most frequent first skill',guide)
        self.assertIn('Wearers\tBoth T1–2',guide)

    def test_read_more(self):
        a=self.a
        a.show(RARES[0])
        w=a.explain()
        t=next(c for c in w.winfo_children() if isinstance(c,tk.Text))
        w.update()
        for heading in ['Reasoning','Rolls on this item','Why these rolls matter']:
            self.assertIn(heading,t.get('1.0','end'))
        for check in [True,False]:
            t.see('disclose.first')
            w.update()
            x,y,width,height=t.bbox('disclose.first')
            for event in ('<Motion>','<ButtonPress-1>','<ButtonRelease-1>'):
                t.event_generate(event,x=x+1,y=y+1)
            w.update()
            self.assertEqual('Hide roll notes' in t.get('1.0','end'),check)
        w.destroy()

