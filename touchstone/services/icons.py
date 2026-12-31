"""Fixed public artwork links and a local, bounded-size-per-file thumbnail cache."""
import hashlib
from io import BytesIO
import os
from pathlib import Path
import struct
import sys
import tempfile
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import urlsplit

from touchstone.paths import CACHE_DIR, DATA_DIR, PROJECT

# Pillow is optional. The Windows installation can keep it private to the app.
if (PROJECT / '.deps').is_dir():
    sys.path.append(str(PROJECT / '.deps'))
try:
    from PIL import Image
except (ImportError, OSError):
    Image = None

LIMIT = 2 * 1024 * 1024
BUNDLED = CACHE_DIR / 'icons'
CACHE = CACHE_DIR / 'local-icons'
SOURCES = {'web.poecdn.com': '/gen/image/', 'cdn.poe2db.tw': ('/image/Art/2DItems/', '/image/Art/2DArt/UIImages/Common/Icon')}


def allowed(url):
    parts = urlsplit(url)
    return (parts.scheme == 'https' and parts.netloc in SOURCES
            and parts.path.startswith(SOURCES[parts.netloc])
            and '..' not in parts.path and not parts.query and not parts.fragment
            and parts.path.endswith(('.png', '.webp')))


def index():
    try:
        lines = (DATA_DIR / 'icons.tsv').read_text('utf8').splitlines()
    except OSError:
        return {}
    result = {}
    for line in lines:
        name, _, url = line.partition('\t')
        if url and allowed(url):
            result[name] = url
    return result


URLS = index()
portraits = DATA_DIR / 'ascendancies.tsv'
if portraits.is_file():
    for line in portraits.read_text('utf8').splitlines():
        key, _, link = line.partition('\t')
        if key.startswith('Ascendancy/') and allowed(link):
            URLS[key] = link


def lookup(name):
    return URLS.get(name) or URLS.get(name.removeprefix('Runeforged ').removeprefix('Runemastered '))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download(url):
    if not allowed(url):
        raise ValueError('Unknown artwork source')
    request = Request(url, headers={'User-Agent': 'Touchstone-Reimagined/1.0', 'Accept': 'image/png,image/webp'})
    with build_opener(NoRedirect()).open(request, timeout=6) as response:
        return response.read(LIMIT + 1)


def png(data):
    if len(data) > LIMIT:
        raise ValueError('Oversized icon')
    if Image is None:
        if data[:8] != b'\x89PNG\r\n\x1a\n' or len(data)<33 or max(struct.unpack('>II',data[16:24]))>1024:
            raise ValueError('Unsupported image')
        return data
    with Image.open(BytesIO(data), formats=('PNG','WEBP')) as source:
        if max(source.size)>1024:
            raise ValueError('Oversized icon')
        out = BytesIO()
        source.convert('RGBA').save(out,format='PNG')
        return out.getvalue()


def cache_file(url, folder=CACHE):
    return folder / (hashlib.sha256(url.encode()).hexdigest()+'.png')


def cached_paths(url, folder=None):
    if folder is not None:
        return (cache_file(url,folder),)
    return cache_file(url,CACHE),cache_file(url,BUNDLED)


def _read_cached(path):
    try:
        if path.stat().st_size <= LIMIT:
            data = path.read_bytes()
            if Image:
                with Image.open(BytesIO(data),formats=('PNG',)) as image:
                    if max(image.size)>1024:
                        raise ValueError
                    image.verify()
                return data
            return png(data)
    except (OSError, ValueError, SyntaxError):
        pass


def load(url, folder=None, fetch=download):
    """Prefer local repairs. Never write into the shared thumbnail collection."""
    paths = cached_paths(url,folder)
    for candidate in paths:
        data = _read_cached(candidate)
        if data is not None:
            return data
    path = paths[0]
    folder = path.parent
    if not fetch or (Image is None and url.endswith('.webp')):
        return None
    data = png(fetch(url))
    try:
        folder.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder,delete=False) as tmp:
            tmp.write(data)
        try:
            Path(tmp.name).replace(path)
        finally:
            Path(tmp.name).unlink(missing_ok=True)
    except OSError:
        pass  # A read-only installation can still show the current icon.
    return data


def resize(data, size):
    if not Image:
        return data
    with Image.open(BytesIO(data)) as source:
        source.thumbnail((size,size),Image.Resampling.LANCZOS)
        out = BytesIO()
        source.save(out,format='PNG')
        return out.getvalue()

