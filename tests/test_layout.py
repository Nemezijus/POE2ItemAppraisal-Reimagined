from pathlib import Path
import sys
import tempfile
import tkinter as tk
from tkinter import font
import unittest

from touchstone.paths import DATA_DIR, FONT_DIR
from touchstone.services import prices
from touchstone.ui.typography import FONT, configure_fonts


class ProjectLayout(unittest.TestCase):
    def test_reference_data(self):
        for name in ('rules.json', 'equipment.json', 'library.json', 'pools.json',
                     'bases.json', 'equipped.json.gz', 'trade_stats.tsv'):
            self.assertTrue((DATA_DIR / name).is_file(), name)

    def test_cache_on_fresh_checkout(self):
        with tempfile.TemporaryDirectory() as folder:
            cache = Path(folder) / 'cache' / 'market.json'
            prices.save(cache, {'hour': 42})
            self.assertEqual(prices.read(cache)['hour'], 42)

    @unittest.skipUnless(sys.platform == 'win32', 'Private Windows font registration')
    def test_jost(self):
        self.assertTrue((FONT_DIR / 'OFL.txt').is_file())
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.withdraw()
        configure_fonts(root)
        self.assertEqual(font.nametofont('TkDefaultFont', root=root).actual('family'), 'Jost*')
        for weight in ('normal', 'bold'):
            face = font.Font(root, family=FONT, size=11, weight=weight)
            self.assertEqual(face.actual('family'), 'Jost*')
            self.assertEqual(face.actual('weight'), weight)

