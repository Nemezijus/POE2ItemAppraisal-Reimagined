from unittest import TestCase
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes
from touchstone.crafting.advanced import eligible

class ChanceBelts(TestCase):
    def test_white_belts(self):
        for base,target in [('Heavy Belt','Headhunter'),('Utility Belt','Mageblood'),('Linen Belt','Omen of the Ancients')]:
            raw=f'Item Class: Belts\nRarity: Normal\n{base}\n--------\nItem Level: 80\n--------\n{{ Implicit Modifier }}\n+25 to Strength'
            r=appraise(raw)
            self.assertEqual(r.action,'Keep — Chance base')
            self.assertIn(target,r.reasons[0])
            self.assertFalse(routes(r))
            self.assertFalse(eligible(r))
            for status in ('Corrupted','Mirrored','Sanctified','Unidentified'):
                self.assertNotEqual(appraise(raw+'\n--------\n'+status).action,r.action)
            for rarity in ('Magic','Rare','Unique'):
                self.assertNotEqual(appraise(raw.replace('Normal',rarity)).action,r.action)
            self.assertNotEqual(appraise(raw.replace('Belts','Rings')).action,r.action)
            self.assertNotEqual(appraise(raw.replace('Item Level: 80','')).action,r.action)

