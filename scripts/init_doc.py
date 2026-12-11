# -*- coding: utf-8 -*-
"""Start work on a document: extract the source, render it for inspection, and write a first spec.json and art.py.

usage: python init_doc.py <source.docx> <work dir> [--brand hanyuan] [--h1 "style"] [--h2 "style"] [--h3 "style"] [--force]

  <work dir>/content/         content.json + media/   the source text, verbatim
  <work dir>/source.pdf       the source as it looks today      } look at these first:
  <work dir>/source_pages/    one PNG per page + sheets         } what is wrong with the current layout?
  <work dir>/spec.json        starting configuration (edit it)
  <work dir>/art.py           starting artwork: cover, chapter numerals, every source picture in a frame (edit it)

After this, `make_art.py` + `pipeline.py` already give a clean branded document. The design work is what you add next.
"""
import argparse, pathlib, subprocess, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import BRANDS, SCRIPTS, office_apps, read_json, utf8_stdout, write_json  # noqa: E402

utf8_stdout()
ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('work')
ap.add_argument('--brand', default='hanyuan')
ap.add_argument('--force', action='store_true')
for n in (1, 2, 3):
    ap.add_argument(f'--h{n}', action='append', default=[])
a = ap.parse_args()
src = pathlib.Path(a.src).resolve()
doc = pathlib.Path(a.work).resolve()
doc.mkdir(parents=True, exist_ok=True)
if not (BRANDS / a.brand / 'brand.json').exists() and not (doc / a.brand / 'brand.json').exists():
    raise SystemExit(f'brand "{a.brand}" not found in {BRANDS}; see references/brand.md to create one')

# 1. text and pictures
cmd = [sys.executable, str(SCRIPTS / 'extract.py'), str(src), str(doc / 'content')]
for n in (1, 2, 3):
    for s in getattr(a, f'h{n}'):
        cmd += [f'--h{n}', s]
if subprocess.run(cmd).returncode:
    raise SystemExit('extract failed')
blocks = read_json(doc / 'content' / 'content.json')

# 2. the source as it looks today
apps = dict(office_apps())
if apps:
    sys.path.insert(0, str(SCRIPTS))
    import pipeline
    pipeline.render(apps.get('word') or apps['wps'], src, doc / 'source.pdf')
    pipeline.previews(doc / 'source.pdf', doc / 'source_pages')
else:
    print('Word / WPS not found: the source was not rendered (source_pages/ is missing)')

# 3. starting spec
level = lambda b: b.get('level') or (int(b['style'][-1]) if b.get('style', '').startswith('Heading ') and b['style'][-1].isdigit() else 0)  # noqa: E731
h1 = [b for b in blocks if b['kind'] == 'p' and level(b) == 1]
images = [b['image'] for b in blocks if b.get('image')]
tables = [b for b in blocks if b['kind'] == 'table']
first_h1 = next((i for i, b in enumerate(blocks) if b['kind'] == 'p' and level(b) == 1), len(blocks))
body_tables = [b for b in blocks[first_h1:] if b['kind'] == 'table']
spec_file, art_file = doc / 'spec.json', doc / 'art.py'
if spec_file.exists() and not a.force:
    print('spec.json exists: left untouched (use --force to overwrite)')
else:
    write_json(spec_file, {
        'name': src.stem, 'source': str(src), 'brand': a.brand,
        'cover': {},
        'about': 'brand',
        'removed': [], 'captions': {},
        'figures': {img: f'fig_{pathlib.Path(img).stem}' for img in images},
        'after': [], 'sectionFigures': [],
        'tables': [{'layout': 'table'} for _ in body_tables],
        'chapters': {}, 'breakBefore': [],
    })
if art_file.exists() and not a.force:
    print('art.py exists: left untouched (use --force to overwrite)')
else:
    frames = '\n'.join(f"    art.frame('fig_{pathlib.Path(img).stem}', media / '{img}')" for img in images) or '    pass  # the source has no pictures'
    art_file.write_text(f'''# -*- coding: utf-8 -*-
"""Artwork for 《{src.stem}》.  Run:  python <skill>/scripts/make_art.py <this folder> [asset names | prefix*]"""
from artlib import icon  # noqa: F401  (for your own diagrams)


def build(art):
    media = art.media                      # pictures extracted from the source document

    # Cover. Give it a 16:9 picture when the source has a scene / result picture (then map that picture to null in
    # spec.figures so it does not repeat in the body):   art.cover(media / 'image1.png')
    art.cover(None)
    art.decos()                            # pale numerals for the chapter openers

    # Every picture of the source, framed. For product screenshots use art.stage(name, file, 13.6) instead
    # (window frame; one width for all screenshots of the document).
{frames}

    # Icon tiles for chapters laid out as icon rows / cards (spec.chapters) and for tables laid out as cards (spec.tables):
    # art.tiles({{'sc1': 'megaphone', 'sc2': 'presentation'}})   ->  assets ic_sc1, ic_sc2

    # Diagrams that draw a sentence of the text (labels verbatim), placed with spec.after:
    # art.flow('flow', '核心流程', [('上传课件', 'file-up', ''), ('教师确认', 'user-check', 'key'), ...])
    # art.card_flow('stages', '业务流程', [{{'tag': '01', 'title': '…', 'desc': '…'}}, ...])

    art.common()                           # logos for header / contact band, icons of the company page
''', encoding='utf-8')

if not h1:
    print(f'''
NOT READY: the source has no headings the engine can use as chapters, so nothing can be built yet.
  - The titles use custom styles: run again with  --h1 "<style of the chapter titles>" --h2 "<style of the section titles>"
    (the style names are in the list above).
  - The titles are plain bold paragraphs: add  "level": 1  (chapters) and  "level": 2  (sections) to their blocks in
    {doc / 'content' / 'content.json'}  with a short script — only that mark, the text stays as it is.
Then continue with make_art.py and pipeline.py.''')
    sys.exit(2)
print(f'''
Ready: {doc}
  chapters (level-1 headings): {len(h1)}   pictures: {len(images)}   tables in the body: {len(body_tables)}
Next:
  1. Look at source_pages/sheet_*.png and read content/content.json. Decide what each chapter needs.
  2. python "{SCRIPTS / 'make_art.py'}" "{doc}"
  3. python "{SCRIPTS / 'pipeline.py'}" "{doc}" --wps        then look at out_pages/sheet_*.png
  4. python "{SCRIPTS / 'verify_text.py'}" "{doc}"''')
