// Layout engine: builds the redesigned .docx from
//   <doc>/content/content.json   the source text, extracted verbatim (extract.py)
//   <doc>/art/                   rendered artwork + manifest.json (make_art.py, driven by <doc>/art.py)
//   <doc>/spec.json              what is specific to this document (see references/spec-and-art.md)
//   brand preset                 assets/brands/<spec.brand>/brand.json (colours, fonts, logo, company page)
// usage: NODE_PATH=<npm root -g> node build.js <doc dir>      (normally run through pipeline.py)
const fs = require('fs');
const path = require('path');
const D = require('docx');

const DOC = path.resolve(process.argv[2]);
const SKILL = path.resolve(__dirname, '..');
const ART = path.join(DOC, 'art');
const readJson = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const SPEC = readJson(path.join(DOC, 'spec.json'));
const BRAND_DIR = [path.join(DOC, SPEC.brand || 'default'), path.resolve(SPEC.brand || '.'), path.join(SKILL, 'assets', 'brands', SPEC.brand || 'default')]
  .find((d) => fs.existsSync(path.join(d, 'brand.json')));
if (!BRAND_DIR) throw new Error(`brand "${SPEC.brand}" not found`);
const BRAND = readJson(path.join(BRAND_DIR, 'brand.json'));
const MAN = readJson(path.join(ART, 'manifest.json'));
const blocks = readJson(path.join(DOC, 'content', 'content.json'));
const pagesFile = path.join(DOC, 'pages.json');
const PAGES = fs.existsSync(pagesFile) ? readJson(pagesFile) : {};
const outFile = path.join(DOC, 'out.docx');
const notes = [];                                  // things the agent should know about, printed at the end

// ───────────── tokens ─────────────
const cm = (v) => Math.round(v * 567);            // twips
const emu = (v) => Math.round(v * 360000);        // EMU
const hex = (k) => BRAND.colors[k].replace('#', '').toUpperCase();
const C = {
  ink: hex('ink'), brand: hex('brand'), deep: hex('deep'), mid: hex('mid'), soft: hex('soft'), line: hex('line'),
  bg: hex('bg'), paper: hex('paper'), amber: hex('amber'), amberShade: hex('amberShade'), amberLight: hex('amberLight'),
  muted: hex('muted'), body: hex('body'), white: hex('white'), bandMuted: hex('bandMuted'),
};
const face = (n) => ({ ascii: n, eastAsia: n, hAnsi: n, cs: n });
const YH = face(BRAND.fonts.body);
const YHL = face(BRAND.fonts.light);
const NUM = { ascii: BRAND.fonts.number, eastAsia: BRAND.fonts.body, hAnsi: BRAND.fonts.number, cs: BRAND.fonts.number };
const A4 = { width: 11906, height: 16838 };
const MARGIN = { top: cm(2.7), bottom: cm(2.3), left: cm(2.3), right: cm(2.3), header: cm(1.05), footer: cm(0.95) };
const TW = A4.width - MARGIN.left - MARGIN.right; // text width (twips) ≈ 16.4cm
const { AlignmentType: AL, BorderStyle: BS, WidthType: WT, ShadingType: SH, LineRuleType: LR, HeightRule: HR } = D;
const NONE = { style: BS.NONE, size: 0, color: 'auto' };
const NOBORDERS = { top: NONE, bottom: NONE, left: NONE, right: NONE };
const TBL_NOBORDERS = { ...NOBORDERS, insideHorizontal: NONE, insideVertical: NONE };
const CN1 = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九'];
const cnNum = (n) => (n < 10 ? CN1[n] : n < 20 ? `十${CN1[n - 10]}` : `${CN1[Math.floor(n / 10)]}十${CN1[n % 10]}`);
const pad2 = (n) => String(n).padStart(2, '0');

// ───────────── helpers ─────────────
const P = (o) => new D.Paragraph(o);
const HINT = { ...YH, hint: 'eastAsia' };
const T = (text, o = {}) => new D.TextRun({ text, font: HINT, ...o });
// running text: curly quotes are set in a Latin face (narrow glyphs), because Word does not compress
// full-width quotes and would leave a gap before the following punctuation
const QF = { ascii: BRAND.fonts.quote, hAnsi: BRAND.fonts.quote, eastAsia: BRAND.fonts.body, cs: BRAND.fonts.quote };
const Q = (text, o = {}) => text.split(/([‘’“”]+)/).filter((t) => t !== '')
  .map((t) => (/^[‘’“”]+$/.test(t) ? new D.TextRun({ text: t, ...o, font: QF }) : T(t, o)));
// a content item as runs: inline bold of the source is kept
const STRONG = { bold: true, color: C.ink };
const inl = (it, o = {}) => (typeof it === 'string' ? Q(it, o)
  : it.runs ? it.runs.flatMap((r) => Q(r.t, r.b ? { ...o, ...STRONG } : o))
    : Q(it.text, it.bold ? { ...o, ...STRONG } : o));

class X extends D.XmlComponent {
  constructor(name, attrs, kids) {
    super(name);
    if (attrs) this.root.push({ _attr: attrs });
    (kids || []).forEach((k) => this.root.push(k));
  }
}
// complex field with a cached result, so nothing needs updating when the file is opened
function field(instr, cached, run = {}) {
  const r = (kids) => new D.TextRun({ ...run, children: kids });
  return [
    r([new X('w:fldChar', { 'w:fldCharType': 'begin' })]),
    r([new X('w:instrText', { 'xml:space': 'preserve' }, [` ${instr} `])]),
    r([new X('w:fldChar', { 'w:fldCharType': 'separate' })]),
    new D.TextRun({ ...run, text: String(cached) }),
    r([new X('w:fldChar', { 'w:fldCharType': 'end' })]),
  ];
}
function img(name, wcm, extra = {}) {
  const m = MAN[name];
  if (!m) throw new Error(`artwork "${name}" is not in ${path.join(ART, 'manifest.json')}: add it to art.py and run make_art.py`);
  const file = path.join(ART, m.file);
  const ratio = m.h_cm ? m.h_cm / m.w_cm : 1 / m.ratio;
  const w = (wcm / 2.54) * 96;
  return new D.ImageRun({
    type: file.endsWith('.jpg') ? 'jpg' : 'png',
    data: fs.readFileSync(file),
    transformation: { width: w, height: w * ratio },
    altText: { title: extra.alt || name, description: extra.alt || name, name },
    ...(extra.floating ? { floating: extra.floating } : {}),
  });
}
const behind = (hRel, vRel, x = 0, y = 0) => ({
  horizontalPosition: { relative: hRel, offset: emu(x) },
  verticalPosition: { relative: vRel, offset: emu(y) },
  behindDocument: true, allowOverlap: true, lockAnchor: true,
  wrap: { type: D.TextWrappingType.NONE },
  margins: { top: 0, bottom: 0, left: 0, right: 0 },
});
const spacer = (twips) => P({ spacing: { line: twips, lineRule: LR.EXACT, before: 0, after: 0 }, children: [] });
const cell = (o) => new D.TableCell({ borders: NOBORDERS, ...o });
const ex = (pt, o = {}) => ({ line: Math.round(pt * 20), lineRule: LR.EXACT, before: 0, after: 0, ...o });
const au = (o = {}) => ({ line: 240, lineRule: LR.AUTO, before: 0, after: 0, ...o });
const fill = (c) => ({ fill: c, type: SH.CLEAR, color: 'auto' });
// width of a string in em (CJK = 1, Latin ≈ 0.6)
const ems = (s) => [...s].reduce((u, ch) => u + (/[\u2E80-\uFFFF]/.test(ch) ? 1 : 0.6), 0);

