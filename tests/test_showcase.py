from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
from touchstone.ui.app import App, EXAMPLES, appraise
from tests.items import REGRESSION_ITEMS
from touchstone.crafting.advanced import eligible
from touchstone.ui.showcase import CASES

class Showcase(TestCase):
    def test_examples(self):
        self.assertEqual(len(CASES),10)
        self.assertFalse(set(EXAMPLES).intersection(REGRESSION_ITEMS))
        items=list(map(appraise,EXAMPLES))
        self.assertEqual([x.action for x in items],
                         ['Vendor','Craft','Keep — Chance base','Vendor','Craft','Craft','Craft','Vendor','Price-check','Price-check'])
        self.assertTrue(items[4].equipped.high)
        self.assertTrue(eligible(items[8]))
        self.assertTrue(eligible(items[9]))
        self.assertEqual(sum(m.strong for m in items[8].mods),5)

    @patch('sys.argv',['app.py','--smoke'])
    def test_vendor_reason(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        a=App(root)
        a.show(EXAMPLES[3].replace('19.6','18.3'))
        self.assertEqual(a.title['text'],'Vendor')
        self.assertIn('regeneration suffix',a.brief['text'])
        self.assertNotIn('T3 allies',a.output('Verdict'))
        w=a.explain()
        text=next(c for c in w.winfo_children() if isinstance(c,tk.Text)).get('1.0','end')
        self.assertIn(a.brief['text'],text)
        self.assertNotIn('KEEP',text)
        self.assertNotIn('T3 allies',text)
        w.destroy()
        a.select('Craft plans')
        self.assertIn(a.brief['text'],a.output('View'))

