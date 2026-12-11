# -*- coding: utf-8 -*-
"""Add new material to a document without touching the original text (only when the user asked for additions).

usage: python add_content.py <doc dir> --list      number every block of the ORIGINAL content
       python add_content.py <doc dir>             apply <doc dir>/additions.json

additions.json   { "<number of an original block>": [ "a new paragraph", {"kind": "p", "style": "Heading 2", "text": "…"},
                                                      {"kind": "table", "rows": [[["cell"], ["cell"]], …]} ], … }
                 the new blocks are placed AFTER the block with that number.
The first run keeps the untouched original as content/source_content.json; content/content.json = original + additions.
verify_text.py then checks the original and the additions separately, so both stay traceable.
Every added statement needs a source you checked (product documentation, the user's own words); write the sources down
in <doc dir>/sources.md.
"""
import pathlib, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import read_json, utf8_stdout, write_json  # noqa: E402

utf8_stdout()
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
doc = pathlib.Path(sys.argv[1]).resolve()
content, baseline = doc / 'content' / 'content.json', doc / 'content' / 'source_content.json'
if not baseline.exists():
    baseline.write_bytes(content.read_bytes())
source = read_json(baseline)

if '--list' in sys.argv:
    for i, b in enumerate(source):
        if b['kind'] == 'table':
            print(f'{i:4d}  TABLE  {" | ".join("".join(c)[:12] for c in b["rows"][0])}')
        elif b.get('image'):
            print(f'{i:4d}  IMAGE  {b["image"]}')
        elif b['text'].strip():
            print(f'{i:4d}  {b["style"][:10]:10s}  {b["text"][:60]}')
    raise SystemExit(0)

additions = read_json(doc / 'additions.json')
result, added = [], 0
for i, block in enumerate(source):
    result.append(block)
    for extra in additions.get(str(i), []):
        result.append({'kind': 'p', 'style': 'Normal', 'text': extra} if isinstance(extra, str) else extra)
        added += 1
unknown = [k for k in additions if not (k.isdigit() and int(k) < len(source))]
if unknown:
    raise SystemExit(f'additions.json: no original block numbered {unknown}')
write_json(content, result)
print(f'{len(source)} original blocks + {added} added -> {content}')