// ───────────── content model ─────────────
const levelOf = (b) => b.level || Number((/^Heading (\d)$/.exec(b.style || '') || [])[1] || 0);
const iH1 = blocks.findIndex((b) => b.kind === 'p' && levelOf(b) === 1);
if (iH1 < 0) throw new Error('content.json has no level-1 heading: re-run extract.py with --h1 "<style of the chapter titles>"');
const front = blocks.slice(0, iH1);
const removed = new Set(SPEC.removed || []);
const figures = SPEC.figures || {};        // source picture -> artwork name; null = not used in the body (e.g. moved to the cover)
const captions = SPEC.captions || {};      // caption in the source -> caption in this document (renumbering)
const SC = SPEC.cover || {};

// front matter: title, subtitle ("解决方案": a table cell, a Subtitle paragraph, or one character per paragraph), company, date
const isToc = (b) => b.kind === 'p' && (/^toc/i.test(b.style || '') || (b.style === 'Title' && /^目\s*录$/.test(b.text.trim())));
const titleB = front.find((b) => b.kind === 'p' && b.style === 'Title' && !isToc(b));
const coverTable = front.find((b) => b.kind === 'table');
const frontP = front.filter((b) => b.kind === 'p' && b.text.trim() !== '' && b !== titleB && !isToc(b));
const oneChar = frontP.filter((b) => b.text.trim().length === 1);
const subB = frontP.find((b) => b.style === 'Subtitle');
const companyB = frontP.find((b) => /公司$/.test(b.text.trim()));
const dateB = frontP.find((b) => /\d{4}\s*年\s*\d{1,2}\s*月/.test(b.text) && b.text.trim().length <= 24);
const tocTitleB = front.find((b) => isToc(b) && !/^toc \d/.test(b.style || ''));
const cover = {
  title: SC.title || (titleB ? titleB.text : ''),
  sub: SC.sub !== undefined ? SC.sub : coverTable ? coverTable.rows[0][0].join('') : subB ? subB.text : oneChar.map((b) => b.text.trim()).join(''),
  company: SC.company || (companyB ? companyB.text : BRAND.company),
  date: SC.date !== undefined ? SC.date : dateB ? dateB.text : '',
  tocTitle: tocTitleB ? tocTitleB.text : '目录',
};
if (!cover.title) throw new Error('no title found in the source: set spec.cover.title');

// turn source blocks into layout items
function toItems(list) {
  const items = [];
  for (const b of list) {
    if (b.kind === 'table') {
      items.push({ type: 'table', rows: b.rows.map((r) => r.map((c) => (Array.isArray(c) ? c : [c]))) });
    } else if (b.image) {
      const asset = b.image in figures ? figures[b.image] : MAN[`fig_${path.parse(b.image).name}`] ? `fig_${path.parse(b.image).name}` : undefined;
      if (asset === undefined) throw new Error(`no artwork for the source picture ${b.image}: add it to spec.figures (name of an art asset, or null to leave it out) `
        + `or render it as fig_${path.parse(b.image).name} in art.py`);
      items.push({ type: 'img', asset });
    } else if (b.text !== '') {
      const lv = levelOf(b);
      const type = lv === 2 ? 'h2' : lv >= 3 ? 'h3' : b.list ? 'li'
        : { Caption: 'caption', 'Company Name': 'company', 'Company Heading': 'bizhead' }[b.style] || 'p';
      const text = type === 'caption' && captions[b.text] ? captions[b.text] : b.text;
      items.push({ type, text, runs: b.runs, bold: b.bold, ...(b.list ? { ordered: b.list.type === 'number', level: b.list.level || 0 } : {}) });
    }
  }
  // pictures that are not used in the body leave together with their caption; texts listed in spec.removed are dropped
  return items.filter((it, i, all) => !(it.type === 'img' && it.asset === null)
    && !(it.type === 'caption' && i > 0 && all[i - 1].type === 'img' && all[i - 1].asset === null)
    && !(it.text !== undefined && removed.has(it.text)));
}

const chapters = [];
blocks.slice(iH1).forEach((b) => {
  if (b.kind === 'p' && levelOf(b) === 1) chapters.push({ title: b.text, numId: b.numId, src: [] });
  else chapters[chapters.length - 1].src.push(b);
});
chapters.forEach((ch) => { ch.items = toItems(ch.src); });
// extra figures (product screenshots): placed at the end of a section, or after its n-th paragraph
(SPEC.sectionFigures || []).forEach((f) => {
  const ch = chapters.find((c) => c.items.some((it) => it.type === 'h2' && it.text === f.h2));
  if (!ch) throw new Error(`spec.sectionFigures: section "${f.h2}" not found`);
  let i = ch.items.findIndex((it) => it.type === 'h2' && it.text === f.h2) + 1;
  let seen = 0;
  while (i < ch.items.length && ch.items[i].type !== 'h2' && !(f.afterParagraph && seen >= f.afterParagraph)) {
    if (ch.items[i].type === 'p') seen += 1;
    i += 1;
  }
  ch.items.splice(i, 0, { type: 'img', asset: f.asset }, ...(f.caption ? [{ type: 'caption', text: f.caption }] : []));
});
// the company page: taken from the source when it has one, otherwise from the brand preset
const ABOUT = BRAND.about || {};
const isAbout = (ch) => ch.items.some((it) => it.type === 'company') || (ABOUT.title && ch.title === ABOUT.title);
if (['shared', 'brand', true].includes(SPEC.about) && !chapters.some(isAbout)) {
  chapters.push({ title: ABOUT.title, numId: '0', items: readJson(path.join(BRAND_DIR, ABOUT.file)) });
}
// headings that carry their own numbers ("第一部分 …", "1. …") keep them; otherwise chapters are numbered 第X章 / X.Y
const SELF_H1 = /^(第[一二三四五六七八九十百\d]+(?:部分|章|节|篇|部|编)|[一二三四五六七八九十百]+、|\d+[.、．](?!\d)|\d+[\s\u3000])/;
const selfNumbered = chapters.filter((c) => SELF_H1.test(c.title)).length;
const NUMBERING = SPEC.numbering || (selfNumbered > 0 && selfNumbered >= chapters.length / 2 ? 'none' : 'chapter');
let n = 0;
chapters.forEach((ch) => {
  ch.about = isAbout(ch);
  ch.numbered = !(ch.about || ch.numId === '0' || (SPEC.unnumbered || []).includes(ch.title));
  ch.no = ch.numbered ? ++n : 0;
  ch.bm = ch.numbered ? `ch${ch.no}` : ch.about ? 'about' : `x${chapters.indexOf(ch)}`;
  ch.h2s = ch.items.filter((i) => i.type === 'h2').map((i) => i.text);
});
const pageOf = (bm, fallback) => String(PAGES[bm] || fallback);

