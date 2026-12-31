from unittest import TestCase
from types import SimpleNamespace
import tkinter as tk
from tests.items import DROPS, SPECIAL, REGRESSION_ITEMS
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes, restrictions
from touchstone.ui.rolls import POOLS, key_for, lookup
from touchstone.ui.card import Card

class Strict(TestCase):
    def test_decisions(self):
        a,b,c=map(appraise,DROPS)
        self.assertEqual([a.action,b.action,c.action],['Vendor','Vendor','Price-check'])
        self.assertEqual(len(a.mods),4)
        self.assertEqual(a.mods[0].group,'hybrid defence and life')
        self.assertEqual(len(c.mods),6)
        self.assertEqual(len(c.extras),2)
        self.assertEqual(c.states,('Corrupted',))
        self.assertTrue('Artificer' in restrictions(c)[0])
        self.assertEqual(c.reasons,appraise(DROPS[2].split('Note:')[0]).reasons)
        self.assertFalse(any(routes(x) for x in (a,b,c)))
        self.assertEqual(appraise(SPECIAL[0]).action,'Price-check')
        self.assertEqual(set(appraise(x).action for x in REGRESSION_ITEMS),{'Vendor','Craft','Price-check'})

    def test_pools(self):
        a,b,c=map(appraise,DROPS)
        self.assertEqual([key_for(r) for r in (a,b,c)],['Gloves_str_int','Gloves_str','Amulets'])
        for r in (a,b,c):
            for side in ['Prefix','Suffix']:
                rows=lookup(r,side)
                self.assertEqual(sum(row[0]=='Occupied' for row in rows),sum(m.side==side for m in r.mods))
                self.assertTrue(any(row[0]=='Preferred' for row in rows))
        self.assertTrue(any(row[1]==68 and 'Chaos Resistance' in row[2] for row in lookup(c,'Suffix')))
        for pool in POOLS.values():
            self.assertTrue(all(side in ('P','S') and ids and desc for side,ids,level,name,desc in pool))

    def test_right_click(self):
        root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        card=Card(root)
        card.winfo_width=lambda:715
        for raw in DROPS:
            card.show(appraise(raw))
            self.assertEqual(len(card.hitboxes),6)
            for box,side in card.hitboxes:
                x,y,_,_=card.coords(box)
                popup=card.open_pool(SimpleNamespace(x=x+8-card.canvasx(0),y=y+8-card.canvasy(0)))
                self.assertIn(side,popup.title())
                popup.withdraw()
                popup.update_idletasks()
                popup.destroy()
