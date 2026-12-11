# -*- coding: utf-8 -*-
"""Replace a short piece of text inside a UI screenshot (e.g. a person's name) so that it still looks native.

The old text is re-rendered with headless Chrome over a grid of font sizes / weights / letter-spacings; the variant that
reproduces the original pixels best gives the font parameters and position, and the new text is drawn with exactly those.
"""
import pathlib, sys
import numpy as np
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from shot import TMP as _TMP, shot  # noqa: E402

TMP = _TMP / 'retext'


def _hex(c):
    return '#%02x%02x%02x' % tuple(int(round(v)) for v in c[:3])


def _render(tiles, w, h, bg, name):
    """tiles: list of (text, css). One screenshot, tiles stacked vertically; returns a list of RGB arrays (h, w, 3)."""
    TMP.mkdir(parents=True, exist_ok=True)
    divs = ''.join(
        f'<div style="position:absolute;left:0;top:{k * h}px;width:{w}px;height:{h}px;overflow:hidden">'
        f'<span style="position:absolute;white-space:nowrap;line-height:1;{css}">{text}</span></div>'
        for k, (text, css) in enumerate(tiles))
    html = (f'<!doctype html><html><head><meta charset="utf-8"><style>html,body{{margin:0;background:{bg}}}'
            f'</style></head><body>{divs}</body></html>')
    f = TMP / f'{name}.html'
    f.write_text(html, encoding='utf-8')
    out = shot(f, TMP / f'{name}.png', w, h * len(tiles), 1, False)
    a = np.asarray(Image.open(out).convert('RGB'), dtype=np.float32)
    return [a[k * h:(k + 1) * h] for k in range(len(tiles))]


def _ink(a, bg):
    return np.abs(a - np.asarray(bg, dtype=np.float32)).sum(axis=2) > 60


def _bbox(mask):
    ys, xs = np.where(mask)
    return (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None


def retext(img, box, old, new, family, sizes, weights=(400,), spacings=(0,), color=None, name='t', verbose=True):
    """img: PIL RGB image (modified in place). box: (x0, y0, x1, y1) holding only the old text on a flat background."""
    x0, y0, x1, y1 = box
    crop = np.asarray(img.crop(box).convert('RGB'), dtype=np.float32)
    h, w = crop.shape[:2]
    border = np.concatenate([crop[0], crop[-1], crop[:, 0], crop[:, -1]])
    bg = np.median(border, axis=0)
    if np.abs(border - bg).max() > 40:
        raise ValueError(f'{name}: the box border is not a flat background')
    ink = _ink(crop, bg)
    ob = _bbox(ink)
    if color is None:                       # text colour = the darkest tenth of the inked pixels
        px = crop[ink]
        lum = px.sum(axis=1)
        color = px[lum <= np.percentile(lum, 10)].mean(axis=0)
    PAD = 6
    cands = []
    for s in sizes:
        for wt in weights:
            for ls in spacings:
                for fx in (0, .33, .66):
                    for fy in (0, .5):
                        cands.append((s, wt, ls, fx, fy))

    def css(s, wt, ls, fx, fy):
        return (f"left:{PAD + fx}px;top:{PAD + fy}px;font-family:{family};font-size:{s}px;font-weight:{wt};"
                f"letter-spacing:{ls}em;color:{_hex(color)}")

    W, H = w + 2 * PAD + 40, h + 2 * PAD + 10
    tiles = _render([(old, css(*c)) for c in cands], W, H, _hex(bg), name + '_fit')
    best = None
    for c, t in zip(cands, tiles):
        tb = _bbox(_ink(t, bg))
        if tb is None:
            continue
        for ddx in (-1, 0, 1):
            for ddy in (-1, 0, 1):
                dx, dy = tb[0] - ob[0] + ddx, tb[1] - ob[1] + ddy      # tile coordinate of the crop's origin
                if dx < 0 or dy < 0 or dx + w > W or dy + h > H:
                    continue
                score = np.abs(t[dy:dy + h, dx:dx + w] - crop).mean()
                if best is None or score < best[0]:
                    best = (score, c, dx, dy)
    score, c, dx, dy = best
    out = _render([(new, css(*c))], W, H, _hex(bg), name + '_new')[0][dy:dy + h, dx:dx + w]
    nb = _bbox(_ink(out, bg))
    if nb is None or nb[2] >= w - 1:
        raise ValueError(f'{name}: the new text does not fit into the box')
    img.paste(Image.fromarray(out.astype(np.uint8)), (x0, y0))
    if verbose:
        print(f'{name}: "{old}" -> "{new}"  size {c[0]}px weight {c[1]} spacing {c[2]}em  fit error {score:.2f} (0 = identical)')
    return score