// what the source has before its first chapter besides title / subtitle / company / date / contents (a foreword, a picture …)
const consumed = new Set([titleB, subB, companyB, dateB, coverTable, ...oneChar]);
const preface = toItems(front.filter((b) => !consumed.has(b) && !isToc(b) && !(b.kind === 'p' && b.text.trim() === BRAND.name)));
if (preface.length) notes.push(`the source has ${preface.length} block(s) before its first chapter that are not cover data; they are laid out on a page after the contents `
  + `(first: "${(preface.find((x) => x.text) || {}).text || 'picture'}"). List a text in spec.removed to leave it out.`);

// split a chapter into [intro items] + [{h2, items}]
function sections(items) {
  const pre = []; const secs = [];
  for (const it of items) {
    if (it.type === 'h2') secs.push({ h2: it.text, items: [] });
    else if (secs.length) secs[secs.length - 1].items.push(it);
    else pre.push(it);
  }
  return { pre, secs };
}

// ───────────── block renderers ─────────────
// own numbers of a heading are set like the automatic ones (amber), without changing a character
const OWN_H1 = /^(第[一二三四五六七八九十百\d]+(?:部分|章|节|篇|部|编)|[一二三四五六七八九十百]+、|\d+[.、．](?!\d)|\d+(?=[\s\u3000]))([\s\u3000]*)(.+)$/;
const OWN_H2 = /^(\d+(?:\.\d+)*(?:[.、．](?!\d)|(?=[\s\u3000]))|[（(][一二三四五六七八九十百\d]+[)）]|[一二三四五六七八九十百]+、)([\s\u3000]*)(.+)$/;
// the gap between a heading's own number and its title: the source's whitespace; a thin space when the source has none
// and the number does not end in punctuation (full-width punctuation already carries its own space)
const gapAfter = (num, ws) => ws || (/[、．.)）]$/.test(num) ? '' : '\u2002');
function h2Runs(text) {
  const m = NUMBERING === 'none' ? OWN_H2.exec(text) : null;
  if (!m) return Q(text);
  // Latin numbers like the automatic ones (Cambria bold italic); Chinese numerals upright, they do not take italics well
  const num = /[\u4e00-\u9fff]/.test(m[1]) ? T(m[1], { color: C.amberShade }) : new D.TextRun({ text: m[1], font: NUM, bold: true, italics: true, color: C.amberShade, size: 28 });
  return [num, T(gapAfter(m[1], m[2])), ...Q(m[3])];
}
const H2 = (text, o = {}) => P({ heading: D.HeadingLevel.HEADING_2, ...o, children: h2Runs(text) });
const H3 = (it) => P({ heading: D.HeadingLevel.HEADING_3, children: inl(it.text) });
const body = (it, o = {}) => P({ style: 'BodyP', widowControl: true, ...o, children: inl(it) });
function caption(text) {
  const m = /^((?:图|表)\s*[\d.\-]+)(\s*)(.*)$/.exec(text);
  return P({ style: 'Caption', children: m ? [T(m[1], { bold: true, color: C.brand }), T(m[2] + m[3])] : [T(text)] });
}
const figure = (asset, alt, o = {}) => P({ style: 'Figure', ...o, children: [img(asset, 16.4, { alt })] });
// diagrams that visualise one sentence follow the paragraph that contains it
const afterUsed = new Set();
const afterParagraph = (text) => (SPEC.after || []).filter((a) => text.includes(a.match)).map((a) => {
  afterUsed.add(a.match);
  return figure(a.asset, a.alt, { spacing: au({ before: a.before === undefined ? 100 : a.before, after: a.after === undefined ? 240 : a.after }), keepNext: false });
});

function dataTable(rows, widths) {
  const head = rows[0]; const data = rows.slice(1);
  const PAD = 150;
  const mk = (paras, i, o) => cell({
    width: { size: widths[i], type: WT.DXA }, verticalAlign: D.VerticalAlign.CENTER,
    margins: { top: 95, bottom: 95, left: PAD, right: PAD }, ...o.cell,
    children: (paras.length ? paras : ['']).map((txt) => P({ style: 'TableText', keepNext: !!o.keep, children: Q(txt, o.run) })),
  });
  // header = one merged, filled cell with tab-aligned labels: a single rectangle, so PDF viewers show no seams
  const stops = []; let x = 0;
  widths.slice(0, -1).forEach((w) => { x += w; stops.push({ type: D.TabStopType.LEFT, position: x }); });
  const headRuns = [];
  head.forEach((t, i) => { if (i) headRuns.push(T('\t')); headRuns.push(T(t.join(''), { bold: true, color: C.white })); });
  return new D.Table({
    width: { size: TW, type: WT.DXA }, columnWidths: widths, layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
    rows: [
      new D.TableRow({
        tableHeader: true, cantSplit: true, height: { value: cm(0.9), rule: HR.ATLEAST },
        children: [cell({
          width: { size: TW, type: WT.DXA }, columnSpan: widths.length, shading: fill(C.brand), verticalAlign: D.VerticalAlign.CENTER,
          margins: { top: 95, bottom: 95, left: PAD, right: PAD },
          children: [P({ style: 'TableText', keepNext: true, tabStops: stops, children: headRuns })],
        })],
      }),
      ...data.map((r, ri) => new D.TableRow({
        cantSplit: true,
        children: r.map((paras, i) => mk(paras, i, {
          keep: ri < data.length - 1,
          cell: {
            shading: fill(ri % 2 ? C.paper : C.white),
            borders: { ...NOBORDERS, bottom: { style: BS.SINGLE, size: 4, color: C.line } },
          },
          run: i === 0 ? { bold: true, color: C.ink } : {},
        })),
      })),
    ],
  });
}
// column widths from the text: every column wide enough for its longest entry when that fits, otherwise in proportion
function autoWidths(rows) {
  const cols = Math.max(...rows.map((r) => r.length));
  const need = Array.from({ length: cols }, (_, i) => Math.max(...rows.map((r) => (r[i] ? Math.max(...r[i].map(ems)) : 0))) * 9.5 * 20 + 2 * 150 + 60);
  const total = need.reduce((a, b) => a + b, 0);
  const min = cm(2.2);
  let w = total <= TW ? need.map((x) => x + (TW - total) / cols) : need.map((x) => Math.max(min, (x / total) * TW));
  const scale = TW / w.reduce((a, b) => a + b, 0);
  w = w.map((x) => Math.floor(x * scale));
  w[cols - 1] += TW - w.reduce((a, b) => a + b, 0);
  return w;
}

