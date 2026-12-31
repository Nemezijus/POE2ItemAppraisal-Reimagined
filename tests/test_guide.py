from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
import sys
from touchstone.services import prices
import tempfile
from pathlib import Path
from touchstone.ui.app import App, EXAMPLES
from tests.items import CRAFT
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes
from touchstone.crafting.guide import Session, batches

BLUE=CRAFT[1]
BASE=BLUE.replace('Magic\nUnassailable Ancestral Tiara of the Ice','Rare\nMind Crown\nAncestral Tiara')
FIRST=BASE+'\n{ Suffix Modifier "of the Volcano" (Tier: 3) }\n+34(31-35)% to Fire Resistance'
SECOND=FIRST+'\n{ Suffix Modifier "of Exile" (Tier: 2) }\n+23% to Chaos Resistance'
MISS=SECOND+'\n{ Prefix Modifier "Aqua" (Tier: 4) }\n+71 to maximum Mana'
WEAK=SECOND+'\n{ Prefix Modifier "Glittering" (Tier: 7) }\n+20 to maximum Energy Shield'
GOOD=SECOND+'\n{ Prefix Modifier "Dazzling" (Tier: 1) }\n+71 to maximum Energy Shield'
FINAL=MISS+'\n{ Desecrated Prefix Modifier "Dazzling" (Tier: 1) }\n+71 to maximum Energy Shield'
BAD=MISS+'\n{ Desecrated Prefix Modifier "Glittering" (Tier: 7) }\n+20 to maximum Energy Shield'

class Guided(TestCase):
    def setUp(self):
        self.s=Session(appraise(BLUE),BLUE,'Premium')

    def push(self,*items):
        for raw in items:
            self.assertTrue(self.s.accept(appraise(raw),raw),self.s.alert)

    def test_spear(self):
        r=appraise(CRAFT[0])
        self.assertIn('Grants Skill: Spear Throw',r.core)
        self.assertEqual(len(r.extras),1)
        self.assertEqual([(m.side,m.group,m.tier) for m in r.mods],[('Prefix','element',1),('Suffix','stun buildup',2)])
        self.assertEqual(r.action,'Price-check')

    def test_bundles(self):
        for raw in EXAMPLES:
            for steps in routes(appraise(raw)).values():
                for group in batches(steps):
                    self.assertFalse(group[-1][0].startswith('Omen of'))
                    if 'Regal Orb' in group[-1][0]:
                        self.assertIn('Coronation',group[0][0])
        self.assertEqual([len(g) for g in self.s.blocks],[1,2,1,1])
        self.assertEqual(self.s.options['Budget'][0][0],'Greater Essence of Insulation')
        self.s.switch()
        self.push(FIRST)
        self.s.switch()
        self.assertEqual(self.s.index,1)
        self.push(SECOND,GOOD)
        self.assertIn('hybrid ES',self.s.history[-1][-1])

    def test_miss_and_repair(self):
        self.push(FIRST,SECOND,MISS)
        self.assertIn('flat ES',self.s.history[-1][-1])
        self.push(BAD)
        self.assertIn('Stop',self.s.history[-1][-1])
        self.push(MISS,FINAL)
        self.assertEqual(self.s.index,4)
        self.assertIn('Useful finish',self.s.history[-1][-1])
        self.s.undo()
        self.assertEqual(self.s.index,3)
        self.assertEqual(self.s.origin.rarity,'Magic')

    def test_blocks(self):
        self.push(FIRST,SECOND,WEAK)
        self.assertIn('blocks',self.s.history[-1][-1])

    def test_resume(self):
        self.push(FIRST,SECOND,MISS)
        with tempfile.TemporaryDirectory() as td:
            path=Path(td)/'craft.json'
            self.s.save(path)
            self.s=Session.load(path)
            self.assertEqual(self.s.index,3)
            self.push(FINAL)
            path.write_text(path.read_text(encoding='utf8').replace('Mind Crown','Other Name',1),encoding='utf8')
            with self.assertRaises(ValueError):
                Session.load(path)

    def test_mismatch(self):
        for raw in [BLUE,CRAFT[0],FIRST.replace('92(','99('),FIRST.replace('Fire Resistance','Lightning Resistance'),SECOND,FIRST+'\n--------\nCorrupted']:
            self.assertFalse(self.s.accept(appraise(raw),raw))
            self.assertEqual(self.s.index,0)
        self.push(FIRST)
        self.assertFalse(self.s.accept(appraise(SECOND.replace('Mind Crown','Other Rare')),SECOND))
        self.assertEqual(self.s.index,1)

    def test_ui(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch.object(sys,'argv',['app.py','--smoke']):
            app=App(root)
            app.snapshot={'rates':{k:1.0 for k in prices.IDS}}
            app.show(BLUE)
            app.select('Craft plans')
            app.pin_route('Premium')
            for raw in [FIRST,SECOND,MISS,BAD]:
                app.show(raw)
                root.update_idletasks()
                app.plans.toggle(('full','Premium'))
                text=app.output('View')
                self.assertIn('2a   Omen of Dextral Exaltation',text)
                self.assertIn('2b   Greater Exalted Orb',text)
                if raw==BAD:
                    self.assertIn('Activate Omen of Light',text)
                else:
                    self.assertNotIn('Activate Omen of Light',text)
                    app.plans.toggle(('Premium',4))
                    self.assertIn('Activate Omen of Light',app.output('View'))
                    app.plans.toggle(('Premium',4))
                self.assertEqual(app.output('Item'),raw)
                self.assertNotIn('Vendor',app.output('Verdict'))
            with patch.object(root,'clipboard_clear'),patch.object(root,'clipboard_append') as copied:
                app.copy('View')
                copied.assert_called_once_with(text)
            app.session_action('Undo')
            self.assertEqual(app.raw,MISS)
            app.session_action('End')
            self.assertIsNone(app.session)


