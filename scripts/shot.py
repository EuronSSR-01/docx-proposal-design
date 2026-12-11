# -*- coding: utf-8 -*-
"""Render a local HTML file to PNG with headless Chrome / Edge.
usage: python shot.py in.html out.png W H [scale] [transparent 0|1]"""
import os, pathlib, subprocess, sys, tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import find_chrome  # noqa: E402

# scratch space (browser profile, intermediate renders): the system temp folder, or DOCX_DESIGN_TMP when set
TMP = pathlib.Path(os.environ.get('DOCX_DESIGN_TMP') or tempfile.gettempdir()) / 'docx-design'
PROFILE = TMP / 'chrome-profile'


def shot(html, out, w, h, scale=3.0, transparent=False):
    chrome = find_chrome()
    if not chrome:
        raise SystemExit('Chrome / Edge not found. Install one, or set the CHROME environment variable to its executable.')
    html = pathlib.Path(html).resolve()
    out = pathlib.Path(out).resolve()
    TMP.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    args = [chrome, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--no-first-run', '--no-default-browser-check',
            '--allow-file-access-from-files', '--disable-extensions', '--disable-background-networking', '--disable-sync',
            f'--user-data-dir={PROFILE}',
            f'--window-size={int(w)},{int(h)}', f'--force-device-scale-factor={scale}',
            f'--screenshot={out}']
    if transparent:
        args.append('--default-background-color=00000000')
    args.append(html.as_uri())
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='ignore', timeout=180)
    if not out.exists():
        raise RuntimeError('screenshot failed: ' + r.stderr[-800:])
    return out


if __name__ == '__main__':
    a = sys.argv
    shot(a[1], a[2], a[3], a[4], float(a[5]) if len(a) > 5 else 3.0, len(a) > 6 and a[6] == '1')
    print('ok', a[2])
