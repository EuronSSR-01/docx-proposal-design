# -*- coding: utf-8 -*-
"""Artwork for 《OPC课程及实践平台解决方案》.  Run:  python <skill>/scripts/make_art.py <this folder> [asset names | prefix*]

retouch.py prepares the product screenshots in screens/ first (full names -> 姓 + 老师, cropped to the part with content).
"""
from artlib import icon


def build(art):
    shots = art.doc / 'screens'

    # cover: the scene picture of the source (its 图1) becomes the cover image
    art.cover(art.media / 'image1.png', 'OPC课程及实践平台', '解决方案', '福州翰渊智能科技有限公司', '2026年12月')
    art.decos(7)

    # product screenshots: one window width for all four
    WIN = 13.6
    art.stage('shot_chapters', shots / 'shot_chapters.png', WIN, .4)      # 未来学习中心 · 章节管理
    art.stage('shot_graph', shots / 'shot_graph.png', WIN, .4)            # 未来学习中心 · 课程图谱
    art.stage('shot_match', shots / 'shot_match.png', WIN, .4)            # 撮合系统 · 匹配推荐
    art.stage('shot_qc', shots / 'shot_qc.png', WIN, .4)                  # 撮合系统 · 成果检查

    progress(art)
    virtual_flow(art)
    arch(art)

    art.tiles({'m1': 'graduation-cap', 'm2': 'library', 'm3': 'workflow', 'm4': 'folder-open',                 # module cards (chapter 1)
               'v1': 'book-open', 'v2': 'bot', 'v3': 'arrow-left-right', 'v4': 'layers', 'v5': 'users'})       # values (chapter 7)
    art.common()


def progress(art):
    """2.1 — "教学采用“标准解析—案例推演—项目实践”的递进方式": the three steps, each with what the student does (same paragraph)."""
    art.card_flow('progress', '递进方式', [
        {'tag': '01', 'title': '标准解析', 'desc': '理解任务依据'},
        {'tag': '02', 'title': '案例推演', 'desc': '分析有明确输入和成果的案例'},
        {'tag': '03', 'title': '项目实践', 'desc': '完成可检查的实践任务'}], height=3.72)


def virtual_flow(art):
    """Chapter 4 — the virtual company's business flow. No screenshot of this product is available, so no mock screen:
    the three stages named in the text, each with its work items, and what applies to every stage underneath."""
    art.card_flow('virtual_flow', 'OPC虚拟仿真业务流程', [
        {'tag': '开办', 'title': '企业工作台', 'items': ['公司信息', '工商注册', '税务办理', '合规经营']},
        {'tag': '接单', 'title': '需求与任务', 'items': ['需求分析', '服务报价', '任务拆解', '过程记录']},
        {'tag': '交付', 'title': '成果与复盘', 'items': ['成果编辑', '版本记录', '标准检查', '教师批注']}],
        footer=('贯穿业务节点', ['标准条款与学习资源提示', 'AI结果人工确认']), height=6.2)


