# -*- coding: utf-8 -*-
"""Extract a source .docx into <out>/content.json (+ <out>/media/), keeping every piece of text byte-for-byte.

usage: python extract.py <source.docx> <doc dir>/content [--h1 "style name"] [--h2 "style name"] [--h3 "style name"]

The --hN options map custom paragraph styles to heading levels when the source does not use the built-in
"Heading N" styles. The script ends with a structure report: read it, it lists what the layout engine will
and will not carry over (lists, inline bold, text boxes, merged cells, …).
"""
import argparse, collections, json, os, pathlib, re, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import utf8_stdout  # noqa: E402
from docx import Document  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402
from docx.table import Table  # noqa: E402
from docx.text.paragraph import Paragraph  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('out')
for n in (1, 2, 3):
    ap.add_argument(f'--h{n}', action='append', default=[])
args = ap.parse_args()
utf8_stdout()

out_dir = pathlib.Path(args.out)
(out_dir / 'media').mkdir(parents=True, exist_ok=True)
d = Document(args.src)
rels = d.part.rels
custom_levels = {name: n for n in (1, 2, 3) for name in getattr(args, f'h{n}')}


def heading_level(para, style_name):
    if style_name in custom_levels:
        return custom_levels[style_name]
    m = re.match(r'^(?:Heading|标题)\s*(\d)$', style_name or '')
    if m:
        return int(m.group(1))
    # outline level set on the paragraph itself or anywhere in its style chain
    lvl = para._p.find('.//' + qn('w:outlineLvl'))
    st = para.style
    while lvl is None and st is not None:
        lvl = st.element.find('.//' + qn('w:outlineLvl'))
        st = st.base_style
    if lvl is not None and lvl.get(qn('w:val')) is not None and int(lvl.get(qn('w:val'))) < 9:
        return int(lvl.get(qn('w:val'))) + 1
    return None


def list_info(p_el, style_name):
    """bullet / number list membership of a body paragraph (numbering applied directly or through a list style)."""
    numpr = p_el.find('.//' + qn('w:numPr'))
    num_id = ilvl = None
    if numpr is not None:
        n = numpr.find(qn('w:numId'))
        i = numpr.find(qn('w:ilvl'))
        num_id = n.get(qn('w:val')) if n is not None else None
        ilvl = int(i.get(qn('w:val'))) if i is not None else 0
    if num_id in (None, '0'):
        if re.match(r'^List (Bullet|Number)', style_name or ''):
            return {'type': 'bullet' if 'Bullet' in style_name else 'number', 'level': 0}
        return None
    fmt = 'decimal'
    try:
        numbering = d.part.numbering_part.element
        num = next(x for x in numbering.findall(qn('w:num')) if x.get(qn('w:numId')) == num_id)
        abs_id = num.find(qn('w:abstractNumId')).get(qn('w:val'))
        absn = next(x for x in numbering.findall(qn('w:abstractNum')) if x.get(qn('w:abstractNumId')) == abs_id)
        lvl = next(x for x in absn.findall(qn('w:lvl')) if x.get(qn('w:ilvl')) == str(ilvl))
        fmt = lvl.find(qn('w:numFmt')).get(qn('w:val'))
    except Exception:
        pass
    return {'type': 'bullet' if fmt == 'bullet' else 'number', 'level': ilvl, 'numId': num_id}


def save_image(rid):
    part = rels[rid].target_part
    fn = os.path.basename(str(part.partname))
    (out_dir / 'media' / fn).write_bytes(part.blob)
    return fn


