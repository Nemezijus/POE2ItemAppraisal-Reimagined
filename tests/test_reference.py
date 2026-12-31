from unittest import TestCase
from unittest.mock import patch
import tkinter as tk
from touchstone.ui.app import App, LIB
from tests.items import REGRESSION_ITEMS, MERCILESS
from touchstone.ui import rollguide
from touchstone.ui import rolls

class Reference(TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.attributes('-alpha',0)
        with patch('sys.argv',['app.py','--smoke']):
            self.a=App(self.root)
        self.root.geometry('600x620')

    def test_reference(self):
        a=self.a
        a.show(MERCILESS)
        a.select('Roll guide')
        self.assertIn('Adds # to # Physical Damage',a.output('View'))
        self.assertTrue(a.text.tag_ranges('guidehit'))
        rollguide.activate(a,next(iter(a.links))+'.0')
        self.assertIn('Show less',a.output('View'))
        self.assertNotIn('WHEN TO INVEST',a.output('View'))
        for cls in rollguide.TYPES:
            a.roll_class.set(cls)
            a.populate()
            self.assertIn(cls if cls!='Bows' else a.item.base,a.output('View'))
        a.select('Crafting library')
        self.assertEqual(len(a.links),2*len(set(v[0] for v in LIB.values())))
        rollguide.activate(a,next(iter(a.links))+'.0')
        self.assertIn('Orb of Transmutation',a.output('View'))
        rollguide.activate(a,next(iter(a.links))+'.0')
        a.query.set('sinistral exaltation')
        self.assertIn('Omen of Sinistral Exaltation',a.output('View'))

    def test_guide_layout(self):
        from touchstone.ui.app import EXAMPLES
        from touchstone.ui.card import ROLL_COLORS
        a=self.a
        a.show(EXAMPLES[8])
        a.open_rolls()
        self.root.update()
        t=a.text
        view=a.output('View')
        for part in ('Amethyst Ring','Item Level: 82','Best combinations','Attack\n',
                     'Popular across all classes','Prefix\tSuffix\tWearers','Exceptional Tier 1 rolls'):
            self.assertIn(part,view)
        self.assertIn('Best combinations for rings',view)
        self.assertIn('Adds # to # Physical Damage to Attacks',view)
        self.assertTrue(t.tag_ranges('itemFrame'))
        self.assertEqual(t['bg'],self.root['bg'])
        self.assertEqual(t.tag_cget('section','justify'),'center')
        self.assertTrue(t.tag_cget('guideRow','tabs'))
        for side in ('Prefix','Suffix'):
            self.assertEqual(t.tag_cget('guide'+side,'foreground'),ROLL_COLORS[side])
        for pick in (a.roll_pick,a.asc_pick):
            pop=pick.tk.call('ttk::combobox::PopdownWindow',str(pick))
            self.assertEqual(str(pick.tk.call(pop+'.f.sb','cget','-style')),'Guide.Vertical.TScrollbar')
        a.ascendancy.set('Tactician')
        a.populate()
        self.assertIn('Popular with Tactician',a.output('View'))
        self.assertNotIn('across all classes',a.output('View'))

    def test_expanded_usage(self):
        a=self.a
        a.roll_class.set('Rings')
        a.expanded.add('Rings')
        a.icons.enabled=True
        a.select('Roll guide')
        view=a.output('View')
        self.assertIn('428/2411',view)
        self.assertIn('Master at Arms\t56/100   (56%)',view)
        self.assertIn('both rolls on one item',view)
        self.assertNotIn('without mirrors',view)
        self.assertNotIn('·',view)
        self.assertTrue(a.text.image_names())

    def test_library_rates(self):
        rates={'Chaos Orb':20,'Divine Orb':260,'Ancient Jawbone':1040,'Orb of Chance':24,
               'Regal Orb':0.125,'Orb of Augmentation':0.00001}
        for item,price in [('Ancient Jawbone','4.000 div'),('Orb of Chance','1.200 chaos'),
                           ('Regal Orb','0.125 ex'),('Missing','—'),('Orb of Augmentation','<0.001 ex')]:
            self.assertEqual(rollguide.library_price(item,rates),price)
        a=self.a
        a.snapshot={'rates':rates}
        a.select('Crafting library')
        a.category.set('Orbs')
        a.populate()
        self.root.update()
        self.assertEqual(a.text['bg'],self.root['bg'])
        self.assertIn('Orb of Chance\t1.200 chaos',a.output('View'))
        self.assertIn('\t—',a.output('View'))
        self.assertIn('right',str(a.text.tag_cget('refroll','tabs')))
        self.assertTrue(a.text.tag_ranges('refdivide'))


    def test_numeric_sort(self):
        names=['Unpriced','cheap','Ancient','Divine']
        rates={'cheap':0.01,'Ancient':99,'Divine':1000}
        expected=[['Ancient','cheap','Divine','Unpriced'],['Unpriced','Divine','cheap','Ancient'],
                  ['cheap','Ancient','Divine','Unpriced'],['Divine','Ancient','cheap','Unpriced']]
        for order,want in zip(rollguide.SORTS,expected):
            self.assertEqual(rollguide.sorted_names(names,rates,order),want)

    def test_sort_controls(self):
        a=self.a
        a.snapshot={'rates':{'Divine Orb':300,'Chaos Orb':20,'Regal Orb':0.5}}
        a.select('Crafting library')
        self.assertFalse(a.library_sort.winfo_manager())
        a.category.set('Orbs')
        a.populate()
        self.root.update()
        self.assertTrue(a.library_sort.winfo_ismapped())
        for picker,idx in [(a.library_sort,3),(a.rates_sort,2)]:
            if picker is a.rates_sort:
                a.select('Rates')
                self.root.update()
                self.assertEqual(a.text.tag_cget('rateTitle','justify'),'center')
                self.assertEqual(picker.current(),0)
            picker.current(idx)
            picker.event_generate('<<ComboboxSelected>>')
            self.root.update()
            view=a.output('View')
            names=['Regal Orb','Chaos Orb','Divine Orb']
            if idx==3:names.reverse()
            positions=[view.index(n+'\t') for n in names]
            self.assertEqual(positions,sorted(positions))
        a.select('Crafting library')
        self.assertEqual(a.library_sort.current(),3)
        a.category.set('All families')
        a.query.set('orb')
        self.assertTrue(a.library_sort.winfo_manager())
        a.query.set('')
        self.assertFalse(a.library_sort.winfo_manager())


    def test_fixed_position(self):
        positions=set()
        for raw in REGRESSION_ITEMS:
            self.a.show(raw)
            self.root.update()
            positions.add(self.a.sheet.winfo_rooty())
            self.assertFalse(self.a.status.winfo_manager())
        self.assertEqual(len(positions),1)

    def test_roll_popup(self):
        a=self.a
        a.show(MERCILESS)
        self.root.update()
        w=rolls.window(a.sheet,a.item,'Prefix')
        w.attributes('-alpha',0)
        self.root.update()
        text=next(x for x in w.winfo_children() if isinstance(x,tk.Text))
        self.assertIn('Exceptional',text.get('1.0','end'))
        text.focus_set()
        self.root.update()
        self.assertTrue(w.winfo_exists())
        self.root.focus_set()
        self.root.update()
        if w.winfo_exists() and not self.root.focus_displayof():
            text.event_generate("<FocusOut>")
            self.root.update()
        self.assertFalse(w.winfo_exists())

    def test_pool(self):
        a=self.a
        a.show(REGRESSION_ITEMS[3])
        w=rolls.window(a.sheet,a.item,'Suffix')
        w.withdraw()
        text=next(x for x in w.winfo_children() if isinstance(x,tk.Text))
        def children(node):
            for x in node.winfo_children():
                yield x
                yield from children(x)
        next(x for x in children(w) if isinstance(x,tk.Button) and x['text'].startswith('Occupied')).invoke()
        self.assertIn('Occupied',text.get('1.0','end'))
        self.assertNotIn('Preferred',text.get('1.0','end'))
        next(x for x in children(w) if isinstance(x,tk.Checkbutton)).invoke()
        self.assertIn('Chaos Resistance',text.get('1.0','end'))
        w.destroy()

