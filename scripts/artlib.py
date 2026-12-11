# -*- coding: utf-8 -*-
"""Artwork toolkit: HTML/CSS -> headless Chrome -> PNG, plus the reusable components
(cover, chapter numerals, step flow, card flow, screenshot stage, picture frame, icon tiles, logos).

A document's own  <doc>/art.py  defines  build(art)  and calls these with its own labels and pictures;
run it with  python make_art.py <doc dir> [asset names | prefix*].
Colours and fonts come from the brand preset, as CSS variables (--brand, --amber, …) and as  art.c['brand'].
"""
import json, os, pathlib, re, sys, urllib.request
from PIL import Image

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import ICONS, load_brand, read_json  # noqa: E402
from shot import shot  # noqa: E402

PXCM = 96 / 2.54
LUCIDE = 'https://unpkg.com/lucide-static@0.460.0/icons/{}.svg'
CHEV = ('<svg class="chev" viewBox="0 0 10 10"><path d="M3 1.5 6.5 5 3 8.5" fill="none" stroke="var(--mid)" '
        'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
ARROW = ('<svg class="arw" viewBox="0 0 28 10"><path d="M2 5h22M19.5 1.5 24.5 5 19.5 8.5" fill="none" stroke="var(--mid)" '
         'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')

# cover geometry (cm): the panel is as wide as the text column of the inner pages
PX, PW, PT, PH = 2.3, 16.4, 4.6, 18.7
HH = PW * 9 / 16
TX, TY = PX + 1.25, PT + 2.4


def uri(p):
    return pathlib.Path(p).resolve().as_uri()


def icon(name, color='currentColor', sw=1.75):
    """Inline SVG of a Lucide icon (assets/icons; fetched once from the network when it is not there yet)."""
    f = ICONS / f'{name}.svg'
    if not f.exists():
        try:
            data = urllib.request.urlopen(LUCIDE.format(name), timeout=20).read()
            f.write_bytes(data)
        except Exception as e:
            have = ', '.join(sorted(p.stem for p in ICONS.glob('*.svg')))
            raise SystemExit(f'icon "{name}" is not in {ICONS} and could not be downloaded ({e}).\nAvailable: {have}')
    s = f.read_text(encoding='utf-8')
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S).strip()
    head, rest = s.split('>', 1)
    head = re.sub(r'\s(width|height|class)="[^"]*"', '', head)
    s = head + '>' + rest
    return s.replace('stroke="currentColor"', f'stroke="{color}"').replace('stroke-width="2"', f'stroke-width="{sw}"')


def _kebab(k):
    return re.sub(r'([A-Z])', lambda m: '-' + m.group(1).lower(), k)


def _rgb(h):
    h = h.lstrip('#')
    return ','.join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


