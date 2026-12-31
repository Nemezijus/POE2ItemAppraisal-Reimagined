from unittest import TestCase
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
import tkinter as tk
from tests.items import RARES, DROPS, SPECIAL
from touchstone.ui.app import App, LIB
from touchstone.crafting.advanced import Advanced, eligible, selected, exposed, level, ANNUL, WHITTLE, CHAOS, HYST, BREACH, LIGHT, EXALT, FRACTURE
from touchstone.crafting.guide import Session
from touchstone.appraisal.engine import appraise
from touchstone.services import prices

GLOVE,RING=RARES
BAD='{ Prefix Modifier "Hale" (Tier: 9) }\n+14 to maximum Life\n'
CLEAN=GLOVE.replace(BAD,'')
BONUS='{ Crafted Suffix Modifier "Essence" }\n28% increased Critical Damage Bonus\n'
WEAK='{ Suffix Modifier "of the Kiln" (Tier: 5) }\n+22% to Fire Resistance'
REPAIRED=RING.replace(WEAK,'{ Suffix Modifier "of the Volcano" (Tier: 3) }\n+34% to Fire Resistance')
def start(raw):
    return Advanced(appraise(raw),raw)
def get(s,*materials):
    return next(x for x in selected(s.current,s.release) if x.materials==materials)
def submit(s,raw):
    return s.accept(appraise(raw),raw)

