from unittest import TestCase
import re
from touchstone.appraisal import engine
from touchstone.appraisal import evidence
from touchstone.appraisal import natural
from touchstone.crafting import plans
from touchstone.appraisal import profiles
from touchstone.ui import rolls
from tests.items import REGRESSION_ITEMS

HAMMER = """Item Class: Two Hand Maces
Rarity: Rare
Eagle Brand
Fanatic Greathammer
--------
Physical Damage: 92-125
Lightning Damage: 3-144 (lightning)
Critical Hit Chance: 5.00%
Attacks per Second: 1.18 (augmented)
--------
Requires: Level 78, 163 (unmet) Str
--------
Item Level: 82
--------
{ Implicit Modifier — Attack }
Strikes deal Splash Damage
--------
{ Prefix Modifier "Shocking" (Tier: 4) — Damage, Elemental, Lightning, Attack }
Adds 3(1-8) to 144(117-149) Lightning Damage
{ Suffix Modifier "of Mastery" (Tier: 6) — Attack, Speed }
12(11-13)% increased Attack Speed
{ Suffix Modifier "of the Locust" (Tier: 4) — Life, Physical, Attack }
Leeches 6.1(6-6.9)% of Physical Damage as Life
{ Suffix Modifier "of Tremors" (Tier: 2) }
13(11-20)% Surpassing chance for Slam Skills you use yourself to cause an Aftershock"""


class NaturalRollTests(TestCase):
    def test_eagle_brand(self):
        item = engine.appraise(HAMMER)
        self.assertEqual(item.action, 'Vendor')
        self.assertEqual(item.confidence, 'High')
        self.assertFalse(plans.routes(item))
        self.assertEqual([m.tier_text for m in item.mods], ['T4/10','T6/8','T4/4','T2/2'])
        self.assertIn('T2/2 aftershock chance', evidence.headline(item))
        self.assertEqual(evidence.roles(item)[-1][0], 'Low tier')
        self.assertFalse(item.mods[-1].strong)
        top = engine.appraise(HAMMER.replace('of Tremors','of the Earthquake')
                              .replace('Tier: 2','Tier: 1').replace('13(11-20)','30(21-30)'))
        self.assertTrue(top.mods[-1].strong)
        self.assertEqual(top.mods[-1].tier_text, 'T1/2')
        self.assertEqual(top.action, 'Vendor')  # No supporting damage

    def test_unknown_stays_safe(self):
        for text in [HAMMER.replace('Aftershock','Mystery'),
                     HAMMER.replace('of Tremors','of Unknown'),
                     HAMMER.replace(' (Tier: 2)','')]:
            self.assertEqual(engine.appraise(text).action,'Review')
        self.assertEqual(engine.appraise(HAMMER.replace(' "of Tremors"','')).action,'Vendor')

    def test_relative_tiers_and_combos(self):
        ring = engine.appraise(REGRESSION_ITEMS[5])
        self.assertEqual(ring.mods[-1].tier_text,'T2/5')
        self.assertTrue(ring.mods[-1].strong)
        old = engine.appraise(REGRESSION_ITEMS[11])
        self.assertEqual(old.mods[3].tier_text,'T2/3')
        self.assertFalse(old.mods[3].strong)
        self.assertTrue(old.mods[3].useful)
        self.assertEqual(old.action,'Price-check')
        self.assertEqual(engine.appraise(REGRESSION_ITEMS[3]).action,'Price-check')
        self.assertEqual(engine.appraise(REGRESSION_ITEMS[13]).action,'Craft')

    def test_split_exclusion_groups(self):
        wand = engine.appraise(REGRESSION_ITEMS[6])
        self.assertEqual(wand.mods[0].tier_text,'T1/3')
        choices = rolls.lookup(wand,'Prefix')
        fire = next(row for row in choices if 'Level of all Fire Spell Skills' in row[2])
        self.assertEqual((fire[0],len(fire[3])), ('Blocked',4))
        self.assertEqual(sum(row[0]=='Occupied' for row in choices),1)

    def test_hybrid_and_crossbow(self):
        raw = """Item Class: Helmets
Rarity: Rare
Oblivion Brow
Gladiatorial Helm
--------
Armour: 387
Evasion Rating: 347
--------
Item Level: 80
--------
{ Prefix Modifier "Minotaur's" (Tier: 2) }
35(33-38)% increased Armour and Evasion
+31(27-32) to maximum Mana"""
        item = engine.appraise(raw)
        self.assertEqual(len(item.mods),1)
        self.assertEqual(profiles.tag(item.mods[0].group),'defence')
        self.assertEqual(item.mods[0].tier_text,'T2/6')
        bolt = engine.appraise("""Item Class: Crossbows
Rarity: Magic
Crossbow of Shelling
--------
Item Level: 55
--------
{ Suffix Modifier "of Shelling" (Tier: 2) }
Loads an additional bolt""").mods[0]
        self.assertTrue(bolt.bottom)
        self.assertEqual(bolt.tier_text,'T2/2')

    def test_entire_snapshot(self):
        # Exercise every recorded description as English advanced clipboard text.
        tested = 0
        for key,table in natural.POOLS.items():
            r = engine.Result()
            r.cls = key.replace('_',' ')
            if key.split('_')[-1] in ('str','dex','int'):
                r.cls = re.split('_(?:str|dex|int)',key)[0].replace('_',' ')
                r.core = [key.replace('_',' ')]
            if r.cls not in profiles.CLASSES:
                r.base,r.cls = r.cls,'Jewels'
            r.profile = profiles.CLASSES[r.cls]
            self.assertEqual(natural.key_for(r),key)
            for (s,ids,shape),rows in natural.families(key).items():
                side = 'Prefix' if s=='P' else 'Suffix'
                for tier,(_,name,desc) in enumerate(rows,1):
                    head = '{ '+side+' Modifier "'+name+'" (Tier: '+str(tier)+') }'
                    body = re.sub(r'\(([\d.]+)[–—-][\d.]+\)',r'\1\g<0>',desc).split(' / ')
                    m = engine.modifier(head,body,r.cls,100,False)
                    natural.identify(r,m)
                    self.assertNotEqual(m.group,'?',(key,name,desc))
                    self.assertEqual((m.side,m.pool_ids,m.tier_count),(side,ids,len(rows)),(key,name,desc))
                    tested += 1
        self.assertEqual(tested,sum(map(len,natural.POOLS.values())))

