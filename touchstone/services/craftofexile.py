"""Manual import documented at https://beta.craftofexile.com/developers."""
import re
from urllib.parse import urlencode, quote
import webbrowser


def item_url(raw):
    # Use the displayed snapshot, never whatever happens to be on the clipboard.
    lines = [line.strip().strip('\\').strip() for line in raw.lstrip('\ufeff').splitlines()]
    item = []
    for line in lines:
        if re.match(r'^(?:Note|Price|Account|Seller|Whisper|Stash Tab):', line, re.I):
            break
        if line:
            item.append(line)
    while item and re.fullmatch('-{4,}', item[-1]):
        item.pop()
    if not item or not item[0].startswith('Item Class:') or sum(x.startswith('Item Class:') for x in lines)!=1:
        raise ValueError('Expected one item')
    return 'https://beta.craftofexile.com/?'+urlencode({'game':'poe2','eimport':'\r\n'.join(item)},quote_via=quote)


def open_item(app):
    try:
        if webbrowser.open_new_tab(item_url(app.raw)):
            return
    except (OSError,ValueError,webbrowser.Error):
        pass
    app.toast('Could not open Craft of Exile. Copy the item and import it manually.')


