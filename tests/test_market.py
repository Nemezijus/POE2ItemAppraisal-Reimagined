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

    def test_preview_requires_click(self):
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

