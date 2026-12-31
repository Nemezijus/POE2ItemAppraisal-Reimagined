from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
import time
from touchstone.services import prices
from touchstone.ui.app import App
from tests.items import BOW
from tests.test_guide import BLUE, FIRST, SECOND, MISS

class Journey(TestCase):
    def setUp(self):
        root=self.root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        with patch('sys.argv',['app.py','--smoke']):
            self.app=a=App(root)
        root.geometry('600x620')
        a.snapshot={'rates':{k:1.0 for k in prices.IDS},'hour':time.time()}
        a.show(BLUE)
        a.select('Craft plans')

    def test_compare_and_focus(self):
        a=self.app
        self.assertFalse(a.card.winfo_manager())
        self.assertNotIn('2a   ',a.output('View'))
        next(b for b in a.plans.widgets if b['text']=='Start Premium').invoke()
        a.show(FIRST)
        with patch("sys.argv",["app.py","--smoke"]): self.root.update()
        self.assertIn('2a   ',a.output('View'))
        self.assertNotIn('Preserved Rib',a.output('View'))
        for term in ('UP NEXT','This step','Remaining including','Stop if'):
            pos=a.text.search(term,'1.0')
            self.assertTrue(pos)
            if self.root.tk.call('tk','scaling')<1.5:
                self.assertIsNotNone(a.text.dlineinfo(pos),term)
        a.select('Equipment')
        self.assertTrue(a.card.winfo_manager())

    def test_pause(self):
        a=self.app
        a.pin_route('Premium')
        for raw in (FIRST,SECOND,MISS):
            a.show(raw)
        self.assertIn('Review the last roll',a.output('View'))
        self.assertNotIn('UP NEXT',a.output('View'))
        a.show(BOW)
        self.assertIn('Do not spend again',a.output('View'))
        self.assertNotIn('UP NEXT',a.output('View'))

    def test_budget_and_missing_prices(self):
        a=self.app
        a.plans.limit=.5
        a.pin_route('Premium')
        self.assertIn('Over your remaining limit',a.output('View'))
        self.assertNotIn('UP NEXT',a.output('View'))
        a.snapshot={}
        a.populate()
        self.assertIn('Check missing prices',a.output('View'))
        self.assertNotIn('UP NEXT',a.output('View'))