// tables are handled in document order: spec.tables[k] = { layout: 'cards', icons } | { layout: 'table', widths (cm, last column = rest) }
let tableSeq = 0;
function renderTable(rows) {
  const t = (SPEC.tables || [])[tableSeq++] || { layout: 'table' };
  const cols = Math.max(...rows.map((r) => r.length));
  if (t.layout === 'cards') {
    if (cols === 3 && rows.every((r) => r.length === 3)) return moduleCards(rows.map((r) => r.map((c) => c.join(''))), t.icons);
    notes.push(`table ${tableSeq} is set to "cards" but does not have exactly three columns: laid out as a table`);
  }
  if (rows.some((r) => r.length !== cols)) {
    notes.push(`table ${tableSeq} has rows of different lengths (merged cells in the source): short rows are padded, check it`);
    rows = rows.map((r) => [...r, ...Array.from({ length: cols - r.length }, () => [''])]);
  }
  if (!t.widths) return [dataTable(rows, autoWidths(rows))];
  const w = t.widths.map(cm);
  return [dataTable(rows, [...w, TW - w.reduce((a, b) => a + b, 0)])];
}

let listSeq = 0;
function renderItems(items) {
  const out = [];
  items.forEach((it, i) => {
    const next = items[i + 1]; const prev = items[i - 1];
    if (it.type === 'h2') out.push(H2(it.text, (SPEC.breakBefore || []).includes(it.text) ? { pageBreakBefore: true } : {}));
    else if (it.type === 'h3') out.push(H3(it));
    else if (it.type === 'img') out.push(figure(it.asset, next && next.type === 'caption' ? next.text : ''));
    else if (it.type === 'caption') out.push(caption(it.text));
    else if (it.type === 'table') out.push(...renderTable(it.rows));
    else if (it.type === 'li') {
      if (!prev || prev.type !== 'li' || (prev.ordered !== it.ordered && prev.level === it.level)) listSeq += 1;
      const last = !next || next.type !== 'li';
      const gap = prev && prev.type === 'table' ? { before: 200 } : {};
      out.push(P({ style: 'ListP', numbering: { reference: it.ordered ? 'ol' : 'ul', level: Math.min(it.level, 1), instance: listSeq },
        ...(last || gap.before ? { spacing: ex(19, { ...gap, after: last ? 150 : 70 }) } : {}), children: inl(it) }));
    } else if (it.type === 'p') {
      const tight = next && next.type === 'table';
      const before = prev && prev.type === 'table' ? { before: 200 } : {};      // a table has no space after it of its own
      out.push(body(it, tight ? { spacing: ex(19, { ...before, after: 220 }), keepNext: true }
        : next && next.type === 'li' ? { spacing: ex(19, { ...before, after: 90 }), keepNext: true }
          : before.before ? { spacing: ex(19, { ...before, after: 150 }) } : {}));
      out.push(...afterParagraph(it.text));
    }
  });
  return out;
}

// chapter opener: Heading 1 + ghost numeral anchored behind the text
function chapterHead(ch) {
  const own = NUMBERING === 'none' && ch.numbered ? OWN_H1.exec(ch.title) : null;
  // the pale numeral sits at the right end of the title line: leave it out when the title reaches that far
  const width = own ? ems(own[1]) * 0.53 + 0.3 + ems(own[3]) * 0.917 : (NUMBERING === 'chapter' && ch.numbered ? 2.1 : 0) + ems(ch.title) * 0.917;
  const deco = width > 12.9 ? null : ch.numbered ? `deco_${pad2(ch.no)}` : ch.about ? 'deco_about' : null;
  if (width > 15.6) notes.push(`chapter title "${ch.title}" is longer than one line: check its page`);
  const title = own
    ? [T(own[1], { size: 30, color: C.amberShade }), T(gapAfter(own[1], own[2])), new D.Bookmark({ id: ch.bm, children: [T(own[3])] })]
    : [new D.Bookmark({ id: ch.bm, children: [T(ch.title)] })];
  return P({
    heading: D.HeadingLevel.HEADING_1, pageBreakBefore: true,
    ...(NUMBERING === 'chapter' && !ch.numbered ? { numbering: false } : {}),
    children: [
      ...(deco && MAN[deco] ? [img(deco, 16.4, { alt: ' ', floating: behind(D.HorizontalPositionRelativeFrom.MARGIN, D.VerticalPositionRelativeFrom.MARGIN) })] : []),
      ...title,
    ],
  });
}

// layouts that turn sections into rows or cards only hold paragraphs: refuse anything that would silently drop content
function onlyParagraphs(ch, secs, layout) {
  secs.forEach((s) => {
    const other = s.items.filter((x) => x.type !== 'p');
    if (other.length) throw new Error(`chapter ${ch.no} uses the "${layout}" layout, but its section "${s.h2}" contains a ${other[0].type}: `
      + 'remove the layout from spec.chapters for this chapter');
  });
}

// rows of "icon + section" separated by hairlines; tight = smaller gaps, when one more row has to fit on the page
function iconRows(secs, icons, tight) {
  const W0 = cm(1.55);
  const padT = cm(tight ? 0.26 : 0.42); const padB = cm(tight ? 0.1 : 0.2);
  return new D.Table({
    width: { size: TW, type: WT.DXA }, columnWidths: [W0, TW - W0], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
    rows: secs.map((s, i) => {
      const line = { ...NOBORDERS, bottom: i < secs.length - 1 ? { style: BS.SINGLE, size: 4, color: C.line } : NONE };
      const texts = s.items.filter((x) => x.type === 'p');
      return new D.TableRow({
        cantSplit: true,
        children: [
          cell({ width: { size: W0, type: WT.DXA }, borders: line, margins: { top: padT, bottom: padB, left: 0, right: 0 },
            children: [P({ style: 'IconP', children: [img(icons[i], 1.1, { alt: s.h2 })] })] }),
          cell({ width: { size: TW - W0, type: WT.DXA }, borders: line, margins: { top: padT, bottom: padB, left: 0, right: 0 },
            children: [H2(s.h2, { spacing: ex(22, { before: tight ? 60 : 90, after: 110 }) }),
              ...texts.map((t, k) => body(t, k === texts.length - 1 ? { spacing: ex(19, { after: tight ? 0 : 60 }) }
                : (tight ? { spacing: ex(19, { after: 110 }) } : {})))] }),
        ],
      });
    }),
  });
}

// tinted cards with an accent rule
function card(children, width, span) {
  return cell({
    width: { size: width, type: WT.DXA }, columnSpan: span, shading: fill(C.bg),
    borders: { ...NOBORDERS, top: { style: BS.SINGLE, size: 18, color: C.amber } },
    margins: { top: cm(0.45), bottom: cm(0.42), left: cm(0.5), right: cm(0.5) },
    children,
  });
}
const fullCard = (children) => new D.Table({ width: { size: TW, type: WT.DXA }, columnWidths: [TW], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
  rows: [new D.TableRow({ cantSplit: true, children: [card(children, TW)] })] });
