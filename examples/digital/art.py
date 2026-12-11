# -*- coding: utf-8 -*-
"""Artwork for 《AI数字人课程制作平台解决方案》.  Run:  python <skill>/scripts/make_art.py <this folder> [asset names | prefix*]"""
from artlib import icon


def build(art):
    media = art.media                                       # pictures extracted from the source document

    # cover: the "效果示意" picture of the source becomes the cover image (no caption on the cover)
    art.cover(media / 'image1.png', 'AI 数字人课程制作平台', '解决方案', '福州翰渊智能科技有限公司', '2026年12月')
    art.decos(6)

    # 1.3 — the sentence "核心流程是“上传课件—生成讲稿—教师确认—配音与课件视频—数字人成片—资源输出”": labels verbatim,
    # the human checkpoint is the one accent node, the optional stage is dashed with the wording of the next sentence
    art.flow('flow', '核心流程', [
        ('上传课件', 'file-up', ''), ('生成讲稿', 'file-text', ''), ('教师确认', 'user-check', 'key'),
        ('配音与课件视频', 'mic', ''), ('数字人成片', 'square-user-round', 'opt', '可按需加入'), ('资源输出', 'folder-output', '')])

    arch(art)

    # product screenshots of the source, each in a window frame
    art.stage('fig1', media / 'image2.png', 15.2)
    art.stage('fig2', media / 'image3.png', 12.2)
    art.stage('fig3', media / 'image4.png', 11.4)
    art.stage('fig4', media / 'image5.png', 9.0)

    art.tiles({'sc1': 'tv-minimal-play', 'sc2': 'award', 'sc3': 'presentation', 'sc4': 'languages',                       # chapter 2 scenarios
               'v1': 'presentation', 'v2': 'sparkles', 'v3': 'picture-in-picture-2', 'v4': 'layers', 'v5': 'refresh-cw',  # chapter 6 values
               'm1': 'presentation', 'm2': 'square-user-round', 'm3': 'file-check-2', 'm4': 'library', 'm5': 'shield-check'})  # module cards
    art.common()


