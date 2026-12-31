from pathlib import Path
import sys
import tempfile
from unittest import TestCase
from unittest.mock import patch

from touchstone.appraisal import targets, equipped, natural
from touchstone.appraisal.engine import appraise
from touchstone.appraisal.affixes import catalog
from touchstone.crafting import checkpoint, plans
from touchstone.crafting.guide import Session
from touchstone.ui import app

with patch.object(sys,'path',[str(Path(__file__).resolve().parents[1]/'GearCollector'),*sys.path]):
    import build_targets as builder

TALISMAN="""Item Class: Talismans
Rarity: Magic
Discharging Maji Talisman of Infamy
--------
Physical Damage: 62-115
Lightning Damage: 4-155 (lightning)
Critical Hit Chance: 8.00%
Attacks per Second: 1.50 (augmented)
--------
Requires: Level 79, 100 Str, 67 Int
--------
Item Level: 80
--------
{ Implicit Modifier }
+7(7-10) to Maximum Rage
--------
{ Prefix Modifier "Discharging" (Tier: 3) — Damage, Elemental, Lightning, Attack }
Adds 4(1-12) to 155(154-212) Lightning Damage
{ Suffix Modifier "of Infamy" (Tier: 2) — Attack, Speed }
25(23-25)% increased Attack Speed"""
OBSERVED="""T4
Adds 44 to 79 Cold Damage
T2
165% increased Physical Damage
T1
Adds 4 to 310 Lightning Damage
T3
Gain 23 Mana per enemy killed
T1
27% increased Attack Speed
C1
+3 to Level of all Attack Skills"""


class SourceTests(TestCase):
    def test_collection_boundaries(self):
        def row(text,setno=1):
            return ('Talismans',setno,'Maji Talisman',text,False)
        data=builder.collect([row(OBSERVED),row(OBSERVED,2),row(OBSERVED,3),
            row('Mirrored\n'+OBSERVED),row('+1 Suffix Modifier allowed\n'+OBSERVED),
            row('Can roll Ring Modifiers\n'+OBSERVED),
            row(OBSERVED.replace('C1','C')),row(OBSERVED.replace('C1','R')),
            row(OBSERVED.replace('+3 to Level of all Attack Skills','Cannot be Frozen'))],
            builder.read_rules())
        audit=data['audit']['Talismans']
        self.assertEqual((audit['full'],audit['partial'],audit['excluded'],audit['C']),(2,3,4,2))
        self.assertEqual({second for n,second,combo in data['pools']['Talismans']},{False,True})

    def test_desecrated_and_two_sided_rarity(self):
        body="""T1
45% increased Chaos Damage
T1
+132 to maximum Life
T1
17% increased Rarity of Items found
T1
+16% to all Elemental Resistances
D
+15% to Fire and Chaos Resistances
C1
18% increased Rarity of Items found"""
        combo=dict(builder.resolve(builder.parse_rolls('Rings',body,builder.read_rules())))
        self.assertEqual(combo['S#% increased rarity of items found'][2],'Greater Essence of Opulence')
        self.assertFalse(combo['P#% increased rarity of items found'])
        self.assertEqual(combo['S#% to fire and chaos resistances'][0],'D')
        self.assertIsNone(builder.resolve([[('P# to life',('life',),())]]*6))

    def test_every_exported_target(self):
        self.assertEqual(len(targets.archive()),48)
        for pool,entries in targets.archive().items():
            for n,second,rows in entries:
                self.assertGreater(n,0)
                self.assertIn(len(rows),(5,6))
                self.assertEqual(len(dict(rows)),len(rows))
                for side in 'PS':
                    self.assertLessEqual(sum(k.startswith(side) for k,_ in rows),3)
                for key,meta in rows:
                    if meta:
                        self.assertIn(meta[0],('C','D'))
                        self.assertEqual(natural.effect(meta[3]),key[1:])
                    else:
                        self.assertIn(key,catalog(pool))

    def test_talisman_market_and_plan(self):
        item=appraise(TALISMAN)
        option=targets.targets(item)[0]
        self.assertEqual(option[0],0)
        self.assertFalse(option[1].secondary)
        self.assertEqual(len(option[1]),6)
        text=checkpoint.target_text(item,option)
        self.assertIn('Perfect Essence of Battle',text)
        self.assertIn('replaces a random modifier',text)
        self.assertIn('T3 (keep)',text)
        self.assertNotIn('TC ',text)
        self.assertTrue(all(v[1]<=80 for _,v in option[1]))
        preview,(_,rows)=checkpoint.market_target(item,option)
        attack=next(row for row in rows if 'Attack Skills' in row[0])
        self.assertEqual(attack[1:3],(['crafted.stat_3035140377'],'3'))
        goal=checkpoint.keys(option)
        session=Session(item,TALISMAN,'Premium',{'goal':goal,'opening_goal':goal})
        self.assertEqual(len(session.blocks),1)
        self.assertEqual(session.blocks[0][0][0],'Omen of Sinistral Coronation')
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'saved.json'
            session.save(path)
            self.assertEqual(Session.load(path).blocks,session.blocks)
        with patch.object(targets,'templates',return_value={tuple(goal):((True,1,0),
                {goal[0]:('D',81,'Desecration','test')})}):
            self.assertFalse(targets.targets(item))

    def test_special_target_display(self):
        root=app.tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        with patch('sys.argv',['test','--smoke']):
            view=app.App(root)
            view.show(TALISMAN)
            view.select('Craft plans')
            self.assertIn('Perfect Essence of Battle',view.output('View'))
            self.assertTrue(view.text.tag_ranges('affix#1b3345'))
            view.pin_route('Premium')
            self.assertIn('random modifier',view.output('View'))

