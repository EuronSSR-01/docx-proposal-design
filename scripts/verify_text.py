# -*- coding: utf-8 -*-
"""Check that the text of the source document is present, unchanged, in the redesigned one.

usage: python verify_text.py <doc dir> [docx to check]        default: <doc dir>/out.docx
       (pass the delivered file, or a version the user edited, as the second argument to check that one)
Reads <doc>/spec.json:  removed = source texts dropped on purpose,  captions = renumbered figure captions.
If <doc>/content/source_content.json exists (the untouched original, when content.json carries additions),
the original is checked first and the additions are listed separately.
"""
import sys, io, re, json, pathlib
from docx import Document
from docx.oxml.ns import qn

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
doc = pathlib.Path(sys.argv[1]).resolve()
target = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else doc / 'out.docx'
spec = json.load(open(doc / 'spec.json', encoding='utf-8'))


def all_text(path):
    out = []
    for p in Document(path).element.body.iter(qn('w:p')):
        t = ''.join(x.text or '' for x in p.iter(qn('w:t')))
        if t.strip():
            out.append(t)
    return out


def norm(s):
    return re.sub(r'\s+', '', s)


def blocks_text(blocks):
    out = []
    for b in blocks:
        if b['kind'] == 'p':
            if b['text'].strip():
                out.append((b['style'], b['text']))
        else:
            out += [('cell', ''.join(c)) for r in b['rows'] for c in r]
    return out


new = all_text(target)
blob = norm(' '.join(new))
removed, renamed = set(spec.get('removed', [])), spec.get('captions', {})


def check(label, want):
    missing, changed = [], []
    for style, t in want:
        if style.lower().startswith('toc '):       # static contents lines of the source: "第一章 方案概述<tab>3"
            t = re.sub(r'^第.章\s*', '', t.split('\t')[0])
        if t in removed:
            continue
        if t in renamed:
            changed.append((t, renamed[t]))
            t = renamed[t]
        if norm(t) not in blob:
            missing.append((style, t))
    print(f'[{label}] text blocks: {len(want)} | MISSING: {len(missing)} | renumbered captions: {changed}')
    for m in missing:
        print('   ', m)
    if missing:
        check.failed = True
    return missing


print('document:', target.name, '| paragraphs:', len(new))
print('removed on purpose:', sorted(removed))
content = blocks_text(json.load(open(doc / 'content' / 'content.json', encoding='utf-8')))
original_file = doc / 'content' / 'source_content.json'
if original_file.exists():
    original = blocks_text(json.load(open(original_file, encoding='utf-8')))
    check('original', original)
    have = {norm(t) for _, t in original}
    added = [(s, t) for s, t in content if norm(t) not in have]
    check('additions', added)
    print('additions (text that is not in the original):', len(added))
    for s, t in added:
        print('   +', t[:90])
else:
    check('source', content)
# text that this document has beyond its content file (chapter numbers, contents entries, new captions, company page …)
srcblob = norm(' '.join(t for _, t in content))
extra = [t for t in new if norm(t) not in srcblob]
print('paragraphs that are not verbatim content text (numbers, contents entries, new captions, company page …):', len(extra))
for t in extra:
    print('   +', t[:90])
if getattr(check, 'failed', False):
    print('RESULT: text is missing — fix the build or list intentional removals in spec.removed')
    sys.exit(1)
print('RESULT: every source text is present')