def arch(art):
    """图5 logical architecture, redrawn from the AI-generated bitmap of the source: same layers, same labels."""
    c = art.c
    ARR = (f'<svg class="arr" viewBox="0 0 22 10"><path d="M1 5h18M15 1.5 19.5 5 15 8.5" fill="none" stroke="{c["mid"]}" '
           'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    PATHS = {'down': 'M5 1v27M1.5 24 5 28.5 8.5 24', 'up': 'M5 29V2M1.5 6 5 1.5 8.5 6',
             'both': 'M5 2v26M1.5 6 5 1.5 8.5 6M1.5 24 5 28.5 8.5 24'}

    def chips(items, key=None, arrows=False):
        out = ''
        for i, t in enumerate(items):
            if arrows and i:
                out += ARR
            out += f'<div class="chip{" key" if t == key else ""}">{t}</div>'
        return out

    def varrow(cls, lab, kind):
        span = f'<span>{lab}</span>' if lab else ''
        return f'<div class="va {cls}"><svg viewBox="0 0 10 30" preserveAspectRatio="none"><path d="{PATHS[kind]}"/></svg>{span}</div>'

    body = f"""<div class="stage">
      <div class="main">
        <div class="layer"><div class="ll">{icon('users', c['brand'], 1.7)}<b>用户操作</b></div><div class="row">{chips(['课件上传', '讲稿确认', '视频设置'])}</div></div>
        <div class="gap g1">{varrow('a1', '提交', 'down')}{varrow('a2', '进度反馈', 'up')}</div>
        <div class="layer"><div class="ll">{icon('workflow', c['brand'], 1.7)}<b>任务处理</b></div><div class="row">{chips(['讲稿生成', '教师确认', '配音与合成', '资源导出'], key='教师确认', arrows=True)}</div></div>
        <div class="gap g2">{varrow('b1', '', 'both')}{varrow('b2', '', 'both')}</div>
        <div class="pair">
          <div class="group"><div class="gl">{icon('sparkles', c['brand'], 1.7)}<b>AI能力</b></div><div class="row">{chips(['语言模型', '语音合成', '数字人处理'])}</div></div>
          <div class="group"><div class="gl">{icon('database', c['brand'], 1.7)}<b>资源数据</b></div><div class="row">{chips(['源课件', '人物与声音', '课程视频与题库'])}</div></div>
        </div>
        <div class="base">{icon('cpu', c['amberLight'], 1.7)}<b>算力与存储</b></div>
      </div>
      <div class="side">{icon('shield-check', c['amberLight'], 1.7)}<b>账号权限与操作记录</b></div>
    </div>"""
    css = """
    .stage{width:16.4cm;height:9.3cm;background:var(--bg);border-radius:.28cm;padding:.5cm;display:grid;grid-template-columns:1fr 1.25cm;gap:.3cm}
    .main{display:flex;flex-direction:column;min-width:0}
    .layer{display:flex;align-items:stretch;background:#fff;border:1px solid var(--line);border-radius:.18cm;height:1.55cm;box-shadow:0 .04cm .12cm rgba(var(--ink-rgb),.05)}
    .ll{flex:0 0 2.75cm;display:flex;align-items:center;gap:.2cm;padding-left:.4cm;white-space:nowrap;border-right:1px solid var(--line);font-size:10.5pt;color:var(--ink)}
    .ll svg,.gl svg{width:.46cm;height:.46cm}
    .row{flex:1;display:flex;align-items:center;gap:.22cm;padding:0 .36cm}
    .chip{flex:1;text-align:center;background:var(--bg);border:1px solid var(--line);border-radius:.12cm;font-size:9.5pt;color:var(--ink);height:.82cm;line-height:.8cm;white-space:nowrap}
    .chip.key{background:var(--amber);border-color:var(--amber-shade);font-weight:700;box-shadow:0 .05cm .18cm rgba(var(--amber-shade-rgb),.32)}
    .arr{flex:0 0 .5cm;width:.5cm;height:.24cm}
    .gap{position:relative}.g1{height:.95cm}.g2{height:.7cm}
    .va{position:absolute;top:.08cm;bottom:.08cm;display:flex;align-items:center;gap:.14cm;font-size:8.5pt;color:var(--muted)}
    .va svg{height:100%;width:.26cm;fill:none;stroke:var(--mid);stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}
    .va svg path{vector-effect:non-scaling-stroke}
    .va span{background:#fff;border:1px solid var(--line);border-radius:.3cm;padding:.02cm .24cm}
    .a1{left:34%}.a2{left:62%}.b1{left:24%}.b2{left:74%}
    .pair{display:grid;grid-template-columns:1fr 1fr;gap:.3cm}
    .group{background:#fff;border:1px solid var(--line);border-radius:.18cm;padding:.3cm .32cm .34cm;box-shadow:0 .04cm .12cm rgba(var(--ink-rgb),.05)}
    .gl{display:flex;align-items:center;gap:.18cm;font-size:10.5pt;color:var(--ink);margin-bottom:.26cm}
    .group .row{padding:0;gap:.16cm}.group .chip{flex:1 1 auto;padding:0 .16cm;font-size:9pt;height:.78cm;line-height:.76cm}
    .base{margin-top:.3cm;flex:1;min-height:.95cm;background:linear-gradient(100deg,var(--brand),var(--deep));border-radius:.18cm;display:flex;align-items:center;justify-content:center;gap:.24cm;color:#fff;font-size:10.5pt;letter-spacing:.3em}
    .base svg,.side svg{width:.46cm;height:.46cm}
    .side{background:linear-gradient(180deg,var(--brand-light),var(--deep));border-radius:.18cm;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:.3cm;color:#fff;font-size:10.5pt}
    .side b{writing-mode:vertical-rl;letter-spacing:.34em}
    """
    art.render('arch', body, 16.4, 9.3, css=css)