const gapCell = (w, span) => cell({ width: { size: w, type: WT.DXA }, columnSpan: span, children: [spacer(40)] });
const gapRow = (widths, h) => new D.TableRow({ height: { value: h, rule: HR.EXACT }, children: widths.map((w) => gapCell(w)) });

// two-column card grid; an odd last card spans the full width (as its own table, so its accent rule is not broken)
function cardGrid(count, one) {
  const G = cm(0.4); const W = Math.floor((TW - G) / 2); const widths = [W, G, TW - W - G];
  const rows = []; let tail = [];
  for (let i = 0; i < count; i += 2) {
    if (i) rows.push(gapRow(widths, G));
    if (i + 1 < count) {
      rows.push(new D.TableRow({ cantSplit: true, children: [card(one(i, widths[0]), widths[0]), gapCell(G), card(one(i + 1, widths[2]), widths[2])] }));
    } else {
      rows.pop();
      tail = [...(count > 1 ? [spacer(G)] : []), fullCard(one(i, TW))];
    }
  }
  return [...(rows.length ? [new D.Table({ width: { size: TW, type: WT.DXA }, columnWidths: widths, layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS, rows })] : []), ...tail];
}

// sections as cards: icon, numbered heading, text
function valueCards(secs, icons) {
  return cardGrid(secs.length, (i) => [
    P({ style: 'IconP', spacing: au({ after: 150 }), children: [img(icons[i], 1.1, { alt: secs[i].h2 })] }),
    H2(secs[i].h2, { spacing: ex(22, { after: 90 }) }),
    ...secs[i].items.filter((x) => x.type === 'p').map((t) => body(t, { spacing: ex(19), alignment: AL.LEFT })),
  ]);
}

// a three-column table as cards: first column = card title, the other two header words become labels
function moduleCards(rows, icons) {
  const [hName, hCap, hRes] = rows[0];
  const data = rows.slice(1);
  if (!icons || icons.length < data.length) throw new Error(`spec.tables: the "cards" layout needs ${data.length} icons (one per row)`);
  const label = (t) => P({ style: 'CardLabel', children: [T(t)] });
  const IW = cm(1.25);
  const headRow = (ic, name, inner) => new D.Table({
    width: { size: inner, type: WT.DXA }, columnWidths: [IW, inner - IW], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
    rows: [new D.TableRow({ children: [
      cell({ width: { size: IW, type: WT.DXA }, verticalAlign: D.VerticalAlign.CENTER, margins: { top: 0, bottom: 0, left: 0, right: 0 },
        children: [P({ style: 'IconP', children: [img(ic, 0.95, { alt: name })] })] }),
      cell({ width: { size: inner - IW, type: WT.DXA }, verticalAlign: D.VerticalAlign.CENTER, margins: { top: 0, bottom: 0, left: 0, right: 0 },
        children: [P({ style: 'CardHead', spacing: ex(19), children: [T(name)] })] }),
    ] })],
  });
  return [
    P({ style: 'Eyebrow', children: [T(hName)] }),
    ...cardGrid(data.length, (i, w) => [
      headRow(icons[i], data[i][0], w - cm(1.0)),
      label(hCap), P({ style: 'CardText', children: Q(data[i][1]) }),
      label(hRes), P({ style: 'CardText', children: Q(data[i][2]) }),
    ]),
  ];
}

// company page: name, introduction, one card per line of business, contact band at the foot of the page
function aboutPage(ch) {
  const out = [chapterHead(ch)];
  const company = ch.items.find((i) => i.type === 'company');
  const firstBiz = ch.items.findIndex((i) => i.type === 'bizhead');
  const intro = ch.items.slice(0, firstBiz < 0 ? ch.items.length : firstBiz).filter((i) => i.type === 'p');
  const biz = [];
  ch.items.slice(firstBiz < 0 ? ch.items.length : firstBiz).forEach((it) => {
    if (it.type === 'bizhead') biz.push({ head: it.text, ps: [] });
    else if (it.type === 'p') biz[biz.length - 1].ps.push(it.text);
  });
  // the last paragraph of the last block is the contact line ("官网　example.com")
  const site = biz.length && biz[biz.length - 1].ps.length > 1 ? biz[biz.length - 1].ps.pop() : null;
  if (company) out.push(P({ style: 'CompanyName', children: [T(company.text)] }));
  intro.forEach((p) => out.push(P({ style: 'Lead', spacing: ex(22.5, { before: 40 }), children: Q(p.text) })));
  out.push(spacer(cm(0.6)));   // keeps the accent bar of the lead clear of the cards below
  if (biz.length) {
    const N = biz.length; const G = cm(0.35); const W = Math.floor((TW - (N - 1) * G) / N);
    const widths = []; const cells = [];
    biz.forEach((b, i) => {
      if (i) { widths.push(G); cells.push(gapCell(G)); }
      const w = i === N - 1 ? TW - (N - 1) * (W + G) : W;
      widths.push(w);
      cells.push(card([
        ...(MAN[`ic_about${i + 1}`] ? [P({ style: 'IconP', spacing: au({ after: 160 }), children: [img(`ic_about${i + 1}`, 1.1, { alt: b.head })] })] : []),
        P({ style: 'CardHead', children: [T(b.head)] }),
        ...b.ps.map((t) => P({ style: 'CardText', spacing: ex(19), children: Q(t, { size: 21 }) })),
      ], w));
    });
    out.push(new D.Table({ width: { size: TW, type: WT.DXA }, columnWidths: widths, layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
      rows: [new D.TableRow({ cantSplit: true, children: cells })] }));
  }
  if (!site) return out;
  // contact band
  const m = /^(\S+)(\s+)(\S+)$/.exec(site);
  const PADX = cm(0.6); const IN = TW - 2 * PADX; const WL = cm(4.4);
  const plain = (w, kids) => cell({ width: { size: w, type: WT.DXA }, verticalAlign: D.VerticalAlign.CENTER,
    margins: { top: 0, bottom: 0, left: 0, right: 0 }, children: kids });
  const inner = new D.Table({
    width: { size: IN, type: WT.DXA }, columnWidths: [WL, IN - WL], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
    rows: [new D.TableRow({ children: [
      plain(WL, [P({ style: 'IconP', children: MAN.logo_light ? [img('logo_light', 3.0, { alt: BRAND.name })] : [] })]),
      plain(IN - WL, [P({ style: 'BandText', children: m ? [T(m[1], { color: C.bandMuted }), T(m[2]), T(m[3], { bold: true, color: C.white })] : [T(site, { color: C.white })] })]),
    ] })],
  });
  out.push(new D.Table({
    width: { size: TW, type: WT.DXA }, columnWidths: [TW], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
    float: { horizontalAnchor: D.TableAnchorType.MARGIN, verticalAnchor: D.TableAnchorType.MARGIN,
      relativeHorizontalPosition: D.RelativeHorizontalPosition.LEFT, relativeVerticalPosition: D.RelativeVerticalPosition.BOTTOM },
    rows: [new D.TableRow({
      cantSplit: true, height: { value: cm(2.3), rule: HR.ATLEAST },
      children: [cell({ width: { size: TW, type: WT.DXA }, shading: fill(C.brand), verticalAlign: D.VerticalAlign.CENTER,
        margins: { top: 0, bottom: 0, left: PADX, right: PADX }, children: [inner, spacer(20)] })],
    })],
  }));
  return out;
}