class Art:
    def __init__(self, doc_dir, only=()):
        self.doc = pathlib.Path(doc_dir).resolve()
        self.out = self.doc / 'art'
        self.html = self.out / 'html'
        self.html.mkdir(parents=True, exist_ok=True)
        self.media = self.doc / 'content' / 'media'          # pictures extracted from the source document
        self.only = set(only)
        self.mf = self.out / 'manifest.json'
        self.manifest = json.load(open(self.mf, encoding='utf-8')) if self.mf.exists() else {}
        self.spec = read_json(self.doc / 'spec.json')
        self.brand = load_brand(self.doc, self.spec)
        self.brand_dir = pathlib.Path(self.brand['_dir'])
        self.c = dict(self.brand['colors'])                   # '#RRGGBB' by name, for SVG attributes
        f = self.brand['fonts']
        root = ';'.join(f'--{_kebab(k)}:{v}' for k, v in self.c.items())
        root += ';' + ';'.join(f'--{_kebab(k)}-rgb:{_rgb(v)}' for k, v in self.c.items())
        self.css = f"""
:root{{{root}}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{background:transparent}}
body{{font-family:"{f['body']}","PingFang SC",sans-serif;color:var(--ink);-webkit-font-smoothing:antialiased;text-rendering:geometricPrecision;overflow:hidden}}
.num{{font-family:"Bahnschrift","DIN Alternate","Arial Narrow",Arial,sans-serif;font-feature-settings:"tnum"}}
.serif{{font-family:{f['number']},Georgia,'Times New Roman',serif;font-style:italic;font-weight:700}}
"""
        self.ghost = (f"font-family:{f['number']},Georgia,'Times New Roman',serif;font-style:italic;font-weight:700;"
                      "color:var(--ghost);line-height:1;letter-spacing:-.02em")

    # ── plumbing ──
    def wanted(self, name):
        if not self.only:
            return True
        return name in self.only or any(o.endswith('*') and name.startswith(o[:-1]) for o in self.only)

    def render(self, name, body, w_cm, h_cm, scale=3.2, transparent=True, css='', jpg=False):
        """Render an HTML fragment of w_cm x h_cm to art/<name>.png (16.4 cm = full text width)."""
        if not self.wanted(name):
            return
        w, h = round(w_cm * PXCM), round(h_cm * PXCM)
        html = (f'<!doctype html><html><head><meta charset="utf-8"><style>{self.css}{css}</style></head>'
                f'<body style="width:{w}px;height:{h}px">{body}</body></html>')
        f = self.html / f'{name}.html'
        f.write_text(html, encoding='utf-8')
        o = self.out / f'{name}.png'
        shot(f, o, w, h, scale, transparent)
        if jpg:
            im = Image.open(o).convert('RGB')
            o2 = self.out / f'{name}.jpg'
            im.save(o2, quality=92, subsampling=0, optimize=True)
            o.unlink()
            o = o2
        self.manifest[name] = {'file': o.name, 'w_cm': w / PXCM, 'h_cm': h / PXCM}
        print('rendered', o.name, Image.open(o).size, f'{os.path.getsize(o) / 1024:.0f}KB')

    def save(self):
        json.dump(self.manifest, open(self.mf, 'w', encoding='utf-8'), indent=1)

    # ── cover ──
    def cover(self, hero=None, title=None, sub='', company='', date='', hero_pos='50% 50%'):
        """cover_bg = the artwork behind the live text. hero = a 16:9 picture for the lower half of the panel (optional).
        With a title, cover_preview is rendered too: the same page with the text drawn in, for a quick look."""
        logos = self.brand.get('logo', {})
        logo_html = (f'<img src="{uri(self.brand_dir / logos["dark"])}" '
                     f'style="position:absolute;left:{PX}cm;top:1.95cm;height:1.12cm">') if logos.get('dark') else ''
        css = """
        .page{position:relative;width:21cm;height:29.7cm;background:#fff;overflow:hidden}
        .panel{position:absolute;border-radius:.5cm;overflow:hidden;background:linear-gradient(158deg,var(--brand-light) 0%,var(--brand) 34%,var(--deep) 78%,var(--deeper) 100%)}
        .glow{position:absolute;right:-4cm;top:-5cm;width:14cm;height:14cm;border-radius:50%;background:radial-gradient(circle,rgba(var(--glow-rgb),.34),rgba(var(--glow-rgb),0) 62%)}
        .ring{position:absolute;border-radius:50%;border:1px solid rgba(255,255,255,.085)}
        .r1{right:-3.2cm;top:-3.2cm;width:8.4cm;height:8.4cm}.r2{right:-5.6cm;top:-5.6cm;width:13.2cm;height:13.2cm}
        .r3{right:-8.2cm;top:-8.2cm;width:18.4cm;height:18.4cm;border-color:rgba(255,255,255,.05)}
        .hero{position:absolute;left:0;bottom:0;width:100%;overflow:hidden}
        .hero img{display:block;width:100%;height:100%;object-fit:cover}
        .fade{position:absolute;left:0;top:0;right:0;height:4.2cm;background:linear-gradient(180deg,var(--cover-fade) 0%,rgba(var(--cover-fade-rgb),.82) 22%,rgba(var(--cover-fade-rgb),0) 100%)}
        .mark{position:absolute;right:1.3cm;bottom:1.3cm;width:6.2cm;opacity:.09}
        .r4{left:-6cm;bottom:-6cm;width:15cm;height:15cm}.r5{left:-9cm;bottom:-9cm;width:21cm;height:21cm;border-color:rgba(255,255,255,.05)}
        """
        if hero:
            art = (f'<div class="hero" style="height:{HH}cm"><img src="{uri(hero)}" style="object-position:{hero_pos}">'
                   '<div class="fade"></div></div>')
        else:
            art = '<div class="ring r4"></div><div class="ring r5"></div>'
            if logos.get('symbolGhost'):
                art += f'<img class="mark" src="{uri(self.brand_dir / logos["symbolGhost"])}">'
        for name, preview in (('cover_preview', True), ('cover_bg', False)):
            if preview and not title:
                continue
            txt = ''
            if preview:
                txt = f"""
                <div style="position:absolute;left:{TX}cm;top:{TY}cm;color:#fff;font-weight:700;font-size:38pt;line-height:50pt;letter-spacing:-.01em">{title}</div>
                <div style="position:absolute;left:{TX}cm;top:{TY + 1.8}cm;color:var(--amber-light);font-weight:300;font-size:38pt;line-height:50pt">{sub}</div>
                <div style="position:absolute;right:{PX}cm;top:26.5cm;color:var(--ink);font-weight:700;font-size:12pt">{company}</div>
                <div style="position:absolute;right:{PX}cm;top:27.25cm;color:var(--muted);font-size:10.5pt">{date}</div>"""
            body = f"""
            <div class="page">
              {logo_html}
              <div class="panel" style="left:{PX}cm;top:{PT}cm;width:{PW}cm;height:{PH}cm">
                <div class="glow"></div><div class="ring r1"></div><div class="ring r2"></div><div class="ring r3"></div>
                {art}
              </div>
              <div style="position:absolute;left:{PX}cm;width:{PW}cm;top:26.05cm;height:1px;background:var(--line)"></div>
              {txt}
            </div>"""
            self.render(name, body, 21, 29.7, scale=2.6, transparent=False, css=css, jpg=True)

    # ── chapter numerals, "Contents", company mark (sit behind the chapter titles) ──
    def deco(self, name, ghost_html):
        body = f"""<div style="position:relative;width:16.4cm;height:3.0cm;overflow:hidden">
      {ghost_html}</div>"""
        self.render(name, body, 16.4, 3.0, scale=3.2, transparent=True)

    def decos(self, chapters=None):
        """Pale numerals 01..N for the chapter openers, plus the contents and company-page decorations.
        chapters: number of numbered chapters; default = the level-1 headings of content.json."""
        if chapters is None:
            blocks = read_json(self.doc / 'content' / 'content.json')
            chapters = sum(1 for b in blocks if b['kind'] == 'p' and (b.get('level') == 1 or b.get('style') == 'Heading 1'))
        for n in range(1, chapters + 1):
            self.deco(f'deco_{n:02d}', f'<div style="position:absolute;right:.05cm;top:-.44cm;font-size:84pt;{self.ghost}">{n:02d}</div>')
        self.deco('deco_toc', f'<div style="position:absolute;right:.05cm;top:.36cm;font-size:46pt;{self.ghost}">Contents</div>')
        symbol = self.brand.get('logo', {}).get('symbolGhost')
        ghost_html = (f'<img src="{uri(self.brand_dir / symbol)}" '
                      'style="position:absolute;right:.05cm;top:.16cm;height:1.95cm">') if symbol else ''
        self.deco('deco_about', ghost_html)

    # ── numbered step flow: circles on a rail ──
    def flow(self, name, eyebrow, steps, groups=None, height=None):
        """steps: (label, icon, kind[, tag]); kind '' | 'key' (accent) | 'opt' (dashed) | 'dark' (brand colour).
        groups: optional (label, first, last, tone) zones drawn behind the nodes, 1-based inclusive; tone '' | 'dark'.
        Use at most one 'key' node: the step the reader must not miss."""
        n = len(steps)
        zone_of = {}
        for label, a, b, tone in groups or []:
            for k in range(a, b + 1):
                zone_of[k] = (a, tone)
        cols = ''
        for i, st in enumerate(steps):
            label, ic, kind = st[0], st[1], st[2]
            tag = f'<div class="tag">{st[3]}</div>' if len(st) > 3 and st[3] else ''
            fg = {'key': self.c['ink'], 'dark': '#FFFFFF'}.get(kind, self.c['brand'])
            chev = CHEV if i else ''
            if chev and groups and zone_of.get(i) == zone_of.get(i + 1):      # chevron inside a zone: blend with the zone
                chev = chev.replace('class="chev"', 'class="chev %s"' % ('zd' if zone_of[i + 1][1] == 'dark' else 'zl'))
            cols += (f'<div class="step">{chev}<div class="no num">{i + 1:02d}</div>'
                     f'<div class="node {kind}">{icon(ic, fg, 1.7)}</div>'
                     f'<div class="lab">{label}</div>{tag}</div>')
        zones = ''
        height = height or (5.0 if groups else 4.55)
        if groups:
            for label, a, b, tone in groups:
                left = (a - 1) / n * 100
                width = (b - a + 1) / n * 100
                zones += (f'<div class="zone {tone}" style="left:calc({left:.3f}% + .12cm);width:calc({width:.3f}% - .24cm)">'
                          f'<span>{label}</span></div>')
        body = f"""<div class="stage"><div class="eyebrow"><span>{eyebrow}</span></div>
      <div class="track">{zones}<div class="rail"></div>{cols}</div></div>"""
        css = f"""
    .stage{{position:relative;width:16.4cm;height:{height}cm;background:var(--bg);border-radius:.28cm;padding:.48cm .5cm 0 .5cm}}
    .eyebrow{{display:flex;align-items:center;gap:.22cm;font-size:9pt;font-weight:700;color:var(--ink);letter-spacing:.12em}}
    .track{{position:relative;display:grid;grid-template-columns:repeat({n},1fr);margin-top:.42cm}}
    .rail{{position:absolute;left:{50 / n:.2f}%;right:{50 / n:.2f}%;top:1.03cm;height:1.5px;background:var(--soft)}}
    .step{{position:relative;display:flex;flex-direction:column;align-items:center}}
    .no{{font-size:9pt;color:var(--mid);font-weight:600;letter-spacing:.06em;height:.45cm;line-height:.45cm}}
    .node{{position:relative;width:1.16cm;height:1.16cm;border-radius:50%;background:#fff;border:1.2px solid var(--soft);box-shadow:0 0 0 .13cm var(--bg),0 .08cm .22cm rgba(var(--ink-rgb),.10);display:flex;align-items:center;justify-content:center}}
    .node svg{{width:.56cm;height:.56cm}}
    .node.key{{background:var(--amber);border-color:var(--amber-shade);box-shadow:0 0 0 .13cm var(--bg),0 .08cm .26cm rgba(var(--amber-shade-rgb),.38)}}
    .node.opt{{border-style:dashed;border-color:var(--mid)}}
    .node.dark{{background:linear-gradient(150deg,var(--brand-light),var(--tile-deep));border-color:var(--deep)}}
    .lab{{margin-top:.24cm;font-size:9.5pt;font-weight:700;color:var(--ink);white-space:nowrap}}
    .tag{{margin-top:.1cm;font-size:7.5pt;color:var(--muted);border:1px solid var(--soft-line);border-radius:.3cm;padding:.02cm .2cm;background:#fff}}
    .chev{{position:absolute;left:-.13cm;top:.9cm;width:.26cm;height:.26cm;background:var(--bg)}}
    """
        if groups:
            css += """
    .track{margin-top:.36cm;padding-top:.62cm;padding-bottom:.34cm}
    .lab{font-size:8.5pt}
    .chev.zl{background:#fff}.chev.zd{background:var(--tint)}
    .rail{top:1.65cm}
    .zone{position:absolute;top:0;bottom:0;border-radius:.2cm;background:#fff;border:1px solid var(--line)}
    .zone.dark{background:var(--tint);border-color:var(--tint-line)}
    .zone span{position:absolute;left:0;right:0;top:.13cm;text-align:center;font-size:8.5pt;font-weight:700;color:var(--muted);letter-spacing:.08em}
    .zone.dark span{color:var(--brand)}
    .node{box-shadow:0 0 0 .13cm #fff,0 .08cm .22cm rgba(var(--ink-rgb),.10)}
    .node.dark{box-shadow:0 0 0 .13cm var(--tint),0 .08cm .22cm rgba(var(--ink-rgb),.18)}
    """
        self.render(name, body, 16.4, height, css=css)

    # ── stages as cards joined by arrows ──
    def card_flow(self, name, eyebrow, cards, footer=None, height=None):
        """cards: dicts with  tag (small accent label, e.g. '01' or '开办'), title, and either
        items (short labels, set as chips in two columns) or desc (one short line; it does not wrap).
        footer: optional (label, [chips]) shown under a hairline — things that apply to every stage."""
        n = len(cards)
        compact = not any(cd.get('items') for cd in cards)          # title + one line: tighter cards
        gap, pad, padx = (.8, '.26cm .32cm .3cm', .32) if compact else (.9, '.3cm .36cm .32cm', .36)
        room = (16.4 - 1.0 - (n - 1) * gap) / n - 2 * padx          # cm of text width inside a card
        for cd in cards:
            w = sum(1 if '\u2e80' <= ch else .55 for ch in cd.get('desc', '')) * 8.5 * .03528
            if w > room:
                print(f'NOTE card_flow "{name}": the line "{cd["desc"]}" is wider than its card ({w:.1f} > {room:.1f} cm): shorten it or use fewer cards')
        cells = ''
        for i, cd in enumerate(cards):
            if i:
                cells += ARROW
            tag = cd.get('tag', '')
            em = f'<em class="{"serif" if re.fullmatch(r"[0-9]+", tag) else ""}">{tag}</em>' if tag else ''
            inner = (f'<div class="items">{"".join(f"<span>{a}</span>" for a in cd["items"])}</div>' if cd.get('items')
                     else f'<p>{cd.get("desc", "")}</p>')
            cells += f'<div class="card">{em}<b>{cd["title"]}</b>{inner}</div>'
        rows = max((len(cd.get('items', [])) + 1) // 2 for cd in cards)
        has_tag = any(cd.get('tag') for cd in cards)
        card_h = (.26 + (.51 if has_tag else 0) + .56 + .5 + .3) if compact else (.3 + (.5 if has_tag else 0) + .56 + .24 + rows * .72 - .12 + .32)
        foot = ''
        if footer:
            foot = f'<div class="guard"><b>{footer[0]}</b>{"".join(f"<span>{t}</span>" for t in footer[1])}</div>'
        height = height or round(.46 + .42 + .34 + card_h + (1.1 if footer else 0) + .46, 2)
        cols = f' {gap}cm '.join(['1fr'] * n)
        body = f'<div class="stage"><div class="eyebrow">{eyebrow}</div><div class="steps">{cells}</div>{foot}</div>'
        css = f"""
    .stage{{width:16.4cm;height:{height}cm;background:var(--bg);border-radius:.28cm;padding:.46cm .5cm 0}}
    .eyebrow{{font-size:9pt;font-weight:700;color:var(--ink);letter-spacing:.12em}}
    .steps{{display:grid;grid-template-columns:{cols};align-items:center;margin-top:.34cm}}
    .arw{{width:.62cm;height:.24cm;justify-self:center}}
    .card{{background:#fff;border:1px solid var(--line);border-radius:.18cm;padding:{pad};box-shadow:0 .04cm .12cm rgba(var(--ink-rgb),.05)}}
    .card em{{display:block;font-style:normal;color:var(--amber-shade);font-size:9pt;font-weight:700;letter-spacing:.08em}}
    .card em.serif{{font-style:italic;font-size:11pt;letter-spacing:0;line-height:1}}
    .card b{{display:block;font-size:12pt;color:var(--ink);margin-top:.08cm}}
    .card em.serif+b{{margin-top:.12cm}}
    .card p{{font-size:8.5pt;color:var(--muted);margin-top:.1cm;white-space:nowrap}}
    .items{{display:grid;grid-template-columns:1fr 1fr;gap:.12cm;margin-top:.24cm}}
    .items span{{background:var(--bg);border:1px solid var(--line);border-radius:.1cm;font-size:8.5pt;color:var(--ink);text-align:center;height:.6cm;line-height:.58cm;white-space:nowrap}}
    .guard{{display:flex;align-items:center;gap:.22cm;border-top:1px solid var(--line);margin-top:.36cm;padding-top:.24cm;font-size:8.5pt;color:var(--muted)}}
    .guard b{{color:var(--brand);margin-right:.14cm}}
    .guard span{{background:#fff;border:1px solid var(--line);border-radius:.3cm;padding:.03cm .26cm}}
    """
        self.render(name, body, 16.4, height, css=css)

    # ── product screenshot in a window frame on a tinted stage ──
    def stage(self, name, img, win_w_cm=13.6, pad_v=.5):
        """Use one window width for all screenshots of a document."""
        iw, ih = Image.open(img).size
        img_h = win_w_cm * ih / iw
        h = img_h + .44 + pad_v * 2 + .02
        body = f"""<div class="stage" style="height:{h}cm;padding:{pad_v}cm 0"><div class="win" style="width:{win_w_cm}cm">
      <div class="bar"><i></i><i></i><i></i></div><img src="{uri(img)}" style="width:{win_w_cm}cm;height:{img_h}cm"></div></div>"""
        css = """
    .stage{width:16.4cm;background:var(--bg);border-radius:.28cm;display:flex;justify-content:center}
    .win{background:#fff;border-radius:.2cm;overflow:hidden;box-shadow:0 0 0 1px var(--line),0 .3cm .8cm rgba(var(--ink-rgb),.13),0 .05cm .15cm rgba(var(--ink-rgb),.08);align-self:flex-start}
    .bar{height:.44cm;background:#FAFBFD;border-bottom:1px solid #E3E8F0;display:flex;align-items:center;gap:.13cm;padding-left:.26cm}
    .bar i{width:.16cm;height:.16cm;border-radius:50%;background:#D0D9E6}.bar i:first-child{background:var(--amber)}
    .win img{display:block}
    """
        self.render(name, body, 16.4, h, css=css)

    # ── any other picture (photo, chart, diagram of the source) on the same tinted stage ──
    def frame(self, name, img, w_cm=None, pad_v=.4):
        """w_cm: width of the picture on the page; by default as wide as its resolution allows (about 120 px per cm),
        at most 13.6 cm wide and 11.5 cm high, so small pictures are not blown up."""
        iw, ih = Image.open(img).size
        if w_cm is None:
            w_cm = max(6.0, min(13.6, iw / 120 * 2.54))
            w_cm = min(w_cm, 11.5 * iw / ih)
        img_h = w_cm * ih / iw
        h = img_h + pad_v * 2
        body = (f'<div class="stage" style="height:{h}cm;padding:{pad_v}cm 0">'
                f'<img src="{uri(img)}" style="width:{w_cm}cm;height:{img_h}cm"></div>')
        css = """
    .stage{width:16.4cm;background:var(--bg);border-radius:.28cm;display:flex;justify-content:center}
    .stage img{display:block;border-radius:.16cm;box-shadow:0 0 0 1px var(--line),0 .2cm .6cm rgba(var(--ink-rgb),.10)}
    """
        self.render(name, body, 16.4, h, css=css)

    # ── rounded icon tile (icon rows, cards) ──
    def tile(self, name, ic):
        body = ('<div style="width:1.1cm;height:1.1cm;border-radius:.26cm;background:linear-gradient(150deg,var(--brand-light),var(--tile-deep));'
                'display:flex;align-items:center;justify-content:center">'
                f'<div style="width:.58cm;height:.58cm">{icon(ic, "#FFFFFF", 1.7)}</div></div>')
        self.render(name, body, 1.1, 1.1, scale=6)

    def tiles(self, mapping):
        """{'sc1': 'megaphone', …} -> assets ic_sc1, …  Pick icons that say what the section is about."""
        for name, ic in mapping.items():
            self.tile('ic_' + name, ic)

    # ── pieces every document needs: header / contact-band logos and the icons of the company page ──
    def common(self):
        for i, ic in enumerate((self.brand.get('about') or {}).get('icons', []), 1):
            self.tile(f'ic_about{i}', ic)
        for key, dst, w in [('dark', 'logo_dark', 900), ('light', 'logo_light', 1200)]:
            source = self.brand.get('logo', {}).get(key)
            if not source:
                self.manifest.pop(dst, None)
                continue
            if self.wanted(dst):
                im = Image.open(self.brand_dir / source)
                im = im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)
                im.save(self.out / f'{dst}.png')
                self.manifest[dst] = {'file': f'{dst}.png', 'ratio': im.width / im.height}
