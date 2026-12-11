# -*- coding: utf-8 -*-
"""Print the structure of a source document: headings, paragraph lengths, lists, tables, pictures.
usage: python inspect_doc.py <source.docx>"""
import sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
from docx import Document
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from docx.table import Table
d = Document(sys.argv[1])
sec = d.sections[0]
print('sections', len(d.sections), '| page %.1f x %.1f cm' % (sec.page_width.cm, sec.page_height.cm))
chars = 0
for child in d.element.body.iterchildren():
    tag = child.tag.split('}')[1]
    if tag == 'p':
        p = Paragraph(child, d); st = p.style.name if p.style is not None else ''
        blips = child.findall('.//' + qn('a:blip'))
        t = p.text.strip(); chars += len(t)
        if blips:
            rid = blips[0].get(qn('r:embed')); print(f'  <IMG {d.part.rels[rid].target_ref}>')
        elif st.startswith('Heading') or st in ('Title', 'Caption') or st.lower().startswith('toc') or 'Company' in st:
            print(f'[{st}] {t}')
        elif t:
            print(f'    p({len(t)}) {t[:46]}…')
    elif tag == 'tbl':
        tb = Table(child, d); print(f'  <TABLE {len(tb.rows)}x{len(tb.columns)}>')
        for r in tb.rows:
            seen = set(); cells = []
            for c in r.cells:
                if id(c._tc) in seen: continue
                seen.add(id(c._tc)); cells.append(c.text.strip().replace('\n', ' / ')[:34])
            print('      |', ' | '.join(cells))
print('total chars', chars)
