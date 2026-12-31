from pathlib import Path
import base64
import json
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch, Mock

from touchstone.services import icons
from touchstone.ui.app import App, EXAMPLES, LIB
from touchstone.paths import DATA_DIR

PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')


class IconTests(unittest.TestCase):
    def test_index(self):
        ranks=json.loads((DATA_DIR/'bases.json').read_text(encoding='utf8'))['ranks']
        for name in set(ranks)|set(LIB):
            self.assertTrue(icons.lookup(name),name)
        self.assertIn('1HSword05.webp',icons.lookup('Molten Shortsword'))
        self.assertEqual(icons.lookup('Runeforged Ancestral Tiara'),icons.lookup('Ancestral Tiara'))
        self.assertIsNone(icons.lookup('https://not-an-icon.example/'))
        self.assertFalse(icons.allowed('https://web.poecdn.com.invalid/gen/image/test.png'))

    def test_shared_thumbnails_stay_read_only(self):
        url=icons.lookup('Divine Orb')
        with tempfile.TemporaryDirectory() as d, patch.object(icons,'CACHE',Path(d)/'local-icons'), patch.object(icons,'BUNDLED',Path(d)/'icons'):
            local,shared=icons.cached_paths(url)
            shared.parent.mkdir()
            shared.write_bytes(PNG)
            self.assertTrue(icons.load(url,fetch=None))
            self.assertFalse(local.exists())
            shared.write_bytes(b'invalid')
            fetch=Mock(return_value=PNG)
            repaired=icons.load(url,fetch=fetch)
            self.assertEqual(local.read_bytes(),repaired)
            self.assertEqual(shared.read_bytes(),b'invalid')
            self.assertEqual(icons.load(url,fetch=None),repaired)
            fetch.assert_called_once_with(url)

    def test_cache(self):
        url=icons.lookup('Divine Orb')
        with tempfile.TemporaryDirectory() as d:
            folder=Path(d)/'images'
            fetch=Mock(return_value=PNG)
            data=icons.load(url,folder,fetch)
            self.assertEqual(icons.load(url,folder,None),data)
            self.assertEqual(icons.load(url,folder,fetch),data)
            fetch.assert_called_once_with(url)
            icons.cache_file(url,folder).write_bytes(b'invalid')
            self.assertEqual(icons.load(url,folder,fetch),data)
            self.assertEqual(fetch.call_count,2)

    @patch('sys.argv',['app.py','--smoke'])
    @patch('touchstone.services.icons.load',return_value=PNG)
    def test_visible(self,load):
        root=tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        app=App(root)
        app.icons.enabled=True
        app.show(EXAMPLES[4])
        root.update()
        for _ in range(50):
            root.update()
            if app.icons.photos:break
            time.sleep(.01)
        self.assertTrue(app.icons.photos)
        app.select('Craft plans')
        raw=app.output('View')
        self.assertTrue(app.text.image_names())
        app.icons.enabled=False
        app.populate()
        self.assertEqual(raw,app.output('View'))
        app.icons.enabled=True
        app.select('Rates')
        root.update()
        self.assertTrue(app.text.image_names())
        self.assertLess(load.call_count,5)
        app.select('Roll guide')
        self.assertTrue(app.text.image_names())
        app.select('Crafting library')
        app.query.set('Exalted Orb')
        self.assertTrue(app.text.image_names())

