from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
import re
import tkinter as tk
from touchstone.ui.app import App, appraise, eligible, routes
from tests.items import BOW, MERCILESS, RARES, SPECIAL
from touchstone.appraisal.standouts import GUIDE, TYPES, BOTH, LOCK, canonical, label, match, priority, notes
from touchstone.appraisal.profiles import CLASSES
from touchstone.appraisal.engine import modifier

class RollGuide(TestCase):
    def test_tables(self):
        for cls in CLASSES:
            self.assertIn(canonical(cls),TYPES)
            self.assertTrue(all(notes(canonical(cls))))
        for cls,rows in GUIDE.items():
            for rule in rows:
                with self.subTest(cls=cls,rule=rule):
                    for bound in (1,2):
                        effect=re.sub(r'\((\d+)[–—-](\d+)\)',lambda m:m[bound],rule.effect)
                        m=modifier('{ '+rule.side+' Modifier "'+rule.name+'" (Tier: 1) }',[effect],cls,82,False)
                        r=SimpleNamespace(cls=cls,level=rule.unlock,rarity='Magic')
                        self.assertEqual(match(r,m),rule)
                        self.assertTrue(priority(r,m))
                        r.rarity='Rare'
                        self.assertEqual(priority(r,m),rule.policy==BOTH)
                        m.states=('Fractured',)
                        self.assertEqual(priority(r,m),rule.policy in (BOTH,LOCK))
                        r.level-=1
                        self.assertFalse(priority(r,m))
                        m.tier=2
                        self.assertIsNone(match(r,m))
    def test_bow(self):
        rare=MERCILESS.replace('Magic\nMerciless Warmonger','Rare\nThirst\nWarmonger')+'\n'+BOW.split('Accuracy Rating\n')[1]
        r=appraise(rare)
        self.assertTrue(eligible(r))
        self.assertIn('177%',label(r))
        self.assertFalse(eligible(appraise(BOW)))
        self.assertIn('iLvl 81',label(appraise(BOW)))
        m=appraise(MERCILESS)
        self.assertEqual(m.action,'Craft')
        self.assertTrue(routes(m))
        self.assertFalse(priority(m,appraise(MERCILESS.replace('177(170-179)','169')).mods[0]))
        self.assertFalse(priority(m,appraise(MERCILESS+'\n+119 to Accuracy Rating').mods[0]))
        weak=appraise(MERCILESS+'\n{ Suffix Modifier (Tier: 5) }\nLeeches 5% of Physical Damage as Life')
        self.assertEqual(weak.action,'Price-check')
        self.assertFalse(routes(weak))
    def test_guide_ui(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['app.py','--smoke']):
            app=App(root)
            app.show(MERCILESS)
            self.assertIn('177%',app.output('Verdict'))
            app.open_rolls()
            self.assertTrue(app.text.tag_ranges('guidehit'))
            self.assertIn('170–179%',app.output('View'))
            app.clear_rolls()
            app.roll_query.set('minion skills')
            self.assertIn('Sceptres',app.output('View'))
            self.assertNotIn('Merciless',app.output('View'))
            app.show(SPECIAL[2])
            self.assertIn('inferred',app.output('Verdict'))
            app.show(RARES[0])
            app.pin_route('Advanced')
            app.open_rolls()
            self.assertIn('+2 to Level of all Melee Skills',app.output('View'))
            self.assertNotIn('of Dueling',app.output('View'))
            self.assertEqual(app.session.route,'Advanced')

