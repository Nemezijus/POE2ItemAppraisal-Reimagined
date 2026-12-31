from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import tkinter as tk
from touchstone.ui.app import App, appraise
from tests.items import REGRESSION_ITEMS
from touchstone.appraisal import evidence

class Equipment(TestCase):
    def test_examples(self):
        def roles(i):
            return [x for x,_ in evidence.roles(appraise(REGRESSION_ITEMS[i]))]
        self.assertEqual(roles(5),['Mismatch','Strong'])
        self.assertEqual(roles(18)[:3],['Low tier','Low tier','Off target'])
        self.assertEqual(roles(19),['Exceptional'])
        self.assertEqual(roles(4).count('Combo'),5)
        self.assertEqual(roles(9),['Low tier']*4)
        self.assertEqual(roles(3)[2],'Combo')
        self.assertIn('chaos resistance',evidence.headline(appraise(REGRESSION_ITEMS[11])))

    @patch('sys.argv',['app.py','--smoke'])
    def test_equipment(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        a=App(root)
        root.geometry('600x620')
        for raw in REGRESSION_ITEMS:
            a.show(raw,True)
            root.update()
            c=a.sheet
            if a.item.recipe=='Last prefix':
                self.assertIn(a.title['text'],('Last try','Hold'))
            else:
                self.assertEqual(a.title['text'],a.item.action)
            self.assertIn(a.brief['text'],a.output('Verdict'))
            self.assertTrue(a.brief['text'])
            dialog=a.explain()
            dialog.withdraw()
            dialog.destroy()
            if c.hitboxes and root.tk.call('tk','scaling')<1.5:
                self.assertLess(c.coords(c.hitboxes[0][0])[3],c.winfo_height())
            for box,(m,role,_) in c.details.items():
                x,y,x2,y2=c.coords(box)
                popup=c.inspect(SimpleNamespace(x=x+15-c.canvasx(0),y=y+15-c.canvasy(0)))
                popup.withdraw()
                self.assertIn(m.raw,popup.winfo_children()[0].get('1.0','end'))
                popup.destroy()
        a.pin_route('Budget')
        if a.session:
            a.select('Equipment')
            self.assertIn('Pinned',a.output('Verdict'))