// ───────────── cover ─────────────
// The artwork (cover_bg) carries logo, panel and picture; title, subtitle, company and date are live text on top of it.
// A long title gets a smaller size, then a second line; set spec.cover.titleLines to choose the break yourself.
const COVER_M = { top: cm(1.0), bottom: cm(1.0), left: cm(2.3), right: cm(2.3), header: 0, footer: 0 };
const TITLE_W = 16.4 - 1.25 - 0.9;                 // cm available inside the panel
function fitTitle(title) {
  const fits = (s, pt) => ems(s) * pt * 0.03528 <= TITLE_W;
  if (SC.titleLines) return { pt: [38, 34, 30, 27].find((pt) => SC.titleLines.every((l) => fits(l, pt))) || 27, lines: SC.titleLines };
  const one = [38, 34].find((pt) => fits(title, pt));
  if (one) return { pt: one, lines: [title] };
  const m = /^(.+?)((?:建设|实施|规划|解决)?方案|(?:培训|操作|使用|用户)?手册|指南|白皮书|(?:研究|分析|可行性)?报告|说明书|规划)$/.exec(title);
  const cut = m ? m[1].length : Math.ceil([...title].length / 2);
  const lines = [[...title].slice(0, cut).join(''), [...title].slice(cut).join('')];
  return { pt: [38, 34, 30, 27].find((pt) => lines.every((l) => fits(l, pt))) || 27, lines };
}
const ct = fitTitle(cover.title);
if (ct.lines.length > 1 || ct.pt !== 38) notes.push(`cover title set at ${ct.pt}pt in ${ct.lines.length} line(s): ${ct.lines.join(' / ')} (spec.cover.titleLines overrides the break)`);
const lineTw = Math.round(ct.pt * 20 * 1000 / 760);
const titleRun = ct.pt === 38 ? {} : { size: ct.pt * 2 };
const titleSpacing = (after) => (ct.pt === 38 ? {} : { spacing: { line: lineTw, lineRule: LR.EXACT, before: 0, after } });
const coverTop = ct.lines.length * lineTw + 20 + (cover.sub ? lineTw : 0);
const coverChildren = [
  P({ spacing: { line: cm(6.0), lineRule: LR.EXACT, before: 0, after: 0 },
    children: [img('cover_bg', 21, { alt: BRAND.name, floating: behind(D.HorizontalPositionRelativeFrom.PAGE, D.VerticalPositionRelativeFrom.PAGE) })] }),
  ...ct.lines.map((l, i) => P({ style: 'Title', ...titleSpacing(i === ct.lines.length - 1 ? 20 : 0),
    ...(ct.pt === 38 && i < ct.lines.length - 1 ? { spacing: { line: 1000, lineRule: LR.EXACT, before: 0, after: 0 } } : {}), children: [T(l, titleRun)] })),
  ...(cover.sub ? [P({ style: 'CoverSub', ...titleSpacing(0), children: [T(cover.sub, titleRun)] })] : []),
  spacer(cm(15.94) + 2020 - coverTop),
  P({ style: 'CoverCompany', children: [T(cover.company)] }),
  P({ style: 'CoverDate', children: cover.date ? [T(cover.date)] : [] }),
];

// ───────────── table of contents ─────────────
// two columns; the compact setting is chosen when a column would not fit the page
const numberedCh = chapters.filter((c) => c.numbered); const restCh = chapters.filter((c) => !c.numbered);
const half = Math.ceil(numberedCh.length / 2);
const TOC = SPEC.toc || {};
const tocSections = TOC.sections !== false;
const colHeight = (list, compact) => list.reduce((h, ch, k) => h + (ch.numbered ? (compact ? 400 : 620) : 120) + (k ? (compact ? 140 : 320) + 240 : 40)
  + (compact ? 420 : 510) + (tocSections ? ch.h2s.length : 0) * (compact ? 320 : 400), 0);
const TOC_ROOM = cm(21.3);
const tocCompact = TOC.compact !== undefined ? TOC.compact : SPEC.tocCompact !== undefined ? SPEC.tocCompact
  : Math.max(colHeight([...numberedCh.slice(0, half), ...restCh], false), colHeight(numberedCh.slice(half), false)) > TOC_ROOM;
if (tocCompact && Math.max(colHeight(numberedCh.slice(0, half), true), colHeight([...numberedCh.slice(half), ...restCh], true)) > TOC_ROOM) {
  notes.push('the contents do not fit on one page even in the compact setting: set spec.toc.sections to false to list chapters only');
}
function tocColumn(list, width) {
  const out = [];
  list.forEach((ch, k) => {
    const top = k ? { border: { top: { style: BS.SINGLE, size: 4, color: C.line, space: 12 } } } : {};
    const numRun = { font: NUM, bold: true, italics: true, color: C.amberShade };
    if (ch.numbered) {
      out.push(P({ style: 'TocNum', ...top, spacing: ex(tocCompact ? 20 : 31, { before: k ? (tocCompact ? 140 : 320) : 40 }), children: [T(pad2(ch.no))] }));
    } else {
      out.push(P({ style: 'TocNum', ...top, spacing: ex(6, { before: tocCompact ? 140 : 320 }), children: [] }));
    }
    const label = ch.numbered && NUMBERING === 'chapter' ? `第${cnNum(ch.no)}章\u3000${ch.title}` : ch.title;
    out.push(P({
      style: 'TocChapter', tabStops: [{ type: D.TabStopType.RIGHT, position: width }],
      children: [new D.InternalHyperlink({ anchor: ch.bm, children: [T(label)] }), T('\t'),
        ...field(`PAGEREF ${ch.bm} \\h`, pageOf(ch.bm, ch.no + 1), { ...numRun, size: 24 })],
    }));
    if (tocSections) {
      ch.h2s.forEach((h, j) => out.push(P({ style: 'TocSub',
        children: NUMBERING === 'chapter' ? [T(`${ch.no}.${j + 1}`, { color: C.mid }), T(`\u2002${h}`)] : [T(h)] })));
    }
  });
  return out;
}
function tocPage() {
  const G = cm(1.0); const W = Math.floor((TW - G) / 2);
  return [
    P({ style: 'TocTitle', children: [
      img('deco_toc', 16.4, { alt: ' ', floating: behind(D.HorizontalPositionRelativeFrom.MARGIN, D.VerticalPositionRelativeFrom.MARGIN) }),
      T(cover.tocTitle)] }),
    new D.Table({
      width: { size: TW, type: WT.DXA }, columnWidths: [W, G, TW - W - G], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
      rows: [new D.TableRow({ children: [
        cell({ width: { size: W, type: WT.DXA }, margins: { left: 0, right: 0, top: 0, bottom: 0 }, children: tocColumn([...numberedCh.slice(0, half), ...(tocCompact ? [] : restCh)], W) }),
        gapCell(G),
        cell({ width: { size: TW - W - G, type: WT.DXA }, margins: { left: 0, right: 0, top: 0, bottom: 0 }, children: tocColumn([...numberedCh.slice(half), ...(tocCompact ? restCh : [])], TW - W - G) }),
      ] })],
    }),
  ];
}