class RareCraft(TestCase):
    def test_isolation(self):
        s=start(GLOVE)
        with self.assertRaises(ValueError):
            s.mark(1)
        s.mark(0)
        self.assertEqual(exposed(get(s,ANNUL),s.release),{2})
        with self.assertRaises(ValueError):
            s.arm(get(s,ANNUL),1)
        s.arm(get(s,'Omen of Sinistral Annulment',ANNUL),15)
        for raw in (GLOVE,RING,CLEAN.replace('34%','30%'),CLEAN.replace('Fractured Suffix','Suffix'),CLEAN.replace('Storm Grip','Other')):
            self.assertFalse(submit(s,raw))
            self.assertEqual(s.spent,0)
        self.assertTrue(submit(s,CLEAN),s.alert)
        self.assertEqual(s.spent,15)
        self.assertFalse(s.release)
        s.arm(get(s,'Omen of Sinistral Exaltation',EXALT),12)
        self.assertTrue(submit(s,GLOVE),s.alert)
        self.assertEqual(s.spent,27)
        s.undo()
        self.assertEqual(s.spent,15)

    def test_whittle_and_resume(self):
        s=start(RING)
        self.assertEqual([level(s.current,m) for m in s.current.mods],[75,54,36,68,74])
        op=get(s,WHITTLE,CHAOS)
        self.assertEqual(op.pool,(2,))
        s.mark(2)
        s.limit=3
        with self.assertRaises(ValueError):
            s.arm(op,4)
        s.arm(op,2)
        with TemporaryDirectory() as td:
            p=Path(td)/'save.json'
            s.save(p)
            s=Session.load(p)
            self.assertTrue(submit(s,REPAIRED),s.alert)
            self.assertEqual(s.spent,2)
            s.save(p)
            s=Session.load(p)
            self.assertEqual((s.limit,s.spent,s.index),(3,2,1))
            self.assertEqual(get(s,WHITTLE,CHAOS).pool,(1,))
        s=start(RING.replace('of the Kiln','???'))
        self.assertNotIn('Whittle',[a.kind for a in selected(s.current,s.release)])

    def test_essence(self):
        s=start(GLOVE)
        s.mark(0)
        s.arm(get(s,'Omen of Sinistral Crystallisation',HYST),5)
        self.assertFalse(submit(s,GLOVE.replace(BAD,BONUS.replace('Damage Bonus','Hit Chance'))))
        self.assertTrue(submit(s,GLOVE.replace(BAD,BONUS)),s.alert)
        self.assertFalse(any(o.kind=='Essence' for o in selected(s.current,s.release)))
        s=start(RING)
        for i in [2,3,4]:
            s.mark(i)
        s.arm(get(s,'Omen of Dextral Crystallisation',BREACH),11)
        raw=RING.replace(WEAK,'{ Fractured Crafted Prefix Modifier "Essence" }\n+20% to Maximum Quality')
        self.assertTrue(submit(s,raw),s.alert)
        self.assertTrue(any(op.materials[0].startswith('40 ×') for op in selected(s.current,s.release)))
    def test_fracture_and_forge(self):
        s=start(RING)
        s.arm(get(s,FRACTURE),3)
        self.assertFalse(submit(s,REPAIRED))
        self.assertTrue(submit(s,RING.replace('Prefix Modifier','Fractured Prefix Modifier',1)),s.alert)
        self.assertFalse(any(o.kind in ('Reforge','Fracture') for o in selected(s.current,s.release)))
        s=start(RING)
        s.mark(2)
        s.arm(get(s,'Auric Gold'),2)
        self.assertTrue(submit(s,REPAIRED.replace('Suffix Modifier','Fractured Suffix Modifier',1)),s.alert)
    def test_locks(self):
        for state in ['Corrupted','Mirrored','Sanctified','Fractured Item','Bloodmarked','Forgemark','Unrevealed']:
            self.assertFalse(eligible(appraise(RING+'\n--------\n'+state)),state)
        self.assertFalse(eligible(appraise(DROPS[2])))
        self.assertEqual([appraise(x).action for x in DROPS[:2]],['Vendor','Vendor'])
        s=start(SPECIAL[0])
        self.assertEqual(get(s,LIGHT,ANNUL).pool,(2,))
        self.assertFalse(any(o.kind=='Reveal' for o in selected(s.current,s.release)))
        self.assertFalse(any(set(o.pool)&{0,1} for o in selected(s.current,s.release)))
    def test_prices(self):
        for raw in [GLOVE,RING,SPECIAL[0],*DROPS[:2]]:
            s=start(raw)
            for op in selected(s.current,{2}):
                for n in op.materials:
                    self.assertIn(n.split(' × ')[-1],LIB)
                    self.assertIn(n.split(' × ')[-1],prices.IDS)
    def test_tied_whittle(self):
        s=start(RING+'\n{ Prefix Modifier "Consistent" (Tier: 4) }\n+151 to Accuracy Rating')
        s.mark(2)
        op=get(s,WHITTLE,CHAOS)
        self.assertEqual(exposed(op,s.release),{5})
        with self.assertRaises(ValueError):
            s.arm(op,100)
    def test_wrong_item_keeps_history(self):
        s=start(GLOVE)
        s.mark(0)
        s.arm(get(s,'Omen of Sinistral Annulment',ANNUL),15)
        self.assertTrue(submit(s,CLEAN))
        self.assertFalse(submit(s,RING))
        s.undo()
        self.assertEqual((s.spent,s.index),(15,1))
    def test_unpriced_block(self):
        s=start(GLOVE)
        s.mark(0)
        op=get(s,'Omen of Sinistral Annulment',ANNUL)
        self.assertIsNone(op.cost({ANNUL:50}))
        with self.assertRaises(ValueError):
            s.arm(op,None)
    def test_ui(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['app.py','--smoke']):
            app=App(root)
            app.snapshot={'rates':{k:1.0 for k in prices.IDS}}
            def click(label):
                b=next(w for w in app.plans.widgets if w.cget('text').endswith(label))
                b.invoke()
                root.update_idletasks()
            app.show(GLOVE)
            app.select('Craft plans')
            app.pin_route('Advanced')
            self.assertIn('LOCKED',app.output('View'))
            click('Release P1')
            self.assertIn('Only candidate',app.output('View'))
            click('Replace')
            self.assertIn(HYST,app.output('View'))
            click('Repair')
            click('Track this step')
            self.assertTrue(app.session.pending)
            click('Cancel selection')
            app.session_action('End')
            app.show(RING)
            app.pin_route('Advanced')
            for label in ('Finish','Catalysts','Fracture','Repair','History   0','Back to rolls'):
                click(label)
            self.assertIn('Keep rolls exposed',app.output('View'))

