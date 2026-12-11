# -*- coding: utf-8 -*-
"""What changed between two versions of a document — e.g. the file you delivered and the one the user edited in WPS.

usage: python compare_docx.py <a.docx> <b.docx> <out dir> [--engine word|wps]

Reports, from most to least visible:
  1. pages: both files rendered with the SAME engine, pixel difference per page, changed regions in cm;
     side-by-side pictures with the regions boxed are written to <out dir>/page_NN.png  (look at them)
  2. text: paragraphs added / removed / changed
  3. formatting: for paragraphs with the same text — style, alignment and run formatting (font, size, bold, italic, colour)
  4. headers / footers, page setup, pictures
Re-saving in WPS renames styles and downsamples pictures; those alone are not user edits.
"""
import argparse, difflib, pathlib, re, sys, zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import office_apps, utf8_stdout  # noqa: E402
import fitz  # noqa: E402
import numpy as np  # noqa: E402
from lxml import etree  # noqa: E402
from PIL import Image, ImageChops, ImageDraw, ImageFilter  # noqa: E402

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
q = lambda t: '{%s}%s' % (W, t)  # noqa: E731
DPI = 110

utf8_stdout()
ap = argparse.ArgumentParser()
ap.add_argument('a')
ap.add_argument('b')
ap.add_argument('out')
ap.add_argument('--engine', choices=['word', 'wps'])
args = ap.parse_args()
A, B = pathlib.Path(args.a).resolve(), pathlib.Path(args.b).resolve()
out = pathlib.Path(args.out).resolve()
out.mkdir(parents=True, exist_ok=True)

# ───────────── 1. pages ─────────────
apps = dict(office_apps())
engine = args.engine or ('word' if 'word' in apps else 'wps' if 'wps' in apps else None)
if engine:
    import pipeline
    pdfs = []
    for tag, f in (('a', A), ('b', B)):
        pdf = out / f'{tag}_{engine}.pdf'
        pipeline.render(apps[engine], f, pdf)
        pdfs.append(fitz.open(pdf))
    pa, pb = pdfs
    print(f'1. PAGES (rendered with {engine}): {len(pa)} vs {len(pb)}')
    cm = lambda px: round(px / DPI * 2.54, 1)  # noqa: E731
    same, slight = 0, []
    for i in range(min(len(pa), len(pb))):
        ims = []
        for d in (pa, pb):
            pix = d[i].get_pixmap(dpi=DPI)
            ims.append(Image.frombytes('RGB', (pix.width, pix.height), pix.samples))
        if ims[0].size != ims[1].size:
            ims[1] = ims[1].resize(ims[0].size)
        blur = [im.filter(ImageFilter.GaussianBlur(1.2)) for im in ims]
        mask = np.asarray(ImageChops.difference(*blur).convert('L')) > 28
        rows = np.where(mask.sum(axis=1) > 2)[0]
        if not len(rows):
            same += 1
            continue
        if mask.sum() < 150:                       # a few pixels: a picture that was resampled on saving, not an edit
            slight.append(i + 1)
            continue
        bands, s, prev = [], rows[0], rows[0]
        for r in rows[1:]:
            if r - prev > 14:
                bands.append((s, prev))
                s = r
            prev = r
        bands.append((s, prev))
        side = Image.new('RGB', (ims[0].width * 2 + 30, ims[0].height), (112, 116, 124))
        side.paste(ims[0], (0, 0))
        side.paste(ims[1], (ims[0].width + 30, 0))
        dr = ImageDraw.Draw(side)
        desc = []
        for s, e in bands:
            cols = np.where(mask[s:e + 1].any(axis=0))[0]
            desc.append(f'y {cm(s)}–{cm(e)}cm, x {cm(cols.min())}–{cm(cols.max())}cm')
            dr.rectangle((ims[0].width + 30 + cols.min() - 4, s - 4, ims[0].width + 30 + cols.max() + 4, e + 4), outline=(230, 30, 30), width=2)
        side.save(out / f'page_{i + 1:02d}.png')
        print(f'   page {i + 1:02d}: {mask.mean():.2%} of the pixels differ — ' + '; '.join(desc[:6]) + (' …' if len(desc) > 6 else ''))
    print(f'   {same} page(s) identical'
          + (f'; {len(slight)} page(s) differ by a few pixels only (pictures resampled on saving, not an edit): {slight}' if slight else '')
          + ('' if len(pa) == len(pb) else '; page counts differ, later pages are shifted'))
else:
    print('1. PAGES: skipped (neither Word nor WPS installed)')

# ───────────── helpers on the XML ─────────────
SKIP_ATTR = {'rsid', 'rsidR', 'rsidRPr', 'rsidP', 'rsidRDefault', 'rsidTr', 'paraId', 'textId', 'hint'}
NOISE = {'rPrChange', 'pPrChange', 'lang', 'kern', 'snapToGrid', 'autoSpaceDE', 'autoSpaceDN', 'kinsoku', 'overflowPunct',
         'topLinePunct', 'adjustRightInd', 'textAlignment', 'bidi', 'wordWrap', 'vertAlign', 'noProof'}


def part(docx, name):
    with zipfile.ZipFile(docx) as z:
        return etree.fromstring(z.read(name)) if name in z.namelist() else None


def style_names(docx):
    st = part(docx, 'word/styles.xml')
    return {s.get(q('styleId')): s.find(q('name')).get(q('val')).lower() for s in st.findall(q('style')) if s.find(q('name')) is not None}


