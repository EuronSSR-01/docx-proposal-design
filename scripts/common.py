# -*- coding: utf-8 -*-
"""Shared helpers: locating the skill, the brand preset, Chrome, Node's global modules and the Office apps."""
import io, json, os, pathlib, shutil, subprocess, sys

SKILL = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / 'scripts'
ICONS = SKILL / 'assets' / 'icons'
BRANDS = SKILL / 'assets' / 'brands'


def utf8_stdout():
    if hasattr(sys.stdout, 'buffer') and (sys.stdout.encoding or '').lower().replace('-', '') != 'utf8':
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')


def read_json(p):
    return json.load(open(p, encoding='utf-8'))


def write_json(p, obj):
    json.dump(obj, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def brand_dir(doc_dir, spec=None):
    """spec.brand = name of a preset in assets/brands, or a folder path relative to the document's work folder."""
    doc_dir = pathlib.Path(doc_dir)
    spec = spec if spec is not None else read_json(doc_dir / 'spec.json')
    name = spec.get('brand', 'hanyuan')
    for cand in (doc_dir / name, pathlib.Path(name), BRANDS / name):
        if (cand / 'brand.json').exists():
            return cand.resolve()
    raise SystemExit(f'brand "{name}" not found (looked in {doc_dir / name} and {BRANDS / name})')


def load_brand(doc_dir, spec=None):
    d = brand_dir(doc_dir, spec)
    b = read_json(d / 'brand.json')
    b['_dir'] = str(d)
    return b


def find_chrome():
    cands = [os.environ.get('CHROME'), shutil.which('chrome'), shutil.which('msedge'), shutil.which('chromium'),
             shutil.which('google-chrome')]
    for base in (os.environ.get('PROGRAMFILES'), os.environ.get('PROGRAMFILES(X86)'), os.environ.get('LOCALAPPDATA')):
        if base:
            cands += [os.path.join(base, 'Google', 'Chrome', 'Application', 'chrome.exe'),
                      os.path.join(base, 'Microsoft', 'Edge', 'Application', 'msedge.exe')]
    cands += ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
    for c in cands:
        if c and os.path.exists(c):
            return c
    return None


_NODE_PATH = None


def node_path():
    """Folder that holds the globally installed `docx` package (for NODE_PATH)."""
    global _NODE_PATH
    if _NODE_PATH is None:
        if os.environ.get('NODE_PATH') and os.path.isdir(os.path.join(os.environ['NODE_PATH'].split(os.pathsep)[0], 'docx')):
            _NODE_PATH = os.environ['NODE_PATH']
        else:
            try:
                _NODE_PATH = subprocess.run('npm root -g', shell=True, capture_output=True, text=True, timeout=60).stdout.strip()
            except Exception:
                _NODE_PATH = ''
    return _NODE_PATH


def office_apps():
    """COM ProgIDs available on this machine, in the order used for the reference render."""
    found = []
    try:
        import winreg
        for label, progid in (('word', 'Word.Application'), ('wps', 'KWPS.Application')):
            try:
                winreg.CloseKey(winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, progid + r'\CLSID'))
                found.append((label, progid))
            except OSError:
                pass
    except ImportError:
        pass
    return found


def docx_skill_validator():
    """validate.py of the generic `docx` skill, when that skill is installed next to this one (optional)."""
    cands = [os.environ.get('DOCX_VALIDATE')]
    home = pathlib.Path.home()
    for root in (SKILL.parent, home / '.agents' / 'skills', home / '.codex' / 'skills', home / '.claude' / 'skills',
                 home / '.config' / 'devin' / 'skills'):
        cands.append(str(root / 'docx' / 'scripts' / 'office' / 'validate.py'))
    for c in cands:
        if c and os.path.exists(c):
            return pathlib.Path(c)
    return None