// ───────────── body ─────────────
// spec.chapters[no] = { layout: 'iconRows' | 'cards', icons, tight }; the first chapter opens with its first paragraphs as a lead
const bodyChildren = [...tocPage()];
if (preface.length) {
  const first = preface.findIndex((x) => x.type === 'p');
  const kids = renderItems(preface.filter((_, i) => i !== first));
  if (first >= 0) kids.unshift(P({ style: 'Lead', children: inl(preface[first]) }));
  bodyChildren.push(P({ pageBreakBefore: true, spacing: { line: 20, lineRule: LR.EXACT, before: 0, after: 0 }, children: [] }), ...kids);
}
const LEAD = SPEC.lead || 'first';
chapters.forEach((ch) => {
  if (ch.about) { bodyChildren.push(...aboutPage(ch)); return; }
  bodyChildren.push(chapterHead(ch));
  const { pre, secs } = sections(ch.items);
  const cfg = (SPEC.chapters || {})[String(ch.no)] || {};
  const lead = (LEAD === 'all' || (LEAD === 'first' && ch.no === 1)) && pre.every((i) => i.type === 'p');
  const intro = lead ? pre.flatMap((i) => [P({ style: 'Lead', children: inl(i) }), ...afterParagraph(i.text)]) : renderItems(pre);
  if (cfg.layout === 'iconRows' || cfg.layout === 'cards') {
    onlyParagraphs(ch, secs, cfg.layout);
    if (!cfg.icons || cfg.icons.length < secs.length) throw new Error(`spec.chapters["${ch.no}"]: ${secs.length} icons needed (one per section)`);
    bodyChildren.push(...intro, ...(cfg.layout === 'iconRows' ? [iconRows(secs, cfg.icons, cfg.tight)] : valueCards(secs, cfg.icons)));
  } else {
    bodyChildren.push(...intro, ...renderItems(ch.items.slice(pre.length)));
  }
});
(SPEC.after || []).filter((a) => !afterUsed.has(a.match)).forEach((a) => notes.push(`spec.after: no paragraph contains "${a.match}" — the figure "${a.asset}" was not placed`));
(SPEC.breakBefore || []).filter((t) => !chapters.some((c) => c.h2s.includes(t))).forEach((t) => notes.push(`spec.breakBefore: no section is titled "${t}"`));

// ───────────── header / footer ─────────────
const ARTF = { ...face(BRAND.fonts.header), hint: 'eastAsia' };
const HL = cm(4.0);
const hCell = (w, kids) => cell({
  width: { size: w, type: WT.DXA }, verticalAlign: D.VerticalAlign.CENTER,
  margins: { top: 0, bottom: cm(0.2), left: 0, right: 0 },
  borders: { ...NOBORDERS, bottom: { style: BS.SINGLE, size: 4, color: C.line } }, children: kids,
});
const tm = /^([A-Za-z0-9]+)(.*)$/.exec(cover.title);
const headerTitle = tm
  ? [new D.TextRun({ text: tm[1], font: ARTF, bold: true, italics: true, color: C.amberShade, size: 25 }),
    new D.TextRun({ text: tm[2], font: ARTF, italics: true, color: C.brand, size: 25 })]
  : [new D.TextRun({ text: cover.title, font: ARTF, italics: true, color: C.brand, size: 25 })];
const header = new D.Header({ children: [
  new D.Table({
    width: { size: TW, type: WT.DXA }, columnWidths: [HL, TW - HL], layout: D.TableLayoutType.FIXED, borders: TBL_NOBORDERS,
    rows: [new D.TableRow({ children: [
      hCell(HL, [P({ style: 'IconP', children: MAN.logo_dark ? [img('logo_dark', 2.0, { alt: BRAND.name })] : [] })]),
      hCell(TW - HL, [P({ style: 'HeaderP', children: headerTitle })]),
    ] })],
  }),
  spacer(20),
] });
// page numbers start at the contents page; the total counts this section only (the cover is excluded)
const pn = { font: NUM, bold: true, italics: true, size: 21 };
const footer = new D.Footer({ children: [P({
  style: 'FooterP', alignment: AL.RIGHT,
  children: [...field('PAGE \\# "00"', '01', { ...pn, color: C.ink }), T(' / ', { ...pn, color: C.soft }),
    ...field('SECTIONPAGES \\# "00"', pad2(pageOf('total', 12)), { ...pn, color: C.mid })],
})] });