def canon(el, ids):
    """one-line, order-independent description of a pPr / rPr element; volatile attributes dropped"""
    if el is None:
        return ''
    parts = []
    for c in el:
        tag = etree.QName(c).localname
        if tag in NOISE:
            continue
        at = {etree.QName(k).localname: v for k, v in c.attrib.items() if etree.QName(k).localname not in SKIP_ATTR}
        at = {k: ('0' if v == 'false' else '1' if v == 'true' else v) for k, v in at.items()}
        if tag in ('pStyle', 'rStyle'):
            at = {'val': ids.get(at.get('val'), at.get('val'))}
        if tag in ('b', 'bCs', 'i', 'iCs', 'keepNext', 'keepLines', 'pageBreakBefore', 'widowControl') and at.get('val') in (None, '1'):
            at = {}
        if tag == 'ind':
            at = {{'start': 'left', 'end': 'right'}.get(k, k): v for k, v in at.items() if not k.endswith('Chars') and v != '0'}
            if not at:
                continue
        if tag == 'spacing':
            at = {k: v for k, v in at.items() if not k.endswith('Lines') and not k.endswith('Autospacing')}
        if tag == 'jc':
            at = {'val': {'start': 'left', 'end': 'right'}.get(at.get('val'), at.get('val'))}
        if tag == 'color':
            at = {k: v for k, v in at.items() if k == 'val'}
        sub = canon(c, ids) if len(c) and tag in ('pBdr', 'tabs', 'numPr') else ''
        parts.append(tag + ('(' + ','.join(f'{k}={v}' for k, v in sorted(at.items())) + ')' if at else '') + ('{' + sub + '}' if sub else ''))
    return ' '.join(sorted(parts))


def paragraphs(root, ids):
    out = []
    for p in root.iter(q('p')):
        text = ''.join('\t' if x.tag == q('tab') and x.getparent().tag == q('r') else (x.text or '') for x in p.iter(q('t'), q('tab')))
        runs = []
        for r in p.iter(q('r')):
            t = ''.join('\t' if x.tag == q('tab') else (x.text or '') for x in r.iter(q('t'), q('tab')))
            if not t:
                continue
            f = canon(r.find(q('rPr')), ids)
            if runs and runs[-1][1] == f:
                runs[-1][0] += t
            else:
                runs.append([t, f])
        out.append({'text': text, 'ppr': canon(p.find(q('pPr')), ids), 'runs': runs})
    return out


ia, ib = style_names(A), style_names(B)
PA, PB = paragraphs(part(A, 'word/document.xml'), ia), paragraphs(part(B, 'word/document.xml'), ib)

# ───────────── 2. text, 3. formatting ─────────────
ta, tb = [p['text'] for p in PA], [p['text'] for p in PB]
sm = difflib.SequenceMatcher(None, ta, tb, autojunk=False)
changes = [o for o in sm.get_opcodes() if o[0] != 'equal' and (any(t.strip() for t in ta[o[1]:o[2]]) or any(t.strip() for t in tb[o[3]:o[4]]))]
print(f'2. TEXT: {len(changes)} change(s)')
for tag, i1, i2, j1, j2 in changes:
    for t in ta[i1:i2]:
        if t.strip():
            print('   - ', t[:110])
    for t in tb[j1:j2]:
        if t.strip():
            print('   + ', t[:110])
fmt = []
for tag, i1, i2, j1, j2 in sm.get_opcodes():
    if tag != 'equal':
        continue
    for x, y in zip(PA[i1:i2], PB[j1:j2]):
        if x['text'].strip() and (x['ppr'] != y['ppr'] or x['runs'] != y['runs']):
            fmt.append((x, y))
print(f'3. FORMATTING of unchanged text: {len(fmt)} paragraph(s)')
for x, y in fmt[:40]:
    print(f'   “{x["text"][:36]}”')
    if x['ppr'] != y['ppr']:
        print(f'       paragraph:  {x["ppr"] or "(none)"}\n               ->  {y["ppr"] or "(none)"}')
    if x['runs'] != y['runs']:
        print(f'       runs:       {x["runs"]}\n               ->  {y["runs"]}')

# ───────────── 4. headers / footers, page setup, pictures ─────────────
print('4. HEADERS / FOOTERS, PAGE SETUP, PICTURES')


def hf(docx, ids):
    out = []
    with zipfile.ZipFile(docx) as z:
        for n in sorted(z.namelist()):
            if re.fullmatch(r'word/(header|footer)\d+\.xml', n):
                ps = [p for p in paragraphs(etree.fromstring(z.read(n)), ids) if p['text'].strip()]
                if ps:
                    out.append((n.split('/')[1].rstrip('.xml0123456789'), ps))
    return out


ha, hb = hf(A, ia), hf(B, ib)
if [(k, [(p['text'], p['runs']) for p in ps]) for k, ps in ha] == [(k, [(p['text'], p['runs']) for p in ps]) for k, ps in hb]:
    print('   headers / footers: same text and run formatting')
else:
    for label, h in (('a', ha), ('b', hb)):
        for kind, ps in h:
            for p in ps:
                print(f'   {label} {kind}: {p["runs"]}')


def sections(docx):
    out = []
    for s in part(docx, 'word/document.xml').iter(q('sectPr')):
        d = {}
        for tag in ('pgSz', 'pgMar', 'pgNumType'):
            e = s.find(q(tag))
            if e is not None:
                d[tag] = {etree.QName(k).localname: v for k, v in sorted(e.attrib.items()) if etree.QName(k).localname not in ('orient',)}
        out.append({k: v for k, v in d.items() if v})
    return out


sa, sb = sections(A), sections(B)
print('   page setup:', 'same' if sa == sb else f'differs\n     a: {sa}\n     b: {sb}')


def media(docx):
    with zipfile.ZipFile(docx) as z:
        names = [n for n in z.namelist() if n.startswith('word/media/')]
        return len(names), sum(z.getinfo(n).file_size for n in names) // 1024


print('   pictures: a %d files %d KB, b %d files %d KB' % (media(A) + media(B)))
