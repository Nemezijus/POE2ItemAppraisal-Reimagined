from unittest import TestCase
from unittest.mock import patch
import tkinter as tk

from touchstone.ui.app import App, EXAMPLES


class EquipmentLayout(TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.attributes('-alpha',0)
        with patch('sys.argv',['app.py','--smoke']):
            self.a=App(self.root)
        self.root.update()

    def test_controls(self):
        a=self.a
        buttons=(a.watchbtn,a.pastebtn,a.pinbtn)
        def dims():
            return [(b.winfo_width(),b.winfo_height(),b.winfo_rooty()) for b in buttons]
        initial=dims()
        self.assertEqual(len(set(initial)),1)
        self.assertEqual(len({b['bg'] for b in buttons}),1)
        self.assertLess(initial[0][2],a.section.winfo_rooty())
        for b in (a.watchbtn,a.pinbtn):
            label,bg=b['text'],b['bg']
            b.invoke()
            self.root.update()
            self.assertNotEqual(b['text'],label)
            self.assertNotEqual(b['bg'],bg)
            self.assertEqual(initial,dims())
            b.invoke()
            self.assertEqual((b['text'],b['bg']),(label,bg))

    def test_gallery_and_resize(self):
        a=self.a
        for size in ('910x1080','746x620','860x835'):
            self.root.geometry(size)
            self.root.update()
            self.assertAlmostEqual(a.sheet.winfo_y(),a.area.winfo_height()/3,delta=1)
            self.assertEqual(a.sheet['bg'],self.root['bg'])
            bounds=[a.sheet.coords(b) for b,_ in a.sheet.tiles]
            self.assertEqual(len(bounds),4)
            self.assertEqual(len({p[0] for p in bounds}),2)
            self.assertEqual(len({p[1] for p in bounds}),2)
            self.assertLess(bounds[0][3],bounds[2][1])
        a.select('Rates')
        a.select('Equipment')
        self.root.update()
        left,top,*_=a.sheet.coords(a.sheet.tiles[0][0])
        a.sheet.event_generate('<Button-1>',x=int(left+10),y=int(top+10))
        self.root.update()
        self.assertEqual(a.raw,EXAMPLES[5])
        self.assertEqual(len(a.sheet.hitboxes),2)
        self.assertTrue(a.card.winfo_ismapped())

    def test_label_order(self):
        a=self.a
        a.show(EXAMPLES[8].replace('Item Level: 82','Requires: Level 66\n--------\nItem Level: 82'))
        self.root.update()
        labels=[a.sheet.itemcget(i,'text') for i in a.sheet.find_all() if a.sheet.type(i)=='text']
        ix=[labels.index(s) for s in ['Night Spiral','Amethyst Ring','Ring','Item Level: 82',
                                      '+10% to Chaos Resistance','Prefix','Suffix']]
        self.assertEqual(ix,sorted(ix))
        self.assertFalse(any('Requires:' in s for s in labels))
        self.assertEqual(len(a.sheet.details),6)

