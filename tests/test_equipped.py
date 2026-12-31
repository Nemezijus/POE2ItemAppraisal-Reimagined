from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
import tempfile
from pathlib import Path
from touchstone.appraisal import equipped as e
from touchstone.ui.app import App
from tests.items import JEWELLERY, SPECIAL, TOPAZ, DROPS
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes
from touchstone.crafting.guide import Session

def mod(side,tier,text):
    return f'{{ {side} Modifier (Tier: {tier}) }}\n{text}'

def magic(cls,base,*effects):
    return f'Item Class: {cls}\nRarity: Magic\n{base}\n--------\nItem Level: 82\n--------\n'+'\n'.join(effects)

def rare(raw):
    return raw.replace('Rarity: Magic','Rarity: Rare\nDawn Song')

speed=mod('Prefix',1,'35% increased Movement Speed')
cold=mod('Suffix',2,'+39% to Cold Resistance')
spirit=mod('Prefix',1,'+48 to Spirit')
levels=mod('Suffix',1,'+3 to Level of all Projectile Skills')
boot=magic('Boots','Sekhema Sandals',speed,cold)
amulet=magic('Amulets','Gold Amulet',mod('Prefix',1,'+111 to maximum Life'),levels)
first=rare(amulet)+'\n'+mod('Suffix',3,'+34% to Fire Resistance')
second=first+'\n'+spirit

class Equipped(TestCase):
    def test_counts(self):
        self.assertEqual(len(e.DB['classes']),27)
        self.assertEqual(e.DB['characters'],2700)
        s=appraise(JEWELLERY[1]).equipped
        self.assertEqual((s.stat['n'],s.pool['n'],s.stat['high']),(369,2120,334))
        self.assertEqual(s.stat['by']['Infiltrator'],86)
        self.assertEqual(e.POOLS['Rings']['n'],2411)
        self.assertEqual(e.POOLS['Bows']['n'],156)
        self.assertEqual(e.POOLS['Bows@II']['n'],125)

    def test_preservation(self):
        for raw in [boot,JEWELLERY[1],second,magic('Amulets','Gold Amulet',levels),SPECIAL[0]]:
            r=appraise(raw)
            self.assertTrue(r.equipped and r.equipped.high,raw)
            self.assertNotEqual(r.action,'Vendor')
        for raw in [TOPAZ,DROPS[0],DROPS[1],JEWELLERY[0],boot.replace('82','65'),boot.replace('Tier: 1','Tier: 6')]:
            r=appraise(raw)
            self.assertFalse(r.equipped and r.equipped.high,raw)
        self.assertFalse(routes(appraise(SPECIAL[0])))
        self.assertFalse(routes(appraise(second+'\n--------\nCorrupted')))
        self.assertFalse(e.supported({'n':19},{'plain':15,'high':10}))
        self.assertFalse(e.supported({'n':100},{'plain':9,'high':20}))

    def test_available_targets(self):
        r=appraise(boot)
        self.assertEqual(e.pool_key(r),'Boots_int')
        self.assertIn('Max ES',e.guidance(r,'Prefix',True))
        self.assertFalse(e.guidance(r,'Prefix',True,100))
        self.assertNotIn('movement speed',e.guidance(r,'Prefix',True))
        self.assertFalse(e.guidance(r,'Suffix'))
        self.assertFalse(e.guidance(appraise(second+'\n'+mod('Suffix',1,'+32 to Dexterity')),'Suffix'))

    def test_pivot_and_replay(self):
        s=Session(appraise(amulet),amulet,'Premium')
        for raw in [first,second]:
            self.assertTrue(s.accept(appraise(raw),raw),s.alert)
        self.assertIn('Spirit',e.pivot(s.history[-2][0],s.current))
        self.assertIn('369/2120',s.current.equipped.brief())
        s.branch('Suffix')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'session.json'
            s.save(path)
            replay=Session.load(path)
            self.assertEqual(s.blocks,replay.blocks)
            self.assertEqual(s.current.equipped.match,replay.current.equipped.match)
        s.undo()
        self.assertNotIn('Spirit',s.current.equipped.brief())

    def test_ui(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        with patch('sys.argv',['app.py','--smoke']):
            a=App(root)
        a.show(boot)
        self.assertIn('HIGH VALUE BASE',a.badge.cget('text'))
        a.show(JEWELLERY[1])
        self.assertIn('369/2120',a.output('Verdict'))
        a.select('Roll guide')
        a.ascendancy.set('Infiltrator')
        a.populate()
        self.assertIn('86/96',a.output('View'))
        a.show(amulet)
        a.plans.reference=1  # Select the observed cold-resistance target.
        a.pin_route('Premium')
        self.assertEqual(a.session.blocks[0][0][0],'Greater Essence of Thawing')
        a.show(first.replace('Fire Resistance','Cold Resistance'))
        a.show(second.replace('Fire Resistance','Cold Resistance'))
        self.assertIn('HIGH VALUE',a.output('Verdict'))
        self.assertIn('Pivot option',a.output('View'))
        self.assertTrue(any('Pivot · finish' in w.cget('text') for w in a.plans.widgets))