// ───────────── styles ─────────────
const ps = (id, name, run, paragraph, extra = {}) => ({ id, name, basedOn: 'Normal', next: 'Normal', quickFormat: true, run, paragraph, ...extra });
const auto = NUMBERING === 'chapter';
const doc = new D.Document({
  creator: BRAND.company, title: `${cover.title}${cover.sub}`,
  compatabilityModeVersion: 15,
  features: { updateFields: false },
  styles: {
    default: {
      document: {
        run: { font: YH, size: 21, color: C.body, language: { value: 'en-US', eastAsia: 'zh-CN' } },
        paragraph: { spacing: ex(19, { after: 150 }), alignment: AL.JUSTIFIED },
      },
    },
    paragraphStyles: [
      ps('Title', 'Title', { font: YH, size: 76, bold: true, color: C.white, characterSpacing: -10 },
        { spacing: { line: 1000, lineRule: LR.EXACT, before: 0, after: 20 }, indent: { left: cm(1.25) }, alignment: AL.LEFT }),
      ps('CoverSub', 'Cover Subtitle', { font: YHL, size: 76, color: C.amberLight },
        { spacing: { line: 1000, lineRule: LR.EXACT, before: 0, after: 0 }, indent: { left: cm(1.25) }, alignment: AL.LEFT }),
      ps('CoverCompany', 'Cover Company', { size: 24, bold: true, color: C.ink },
        { spacing: { line: 360, lineRule: LR.EXACT, before: 0, after: 60 }, alignment: AL.RIGHT }),
      ps('CoverDate', 'Cover Date', { size: 21, color: C.muted },
        { spacing: { line: 320, lineRule: LR.EXACT, before: 0, after: 0 }, alignment: AL.RIGHT }),
      ps('Heading1', 'Heading 1', { font: YH, size: 52, bold: true, color: C.ink, characterSpacing: -6 },
        { spacing: ex(58, { after: 340 }), alignment: AL.LEFT, keepNext: true, outlineLevel: 0,
          border: { bottom: { style: BS.SINGLE, size: 4, color: C.line, space: 11 } },
          ...(auto ? { numbering: { reference: 'chapters', level: 0 } } : {}) }),
      ps('Heading2', 'Heading 2', { font: YH, size: 27, bold: true, color: C.ink },
        { spacing: ex(22, { before: 340, after: 110 }), alignment: AL.LEFT, keepNext: true, outlineLevel: 1,
          ...(auto ? { numbering: { reference: 'chapters', level: 1 } } : {}) }),
      ps('Heading3', 'Heading 3', { font: YH, size: 23, bold: true, color: C.brand },
        { spacing: ex(19, { before: 220, after: 80 }), alignment: AL.LEFT, keepNext: true, outlineLevel: 2 }),
      ps('BodyP', 'Body', {}, { spacing: ex(19, { after: 150 }), alignment: AL.JUSTIFIED }),
      ps('ListP', 'List Item', {}, { spacing: ex(19, { after: 70 }), alignment: AL.LEFT }),
      ps('Lead', 'Lead', { size: 24, color: C.ink },
        { spacing: ex(22.5, { before: 40, after: 140 }), indent: { left: cm(0.5) }, alignment: AL.JUSTIFIED,
          border: { left: { style: BS.SINGLE, size: 18, color: C.amber, space: 12 } } }),
      ps('Figure', 'Figure', {}, { spacing: au({ before: 160 }), alignment: AL.CENTER, keepNext: true }),
      ps('Caption', 'Caption', { size: 18, color: C.muted }, { spacing: ex(14, { before: 110, after: 300 }), alignment: AL.CENTER }),
      ps('TableText', 'Table Text', { size: 19 }, { spacing: ex(15), alignment: AL.LEFT }),
      ps('IconP', 'Icon', {}, { spacing: au(), alignment: AL.LEFT }),
      ps('CompanyName', 'Company Name', { size: 36, bold: true, color: C.ink }, { spacing: ex(27, { before: 60, after: 170 }), alignment: AL.LEFT }),
      ps('CardHead', 'Card Heading', { size: 24, bold: true, color: C.ink }, { spacing: ex(19, { after: 90 }), alignment: AL.LEFT, keepNext: true }),
      ps('CardText', 'Card Text', { size: 20 }, { spacing: ex(17.5), alignment: AL.LEFT }),
      ps('CardLabel', 'Card Label', { size: 17, bold: true, color: C.amberShade, characterSpacing: 16 }, { spacing: ex(13, { before: 150, after: 20 }), alignment: AL.LEFT, keepNext: true }),
      ps('Eyebrow', 'Eyebrow', { size: 18, bold: true, color: C.ink, characterSpacing: 24 }, { spacing: ex(14, { before: 60, after: 120 }), alignment: AL.LEFT, keepNext: true }),
      ps('BandText', 'Band Text', { size: 22, color: C.white }, { spacing: ex(18), alignment: AL.RIGHT }),
      ps('TocTitle', 'TOC Title', { font: YH, size: 52, bold: true, color: C.ink, characterSpacing: -6 },
        { spacing: ex(58, { after: 300 }), alignment: AL.LEFT,
          border: { bottom: { style: BS.SINGLE, size: 4, color: C.line, space: 11 } } }),
      ps('TocNum', 'TOC Number', { font: NUM, size: tocCompact ? 40 : 50, bold: true, italics: true, color: C.amberShade },
        { spacing: ex(31), alignment: AL.LEFT, keepNext: true }),
      ps('TocChapter', 'TOC Chapter', { size: tocCompact ? 23 : 26, bold: true, color: C.ink },
        { spacing: ex(tocCompact ? 18 : 20, { after: tocCompact ? 60 : 110 }), alignment: AL.LEFT, keepNext: true }),
      ps('TocSub', 'TOC Section', { size: 20, color: C.muted }, { spacing: ex(tocCompact ? 16 : 18.5, { after: tocCompact ? 0 : 30 }), alignment: AL.LEFT }),
      ps('HeaderP', 'Header Line', { size: 25, color: C.brand }, { spacing: au(), alignment: AL.RIGHT }),
      ps('FooterP', 'Footer Line', { size: 18, color: C.muted }, { spacing: ex(14), alignment: AL.RIGHT }),
    ],
  },
  numbering: {
    config: [{
      reference: 'chapters',
      levels: [
        { level: 0, format: D.LevelFormat.CHINESE_COUNTING_THOUSAND, text: '第%1章\u3000', alignment: AL.LEFT, suffix: D.LevelSuffix.NOTHING,
          style: { run: { font: YH, size: 30, bold: true, color: C.amberShade }, paragraph: { indent: { left: 0, hanging: 0 } } } },
        { level: 1, format: D.LevelFormat.DECIMAL, text: '%1.%2', alignment: AL.LEFT, isLegalNumberingStyle: true, suffix: D.LevelSuffix.TAB,
          style: { run: { font: NUM, size: 28, bold: true, italics: true, color: C.amberShade },
            paragraph: { indent: { left: cm(1.0), hanging: cm(1.0) }, leftTabStop: cm(1.0) } } },
      ],
    }, {
      reference: 'ul',
      levels: [
        { level: 0, format: D.LevelFormat.BULLET, text: '\u2022', alignment: AL.LEFT,
          style: { run: { font: YH, bold: true, color: C.amberShade }, paragraph: { indent: { left: cm(0.72), hanging: cm(0.42) } } } },
        { level: 1, format: D.LevelFormat.BULLET, text: '\u2013', alignment: AL.LEFT,
          style: { run: { font: YH, color: C.mid }, paragraph: { indent: { left: cm(1.4), hanging: cm(0.42) } } } },
      ],
    }, {
      reference: 'ol',
      levels: [
        { level: 0, format: D.LevelFormat.DECIMAL, text: '%1.', alignment: AL.LEFT,
          style: { run: { font: NUM, bold: true, italics: true, color: C.amberShade }, paragraph: { indent: { left: cm(0.8), hanging: cm(0.62) } } } },
        { level: 1, format: D.LevelFormat.LOWER_LETTER, text: '%2)', alignment: AL.LEFT,
          style: { run: { font: NUM, color: C.mid }, paragraph: { indent: { left: cm(1.5), hanging: cm(0.6) } } } },
      ],
    }],
  },
  sections: [
    { properties: { page: { size: A4, margin: COVER_M } }, children: coverChildren },
    { properties: { page: { size: A4, margin: MARGIN, pageNumbers: { start: 1 } } }, headers: { default: header }, footers: { default: footer }, children: bodyChildren },
  ],
});

D.Packer.toBuffer(doc).then((buf) => {
  fs.writeFileSync(outFile, buf);
  console.log('written', outFile, buf.length, 'bytes;', chapters.length, 'chapters; numbering:', NUMBERING, tocCompact ? '; contents: compact' : '');
  notes.forEach((t) => console.log('NOTE:', t));
});