blocks = []
stats = collections.Counter()
warn = []
for child in d.element.body.iterchildren():
    tag = child.tag.split('}')[1]
    if tag == 'p':
        para = Paragraph(child, d)
        style = para.style.name if para.style is not None else ''
        b = {'kind': 'p', 'style': style, 'text': para.text}
        numpr = child.find('.//' + qn('w:numPr'))
        if numpr is not None and numpr.find(qn('w:numId')) is not None:
            b['numId'] = numpr.find(qn('w:numId')).get(qn('w:val'))
        level = heading_level(para, style)
        is_front = style in ('Title', 'Subtitle') or re.match(r'^(toc|TOC)', style)
        if level and not is_front:
            b['level'] = level
            stats[f'heading {level}'] += 1
        elif para.text.strip() and not is_front and style != 'Caption':
            li = list_info(child, style)
            if li:
                b['list'] = li
                stats[f'list item ({li["type"]})'] += 1
            # inline emphasis: keep the bold runs, the engine re-applies them
            runs = [(r.text, bool(r.bold)) for r in para.runs if r.text]
            if any(bold for _, bold in runs):
                if all(bold for _, bold in runs):
                    b['bold'] = True
                    stats['paragraph, all bold'] += 1
                elif ''.join(t for t, _ in runs) == para.text:
                    merged = []
                    for t, bold in runs:
                        if merged and merged[-1]['b'] == bold:
                            merged[-1]['t'] += t
                        else:
                            merged.append({'t': t, 'b': bold})
                    b['runs'] = merged
                    stats['paragraph with inline bold'] += 1
            stats['body paragraph'] += 1
        blips = child.findall('.//' + qn('a:blip'))
        if blips:
            names = [save_image(x.get(qn('r:embed'))) for x in blips if x.get(qn('r:embed'))]
            if names:
                b['image'] = names[0]
                if len(names) > 1:
                    b['images'] = names
                    warn.append(f'paragraph with {len(names)} pictures (only the first is placed automatically): {names}')
                stats['picture'] += len(names)
        if child.findall('.//' + qn('w:txbxContent')):
            warn.append(f'text box near "{para.text[:20]}": its text is NOT in content.json, add it by hand if it matters')
        if style == 'Caption':
            stats['caption'] += 1
        blocks.append(b)
    elif tag == 'tbl':
        tb = Table(child, d)
        rows = []
        for r in tb.rows:
            cells, seen = [], set()
            for c in r.cells:
                if id(c._tc) in seen:
                    continue
                seen.add(id(c._tc))
                cells.append([p.text for p in c.paragraphs])
            rows.append(cells)
        b = {'kind': 'table', 'rows': rows}
        if child.findall('.//' + qn('w:gridSpan')) or child.findall('.//' + qn('w:vMerge')):
            b['merged'] = True
            warn.append(f'table starting "{rows[0][0][0][:16] if rows and rows[0] and rows[0][0] else ""}" has merged cells: check it after the build')
        for x in child.findall('.//' + qn('a:blip')):
            if x.get(qn('r:embed')):
                b.setdefault('images', []).append(save_image(x.get(qn('r:embed'))))
        stats[f'table ({len(rows[0]) if rows else 0} columns)'] += 1
        blocks.append(b)

json.dump(blocks, open(out_dir / 'content.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

# ───────────── structure report ─────────────
print(f'{len(blocks)} blocks -> {out_dir / "content.json"}')
for k in sorted(stats):
    print(f'  {stats[k]:4d}  {k}')
styles = collections.Counter(b['style'] for b in blocks if b['kind'] == 'p' and b['text'].strip())
print('paragraph styles:', dict(styles))
if not stats['heading 1']:
    warn.append('no level-1 headings found: chapters cannot be built. Re-run with --h1 "<style name of the chapter titles>" '
                '(see the style list above), and --h2 for section titles.')
if any(stats[f'heading {n}'] for n in range(4, 10)):
    warn.append('headings below level 3 are laid out as level 3')
try:
    if len(d.part.package.part_related_by('http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes').element) > 2:
        warn.append('the source has footnotes: they are not carried over')
except Exception:
    pass
caps = [i for i, b in enumerate(blocks) if b.get('image')]
nocap = [blocks[i]['image'] for i in caps if not (i + 1 < len(blocks) and blocks[i + 1].get('style') == 'Caption')]
if nocap:
    print('pictures without a caption paragraph after them:', nocap)
for w in warn:
    print('WARNING:', w)
