# -*- coding: utf-8 -*-
"""Product screenshots of the OPC proposal: full names -> 姓 + 老师 / 同学, cropped to the part that carries content.
(The user's rule for this project: names of real people in screenshots become surname + role.)

Reference only — original names are placeholders and the source screenshots are not part of the skill. Copy the pattern into <doc dir>/retouch.py,
point SCRIPTS at <skill>/scripts and run it with python; results go to <doc dir>/screens/ and are framed by art.py.

How a replacement works (scripts/retext.py): the old text is re-rendered over a grid of font sizes / weights /
letter-spacings; the variant that reproduces the original pixels best gives the parameters, and the new text is
drawn with exactly those. So you give: the box that holds ONLY the old text on a flat background, the old text,
the new text, the font family of the UI and the size range to try. "fit error" close to 0 means the font was matched.
Always zoom into the result before using it.
"""
import pathlib, sys
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
SCRIPTS = HERE.parents[1] / 'scripts'          # <skill>/scripts — change this when the file lives in a work folder
sys.path.insert(0, str(SCRIPTS))
from retext import retext  # noqa: E402

L = HERE / 'repos' / 'learning' / 'docs'                       # screenshots that ship with the product repositories
M = HERE / 'repos' / 'matchmaking' / 'tests' / 'screenshots'
OUT = HERE / 'screens'
OUT.mkdir(exist_ok=True)
NOTO = "'Noto Sans SC'"                                         # font of the first product's UI (from its CSS)
YAHEI = "'Microsoft YaHei'"
SIZES = [10, 10.5, 11, 11.5, 12, 12.5, 13, 13.5, 14, 14.5, 15]


def learning(src, dst, right_box, crop_h, drop=None):
    im = Image.open(L / src).convert('RGB')
    # header, left: "MECHANICS · 教师原名甲 · 教师端"
    retext(im, (76, 8, 290, 29), 'MECHANICS · 教师原名甲 · 教师端', 'MECHANICS · 某老师 · 教师端', NOTO, SIZES[:7],
           weights=(400, 500), spacings=(0, .02, .04, .06, .08, .1, .12), name=dst + '_crumb')
    # header, right: "教师原名甲 · 教师"
    retext(im, right_box, '教师原名甲 · 教师', '某老师 · 教师', NOTO, SIZES[2:9], weights=(400, 500),
           spacings=(0, .02, .04), name=dst + '_user')
    if drop:                                   # a control whose label is unreadable in this capture: paint it out
        ImageDraw.Draw(im).rectangle(drop, fill=im.getpixel((drop[0] - 6, drop[1] + 4)))
    im.crop((0, 0, im.width, crop_h)).save(OUT / dst)


def matchmaking(src, dst, student_box=None):
    im = Image.open(M / src).convert('RGB')
    retext(im, (1437, 10, 1502, 31), '教师原名乙', '某老师', YAHEI, SIZES[4:], weights=(600, 700), name=dst + '_user')
    if student_box:
        retext(im, student_box, '学生原名（科技服务 2301 班）', '某同学（科技服务 2301 班）', YAHEI, SIZES[4:],
               weights=(400,), name=dst + '_student')
    im.save(OUT / dst)


# 图1 章节管理：下半截是空的，只保留到章节列表结束
learning('shot-round14-chapters.png', 'shot_chapters.png', (1058, 21, 1150, 43), 646, drop=(860, 10, 968, 52))
# 图2 课程图谱（分类视图，带前置/后置知识点）：裁掉底部的浮动提示
learning('shot-round23-graph-edit.png', 'shot_graph.png', (1378, 21, 1472, 43), 915)
matchmaking('04_match_teacher01.png', 'shot_match.png')
matchmaking('07_qc_teacher01.png', 'shot_qc.png', student_box=(368, 331, 610, 357))
