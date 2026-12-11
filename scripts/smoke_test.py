# -*- coding: utf-8 -*-
"""End-to-end test of the toolchain on a small generated document (about two minutes).

usage: python smoke_test.py [work dir] [--brand=<preset>]     default: a folder in the system temp directory, brand default
Creates a sample .docx (headings, lists, inline bold, two tables, a picture), then runs
init_doc -> make_art -> pipeline (--wps when both Word and WPS are installed) -> verify_text.
"""
import pathlib, subprocess, sys, tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from common import SCRIPTS, office_apps, utf8_stdout  # noqa: E402
from docx import Document  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

utf8_stdout()
args = [x for x in sys.argv[1:] if not x.startswith('--')]
brand = next((x.split('=', 1)[1] for x in sys.argv[1:] if x.startswith('--brand=')), 'default')
root = pathlib.Path(args[0]).resolve() if args else pathlib.Path(tempfile.mkdtemp(prefix='docx-design-smoke-'))
root.mkdir(parents=True, exist_ok=True)
src, work = root / 'sample.docx', root / 'work'

pic = root / 'chart.png'
im = Image.new('RGB', (1200, 520), (247, 249, 252))
dr = ImageDraw.Draw(im)
for i, h in enumerate((180, 260, 330, 410)):
    dr.rectangle((160 + i * 240, 470 - h, 300 + i * 240, 470), fill=(34, 63, 105))
im.save(pic)

d = Document()
d.add_paragraph('示例平台建设方案', style='Title')
d.add_paragraph('解决方案', style='Subtitle')
d.add_paragraph('2026年1月')
d.add_heading('方案概述', level=1)
d.add_paragraph('本方案围绕资料整理、内容生成和成果输出三个环节，说明示例平台的组成和使用方式。')
p = d.add_paragraph('平台的核心流程是“上传资料—生成初稿—人工确认—成果输出”，')
p.add_run('其中人工确认是必经环节').bold = True
p.add_run('。')
d.add_heading('建设目标', level=2)
for t in ('统一资料入口', '缩短内容制作周期', '保留完整的修改记录'):
    d.add_paragraph(t, style='List Bullet')
d.add_heading('方案总体组成', level=2)
t = d.add_table(rows=4, cols=3)
for r, row in enumerate([('模块', '主要能力', '形成结果'), ('资料中心', '上传、分类与检索', '可复用的资料库'),
                         ('生成工作台', '初稿生成与人工修改', '确认后的内容'), ('成果管理', '导出与归档', '可交付的成果')]):
    for c, text in enumerate(row):
        t.cell(r, c).text = text
d.add_heading('使用流程', level=1)
d.add_paragraph('使用流程分为三步，每一步都可以单独完成。')
d.add_heading('操作步骤', level=2)
for t in ('登录平台，进入资料中心。', '选择资料并提交生成任务。', '核对初稿，确认后导出。'):
    d.add_paragraph(t, style='List Number')
d.add_heading('注意事项', level=3)
d.add_paragraph('生成结果需要人工核对后才能对外使用。')
d.add_picture(str(pic))
d.add_paragraph('图1 各阶段完成量示意', style='Caption')
d.add_heading('参考配置', level=2)
t = d.add_table(rows=3, cols=2)
for r, row in enumerate([('项目', '参考值'), ('并发任务', '按实际需要设置'), ('存储空间', '依据资料规模确定')]):
    for c, text in enumerate(row):
        t.cell(r, c).text = text
d.save(src)

apps = dict(office_apps())
steps = [('init_doc', ['init_doc.py', str(src), str(work), '--force', '--brand', brand]), ('make_art', ['make_art.py', str(work)]),
         ('pipeline', ['pipeline.py', str(work)] + (['--wps'] if len(apps) == 2 else [])), ('verify_text', ['verify_text.py', str(work)])]
for name, cmd in steps:
    r = subprocess.run([sys.executable, str(SCRIPTS / cmd[0])] + cmd[1:], capture_output=True, text=True, encoding='utf-8', errors='replace')
    tail = '\n'.join((r.stdout + r.stderr).strip().splitlines()[-6:])
    print(f'--- {name}: {"ok" if r.returncode == 0 else "FAILED"}\n{tail}')
    if r.returncode:
        raise SystemExit(f'SMOKE TEST FAILED at {name}; work folder kept: {root}')
ok = (work / 'out.docx').exists() and (work / 'out_pages' / 'p01.png').exists()
print(f'\nSMOKE TEST {"PASSED" if ok else "FAILED"} — pages: {work / "out_pages"}')
sys.exit(0 if ok else 1)
