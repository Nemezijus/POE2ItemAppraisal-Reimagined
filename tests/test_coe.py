from unittest import TestCase
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs
import tkinter as tk
from touchstone.ui import app
from touchstone.services import craftofexile
from tests.test_guide import BLUE, FIRST


class CraftOfExile(TestCase):
    def imported(self, url):
        parts = urlsplit(url)
        self.assertEqual((parts.scheme, parts.netloc), ('https','beta.craftofexile.com'))
        args = parse_qs(parts.query)
        self.assertEqual(set(args), {'game','eimport'})
        self.assertEqual(args['game'],['poe2'])
        return args['eimport'][0].replace('\r\n','\n')

    def test_roundtrip(self):
        for raw in app.EXAMPLES:
            clean = raw.split('\nNote:')[0].strip().removesuffix('--------').rstrip()
            expected = '\n'.join(line.strip() for line in clean.splitlines() if line.strip())
            self.assertEqual(self.imported(craftofexile.item_url(raw)),expected)
        raw = BLUE.replace('\n','\\\n')+'\n--------\nNote: ~price 1 divine & test'
        self.assertEqual(self.imported(craftofexile.item_url(raw)),BLUE.strip())
        with self.assertRaises(ValueError):
            craftofexile.item_url(BLUE+'\n'+FIRST)

    @patch('sys.argv',['app.py','--smoke'])
    @patch('touchstone.services.craftofexile.webbrowser.open_new_tab')
    def test_click_only_and_current_checkpoint(self, browser):
        root = tk.Tk()
        self.addCleanup(root.destroy)
        root.attributes('-alpha',0)
        a = app.App(root)
        root.geometry('%dx%d'%root.minsize())
        root.update()
        self.assertGreaterEqual(a.coe_button.winfo_width(), a.coe_button.winfo_reqwidth()-1)
        self.assertEqual(str(a.coe_button['state']),'disabled')
        a.show(BLUE)
        browser.assert_not_called()
        a.coe_button.invoke()
        self.assertEqual(self.imported(browser.call_args.args[0]),BLUE.strip())
        a.session = app.Session(a.item,BLUE,'Premium')
        a.show(FIRST)
        browser.assert_called_once()
        a.coe_button.invoke()
        self.assertEqual(self.imported(browser.call_args.args[0]),FIRST.strip())
        self.assertEqual(browser.call_count,2)


