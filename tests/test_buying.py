from unittest import TestCase
from unittest.mock import patch
import time
import tkinter as tk

from touchstone.appraisal import affixes, targets, equipped
from touchstone.services import marketcheck, prices
from touchstone.ui import buying, rollguide
from touchstone.ui.app import App, EXAMPLES, appraise


class BuyingTests(TestCase):
    def test_listing_tiers(self):
        for text,side,tier in [('97% increased Energy Shield','P',1),
                               ('+37% to Fire Resistance','S',2),
                               ('+41% to Fire Resistance','S',1)]:
            found,label,desc=affixes.annotate('Helmets_int',text,82)
            self.assertEqual((found,label),(side,f'~T {tier}'))
            self.assertIn('–',desc)
        self.assertEqual(affixes.annotate('Helmets_int','+41% to Fire Resistance',80)[1],'T ?')
        self.assertEqual(affixes.annotate('Helmets_int','+42% to Fire Resistance',82,(),True)[1],'T ?')
        self.assertEqual(affixes.annotate('Helmets_int','Unsupported',82)[:2],('?','T ?'))
        listing=dict(item={'extended':{'mods':{'explicit':[{'name':'of Magma','tier':'S2'}]}}},
                     listing={'price':{'currency':'chaos','amount':5}})
        meta=marketcheck.listings([listing])[0]['metadata']
        self.assertEqual(affixes.annotate('Helmets_int','+37% to Fire Resistance',82,meta)[1],'T 2')

    def test_targets(self):
        item=appraise(EXAMPLES[5])
        options=targets.targets(item)
        self.assertEqual(options[0][0],0)
        self.assertGreater(len(options),1)
        for missing,rolls in options:
            self.assertEqual(''.join(k[0] for k,_ in rolls),'PPPSSS')
            self.assertTrue(all(row[1]<=item.level for _,row in rolls))
            self.assertEqual(missing,len({equipped.effect(m) for m in item.mods}-{k for k,_ in rolls}))

    def test_presets(self):
        for category in buying.CATEGORIES:
            rows=buying.presets(category)
            self.assertTrue(rows)
            for item,_,pool,filters,_ in rows:
                self.assertIn(item.rank,('A','B'))
                self.assertEqual(item.rarity,'Magic')
                self.assertEqual(len(filters),2)
                for desc,ids,minimum,_,tier,unlock in filters:
                    self.assertTrue(ids and minimum and tier<=2 and unlock<=item.level)
                query=marketcheck.query(item.base,item.rarity,item.level,[f[1:3] for f in filters])
                self.assertEqual(len(query['query']['stats']),2)

    def test_single_price(self):
        rates={'Chaos Orb':20,'Divine Orb':260}
        self.assertEqual(prices.display_cost(1040,rates),'4 div')
        self.assertEqual(prices.display_cost(120,rates),'6 chaos')
        self.assertEqual(prices.display_cost(9,rates),'9 ex')
        self.assertEqual(prices.display_cost(0.25,rates),'0.25 ex')
        self.assertIn('Missing',prices.estimate([('unknown','')],rates))

    @patch('sys.argv',['app','--smoke'])
    @patch.object(marketcheck,'remaining',return_value=0)
    @patch.object(marketcheck,'check')
    def test_manual_search(self,check,remaining):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        app=App(root)
        app.show(EXAMPLES[5])
        current=app.item
        app.select('Craft plans')
        first=app.output('View')
        self.assertEqual(first.count('after upgrade'),4)
        self.assertNotIn('wearers',first)
        next(b for b in app.plans.widgets if b['text']=='→').invoke()
        self.assertIn('Six-affix target   2',app.output('View'))
        app.select('Base Buying')
        app.buy_type.set('Bows')
        app.populate()
        self.assertIn('Warmonger Bow',app.output('View'))
        self.assertNotIn('Chiming Staff',app.output('View'))
        app.buy_category.set('Jewellery')
        app.populate()
        root.update()
        check.assert_not_called()
        check.return_value=({'rows':[],'total':0,'at':time.time(),'url':'https://example.com'},False)
        rollguide.activate(app,next(iter(app.links))+'.0')
        panel=app.comparison
        panel.win.attributes('-alpha',0)
        end=time.monotonic()+3
        while panel.busy and time.monotonic()<end:
            root.update()
            time.sleep(.01)
        self.assertIs(app.item,current)
        check.assert_called_once()
        self.assertEqual(len(check.call_args.args[1]['query']['stats']),2)
        self.assertEqual(panel.link['state'],'normal')

