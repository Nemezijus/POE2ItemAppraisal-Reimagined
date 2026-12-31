import unittest
from touchstone.appraisal.engine import appraise
from tests.items import SAMPLES
from touchstone.services.prices import estimate, parse_exchange

def item(mods,base='Ancestral Tiara',cls='Helmets',level=82):
    return appraise(f'Item Class: {cls}\nRarity: Magic\n{base}\n--------\nRequires: Level 70\n--------\nItem Level: {level}\n--------\n{mods}')

class Cases(unittest.TestCase):
    def test_examples(self):
        a,b,c=map(appraise,SAMPLES)
        self.assertEqual((a.base,a.verdict,len(a.mods),len(a.extras)),('Rambler Jacket','Vendor',2,1))
        self.assertEqual((b.base,b.verdict,len(b.mods)),('Ornate Plate','Vendor',4))
        self.assertEqual(c.verdict,'Keep')
        self.assertIn('Thawing',c.steps[0][0])
        self.assertEqual([m.tier for m in c.mods],[1,1])
        self.assertEqual(appraise(SAMPLES[0].replace('\n','\\\n')).base,a.base)

    def test_helmet(self):
        r=item('+71 to maximum Energy Shield\n+38% to Lightning Resistance')
        self.assertEqual([m.tier for m in r.mods],[1,2])
        self.assertEqual(r.verdict,'Keep')
        self.assertIn('increased ES',str(r.steps))
        self.assertIn('Open suffix',str(item('99% increased Energy Shield').reasons))
        self.assertIn('blocks',str(item('+20 to maximum Energy Shield\n+42% to Cold Resistance').reasons))
        self.assertEqual(item('+15 to maximum Energy Shield\n+12% to Fire Resistance').verdict,'Vendor')
        self.assertEqual(item('+55 to maximum Energy Shield\n+38% to Cold Resistance').verdict,'Budget candidate')
        self.assertIsNone(item('+43% to Fire Resistance',level=81).mods[0].tier)

    def test_ring(self):
        r=item('+20% to Fire Resistance (implicit)\n--------\nAdds 14 to 24 Physical Damage to Attacks','Ruby Ring','Rings')
        self.assertEqual(len(r.mods),1)
        self.assertIsNone(r.mods[0].tier)
        self.assertIn('ambiguous',str(r.reasons))
        r=item('{ Prefix Modifier (Tier: 1) }\nAdds 14 to 24 Physical Damage to Attacks\n{ Suffix Modifier (Tier: 2) }\n+12% to all Elemental Resistances','Ruby Ring','Rings')
        self.assertEqual(r.verdict,'Keep')

    def test_chest(self):
        m='+45% of Armour also applies to Elemental Damage'
        r=item(m+' (implicit)\n--------\n105% increased Armour','Warlord Cuirass','Body Armours')
        self.assertIn('Missing explicit',str(r.info))
        self.assertEqual(item(m+'\n105% increased Armour','Warlord Cuirass','Body Armours').verdict,'Keep')

    def test_special(self):
        self.assertEqual(item('Unidentified').verdict,'Identify first')
        self.assertIsNone(appraise('ordinary clipboard'))
        for x in [item('unrecognised'),item('+12% to Fire Resistance','Other Helmet'),appraise('Item Class: Helmets'),
                  appraise(SAMPLES[2]+'\n--------\nCorrupted'),appraise(SAMPLES[2]+'\n--------\nMirrored')]:
            self.assertEqual((x.verdict,x.steps),('Review',[]))

    def test_hybrid(self):
        r=item('{ Prefix Modifier (Tier: 1) }\n40% increased Energy Shield\n+22 to maximum Life\n{ Suffix Modifier (Tier: 3) }\n+33% to Fire Resistance')
        self.assertEqual(len(r.mods),2)
        self.assertEqual(r.mods[0].group,'hybrid ES')

    def test_currency(self):
        from touchstone.services.prices import IDS, RULES
        def row(name,num,league=RULES['league']):
            path='Metadata/Items/Currency/'
            return dict(league=league,volume_traded={path+IDS[name]:num,path+IDS['Exalted Orb']:100})
        data=dict(next_change_id=7200,markets=[row('Chaos Orb',5),row('Divine Orb',.25),
                    row('Orb of Augmentation',500),row('Chaos Orb',10,'Standard')])
        rates=parse_exchange(data,3600)['rates']
        self.assertEqual(rates['Chaos Orb'],20)
        self.assertEqual(rates['Orb of Augmentation'],.2)
        self.assertIn('2 ex',estimate([('Exalted Orb','')]*2,rates))
        self.assertIn('Missing',estimate([('unknown','')],rates))
        with self.assertRaises(ValueError):
            parse_exchange(data,7200)

    def test_equipped(self):
        from tests.items import DEMOS
        a,b=[appraise(x) for x in DEMOS[3:]]
        for r in [a,b]:
            self.assertEqual(r.verdict,'Price-check')
            self.assertEqual(sum(m.side=='Suffix' for m in r.mods),3)
            self.assertEqual(sum(m.side=='Prefix' for m in r.mods),3)
            self.assertTrue(all(m.tier for m in r.mods))
        self.assertEqual((a.rank,b.rank),('B','D'))
        self.assertEqual(len(a.extras),2)
        self.assertEqual(len(b.extras),1)

    def test_profiles(self):
        from touchstone.appraisal.profiles import CLASSES, DATA
        for cls,p in CLASSES.items():
            with self.subTest(cls=cls):
                r=item('{ Prefix Modifier (Tier: 2) }\n+70 to maximum Life','New Base',cls)
                self.assertEqual(r.recipe,p)
                self.assertTrue(DATA['priorities'][p])
                self.assertEqual(len(r.mods),1)
        for cls,base,first,last in [
            ('Boots','Drakeskin Boots','35% increased Movement Speed','+43% to Fire Resistance'),
            ('Bows','Warmonger Bow','141% increased Physical Damage','17% increased Attack Speed'),
            ('Wands','Withered Wand','90% increased Spell Damage','30% increased Cast Speed'),
            ('Gloves','Massive Mitts','Adds 11 to 20 Physical Damage to Attacks','14% increased Attack Speed'),
            ('Amulets','Amber Amulet','+48 to Spirit','+3 to Level of all Projectile Skills')]:
            with self.subTest(cls=cls):
                r=item('{ Prefix Modifier (Tier: 1) }\n'+first+'\n{ Suffix Modifier (Tier: 1) }\n'+last,base,cls)
                self.assertEqual(r.verdict,'Keep')
                self.assertEqual(r.steps[0][0],'Regal Orb')

    def test_filter(self):
        for base,expected in [('Hardleather Coat','Skip crafting'),('Rambler Jacket','Keep base'),('No such base','Review')]:
            r=appraise('Item Class: Body Armours\nRarity: Normal\n'+base+'\n--------\nItem Level: 82')
            self.assertEqual(r.verdict,expected)
        self.assertEqual(appraise(SAMPLES[0].replace('Rarity: Magic','Rarity: Unique')).verdict,'Excluded')
        self.assertEqual(item('35% increased Movement Speed','Drakeskin Boots','Boots').verdict,'Consider augmenting')
        self.assertEqual(item('35% increased Movement Speed\n--------\nCorrupted','Drakeskin Boots','Boots').steps,[])
        self.assertEqual(item('30% increased Movement Speed','Drakeskin Boots','Boots').mods[0].tier,2)
