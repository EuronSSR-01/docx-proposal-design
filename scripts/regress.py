# -*- coding: utf-8 -*-
"""After changing the engine (build.js, artlib.py, pipeline.py): rebuild documents that were built before
and check that their pages did not change.

usage: python regress.py <doc dir> [<doc dir> …]
Each folder must have been built already (out.pdf). Its out.pdf is kept as out_baseline.pdf, the document is rebuilt
(make_art + pipeline), and the two renders are compared page by page. Pages that differ are written side by side to
<doc dir>/regress/page_NN.png. A difference is not necessarily a mistake — but you must be able to say why it is there.
"""
import pathlib, shutil, subprocess, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import SCRIPTS, utf8_stdout  # noqa: E402
import fitz  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402


def raster(page):
    pix = page.get_pixmap(dpi=100)
    return Image.frombytes('RGB', (pix.width, pix.height), pix.samples)


utf8_stdout()
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
failed = False
for arg in sys.argv[1:]:
    doc = pathlib.Path(arg).resolve()
    if not (doc / 'out.pdf').exists():
        raise SystemExit(f'{doc}: no out.pdf — build it once before the engine change')
    base = doc / 'out_baseline.pdf'
    shutil.copy(doc / 'out.pdf', base)
    for cmd in (['make_art.py', str(doc)], ['pipeline.py', str(doc), '--novalidate']):
        r = subprocess.run([sys.executable, str(SCRIPTS / cmd[0])] + cmd[1:], capture_output=True, text=True, encoding='utf-8', errors='replace')
        if r.returncode:
            print((r.stdout + r.stderr)[-2000:])
            raise SystemExit(f'{doc.name}: {cmd[0]} failed')
    a, b = fitz.open(base), fitz.open(doc / 'out.pdf')
    out = doc / 'regress'
    if out.exists():
        shutil.rmtree(out)
    changed = []
    for i in range(min(len(a), len(b))):
        x, y = raster(a[i]), raster(b[i])
        if x.size != y.size or int(np.asarray(ImageChops.difference(x, y)).max()) > 8:
            out.mkdir(exist_ok=True)
            side = Image.new('RGB', (x.width + y.width + 20, max(x.height, y.height)), (112, 116, 124))
            side.paste(x, (0, 0))
            side.paste(y, (x.width + 20, 0))
            side.save(out / f'page_{i + 1:02d}.png')
            changed.append(i + 1)
    same = len(a) == len(b) and not changed
    failed |= not same
    print(f'{doc.name}: pages {len(a)} -> {len(b)}; ' + ('identical' if same else f'changed pages {changed} (left = before, right = after: {out})'))
sys.exit(1 if failed else 0)
