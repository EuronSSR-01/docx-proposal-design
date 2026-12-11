# -*- coding: utf-8 -*-
"""Render the artwork of a document: runs build(art) from <doc dir>/art.py.

usage: python make_art.py <doc dir>                 everything
       python make_art.py <doc dir> flow arch       only these assets
       python make_art.py <doc dir> 'ic_*' 'deco_*' by prefix
Results go to <doc dir>/art/*.png and art/manifest.json. Look at every new picture before building the document.
"""
import importlib.util, pathlib, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from artlib import Art  # noqa: E402
from common import utf8_stdout  # noqa: E402

utf8_stdout()
if len(sys.argv) < 2:
    raise SystemExit(__doc__)
doc = pathlib.Path(sys.argv[1]).resolve()
spec = importlib.util.spec_from_file_location('doc_art', doc / 'art.py')
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
art = Art(doc, sys.argv[2:])
mod.build(art)
art.save()
