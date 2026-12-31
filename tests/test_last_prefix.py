from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import tempfile
import tkinter as tk
import time
from tests.items import SWORD, WEAK_PREFIX, SCALPEL
from touchstone.ui.app import App, appraise, routes, eligible
from touchstone.crafting.guide import Session
from touchstone.crafting import pivots

FIRST=WEAK_PREFIX[:WEAK_PREFIX.index('{ Prefix Modifier "Mercenary')]+WEAK_PREFIX[WEAK_PREFIX.index('{ Suffix Modifier'):]
HIT=SCALPEL.replace('Shocking','Electrocuting').replace('Tier: 4','Tier: 2').replace('4(1-6) to 107(85-107)','8(1-10) to 183(157-196)')
def snapshot():
    return dict(hour=time.time()-4000,rates={'Exalted Orb':1,'Divine Orb':374,'Greater Exalted Orb':6.51,
                'Omen of Sinistral Exaltation':17.98,'Greater Essence of Haste':9.09})

class LastPrefix(TestCase):
    def test_loath(self):
        for route in ['Budget','Premium']:
            s=Session(appraise(SWORD),SWORD,route)
            for raw in [FIRST,WEAK_PREFIX]:
                self.assertTrue(s.accept(appraise(raw),raw),s.alert)
            self.assertTrue(s.last_try)
            self.assertEqual(len(s.blocks),3)
            self.assertEqual(s.blocks[-1],pivots.ATTEMPT)
            with tempfile.TemporaryDirectory() as d:
                f=Path(d)/'save.json'
                s.save(f)
                s=Session.load(f)
            self.assertTrue(s.accept(appraise(SCALPEL),SCALPEL))
            self.assertEqual(s.current.action,'Vendor')
            self.assertEqual(s.index,len(s.blocks))
            self.assertIn('Vendor',s.headline())
            s.undo()
            self.assertTrue(s.accept(appraise(HIT),HIT))
            self.assertEqual(s.current.action,'Price-check')
            self.assertEqual(s.index,len(s.blocks))
            s.undo()
            s.undo()
            self.assertFalse(s.last_try)
            self.assertEqual(len(s.blocks),2 if route=='Budget' else 4)

    def test_no_spurious_attempt(self):
        for raw in [WEAK_PREFIX+'\n--------\nCorrupted', WEAK_PREFIX.replace('Tier: 1','Tier: 4'),
                    WEAK_PREFIX.replace('Tier: 5','Tier: 7'),WEAK_PREFIX.replace('Tier: 5','Unknown'),
                    WEAK_PREFIX.replace('Crafted Suffix','Fractured Suffix')]:
            self.assertNotEqual(appraise(raw).recipe,pivots.LAST)
        self.assertFalse(routes(appraise(SCALPEL)))
        self.assertFalse(eligible(appraise(SCALPEL)))

    def test_prices(self):
        data=snapshot()
        now=time.time()
        self.assertTrue(pivots.budget(data,None,now)[0])
        self.assertFalse(pivots.budget(data,20,now)[0])
        self.assertFalse(pivots.budget(data,None,now+11000)[0])
        self.assertFalse(pivots.budget({},None,now)[0])
        for key,val in [('Divine Orb',200),('Omen of Sinistral Exaltation',35)]:
            data=snapshot()
            data['rates'][key]=val
            self.assertFalse(pivots.budget(data,None,now)[0])

    @patch('sys.argv',['app.py','--smoke'])
    def test_direct_and_pinned(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        a=App(root)
        a.snapshot=snapshot()
        for start in [SWORD,WEAK_PREFIX]:
            a.show(start)
            a.pin_route('Budget')
            if start==SWORD:
                a.show(FIRST)
                a.show(WEAK_PREFIX)
            self.assertEqual(a.title['text'],'Last try')
            self.assertIn('24.49 ex',a.output('View'))
            a.show(SCALPEL)
            self.assertIn('Vendor',a.output('View'))
            self.assertNotIn('Jawbone',a.output('View'))
            self.assertEqual(a.title['text'],'Vendor')
            a.session_action('End')
            self.assertEqual(a.title['text'],'Vendor')
        a.snapshot={}
        a.show(WEAK_PREFIX)
        a.select('Craft plans')
        self.assertEqual(a.title['text'],'Hold')
        self.assertFalse(any('Start' in w['text'] for w in a.plans.widgets))

