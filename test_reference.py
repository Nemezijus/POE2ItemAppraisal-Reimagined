from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
from app import App,EXAMPLES,LIB,MERCILESS
import rollguide,rolls

class Reference(TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.attributes('-alpha',0)
        with patch('sys.argv',['app.py','--smoke']):
            self.a=App(self.root)
        self.root.geometry('600x620')

    def test_reference(self):
        a=self.a
        a.show(MERCILESS)
        a.select('Roll guide')
        self.assertIn('% physical + flat physical',a.output('View'))
        self.assertIn('MATCH',a.output('View'))
        rollguide.activate(a,next(iter(a.links))+'.0')
        self.assertIn('hybrid physical',a.output('View'))
        for cls in rollguide.TYPES:
            a.roll_class.set(cls)
            a.populate()
            self.assertIn(cls,a.output('View'))
        a.select('Crafting library')
        self.assertEqual(len(a.links),2*len(set(v[0] for v in LIB.values())))
        rollguide.activate(a,next(iter(a.links))+'.0')
        self.assertIn('Orb of Transmutation',a.output('View'))
        rollguide.activate(a,next(iter(a.links))+'.0')
        a.query.set('sinistral exaltation')
        self.assertIn('Omen of Sinistral Exaltation',a.output('View'))

    def test_fixed_position(self):
        positions=set()
        for raw in EXAMPLES:
            self.a.show(raw)
            self.root.update()
            positions.add(self.a.sheet.winfo_rooty())
            self.assertFalse(self.a.status.winfo_manager())
        self.assertEqual(len(positions),1)

    def test_roll_popup(self):
        a=self.a
        a.show(MERCILESS)
        self.root.update()
        w=rolls.window(a.sheet,a.item,'Prefix')
        w.attributes('-alpha',0)
        self.root.update()
        text=next(x for x in w.winfo_children() if isinstance(x,tk.Text))
        self.assertIn('Exceptional',text.get('1.0','end'))
        text.focus_set()
        self.root.update()
        self.assertTrue(w.winfo_exists())
        self.root.focus_set()
        self.root.update()
        if w.winfo_exists() and not self.root.focus_displayof():
            text.event_generate("<FocusOut>")
            self.root.update()
        self.assertFalse(w.winfo_exists())

    def test_pool(self):
        a=self.a
        a.show(EXAMPLES[3])
        w=rolls.window(a.sheet,a.item,'Suffix')
        w.withdraw()
        text=next(x for x in w.winfo_children() if isinstance(x,tk.Text))
        def children(node):
            for x in node.winfo_children():
                yield x
                yield from children(x)
        next(x for x in children(w) if isinstance(x,tk.Button) and x['text'].startswith('Occupied')).invoke()
        self.assertIn('Occupied',text.get('1.0','end'))
        self.assertNotIn('Preferred',text.get('1.0','end'))
        next(x for x in children(w) if isinstance(x,tk.Checkbutton)).invoke()
        self.assertIn('Chaos Resistance',text.get('1.0','end'))
        w.destroy()

