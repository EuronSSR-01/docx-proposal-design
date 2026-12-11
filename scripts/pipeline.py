# -*- coding: utf-8 -*-
"""Build a document and check it:  build.js -> fix-ups -> render -> cached page numbers -> validation -> previews -> layout report.

usage: python pipeline.py <doc dir> [--wps] [--novalidate]

  <doc dir>/out.docx        the document
  <doc dir>/out.pdf         reference render (Word when installed, otherwise WPS)
  <doc dir>/out_pages/      one PNG per page + sheet_N.png (three pages side by side) — LOOK AT THESE
  --wps                     also render with WPS (out_wps.pdf, out_pages_wps/) and compare the two page by page
The layout report at the end lists what usually needs a second look; it does not replace looking at the pages.
"""
import json, os, pathlib, re, shutil, subprocess, sys, zipfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import SCRIPTS, docx_skill_validator, node_path, office_apps, read_json, utf8_stdout  # noqa: E402


def build(doc):
    r = subprocess.run(['node', str(SCRIPTS / 'build.js'), str(doc)], env={**os.environ, 'NODE_PATH': node_path()},
                       capture_output=True, text=True, encoding='utf-8', errors='replace')
    print(r.stdout.strip(), r.stderr.strip()[-3000:])
    if r.returncode:
        raise SystemExit('build failed')


# ───────────── fix-ups for docx-js 9.x output ─────────────
def fix_document(x):
    # every bookmark is written with w:id="1": give each start/end pair its own id
    for tag in ('bookmarkStart', 'bookmarkEnd'):
        k = [0]

        def repl(m):
            k[0] += 1
            return re.sub(r'w:id="\d+"', 'w:id="%d"' % k[0], m.group(0))
        x = re.sub(r'<w:%s\b[^>]*>' % tag, repl, x)
    return x


def fix_numbering(x):
    # <w:isLgl/> is emitted after <w:lvlText>; the schema wants it before <w:suff>/<w:lvlText>
    def lvl(m):
        s = m.group(0)
        if '<w:isLgl/>' not in s:
            return s
        s = s.replace('<w:isLgl/>', '')
        anchor = '<w:suff ' if '<w:suff ' in s else '<w:lvlText '
        return s.replace(anchor, '<w:isLgl/>' + anchor, 1)
    return re.sub(r'<w:lvl\b.*?</w:lvl>', lvl, x, flags=re.S)


def fix_settings(x):
    # Chinese typography: compress adjacent full-width punctuation
    if 'characterSpacingControl' in x:
        return x
    tag = '<w:characterSpacingControl w:val="compressPunctuation"/>'
    for anchor in ('<w:updateFields', '<w:compat>'):
        if anchor in x:
            return x.replace(anchor, tag + anchor, 1)
    return x


def postprocess(docx):
    tmp = docx.with_suffix('.tmp')
    fixes = {'word/document.xml': fix_document, 'word/numbering.xml': fix_numbering, 'word/settings.xml': fix_settings}
    with zipfile.ZipFile(docx) as zin, zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in fixes:
                data = fixes[item.filename](data.decode('utf-8')).encode('utf-8')
            zout.writestr(item, data)
    tmp.replace(docx)


