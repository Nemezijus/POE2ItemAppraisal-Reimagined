from unittest import TestCase
from tests.items import TOPAZ, WAND, DEMOS
from touchstone.ui.app import LIB
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes
from touchstone.services.prices import IDS, estimate, unit_cost
from tests.test_app import item

def pair(cls,base,a,b):
    return item('{ Prefix Modifier (Tier: 1) }\n'+a+'\n{ Suffix Modifier (Tier: 2) }\n'+b,base,cls)

class Plans(TestCase):
    def test_jewel(self):
        r=item('{ Prefix Modifier }\n10% increased Spell Damage\n{ Suffix Modifier }\n4% increased Cast Speed','Sapphire','Jewels')
        self.assertIn('Preserved Cranium',str(routes(r)))
        self.assertNotIn('Perfect',str(routes(r)))

    def test_strict(self):
        r=appraise(TOPAZ)
        self.assertEqual((r.verdict,len(r.extras),r.mods[0].group),('Vendor',1,'accuracy'))
        self.assertFalse(routes(r))
        self.assertEqual(appraise(TOPAZ.replace('Tier: 5','Tier: 1')).verdict,'Vendor')
        self.assertEqual(appraise(TOPAZ.replace('Tier: 5','Tier: 2').replace('Accuracy Rating','maximum Mana')).verdict,'Keep')
        self.assertEqual(appraise(TOPAZ.replace('Accuracy Rating','maximum Mana')).verdict,'Vendor')
        self.assertFalse(routes(appraise(WAND+'\n--------\nCorrupted')))
        self.assertFalse(routes(appraise(DEMOS[-1])))
        self.assertFalse(routes(appraise(DEMOS[-2])))

    def test_slots(self):
        r=appraise(WAND.replace('Rarity: Magic','Rarity: Rare\nExample')+
                   '\n{ Suffix Modifier (Tier: 1) }\n24% increased Critical Hit Chance\n{ Suffix Modifier (Tier: 2) }\n+97 to maximum Mana')
        self.assertEqual([x for x,_ in routes(r)['Premium']],['Perfect Exalted Orb','Preserved Jawbone'])
        normal=appraise('Item Class: Boots\nRarity: Normal\nDrakeskin Boots\n--------\nItem Level: 82')
        self.assertEqual(routes(normal)['Budget'][0][0],'Orb of Transmutation')
        self.assertEqual(routes(item('35% increased Movement Speed','Drakeskin Boots','Boots'))['Premium'][0][0],'Perfect Orb of Augmentation')

    def test_matrix(self):
        for cls,base,a,b in [
            ('Boots','Drakeskin Boots','35% increased Movement Speed','+40% to Fire Resistance'),
            ('Rings','Topaz Ring','Adds 18 to 29 Physical Damage to Attacks','+40% to Fire Resistance'),
            ('Belts','Plate Belt','+130 to maximum Life','+40% to Fire Resistance'),
            ('Amulets','Amber Amulet','+48 to Spirit','+2 to Level of all Projectile Skills'),
            ('Gloves','Massive Mitts','Adds 14 to 22 Physical Damage to Attacks','14% increased Attack Speed'),
            ('Tower Shields','Vaal Tower Shield','+133 to maximum Life','17% increased Block Chance'),
            ('Helmets','Ancestral Tiara','99% increased Energy Shield','+40% to Fire Resistance'),
            ('Body Armours','Ornate Plate','105% increased Armour','+40% to Fire Resistance'),
            ('Quivers','Visceral Quiver','Adds 18 to 24 Physical Damage to Attacks','12% increased Attack Speed'),
            ('Sceptres','Omen Sceptre','+4 to Level of all Minion Skills','Allies in your Presence have 14% increased Attack Speed'),
            ('Bows','Warmonger Bow','140% increased Physical Damage','12% increased Attack Speed'),
            ('Wands','Withered Wand','+3 to Level of all Spell Skills','27% increased Cast Speed')]:
            with self.subTest(cls=cls):
                r=pair(cls,base,a,b)
                opts=routes(r)
                self.assertEqual(list(opts),['Budget','Premium'],str(r))
                for steps in opts.values():
                    for name,_ in steps:
                        self.assertIn(name.split(' × ')[-1],LIB)
                        self.assertIn(name.split(' × ')[-1],IDS)
                if 'Fire Resistance' in b:
                    self.assertNotIn('Insulation',str(opts))
                if cls=='Rings':
                    self.assertIn('20 × Flesh Catalyst',str(opts))
        self.assertEqual(unit_cost('20 × Flesh Catalyst',{'Flesh Catalyst':4}),80)
        self.assertIn('Missing',estimate(routes(appraise(WAND))['Premium'],{}))
