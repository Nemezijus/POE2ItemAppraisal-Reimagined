from unittest import TestCase
from unittest.mock import patch
import time
import tkinter as tk
from tempfile import TemporaryDirectory
from pathlib import Path
from touchstone.services import marketcheck, prices
from touchstone.ui.app import App
from touchstone.ui import rollguide
from touchstone.crafting.guide import Session
from touchstone.crafting import checkpoint
from tests.test_guide import BLUE,FIRST,SECOND,MISS
from tests.items import BOW


class Flow(TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.root.attributes('-alpha',0)
        self.addCleanup(self.root.destroy)
        with patch('sys.argv',['test','--smoke']):
            self.a=App(self.root)
        self.a.snapshot={'rates':{k:1 for k in prices.IDS},'hour':time.time()}
        self.a.show(BLUE)
        self.a.select('Craft plans')
        self.root.update()

    def click(self,name):
        next(b for b in self.a.plans.widgets if b['text']==name).invoke()
        self.root.update()


    def test_sidebar_scroll_and_target_bounds(self):
        a=self.a
        for tab in ['Base Buying','Craft plans','Base Buying','Rates','Craft plans']:
            a.select(tab)
            self.root.update()
            self.assertEqual(a.scroll.winfo_height(),a.area.winfo_height())
            self.assertEqual(a.scroll.winfo_y(),0)
        def button(text):
            return next(b for b in a.plans.widgets if b['text']==text)
        self.assertEqual(sum(b['text']=='Market Check' for b in a.plans.widgets),2)
        self.assertEqual(button('←')['state'],'disabled')
        self.click('←')
        self.assertEqual(a.plans.reference,0)
        self.click('→')
        self.click('→')
        self.assertEqual(button('→')['state'],'disabled')
        self.click('→')
        self.assertEqual(a.plans.reference,2)
        with patch.object(a.icons,'inline', wraps=a.icons.inline) as inline:
            a.populate()
            self.assertEqual(sum(c.args[1]=='Ancestral Tiara' for c in inline.call_args_list),2)

    def test_special_affix_backgrounds(self):
        from touchstone.ui import card
        raw=(Path(__file__).parent/'fixtures'/'special.txt').read_text(encoding='utf-8-sig').split('\n\n')[0]
        self.a.show(raw)
        self.a.select('Craft plans')
        self.root.update()
        for state in ('Fractured','Desecrated'):
            self.assertTrue(self.a.text.tag_ranges('affix'+card.STATE_COLORS[state]))

    def paste(self,raw):
        with patch.object(self.root,'clipboard_get',return_value=raw):
            self.a.pastebtn.invoke()
            self.root.update()

    @patch.object(marketcheck,'check')
    def test_controls(self,check):
        a=self.a
        self.assertIn('Possible Crafting Paths',a.output('View'))
        self.click('→')
        self.click('←')
        self.assertIn('Six-affix target   1',a.output('View'))
        with patch.object(a,'copy') as send:
            self.click('Copy Source')
            send.assert_called_with('Item')
            a.copy_menu.invoke('Copy both')
            text=send.call_args.args[1]
            self.assertIn(BLUE.strip(),text)
            self.assertIn('Target: Rare Ancestral Tiara',text)
            self.assertEqual(text.count('(aim for)'),4)
            self.assertEqual(text.count('(keep)'),2)
        [b for b in a.plans.widgets if b['text']=='Market Check'][-1].invoke()
        panel=a.comparison
        panel.win.attributes('-alpha',0)
        self.assertEqual(panel.rarity.get(),'Rare')
        self.assertEqual(panel.base.get(),'Ancestral Tiara')
        self.assertTrue(all(on.get() for on,*_ in panel.filters))
        self.assertIn('131',[lo.get() for _,_,lo,_ in panel.filters])
        check.assert_not_called()

    def test_gold_ring_target_controls_essence(self):
        raw="""Item Class: Rings
Rarity: Magic
Flaring Gold Ring of the Phantom
--------
Item Level: 82
--------
{ Prefix Modifier "Flaring" (Tier: 1) }
Adds 17 to 29 Physical Damage to Attacks
{ Suffix Modifier "of the Phantom" (Tier: 1) }
+33 to Dexterity"""
        a=self.a
        a.show(raw)
        a.select('Craft plans')
        self.root.update()
        for i,name in enumerate(('Grounding','Thawing','Thawing')):
            if i:self.click(chr(8594))
            view=a.output('View')
            self.assertNotIn('Insulation',view)
            self.assertIn('Greater Essence of '+name,view)
            self.assertIn('Guaranteed T3',view)
            self.assertIn('T1 target',view)
        self.click(chr(8592))
        self.click(chr(8592))
        self.click('Start Premium')
        self.assertEqual(a.session.blocks[0][0][0],'Greater Essence of Grounding')
        with TemporaryDirectory() as d:
            filename=Path(d)/'save.json'
            a.session.save(filename)
            self.assertEqual(Session.load(filename).blocks,a.session.blocks)

    def test_no_matching_resistance(self):
        from touchstone.crafting.plans import routes
        goal=['P# to maximum life','P# to maximum mana','P#% increased energy shield',
              'S# to strength','S# to intelligence','S#% to cold resistance']
        for steps in routes(self.a.item,goal).values():
            self.assertNotIn('Essence',str(steps))
            self.assertEqual(steps[0][0],'Omen of Sinistral Coronation')

    def test_reassess(self):
        a=self.a
        self.click('Start Premium')
        self.paste(FIRST)
        self.assertIn('The affix types match',a.output('View'))
        self.paste(SECOND)
        self.assertIn('Pivot available',a.output('View'))
        self.assertIn('Chaos resistance',a.output('View'))
        self.click('View alternative')
        self.click('Use target')
        self.assertIn('The affix types match',a.output('View'))
        with TemporaryDirectory() as d:
            filename=Path(d)/'save.json'
            a.session.save(filename)
            loaded=Session.load(filename)
            self.assertEqual(loaded.choices['goal'],a.session.choices['goal'])
        self.paste(MISS)
        self.assertIn('Pause spending',a.output('View'))
        self.assertNotIn('UP NEXT',a.output('View'))
        self.paste(BOW)
        self.assertEqual(a.session.index,3)
        self.assertTrue(a.session.alert)
        self.assertNotIn('UP NEXT',a.output('View'))

    def test_budget(self):
        self.click('Start Budget')
        self.paste(FIRST)
        self.assertIn('Stop here',self.a.output('View'))
        self.assertNotIn('UP NEXT',self.a.output('View'))
        self.a.session_action('Switch')
        self.assertEqual(self.a.session.index,1)
        self.assertEqual(self.a.session.route,'Premium')
        self.a.plans.limit=.01
        self.a.populate()
        self.assertIn('Pause spending',self.a.output('View'))

    def test_collapse_near_top(self):
        a=self.a
        a.open_rolls()
        where=next(iter(a.links))
        rollguide.activate(a,where+'.0')
        self.assertEqual(a.output('View').count('Show less'),2)
        self.assertEqual(where,next(iter(a.links)))
        rollguide.activate(a,where+'.0')
        self.assertIn('More pairs',a.output('View'))

