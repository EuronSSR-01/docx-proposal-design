# -*- coding: utf-8 -*-
"""Artwork for 《AIGC视频工厂解决方案》.  Run:  python <skill>/scripts/make_art.py <this folder> [asset names | prefix*]"""
from artlib import icon


def build(art):
    media = art.media                      # pictures extracted from the source document
    shots = art.doc / 'shots'              # product screenshots supplied by the user

    # cover: the scene picture of the source (its 图1) becomes the cover image; spec.figures maps it to null in the body
    art.cover(media / 'image1.png', 'AIGC视频工厂', '解决方案', '福州翰渊智能科技有限公司', '2026年12月')
    art.decos(6)

    # chapter 1 — the six stages named in the opening sentence ("贯通创意策划、分镜设计、素材生成、配音字幕、剪辑和成片输出")
    art.flow('flow', '创作流程', [
        ('创意策划', 'lightbulb', ''), ('分镜设计', 'layout-grid', ''), ('素材生成', 'wand-sparkles', ''),
        ('配音字幕', 'captions', ''), ('剪辑', 'scissors', ''), ('成片输出', 'file-video', 'key')], height=4.15)

    # 4.4 — "完整的数据流为：…": the six steps of that sentence, grouped by where each one runs
    art.flow('dataflow', '数据流', [
        ('组织需求与素材', 'folder-open', ''), ('提交生成任务', 'send', ''),
        ('任务送入工作站', 'cable', 'dark'), ('输出图像或视频', 'images', 'dark'),
        ('结果回传至项目', 'undo-2', ''), ('编辑和输出', 'scissors', '')],
        groups=[('客户端', 1, 2, ''), ('工作站', 3, 4, 'dark'), ('客户端', 5, 6, '')])

    arch(art)

    # product screenshots for chapter 3: only screens of features the text talks about, one window width for all
    art.stage('shot1', shots / 'home.png', 12.0)        # 首页：创作入口
    art.stage('shot2', shots / 'canvas.png', 12.0)      # 无限画布
    art.stage('shot3', shots / 'box3d.png', 12.0)       # 3D-Box

    art.tiles({'m1': 'app-window', 'm2': 'workflow', 'm3': 'cable', 'm4': 'server', 'm5': 'share-2',     # module cards (chapter 1)
               'sc1': 'megaphone', 'sc2': 'presentation', 'sc3': 'palette', 'sc4': 'trophy',             # scenarios (chapter 2)
               'v1': 'blocks', 'v2': 'message-square-text', 'v3': 'cpu', 'v4': 'graduation-cap'})        # values (chapter 6)
    art.common()


def arch(art):
    """Technical architecture, redrawn from the bitmap of the source: same three boxes, same labels.
    The box the text stresses (local generation workstation) is the dark one; its key resource is the accent chip."""
    c = art.c
    DOWN = (f'<svg class="dn" viewBox="0 0 10 14"><path d="M5 1v11M1.8 8.6 5 12.4 8.2 8.6" fill="none" stroke="{c["mid"]}" '
            'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    BOTH = (f'<svg viewBox="0 0 60 10" preserveAspectRatio="none"><path d="M3 5h54" fill="none" stroke="{c["mid"]}" stroke-width="1.5" '
            'stroke-linecap="round" vector-effect="non-scaling-stroke"/></svg>'
            f'<svg class="hl" viewBox="0 0 10 10"><path d="M6 1.5 2 5l4 3.5" fill="none" stroke="{c["mid"]}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
            f'<svg class="hr" viewBox="0 0 10 10"><path d="M4 1.5 8 5 4 8.5" fill="none" stroke="{c["mid"]}" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')

    def col(cls, ic, title, items, key=None, chain=False):
        chips = ''
        for i, t in enumerate(items):
            if chain and i:
                chips += DOWN
            chips += f'<div class="chip{" key" if t == key else ""}">{t}</div>'
        fg = c['amberLight'] if cls == 'dark' else c['brand']
        return (f'<div class="col {cls}"><div class="hd">{icon(ic, fg, 1.7)}<b>{title}</b></div>'
                f'<div class="chips{" chain" if chain else ""}">{chips}</div></div>')

    def link(label):
        return f'<div class="link"><span>{label}</span><div class="ar">{BOTH}</div></div>'

    body = f"""<div class="stage">
      {col('', 'monitor', '创作客户端', ['项目与素材', '画布工作流', '剪辑与导出'])}
      {link('任务与素材')}
      {col('', 'cloud', '账号与协同后台', ['账号访问', '任务中转', '同步与分享'])}
      {link('进度与结果')}
      {col('dark', 'server', '本地生成工作站', ['连接组件', '任务队列', 'ComfyUI执行引擎', '模型与计算资源'], key='模型与计算资源', chain=True)}
    </div>"""
    css = """
    .stage{width:16.4cm;height:7.9cm;background:var(--bg);border-radius:.28cm;padding:.5cm;display:grid;grid-template-columns:1fr 2.05cm 1fr 2.05cm 1.14fr;align-items:stretch}
    .col{background:#fff;border:1px solid var(--line);border-radius:.18cm;box-shadow:0 .04cm .12cm rgba(var(--ink-rgb),.05);display:flex;flex-direction:column;overflow:hidden;min-width:0}
    .hd{height:1.2cm;display:flex;align-items:center;justify-content:center;gap:.2cm;font-size:10.5pt;color:var(--ink);border-bottom:1px solid var(--line);white-space:nowrap}
    .hd svg{width:.46cm;height:.46cm}
    .col.dark .hd{background:linear-gradient(100deg,var(--brand-light),var(--deep));color:#fff;border-bottom:0}
    .chips{flex:1;display:flex;flex-direction:column;justify-content:space-evenly;padding:.3cm .42cm}
    .chips.chain{justify-content:center;padding:.26cm .42cm}
    .chip{text-align:center;background:var(--bg);border:1px solid var(--line);border-radius:.12cm;font-size:9.5pt;color:var(--ink);height:.86cm;line-height:.84cm;white-space:nowrap}
    .chip.key{background:var(--amber);border-color:var(--amber-shade);font-weight:700;box-shadow:0 .05cm .18cm rgba(var(--amber-shade-rgb),.32)}
    .dn{display:block;width:.24cm;height:.34cm;margin:.11cm auto}
    .link{display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.16cm;font-size:8.5pt;color:var(--muted)}
    .link span{background:#fff;border:1px solid var(--line);border-radius:.3cm;padding:.02cm .2cm;white-space:nowrap}
    .ar{position:relative;width:1.45cm;height:.26cm}
    .ar svg{position:absolute;left:0;top:0;width:100%;height:100%}
    .ar .hl{left:0;width:.26cm}.ar .hr{left:auto;right:0;width:.26cm}
    """
    art.render('arch', body, 16.4, 7.9, css=css)
