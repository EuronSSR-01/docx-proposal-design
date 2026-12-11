# -*- coding: utf-8 -*-
"""Check that this machine can build and verify documents.   usage: python check_env.py

Required: Python packages, Node with the `docx` package, Chrome or Edge, and Word or WPS (for rendering).
Both Word and WPS are needed for the cross-check that the layout holds in each of them.
"""
import importlib, os, pathlib, subprocess, sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import docx_skill_validator, find_chrome, node_path, office_apps, utf8_stdout  # noqa: E402

utf8_stdout()
ok = True


def row(name, good, detail, fix=''):
    global ok
    print(f'  [{"ok" if good else "MISSING"}] {name}: {detail}' + (f'\n         fix: {fix}' if not good and fix else ''))
    return good


print('Python packages')
for mod, pip in (('docx', 'python-docx'), ('fitz', 'pymupdf'), ('PIL', 'pillow'), ('numpy', 'numpy'), ('win32com.client', 'pywin32')):
    try:
        importlib.import_module(mod)
        row(pip, True, 'installed')
    except Exception:
        ok = row(pip, False, 'not installed', f'pip install {pip}') and ok

print('Node')
try:
    v = subprocess.run('node -v', shell=True, capture_output=True, text=True, timeout=30).stdout.strip()
    ok = row('node', bool(v), v or 'not found', 'install Node.js') and ok
except Exception:
    ok = row('node', False, 'not found', 'install Node.js') and ok
np = node_path()
pkg = os.path.join(np, 'docx', 'package.json') if np else ''
if pkg and os.path.exists(pkg):
    import json
    ver = json.load(open(pkg, encoding='utf-8'))['version']
    row('docx (npm, global)', True, f'{ver}' + ('' if ver.startswith('9.') else '  — developed with 9.7.1; if the build fails, npm install -g docx@9.7.1'))
else:
    ok = row('docx (npm, global)', False, 'not found', 'npm install -g docx@9.7.1') and ok

print('Browser (renders the artwork)')
c = find_chrome()
ok = row('Chrome / Edge', bool(c), c or 'not found', 'install Chrome, or set CHROME to a Chromium-based browser') and ok

print('Office (renders the document, fills in page numbers)')
apps = dict(office_apps())
row('Microsoft Word', 'word' in apps, 'installed' if 'word' in apps else 'not installed')
row('WPS Office', 'wps' in apps, 'installed' if 'wps' in apps else 'not installed')
if not apps:
    ok = False
    print('         fix: Word or WPS is required. Without them the document can be built but not checked — do not deliver unchecked work.')
elif len(apps) == 1:
    print('         note: only one of the two is installed, so the Word/WPS cross-check cannot run; say so when you hand over.')

print('Fonts used by the default preset')
try:
    import winreg
    names = []
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        try:
            k = winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows NT\CurrentVersion\Fonts')
            i = 0
            while True:
                try:
                    names.append(winreg.EnumValue(k, i)[0])
                    i += 1
                except OSError:
                    break
        except OSError:
            pass
    blob = ' '.join(names).lower()
    for label, keys in (('微软雅黑 (body)', ['microsoft yahei', '微软雅黑']), ('微软雅黑 Light (cover subtitle)', ['yahei light', '雅黑 light']),
                        ('Cambria (numerals)', ['cambria']), ('华文细黑 (running header; ships with Office)', ['stxihei', '华文细黑']),
                        ('Segoe UI (curly quotes)', ['segoe ui'])):
        row(label, any(k in blob for k in keys), 'installed' if any(k in blob for k in keys) else 'not installed — text falls back to another face')
except ImportError:
    print('  (font check needs Windows)')

print('Optional')
v = docx_skill_validator()
row('schema validator of the generic docx skill', bool(v), str(v) if v else 'not installed — only the built-in package checks will run')
print('\nRESULT:', 'ready' if ok else 'not ready — fix the MISSING items above')
sys.exit(0 if ok else 1)
