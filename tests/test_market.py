from tests.items import SWORD, SPECIAL
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from touchstone.ui import app
from touchstone.services import marketcheck as market


class MarketTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name)/'trade.sqlite'
        self.now = 100
        self.calls = []
        self.body = market.query('Molten Shortsword','Rare','79',[])
        self.answers = [
            (200,{},json.dumps(dict(id='code',total=14,result=[str(x) for x in range(14)]))),
            (200,{},json.dumps({'result':[None,dict(item=dict(name='Example',ilvl=80,craftedMods=[{'description':'speed'}]),
              listing=dict(account={'name':'PRIVATE'},price=dict(currency='divine',amount=3)))]}))]

    def send(self,url,data):
        self.calls.append((url,data))
        return self.answers.pop(0)

    def check(self, league='Test League'):
        return market.check(league,self.body,self.db,self.send,lambda:self.now)

    def test_batch_and_shared_cache(self):
        result, cached = self.check()
        self.assertFalse(cached)
        self.assertEqual(self.calls[0][0],market.API+'search/Test%20League')
        self.assertEqual(self.calls[1],(market.API+'fetch/0,1,2,3,4,5,6,7,8,9?query=code',None))
        self.assertEqual(result['rows'][0]['price'],'3 divine')
        self.assertNotIn('PRIVATE',str(result))
        self.assertEqual(result['rows'][0]['mods'],['speed'])
        self.assertTrue(self.check()[1])
        with self.assertRaisesRegex(market.TradeError,'Cooldown'):
            self.check('Other')
        self.assertEqual(len(self.calls),2)
        self.now += 181
        self.answers = [(200,{},'{"id":"abc","total":0,"result":[]}')]
        self.assertFalse(self.check()[1])
        self.assertEqual(len(self.calls),3)

    def test_429_fetch(self):
        self.answers[1] = (429,{'Retry-After':'210'},'')
        with self.assertRaisesRegex(market.TradeError,'429'):
            self.check()
        self.now += 200
        with self.assertRaisesRegex(market.TradeError,'Cooldown'):
            self.check('Another')
        self.assertEqual(len(self.calls),2)

    def test_server_windows(self):
        h = {'X-Rate-Limit-Rules':'Ip, Account','X-Rate-Limit-IP':'5:10:30,30:120:60',
             'X-Rate-Limit-IP-State':'2:10:0,30:120:0','X-Rate-Limit-Account':'10:5:20',
             'X-Rate-Limit-Account-State':'2:5:45'}
        self.answers[0] = (200,h,self.answers[0][2])
        with self.assertRaisesRegex(market.TradeError,'121s'):
            self.check()
        self.assertEqual(len(self.calls),1)
        self.assertEqual(market.cooldown(429,{'Retry-After':'Thu, 01 Jan 1970 00:05:00 GMT'},100),201)

    def test_concurrent_editions(self):
        def nested(url,data):
            with self.assertRaisesRegex(market.TradeError,'busy'):
                self.check()
            return self.send(url,data)
        market.check('Test',self.body,self.db,nested,lambda:self.now)
        self.assertEqual(len(self.calls),2)

    def test_no_retry(self):
        self.answers = [(403,{},'')]
        with self.assertRaisesRegex(market.TradeError,'denied'):
            self.check()
        self.assertEqual(len(self.calls),1)

    def test_stat_preview(self):
        rows = market.options(app.appraise(SWORD))
        self.assertIn('explicit.stat_2375316951',rows[1][1])
        self.assertEqual(rows[1][2],'55')
        spirit = next(x for x in market.options(app.appraise(SPECIAL[0])) if 'Spirit' in x[0])
        self.assertIn('desecrated.stat_3981240776',spirit[1])
        q = market.query('Amber Amulet','Rare','',[(spirit[1],'40')])['query']
        self.assertEqual(q['stats'][0]['filters'][0]['value'],{'min':40})
        self.assertNotIn('ilvl',q['filters']['type_filters']['filters'])
        with self.assertRaises(market.TradeError):
            market.query('X','Rare','',[(['stat'],'NaN')])

    def test_solar_amulet_spirit_and_projectile_search(self):
        item=app.appraise("""Item Class: Amulets
Rarity: Magic
Countess' Solar Amulet of the Sharpshooter
--------
Item Level: 82
--------
{ Prefix Modifier "Countess'" (Tier: 1) }
+50(47-50) to Spirit
{ Suffix Modifier "of the Sharpshooter" (Tier: 1) }
+3 to Level of all Projectile Skills""")
        selected=[(ids,low) for _,ids,low,_ in market.options(item)]
        q=market.query(item.base,item.rarity,str(item.level),selected)['query']
        self.assertEqual(q['type'],'Solar Amulet')
        self.assertEqual(q['filters']['type_filters']['filters']['ilvl'],{'min':82})
        spirit,projectile=q['stats']
        for group,number,minimum,sources in (
                (spirit,'3981240776',45,['explicit','fractured','desecrated','crafted']),
                (projectile,'1202301673',3,['explicit','fractured','desecrated'])):
            self.assertEqual(group['value'],{'min':1})
            self.assertEqual(group['filters'],[{'id':f'{kind}.stat_{number}','value':{'min':minimum}}
                                               for kind in sources])
        self.assertIn('explicit.stat_2704225257',market.mapping()['*','# to spirit'])

    def test_gold_ring_target(self):
        names=['# to maximum life','# to maximum mana','adds # to # physical damage to attacks',
               '# to dexterity','#% to cold resistance','#% to lightning resistance']
        values=[131,165,23,33,20,41]
        rows=[(market.mapping()['*',s],str(low)) for s,low in zip(names,values)]
        groups=market.query('Gold Ring','Rare','',rows)['query']['stats']
        broad=market.query('Gold Ring','Rare','',rows,any_ring=True)['query']
        self.assertNotIn('type',broad)
        self.assertEqual(broad['filters']['type_filters']['filters']['category']['option'],'accessory.ring')
        self.assertEqual(broad['stats'],groups)
        self.assertEqual(len(groups),1)
        self.assertEqual(groups[0]['type'],'and')
        self.assertEqual([f['value']['min'] for f in groups[0]['filters']],values)
        self.assertTrue(all(f['id'].startswith('explicit.') for f in groups[0]['filters']))

    def test_compact_special_sources_and_maximum(self):
        item=app.appraise(SPECIAL[0])
        rows=[(ids,'1','50') for _,ids,_,_ in market.options(item) if ids]
        groups=market.query(item.base,'Rare','',rows)['query']['stats']
        filters=[f for g in groups for f in g['filters']]
        self.assertIn('desecrated.stat_3981240776',[f['id'] for f in filters])
        self.assertTrue(any(f['id'].startswith('fractured.') for f in filters))
        self.assertTrue(all(f['value']['max']==50 for f in filters))

    def test_five_second_wait(self):
        self.check()
        self.now+=4
        with self.assertRaisesRegex(market.TradeError,'Cooldown'):
            self.check('Other')
        self.now+=1
        self.answers=[(200,{},'{"id":"abc","total":0,"result":[]}')]
        self.assertFalse(self.check('Other')[1])

    def test_bounds(self):
        for lo,hi,bounds in [('10','41.5',{'min':10,'max':41.5}),('','39',{'max':39}),('','',{})]:
            body=market.query('Ruby Ring','Rare','', [(['a','b'],lo,hi)])
            for stat in body['query']['stats'][0]['filters']:
                self.assertEqual(stat['value'],bounds)
        for hi in ('8','NaN','-1'):
            with self.assertRaises(market.TradeError):
                market.query('Ruby Ring','Rare','', [(['stat'],'9',hi)])

    def test_comparisons(self):
        base=dict(market.stat(s) for s in ('92% increased Energy Shield','+39% to Fire Resistance',
                                            'Adds 3 to 17 Physical Damage','+20 to maximum Life'))
        self.assertEqual(market.compare('97% increased [EnergyShield|Energy Shield]',base),'↑')
        self.assertEqual(market.compare('+37% to [Resistances|Fire Resistance]',base),'↓')
        self.assertEqual(market.compare('+39% to Fire Resistance',base),'=')
        self.assertEqual(market.compare('+37% to Cold Resistance',base),'—')
        self.assertEqual(market.compare('Adds 5 to 18 Physical Damage',base),'↑')
        self.assertEqual(market.compare('Adds 4 to 16 Physical Damage',base),'=')
        self.assertEqual(market.clean('+20 to maximum [Life]'),'+20 to maximum Life')

    def test_rejection_from_http_body(self):
        from io import BytesIO
        from urllib.error import HTTPError
        raw = b'{"error":{"code":2,"message":"Invalid stat filter"}}'
        with patch.object(market.request,'build_opener') as opener:
            opener.return_value.open.side_effect=HTTPError(market.API,400,'Bad Request',{},BytesIO(raw))
            self.answers=[market.send(market.API,b'{}')]
        self.body=market.query('Solar Amulet','Magic','82',[(['explicit.stat_2704225257'],'45')])
        with self.assertRaises(market.TradeError) as caught:
            self.check()
        self.assertIn('rejected',caught.exception.heading)
        self.assertIn('Invalid stat filter',caught.exception.hint)
        self.assertIn('one at a time',caught.exception.hint)
        self.assertEqual(len(self.calls),1)
        self.assertEqual(market.remaining(self.db,lambda:self.now),5)

    def test_unexplained_rejection(self):
        self.answers=[(400,{},b'<html>internal data</html>')]
        with self.assertRaises(market.TradeError) as caught:
            self.check()
        self.assertIn('match count is unknown',caught.exception.hint)
        self.assertNotIn('internal',caught.exception.hint)

    def test_connection_timeout(self):
        with patch.object(self,'send',side_effect=market.error.URLError(TimeoutError())):
            with self.assertRaisesRegex(market.TradeError,'timed out'):
                self.check()
        self.assertEqual(market.remaining(self.db,lambda:self.now),60)

    def test_missing_result_is_not_empty(self):
        self.answers=[(200,{},'{"id":"code"}')]
        with self.assertRaisesRegex(market.TradeError,'Unexpected'):
            self.check()

    def test_http_and_deadline(self):
        clock=lambda:self.now
        self.assertEqual(market.remaining(self.db,clock),0)
        self.answers[1]=(404,{},'')
        with self.assertRaisesRegex(market.TradeError,'Listing fetch   HTTP 404') as caught:
            self.check()
        self.assertIn('14 matched',caught.exception.hint)
        self.assertTrue(caught.exception.url.endswith('/code'))
        self.assertEqual(market.remaining(self.db,clock),5)
        self.now+=5
        self.answers=[(440,{'Retry-After':'22'},'')]
        with self.assertRaisesRegex(market.TradeError,'Search   HTTP 440'):
            self.check()
        self.assertEqual(market.remaining(self.db,clock),23)
        self.now+=24
        self.assertEqual(market.remaining(self.db,clock),0)
        self.assertEqual(len(self.calls),3)

    @patch.object(market,'remaining',return_value=9)
    @patch.object(market,'check')
    def test_quick_link_and_cards(self,check,remaining):
        root=app.tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        with patch('sys.argv',['test','--smoke']):
            a=app.App(root)
            a.show(app.EXAMPLES[8],True)
            self.assertEqual(a.title['text'],'Price-check')
            self.assertTrue(a.quick_market.winfo_manager())
            a.quick_market.invoke()
            panel=a.comparison
            panel.win.attributes('-alpha',0)
            root.update()
            self.assertEqual(panel.search['text'],'Search in 9s')
            remaining.return_value=0
            panel.countdown()
            self.assertEqual(panel.search['state'],'normal')
            self.assertEqual(panel.rarity['style'],'Guide.TCombobox')
            panel.kind='Rare'
            panel.base_name='Amethyst Ring'
            record=dict(name='Example',level=82,date='2026-12-30',price='5 chaos',corrupted=False,
                        mods=['+37% to [Resistances|Fire Resistance]'])
            panel.reply.put((dict(rows=[record,record],total=2,url='https://example.com',at=100),True))
            panel.finish()
            root.update()
            text=panel.out.get('1.0','end')
            self.assertIn('↓  +37(36–40)% to Fire Resistance',text)
            self.assertIn('Suffix',text)
            self.assertIn('~T 2',text)
            self.assertIn('Listed 2026-12-30',text)
            self.assertNotIn('Last search',text)
            self.assertEqual(len(panel.results.winfo_children()),2)
            panel.clear()
            panel.reply.put(market.http_failure(400,b'',False,True))
            panel.finish()
            self.assertIn('Search rejected',panel.status['text'])
            self.assertFalse(panel.link.winfo_manager())
            self.assertIn('Uncheck',panel.results.winfo_children()[0]['text'])
            panel.clear()
            panel.reply.put((dict(rows=[],total=0,url='https://example.com',at=100),False))
            panel.finish()
            self.assertEqual(panel.status['text'],'No matches')
            self.assertFalse(panel.any_ring.get())
            toggle=next(w for w in panel.base.master.winfo_children()
                        if isinstance(w,app.tk.Checkbutton) and w['text']=='Any ring')
            toggle.invoke()
            self.assertTrue(panel.any_ring.get())
            self.assertEqual(panel.base['state'],'disabled')
            toggle.invoke()
            self.assertEqual(panel.base['state'],'normal')
            self.assertIn('succeeded',panel.results.winfo_children()[0]['text'])
            a.show(app.EXAMPLES[3],True)
            self.assertFalse(a.quick_market.winfo_manager())
            check.assert_not_called()


    @patch.object(market,'remaining',return_value=0)
    @patch.object(market,'check')
    def test_toggle_affixes(self,check,remaining):
        root=app.tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['test','--smoke']):
            view=app.App(root)
            view.show(app.EXAMPLES[8],True)
            view.market_button.invoke()
            panel=view.comparison
            self.assertGreater(len(panel.filters),1)
            first,_,low,high=panel.filters[0]
            high.insert(0,'99')
            minimum=low.get()
            first.set(False)
            self.assertEqual(panel.toggle_all['text'],'Select all')
            panel.toggle_all.invoke()
            self.assertTrue(all(on.get() for on,*_ in panel.filters))
            self.assertEqual(panel.toggle_all['text'],'Deselect all')
            panel.toggle_all.invoke()
            self.assertFalse(any(on.get() for on,*_ in panel.filters))
            self.assertEqual(panel.toggle_all['text'],'Select all')
            self.assertEqual((low.get(),high.get()),(minimum,'99'))
            self.assertIn('item details only',panel.scope['text'])
            check.assert_not_called()

    @patch.object(market,'remaining',return_value=0)
    def test_preview_requires_click(self,remaining):
        root = app.tk.Tk()
        root.withdraw()
        self.addCleanup(root.destroy)
        with patch('sys.argv',['test','--smoke']), patch.object(market,'check') as mock:
            view = app.App(root)
            for raw in app.EXAMPLES:
                view.show(raw,True)
                view.market_button.invoke()
                root.update_idletasks()
                self.assertIs(view.comparison.item,view.item)
            panel = view.comparison
            view.show(SWORD,True)
            self.assertIsNot(panel.item,view.item)
            mock.assert_not_called()
            mock.return_value = (dict(total=1,at=100,url='https://example.com',
                                 rows=[dict(name='Demo',price='1 divine',level=82,date='today',
                                            corrupted=False,mods=['Speed'])]),False)
            with patch.object(panel.win, 'after'):
                panel.search.invoke()
            end = time.monotonic()+3
            while panel.busy and time.monotonic()<end:
                time.sleep(0.01)
                if not panel.reply.empty():
                    panel.finish()
            mock.assert_called_once()
            self.assertIn('1 divine',panel.out.get('1.0','end'))

