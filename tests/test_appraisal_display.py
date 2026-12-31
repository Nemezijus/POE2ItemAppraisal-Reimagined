from pathlib import Path
import tkinter as tk
from unittest import TestCase
from unittest.mock import patch

from touchstone.appraisal import equipped
from touchstone.appraisal.engine import appraise
from touchstone.crafting.plans import routes
from touchstone.services.icons import lookup
from touchstone.ui.app import App, EXAMPLES
from touchstone.ui.card import tier_parts
from touchstone.ui.reading import build_fit, popular_pairs

ITEMS=(Path(__file__).parent/'fixtures'/'quality.txt').read_text(encoding='utf-8-sig').strip().split('\n\n')


class ItemRecognition(TestCase):
    def test_quality_and_sockets(self):
        for text,base,rank,count in zip(ITEMS,['Zenith Vestments','Lavish Crown','Overclad Armour'],'CDB',[0,1,5]):
            for raw in (text,text.replace('Item Level:', 'Sockets: S S\n--------\nItem Level:')):
                with self.subTest(base=base):
                    r=appraise(raw)
                    self.assertEqual((r.base,r.rank,r.action),(base,rank,'Vendor'))
                    self.assertEqual(len(r.mods),count)
                    self.assertFalse(r.restricted)
                    self.assertFalse(routes(r))
        self.assertEqual(appraise(ITEMS[2]).mods[0].group,'mixed flat and increased defence')
        self.assertEqual(appraise(ITEMS[1]).mods[0].states,())
        self.assertEqual(appraise(ITEMS[1]).mods[0].tier_count,5)

    def test_restrictions(self):
        for text in [ITEMS[1]+'\n--------\nSanctified Item',
                     ITEMS[1].replace('Prefix Modifier','Sanctified Prefix Modifier')]:
            r=appraise(text)
            self.assertIn('Sanctified',r.states)
            self.assertTrue(r.restricted)
            self.assertFalse(routes(r))

    def test_ring_pairs(self):
        r=appraise(EXAMPLES[8])
        pairs=popular_pairs(r.equipped)
        self.assertGreater(len(pairs),1)
        key,stat=pairs[0]
        self.assertEqual(key,'P# to maximum life|S#% to fire resistance')
        self.assertIn(('Tactician',26,74),build_fit(r.equipped.pool,stat))
        for name in equipped.DB['classes']:
            self.assertTrue(lookup('Ascendancy/'+name))

    @patch('sys.argv',['app.py','--smoke'])
    def test_card_and_details(self):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        a=App(root)
        for i in [3,4,8]:
            a.show(EXAMPLES[i],True)
            root.update()
            self.assertEqual(a.more['text'],'See why')
            self.assertNotIn('DEMO',a.badge['text'])
            self.assertNotIn('DEMO',a.output('Verdict'))
            labels=[a.sheet.itemcget(k,'text') for k in a.sheet.find_all() if a.sheet.type(k)=='text']
            self.assertIn(a.item.rank,labels)
            for part in tier_parts(a.item.mods[0]):self.assertIn(part,labels)
            win=a.explain()
            t=next(c for c in win.winfo_children() if isinstance(c,tk.Text))
            text=t.get('1.0','end')
            self.assertTrue(text.startswith(a.item.action+'\nReasoning\n'))
            self.assertNotIn('APPRAISAL NOTES',text)
            self.assertNotIn('iLvl',text)
            if i==3:
                self.assertNotIn('Rolls on this item',text)
                self.assertNotIn('Why these rolls matter',text)
            if i==4:self.assertTrue(t.tag_ranges('valuable'))
            if i==8:
                self.assertTrue(t.tag_ranges('weak'))
                self.assertIn('Popular combinations',text)
                self.assertIn('Combination 1',text)
                self.assertIn('Combination 2',text)
                self.assertEqual(t.tag_cget('section','justify'),'center')
                self.assertFalse(t.tag_cget('weak','foreground'))
                self.assertTrue(t.tag_cget('weak','background'))
                self.assertIn('Builds that use it',text)
                self.assertIn('Tactician\t26/74',text)
            win.destroy()

