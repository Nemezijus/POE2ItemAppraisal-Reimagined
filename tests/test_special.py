from unittest import TestCase
import tkinter as tk
from tests.items import SPECIAL
from touchstone.ui.app import Card
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes

class Equipment(TestCase):
    def test_corrupted_blood_is_not_item_corruption(self):
        raw="""Item Class: Daggers
Rarity: Magic
Conqueror's Ritual Dagger of the Jaguar
--------
Physical Damage: 31-83 (augmented)
Critical Hit Chance: 16.00%
Attacks per Second: 1.70
--------
Requires: Level 78, 100 (unmet) Dex, 80 Int
--------
Item Level: 81
--------
{ Implicit Modifier }
Ambushing Hits with this Weapon inflict Corrupted Blood on
Hit equal to 32(21-37)% of Damage dealt
--------
{ Prefix Modifier "Conqueror's" (Tier: 3) — Damage, Physical, Attack }
56(55-64)% increased Physical Damage
+136(124-149) to Accuracy Rating
{ Suffix Modifier "of the Jaguar" (Tier: 2) — Attribute }
+29(28-30) to Dexterity"""
        item=appraise(raw)
        self.assertFalse(item.restricted)
        self.assertNotIn('Corrupted',item.states)
        self.assertIn('Corrupted Blood',item.extras[0])
        self.assertEqual([m.tier for m in item.mods],[3,2])
        for marked in (raw+'\n--------\nCorrupted',raw+'\n--------\nCorrupted Item',
                       raw.replace('Implicit Modifier','Corrupted Implicit Modifier'),
                       raw.replace('Implicit Modifier','Corruption Enhancement')):
            result=appraise(marked)
            self.assertIn('Corrupted',result.states)
            self.assertTrue(result.restricted)
            self.assertFalse(routes(result))

    def test_locket(self):
        r=appraise(SPECIAL[0])
        self.assertEqual((r.verdict,r.level,len(r.extras)),('Price-check',81,2))
        self.assertEqual([m.side for m in r.mods],['Prefix']*3+['Suffix']*3)
        self.assertEqual([m.tier for m in r.mods],[4,1,3,2,1,1])
        self.assertEqual([m.states for m in r.mods[:3]],[('Fractured',),('Fractured',),('Desecrated',)])
        self.assertEqual(r.states,('Fractured','Desecrated'))
        self.assertFalse(routes(r))

    def test_sanctified(self):
        raw=SPECIAL[0].replace('Fractured Item','Sanctified').replace('Suffix Modifier','Sanctified Suffix Modifier')
        r=appraise(raw)
        self.assertIn('Sanctified',r.states)
        self.assertEqual(r.mods[-1].states,('Sanctified',))
        self.assertEqual(len(r.mods),6)
        self.assertFalse(routes(r))
        r=appraise(SPECIAL[2]+'\n--------\nSanctified Item')
        self.assertTrue(r.restricted)
        self.assertFalse(routes(r))

    def test_talisman(self):
        r=appraise(SPECIAL[1])
        self.assertEqual(r.verdict,'Vendor')
        self.assertEqual(r.mods[1].group,'on-kill recovery')
        self.assertFalse(routes(r))

    def test_cap(self):
        for kind in ('Minion','Spell','Trap','Melee','Projectile'):
            r=appraise(SPECIAL[2].replace('Minion',kind))
            self.assertEqual(r.mods[0].tier,1)
            self.assertEqual(r.verdict,'Consider augmenting')
            self.assertIn('prefix',r.reasons[0])
            self.assertIn('Budget',routes(r))
        r=appraise(SPECIAL[2].replace('+3','+4'))
        self.assertFalse(r.mods[0].peak)
        self.assertFalse(routes(r))
        r=appraise(SPECIAL[2].replace('+3','+4').replace('Amulets','Sceptres').replace('Amber Amulet','Omen Sceptre'))
        self.assertEqual(r.mods[0].peak,'+4 minion skills')
        self.assertIn('suffix',r.reasons[0])

    def test_layout(self):
        root=tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        sheet=Card(root)
        for width in (410,715,940):
            sheet.winfo_width=lambda:width
            for i,raw in enumerate(SPECIAL):
                sheet.show(appraise(raw))
                rects=[sheet.coords(j) for j in sheet.find_all() if sheet.type(j)=='rectangle']
                self.assertEqual(len(sheet.hitboxes),6 if i==0 else 2)
                self.assertEqual(len(rects),1+len(sheet.hitboxes))
                self.assertAlmostEqual(rects[0][0]+rects[0][2],width,delta=2)
                labels=[sheet.itemcget(j,'text') for j in sheet.find_all() if sheet.type(j)=='text']
                self.assertNotIn('Slot uncertain',labels)
                self.assertEqual(labels.count('Rare only'),0)
                if i==1:
                    self.assertIn('Physical Damage: 74-124',labels)
                    self.assertIn('Sockets: S S',labels)
                if i==2:
                    self.assertIn('+   Open prefix',labels)