def arch(art):
    """图5 — logical architecture, redrawn from the bitmap of the source (same boxes and labels).
    Solid brand colour = existing products; dashed = layers that are an integration design (legend, top right)."""
    c = art.c
    V = (f'<svg viewBox="0 0 10 16"><path d="M5 1v13M1.6 10.4 5 14.4 8.4 10.4" fill="none" stroke="{c["mid"]}" stroke-width="1.5" '
         'stroke-linecap="round" stroke-linejoin="round"/></svg>')
    VV = (f'<svg viewBox="0 0 10 18"><path d="M5 2v14M1.6 5.6 5 1.6 8.4 5.6M1.6 12.4 5 16.4 8.4 12.4" fill="none" stroke="{c["mid"]}" '
          'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>')
    columns = [('book-open', '数字课程与资源', '未来学习中心', ['数字教材', '知识图谱', '课程知识库']),
               ('workflow', '虚拟仿真运营', 'OPC虚拟仿真平台', ['虚拟公司', '业务任务', '成果与复盘']),
               ('folder-open', '项目实践管理', '科技服务项目撮合系统', ['项目资源池', '认领与指导', '成果归档'])]
    cols = ''.join(
        f'<div class="product"><div class="ph">{icon(ic, c["amberLight"], 1.7)}<b>{name}</b></div><div class="pn">{product}</div>'
        f'<div class="chips">{"".join(f"<span>{n}</span>" for n in nodes)}</div></div>'
        for ic, name, product, nodes in columns)
    roles = ''.join(f'<span>{r}</span>' for r in ['教师', '学生', '导师', '管理员'])
    shared = ''.join(f'<span>{r}</span>' for r in ['账号与角色', '权限与日志', '数据管理'])
    body = f"""<div class="stage">
      <div class="legend"><i class="k1"></i>已有产品能力<i class="k2"></i>跨平台对接设计</div>
      <div class="band"><b>{icon('monitor', c['brand'], 1.7)}浏览器入口</b><div class="row">{roles}</div></div>
      <div class="conn three">{V}{V}{V}</div>
      <div class="products">{cols}</div>
      <div class="conn three">{V}{V}{V}</div>
      <div class="band"><b>{icon('shield-check', c['brand'], 1.7)}共用管理</b><div class="row">{shared}</div></div>
      <div class="conn base">{VV}{VV}<s></s></div>
      <div class="bottom">
        <div class="box"><b>{icon('database', c['brand'], 1.7)}资源与业务数据</b><p>课程 · 任务 · 项目 · 成果</p></div>
        <div class="box"><b>{icon('sparkles', c['brand'], 1.7)}AI能力接口</b><p>知识检索 · 文本辅助 · 项目匹配</p></div>
        <div class="link"></div>
        <div class="model">本地模型或<br>可用模型服务</div>
      </div>
    </div>"""
    css = """
    .stage{width:16.4cm;height:11.2cm;background:var(--bg);border-radius:.28cm;padding:.36cm .5cm .5cm}
    .legend{display:flex;align-items:center;justify-content:flex-end;font-size:8pt;color:var(--muted);height:.5cm;margin-bottom:.16cm}
    .legend i{display:inline-block;width:.56cm;height:.22cm;border-radius:.05cm;margin:0 .14cm 0 .4cm}
    .k1{background:var(--brand)}.k2{border:1.2px dashed var(--mid);background:#fff}
    .band{display:flex;align-items:center;height:1.02cm;background:#fff;border:1.2px dashed var(--mid);border-radius:.18cm;padding:0 .16cm 0 .4cm}
    .band b{flex:0 0 3.1cm;display:flex;align-items:center;gap:.2cm;font-size:10.5pt;color:var(--ink);white-space:nowrap}
    .band svg,.box svg{width:.46cm;height:.46cm}
    .row{flex:1;display:flex;gap:.2cm}
    .row span{flex:1;text-align:center;background:var(--bg);border:1px solid var(--line);border-radius:.12cm;font-size:9.5pt;color:var(--ink);height:.66cm;line-height:.64cm;white-space:nowrap}
    .conn{display:grid;height:.5cm;align-items:center;justify-items:center}
    .conn svg{height:.38cm;width:.24cm}
    .three{grid-template-columns:repeat(3,1fr);column-gap:.26cm}
    .products{display:grid;grid-template-columns:repeat(3,1fr);gap:.26cm}
    .product{background:#fff;border:1px solid var(--soft);border-radius:.18cm;overflow:hidden;box-shadow:0 .05cm .16cm rgba(var(--ink-rgb),.08)}
    .ph{display:flex;align-items:center;justify-content:center;gap:.2cm;height:.98cm;background:linear-gradient(100deg,var(--brand-light),var(--deep));color:#fff;font-size:10.5pt;white-space:nowrap}
    .ph svg{width:.46cm;height:.46cm}
    .pn{text-align:center;font-size:8.5pt;font-weight:700;color:var(--brand);padding:.22cm 0 .16cm;white-space:nowrap}
    .chips{display:grid;gap:.14cm;padding:0 .3cm .3cm}
    .chips span{text-align:center;background:var(--bg);border:1px solid var(--line);border-radius:.12cm;font-size:9.5pt;color:var(--ink);height:.68cm;line-height:.66cm}
    .bottom{display:grid;grid-template-columns:1fr 1fr .5cm 3.3cm;align-items:stretch;column-gap:0}
    .bottom .box:first-child{margin-right:.26cm}
    .base{grid-template-columns:1fr 1fr .5cm 3.3cm;height:.56cm}
    .base svg{height:.44cm}.base svg:first-child{margin-right:.26cm}
    .box{background:#fff;border:1px solid var(--soft);border-radius:.18cm;padding:.26cm .36cm .28cm;box-shadow:0 .05cm .16cm rgba(var(--ink-rgb),.08)}
    .box b{display:flex;align-items:center;gap:.2cm;font-size:10.5pt;color:var(--ink)}
    .box p{font-size:9pt;color:var(--muted);margin-top:.14cm;white-space:nowrap}
    .link{align-self:center;height:1.5px;background:var(--mid)}
    .model{display:flex;align-items:center;justify-content:center;text-align:center;background:var(--amber-soft);border:1px solid var(--amber-soft-line);border-radius:.18cm;font-size:9.5pt;font-weight:700;color:var(--ink);line-height:1.5}
    """
    art.render('arch', body, 16.4, 11.2, css=css)
