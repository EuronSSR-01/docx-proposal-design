# -*- coding: utf-8 -*-
"""Pictures for the handoff message.

usage: python preview.py <doc dir>                      -> preview/overview.png      every page of out.pdf in a grid
       python preview.py <doc dir> --before [file]      -> preview/before_after.png  four pages of the earlier version
                                                           (top row) above the same content in the new one (bottom row)
  --before        a .pdf or .docx; default: <doc dir>/source.pdf (written by init_doc.py)
  --pick 1,3,9,13 sheet numbers of the new document to show (cover is 1); default: cover + three chapter openers.
                  The matching pages of the earlier version are found by their text.
  --labels 原稿,新版
"""
import argparse, pathlib, re, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import office_apps, read_json, utf8_stdout  # noqa: E402
import fitz  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

BG = (112, 116, 124)


def raster(pdf, dpi, only=None):
    d = fitz.open(pdf)
    out = {}
    for i, p in enumerate(d, 1):
        if only is None or i in only:
            pix = p.get_pixmap(dpi=dpi)
            out[i] = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
    return out


def font(size):
    for f in (r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\simhei.ttf', '/System/Library/Fonts/PingFang.ttc'):
        if pathlib.Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def shingles(text, n=10):
    t = re.sub(r'\s+', '', text)
    return {t[i:i + n] for i in range(max(0, len(t) - n))}


utf8_stdout()
ap = argparse.ArgumentParser()
ap.add_argument('doc')
ap.add_argument('--before', nargs='?', const='')
ap.add_argument('--pick')
ap.add_argument('--labels', default='原稿,新版')
a = ap.parse_args()
doc = pathlib.Path(a.doc).resolve()
out = doc / 'preview'
out.mkdir(exist_ok=True)
new_pdf = doc / 'out.pdf'

# overview
pages = raster(new_pdf, 60)
ims = [pages[i] for i in sorted(pages)]
w, h = ims[0].size
g, cols = 14, 5
rows = (len(ims) + cols - 1) // cols
sheet = Image.new('RGB', (cols * w + (cols + 1) * g, rows * h + (rows + 1) * g), BG)
for i, im in enumerate(ims):
    sheet.paste(im, (g + (i % cols) * (w + g), g + (i // cols) * (h + g)))
sheet.save(out / 'overview.png')
print('overview.png', sheet.size, f'{len(ims)} pages')

if a.before is not None:
    before = pathlib.Path(a.before).resolve() if a.before else doc / 'source.pdf'
    if before.suffix.lower() == '.docx':
        import pipeline
        apps = dict(office_apps())
        pdf = out / (before.stem + '.pdf')
        pipeline.render(apps.get('word') or apps['wps'], before, pdf)
        before = pdf
    if not before.exists():
        raise SystemExit(f'{before} not found')
    nd, od = fitz.open(new_pdf), fitz.open(before)
    if a.pick:
        pick = [int(x) for x in a.pick.split(',')]
    else:
        pj = read_json(doc / 'pages.json') if (doc / 'pages.json').exists() else {}
        starts = sorted(v + 1 for k, v in pj.items() if re.fullmatch(r'ch\d+', k))
        pick = [1] + ([starts[0], starts[len(starts) // 2], starts[-1]] if len(starts) >= 3 else starts)
        pick = sorted(set(pick))[:4]
    old_sh = [shingles(p.get_text()) for p in od]
    match = []
    for n in pick:
        if n == 1:
            match.append(1)
            continue
        s = shingles(nd[n - 1].get_text())
        scores = [len(s & o) for o in old_sh]
        match.append(scores.index(max(scores)) + 1 if max(scores) > 0 else min(n, len(od)))
    top, bot = raster(before, 72, set(match)), raster(new_pdf, 72, set(pick))
    w, h = bot[pick[0]].size
    g, lab = 16, 44
    f = font(22)
    labels = a.labels.split(',')
    sheet = Image.new('RGB', (len(pick) * w + (len(pick) + 1) * g, 2 * (h + lab) + 3 * g), BG)
    dr = ImageDraw.Draw(sheet)
    for r, (src, idx, title) in enumerate(((top, match, labels[0]), (bot, pick, labels[1]))):
        y = g + r * (h + lab + g)
        dr.text((g, y + 6), title, font=f, fill=(255, 255, 255))
        for j, n in enumerate(idx):
            sheet.paste(src[n].resize((w, h)), (g + j * (w + g), y + lab))
    sheet.save(out / 'before_after.png')
    print('before_after.png', sheet.size, '| new pages', pick, '| earlier pages', match)
