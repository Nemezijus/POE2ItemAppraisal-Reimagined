from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
import tempfile
import tkinter as tk
from tests.items import JEWELLERY, SWORD
from touchstone.ui.app import App, appraise, routes
from touchstone.crafting.guide import Session
from touchstone.crafting import pivots
from touchstone.services import prices

RARE=SWORD.replace('Magic\nOverpowering Molten Shortsword of Unmaking','Rare\nStorm Edge\nMolten Shortsword')
FAST=RARE+'\n{ Suffix Modifier "of Acceleration" (Tier: 2) }\n24(23-25)% increased Attack Speed'

def prefix(line,tier=2):
    return f'\n{{ Prefix Modifier (Tier: {tier}) }}\n{line}'

FIRE=prefix('Adds 74(62-85) to 115(101-129) Fire Damage')
COLD=prefix('Adds 62 to 95 Cold Damage')
PHYS=prefix('150% increased Physical Damage',3)
FLAT=prefix('Adds 27 to 45 Physical Damage',1)
CRIT='\n{ Suffix Modifier (Tier: 1) }\n+24% to Critical Damage Bonus'
FINAL='\n{ Desecrated Suffix Modifier (Tier: 2) }\n+30 to Strength'

class Adaptive(TestCase):
    def setUp(self):
        self.r=appraise(SWORD)
        self.s=Session(self.r,SWORD,'Premium')
    def push(self,*items):
        for raw in items:
            self.assertTrue(self.s.accept(appraise(raw),raw),self.s.alert)
    def test_exact(self):
        self.assertEqual(self.r.action,'Craft')
        self.assertIn('62–85',pivots.ceiling(self.r))
        self.assertNotIn('88–101',pivots.ceiling(self.r))
        self.assertEqual([x[0] for x in routes(self.r)['Premium']],
          [pivots.HASTE]+['Omen of Sinistral Exaltation','Greater Exalted Orb']*2+['Preserved Jawbone'])
        for original,replacement in [('Critical Hit Chance','Critical Damage Bonus'),('Tier: 2','Tier: 5'),('Item Level: 79','Item Level: 68')]:
            self.assertNotEqual(appraise(SWORD.replace(original,replacement)).recipe,pivots.RECIPE)
    def test_elements(self):
        self.s.switch()
        self.push(FAST,FAST+FIRE)
        self.assertEqual(len(self.s.blocks),2)
        self.s.switch()
        self.assertIn('cold or lightning',str(self.s.blocks[2]))
        self.push(FAST+FIRE+COLD,FAST+FIRE+COLD+FINAL)
        self.assertEqual(self.s.index,4)
        self.s.undo()
        self.s.undo()
        self.s.undo()
        self.assertEqual(self.s.focus,'')
    def test_physical(self):
        for x,y,target in [(PHYS,FLAT,'flat physical'),(FLAT,PHYS,'increased physical')]:
            self.s=Session(self.r,SWORD,'Premium')
            self.push(FAST,FAST+x)
            self.assertIn(target,str(self.s.blocks[2]))
            self.push(FAST+x+y)
            self.assertIn('Physical pair',self.s.history[-1][-1])
    def test_alternate(self):
        self.push(FAST,FAST+PHYS)
        self.s.reserve_prefix(True)
        self.assertIn('Dextral',str(self.s.blocks[2]))
        self.assertFalse(self.s.accept(appraise(FAST+PHYS+FLAT),FAST+PHYS+FLAT))
        self.push(FAST+PHYS+CRIT)
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'save.json'
            self.s.save(f)
            self.s=Session.load(f)
        self.assertTrue(self.s.reserve)
        self.assertEqual(self.s.index,len(self.s.blocks))
        self.s.undo()
        self.s.reserve_prefix(False)
        self.assertIn('Sinistral',str(self.s.blocks[2]))
    def test_miss(self):
        self.assertFalse(self.s.accept(appraise(FAST.replace('24(','12(')),FAST))
        self.push(FAST,FAST+prefix('Adds 20 to 34 Fire Damage',6))
        self.assertTrue(self.s.history[-1][-1].startswith('Pause'))
        with self.assertRaises(ValueError):
            self.s.reserve_prefix(True)
    def test_jewellery_pivots(self):
        for raw,element,stat,side in [(JEWELLERY[0],'Cold','Adds 18 to 33 Cold Damage to Attacks','Prefix'),
                                      (JEWELLERY[1],'Fire','+80 to maximum Energy Shield','Suffix')]:
            self.s=Session(appraise(raw),raw,'Premium')
            first=raw.replace('Rarity: Magic','Rarity: Rare\nDawn Star')+f'\n{{ Suffix Modifier (Tier: 2) }}\n+37% to {element} Resistance'
            self.push(first,first+prefix(stat))
            self.assertTrue(self.s.history[-1][-1].startswith('Pivot'))
            self.s.branch(side)
            self.assertEqual(len(self.s.blocks),3)
            self.s.branch(None)
            self.assertEqual(len(self.s.blocks),4)

    def test_view(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['app.py','--smoke']):
            a=App(root)
            a.snapshot={'rates':{k:1.0 for k in prices.IDS}}
            a.show(SWORD)
            a.pin_route('Premium')
            a.show(FAST)
            a.show(FAST+PHYS)
            self.assertIn('Pivot',a.output('View'))
            next(b for b in a.plans.widgets if b['text'].startswith('Keep prefix open')).invoke()
            self.assertIn('Dextral',a.output('View'))
            a.session_action('Undo')
            a.show(FAST+prefix('Adds 36 to 58 Fire Damage',4))
            self.assertNotIn('UP NEXT',a.output('View'))

