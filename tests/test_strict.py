from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
from touchstone.ui.app import App
from tests.items import BOW, RARES, SPECIAL, DROPS, WAND
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes
from touchstone.crafting.advanced import Advanced, eligible, selected, WHITTLE, CHAOS

class StrictRares(TestCase):
    def test_vendor(self):
        for raw in [BOW, BOW.replace('\n','\\\n'), *DROPS[:2],
                    BOW.replace('Tier: 3','Tier: 1'),
                    BOW.replace('Warmonger Bow','Unranked Bow')]:
            r=appraise(raw)
            self.assertEqual(r.action,'Vendor')
            self.assertFalse(eligible(r))
            self.assertFalse(routes(r))
        self.assertEqual([m.group for m in appraise(BOW).mods],
                         ['hybrid physical','hit','ailment magnitude','leech'])
    def test_standouts(self):
        for raw in [*RARES,SPECIAL[0],BOW.replace('39(31-45)% increased Magnitude of Damaging Ailments you inflict','+4 to Level of all Projectile Skills').replace('Item Level: 79','Item Level: 82')]:
            r=appraise(raw)
            self.assertEqual(r.action,'Price-check')
            self.assertTrue(eligible(r))
        for raw in [DROPS[2],RARES[1].replace('Item Level: 82','Item Level: 74')]:
            self.assertEqual(appraise(raw).action,'Price-check')
            self.assertFalse(eligible(appraise(raw)))
            self.assertFalse(routes(appraise(raw)))
    def test_unknown(self):
        self.assertEqual(appraise(BOW.replace('Magnitude of Damaging Ailments you inflict','unexpected effect')).action,'Review')
    def test_lost_combo_stays_pinned(self):
        raw=RARES[1].split('{ Suffix Modifier "of the Phantom"')[0].strip()
        raw=raw.replace('{ Suffix Modifier "of the Kiln" (Tier: 5) }\n+22% to Fire Resistance\n','')
        r=appraise(raw)
        self.assertTrue(eligible(r))
        s=Advanced(r,raw)
        s.mark(1)
        op=next(o for o in selected(r,s.release) if o.materials==(WHITTLE,CHAOS))
        s.arm(op,100)
        changed=raw.replace('Virile','Hale').replace('+135 to maximum Life','+15 to maximum Life').replace('Hale" (Tier: 1)','Hale" (Tier: 8)')
        self.assertFalse(eligible(appraise(changed)))
        self.assertTrue(s.accept(appraise(changed),changed),s.alert)
        self.assertTrue(list(selected(s.current,set())))
    def test_interface(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['app.py','--smoke']):
            app=App(root)
            for raw,wanted in [(RARES[0],True),(BOW,False)]:
                app.show(raw)
                app.select('Craft plans')
                self.assertEqual(any(b.cget('text')=='Start Advanced' for b in app.plans.widgets),wanted)
            self.assertNotIn('Advanced',app.output('View'))
            self.assertEqual(app.title.cget('text'),'Vendor')