# ───────────── validation ─────────────
def validate(docx):
    """Package sanity checks; plus the schema validator of the generic `docx` skill when that skill is installed."""
    from xml.dom import minidom
    problems = []
    with zipfile.ZipFile(docx) as z:
        names = set(z.namelist())
        for n in names:
            if n.endswith('.xml') or n.endswith('.rels'):
                try:
                    minidom.parseString(z.read(n))
                except Exception as e:
                    problems.append(f'{n}: not well-formed ({e})')
        doc = z.read('word/document.xml').decode('utf-8')
        styles = z.read('word/styles.xml').decode('utf-8')
        ids = re.findall(r'<w:bookmarkStart\b[^>]*w:id="(\d+)"', doc)
        if len(ids) != len(set(ids)):
            problems.append('duplicate bookmark ids')
        defined = set(re.findall(r'w:styleId="([^"]+)"', styles))
        missing = set(re.findall(r'<w:pStyle w:val="([^"]+)"', doc)) - defined
        if missing:
            problems.append(f'paragraph styles used but not defined: {sorted(missing)}')
        for rel in re.findall(r'Target="(media/[^"]+)"', z.read('word/_rels/document.xml.rels').decode('utf-8')):
            if 'word/' + rel not in names:
                problems.append(f'missing media file {rel}')
    print('VALIDATE (package):', 'ok' if not problems else problems)
    v = docx_skill_validator()
    if v:
        r = subprocess.run([sys.executable, v.name, str(docx)], cwd=v.parent, capture_output=True, text=True,
                           encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8': '1'})
        out = (r.stdout + r.stderr).strip()
        print('VALIDATE (schema):', out[-1500:])
        if r.returncode:
            problems.append('schema validation failed')
    else:
        print('VALIDATE (schema): skipped — the generic docx skill is not installed (optional)')
    return not problems


# ───────────── rendering ─────────────
def render(progid, docx, pdf, read_pages=False):
    """Export to PDF through Word or WPS (COM). With read_pages, also read the page number of every chapter bookmark."""
    import win32com.client
    app = win32com.client.DispatchEx(progid)
    info = {}
    try:
        try:
            app.Visible = False
            app.DisplayAlerts = 0
        except Exception:
            pass
        doc = app.Documents.Open(str(docx), ReadOnly=True, AddToRecentFiles=False)
        if pdf.exists():
            pdf.unlink()
        try:
            doc.ExportAsFixedFormat(str(pdf), 17)
        except Exception as e:
            print('ExportAsFixedFormat failed, trying SaveAs:', repr(e)[:200])
            doc.SaveAs(str(pdf), 17)
        if read_pages:
            for b in doc.Bookmarks:
                if re.fullmatch(r'ch\d+|about|x\d+', b.Name):
                    info[b.Name] = int(b.Range.Information(1))   # adjusted page number (numbering starts at the contents page)
            info['total'] = int(doc.ComputeStatistics(2)) - 1    # the cover is not counted
        doc.Close(False)
    finally:
        try:
            app.Quit()
        except Exception:
            pass
    return info


def previews(pdf, folder, dpi=110, per_sheet=3):
    import fitz
    from PIL import Image
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    ims = []
    for i, p in enumerate(fitz.open(pdf)):
        pix = p.get_pixmap(dpi=dpi)
        im = Image.frombytes('RGB', (pix.width, pix.height), pix.samples)
        im.save(folder / f'p{i + 1:02d}.png')
        ims.append(im)
    w, h = ims[0].size
    gap = 18
    for s in range(0, len(ims), per_sheet):
        grp = ims[s:s + per_sheet]
        sheet = Image.new('RGB', (w * per_sheet + gap * (per_sheet + 1), h + gap * 2), (112, 116, 124))
        for j, im in enumerate(grp):
            sheet.paste(im, (gap + j * (w + gap), gap))
        sheet.save(folder / f'sheet_{s // per_sheet + 1}.png')
    print(f'{folder.name}: {len(ims)} pages, sheets sheet_1..{(len(ims) + per_sheet - 1) // per_sheet}.png')


# ───────────── layout report ─────────────
TOP, BOTTOM = 2.7, 27.4          # text area of an inner page, cm from the top of the sheet


def page_metrics(pdf):
    import fitz
    out = []
    for p in fitz.open(pdf):
        cm = lambda v: v / 72 * 2.54  # noqa: E731
        ys = [b[3] for b in p.get_text('blocks') if cm(b[3]) < 27.7] + [im['bbox'][3] for im in p.get_image_info() if cm(im['bbox'][3]) < 27.7]
        orphans = []
        for b in p.get_text('dict')['blocks']:
            if b['type']:
                continue
            for i, line in enumerate(b['lines']):
                t = ''.join(s['text'] for s in line['spans']).strip()
                core = re.sub(r'[\s，。、；：！？）》”’.,;:!?)]', '', t)
                if i > 0 and len(core) == 1 and '\u4e00' <= core <= '\u9fff':
                    prev = ''.join(s['text'] for s in b['lines'][i - 1]['spans']).strip()
                    orphans.append(prev[-8:] + '⏎' + t)
        out.append({'end': round(cm(max(ys)), 1) if ys else 0.0, 'orphans': orphans})
    return out


def layout_report(doc, pages, wps=None):
    m = page_metrics(doc / 'out.pdf')
    starts = {v + 1 for k, v in pages.items() if k != 'total'}       # physical page numbers (cover = 1) where a chapter begins
    print('\nLAYOUT REPORT  (page = sheet number, cover is 1; fill = how far down the text area the content reaches)')
    flags = 0
    first = min(starts) if starts else 3
    for i, pm in enumerate(m, 1):
        if i == 1:
            continue
        fill = max(0, min(1, (pm['end'] - TOP) / (BOTTOM - TOP)))
        last_of_chapter = (i + 1) in starts or i == len(m) or i < first      # contents / foreword pages are judged like chapter ends
        notes = []
        if fill < 0.45 and not last_of_chapter:
            notes.append('half-empty page in the middle of a chapter: a figure or table probably jumped to the next page')
        elif fill < 0.72 and not last_of_chapter:
            notes.append('room left at the bottom although the chapter continues')
        if fill < 0.25 and last_of_chapter and i > 2:
            notes.append('chapter ends with a nearly empty page: tighten the chapter or let it be')
        if pm['end'] > BOTTOM + 0.05:
            notes.append('content below the text area')
        for o in pm['orphans']:
            notes.append(f'single character on a line: “{o}”')
        mark = '  <-- ' + '; '.join(notes) if notes else ''
        flags += bool(notes)
        print(f'  p{i:02d}  fill {fill:4.0%}  ends {pm["end"]:4.1f}cm{"  [chapter start]" if i in starts else ""}{mark}')
    if wps is not None:
        w = page_metrics(wps)
        if len(w) != len(m):
            print(f'  WORD vs WPS: page count differs ({len(m)} vs {len(w)}) — compare out_pages and out_pages_wps')
            flags += 1
        else:
            diff = [f'p{i + 1:02d} {a["end"]} vs {b["end"]}cm' for i, (a, b) in enumerate(zip(m, w)) if abs(a['end'] - b['end']) > 0.3]
            print('  WORD vs WPS: same page count;', 'content ends at the same height on every page' if not diff else 'differences: ' + ', '.join(diff))
            flags += bool(diff)
    print(f'  {flags} page(s) flagged. Open the sheets and judge with your eyes: figure/text pairing, heading wraps, crowding, alignment.')


if __name__ == '__main__':
    utf8_stdout()
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    doc = pathlib.Path(sys.argv[1]).resolve()
    docx, pages_file = doc / 'out.docx', doc / 'pages.json'
    apps = dict(office_apps())
    if not apps:
        build(doc)
        postprocess(docx)
        raise SystemExit('Neither Word nor WPS is installed: out.docx was built, but page numbers could not be filled in and nothing '
                         'was rendered. Do not deliver without a render — ask the user to open it, or run on a machine with Office.')
    ref = apps.get('word') or apps['wps']
    print('reference renderer:', 'Word' if 'word' in apps else 'WPS')
    for attempt in range(4):
        build(doc)
        postprocess(docx)
        info = render(ref, docx, doc / 'out.pdf', read_pages=True)
        old = read_json(pages_file) if pages_file.exists() else {}
        print('pages:', info)
        if info == old:
            break
        json.dump(dict(sorted(info.items())), open(pages_file, 'w'), indent=1)
    if '--novalidate' not in sys.argv:
        validate(docx)
    previews(doc / 'out.pdf', doc / 'out_pages')
    wps_pdf = None
    if '--wps' in sys.argv:
        if 'wps' in apps and 'word' in apps:
            wps_pdf = doc / 'out_wps.pdf'
            render(apps['wps'], docx, wps_pdf)
            previews(wps_pdf, doc / 'out_pages_wps')
        else:
            print('--wps: needs both Word and WPS; only', list(apps), 'found — the cross-check was skipped, say so in the handoff')
    layout_report(doc, read_json(pages_file), wps_pdf)
