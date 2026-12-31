from unittest import TestCase
from unittest.mock import patch
import tempfile
import tkinter as tk
from pathlib import Path
from tests.items import JEWELLERY
from touchstone.ui.app import App, LIB
from touchstone.appraisal.engine import appraise
from touchstone.crafting.guide import Session
from touchstone.crafting.advice import remedies
from touchstone.services.prices import unit_cost

RING,AMULET=JEWELLERY
FIRST=RING.replace('Rarity: Magic','Rarity: Rare\nRuby Eye')+'\n{ Suffix Modifier (Tier: 3) }\n+34% to Cold Resistance'
MISS=FIRST+'\n{ Prefix Modifier (Tier: 4) }\n+71 to maximum Mana'
LIFE='\n{ Desecrated Prefix Modifier (Tier: 1) }\n+135 to maximum Life'
CHAOS='\n{ Suffix Modifier (Tier: 2) }\n+23% to Chaos Resistance'

class Jewellery(TestCase):
    def setUp(self):
        self.s=Session(appraise(RING),RING,'Premium',{'bone':'Ancient'})

    def push(self,*items):
        for raw in items:
            self.assertTrue(self.s.accept(appraise(raw),raw),self.s.alert)

    def test_resume_recovery(self):
        self.push(FIRST,MISS)
        self.assertIn('Life missed',self.s.history[-1][-1])
        self.s.branch('Prefix')
        self.assertEqual(self.s.blocks[-1][0][0],'Omen of Sinistral Necromancy')
        self.assertFalse(self.s.accept(appraise(MISS+CHAOS.replace('Suffix','Desecrated Suffix')),MISS+CHAOS))
        self.push(MISS+LIFE)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'save.json'
            self.s.save(p)
            self.s=Session.load(p)
        self.assertEqual(self.s.early,(2,'Prefix'))
        self.assertEqual(self.s.blocks[-1][-1][0],'Ancient Collarbone')
        self.push(MISS)
        self.s.branch(None)
        self.assertEqual(len(self.s.blocks),4)
        self.push(MISS+CHAOS,MISS+CHAOS+LIFE)
        self.assertIn('Useful life finish',self.s.history[-1][-1])

    def test_amulet(self):
        self.s=Session(appraise(AMULET),AMULET,'Premium',{'catalysts':False,'bone':'Altered'})
        self.assertEqual(len(self.s.blocks[1]),2)
        first=AMULET.replace('Rarity: Magic','Rarity: Rare\nRare Amulet')+'\n{ Suffix Modifier (Tier: 3) }\n+34% to Fire Resistance'
        self.push(first)
        self.s.branch('Suffix')
        self.assertEqual([x for x,_ in self.s.blocks[-1]],['Omen of Dextral Necromancy','Altered Collarbone'])
        self.assertIn('Protect skill levels',next(remedies(self.s.current,self.s.blocks[-1],'Suffix',{})))

    def test_single_open_slot(self):
        from touchstone.crafting.plans import routes
        r=appraise((MISS+CHAOS).replace('Tier: 3','Tier: 2'))
        opts=routes(r)
        self.assertEqual(opts['Budget'][0][0],'Greater Exalted Orb')
        self.assertEqual(opts['Premium'][0][0],'Preserved Collarbone')
        self.assertIn('open prefix',opts['Premium'][0][1])

    # Exercise optional life catalysts on the generic route without a six-roll reference.
    @patch("touchstone.appraisal.targets.targets",return_value=[])
    def test_controls(self,_targets):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['app.py','--smoke']):
            app=App(root)
            app.show(RING)
            app.select('Craft plans')
            app.snapshot={'rates':{k:1.0 for k in LIB}}
            v=app.plans
            def click(label):
                next(w for w in v.widgets if w.cget('text').startswith(label)).invoke()
            v.limit=1
            v.toggle(('full','Premium'))
            click('Ancient')
            self.assertIn('Ancient Collarbone',app.output('View'))
            self.assertIn('Over your remaining limit',app.output('View'))
            self.assertEqual(unit_cost('20 × Flesh Catalyst',{'Flesh Catalyst':2}),40)
            v.tooltip('Ancient Collarbone',20,20)
            self.assertIn(LIB['Ancient Collarbone'][1],v.tip.winfo_children()[0].cget('text'))
            v.hide()
            click('Skip catalysts')
            self.assertNotIn('Flesh Catalyst',app.output('View'))
            click('Include life catalysts')
            app.pin_route('Premium')
            app.show(FIRST)
            app.show(MISS)
            click('Finish with prefix')
            self.assertIn('Omen of Sinistral Necromancy',app.output('View'))
            click('Restore full route')
            self.assertIsNone(app.session.early)

