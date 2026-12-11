# spec.json 和 art.py 的写法

## 工作目录

```
_work/<key>/
  spec.json                 这份文档的排版配置        你来写
  art.py                    这份文档的图形            你来写
  content/content.json      原稿的文字和结构          脚本提取，不要手改
  content/media/            原稿里的图片
  art/*.png  manifest.json  画好的图
  out.docx                  生成的文档
  out.pdf  out_pages/       参考渲染（装了 Word 就用 Word）和逐页预览
  out_wps.pdf  out_pages_wps/   WPS 渲染（pipeline.py --wps）
  pages.json                各章页码，渲染后回填，目录靠它显示页码
  source.pdf  source_pages/ 原稿现在的样子
  preview/                  汇报用的图
```

## spec.json

`init_doc.py` 会写好一份能直接生成的起步配置。下面是全部字段，都可以省略。

| 字段 | 含义 |
|---|---|
| `brand` | 品牌预设的名字（`<skill>/assets/brands/` 下的目录名），或工作目录里一个放了 `brand.json` 的子目录。默认 `hanyuan` |
| `cover.title` `cover.sub` `cover.company` `cover.date` | 封面文字。默认从原稿取：标题样式的段落、副标题、以"公司"结尾的段落、含年月的短段落。原稿没有公司名时用品牌预设里的 |
| `cover.titleLines` | 标题折行的位置，如 `["AI数字人助讲智能体", "培训手册"]`。默认自动：一行放不下时在"方案""手册""报告"这类词前面折 |
| `about` | `"brand"`：原稿没有公司介绍页时，用品牌预设里的那一页补在最后。不写就不补 |
| `figures` | 原稿图片对应哪张图：`{"image2.png": "arch"}`。值为 `null` 表示正文里不放这张图，它后面紧跟的图注也一起去掉，这条图注要同时写进 `removed`。没列出的图片默认用 `fig_<文件名>` |
| `removed` | 有意去掉的原文，逐条写全文。`verify_text.py` 据此不报缺失 |
| `captions` | 图注改编号：`{"图2 原来的图注": "图4 原来的图注"}` |
| `after` | 把图放在某段话后面：`{"match": "核心流程是", "asset": "flow", "alt": "一句话说明图的内容"}`。`match` 是那段话里的一小段原文。`before`、`after` 可调图上下的间距，单位是二十分之一磅，默认 100 和 240 |
| `sectionFigures` | 给某个小节加图和图注：`{"h2": "小节标题原文", "asset": "shot1", "caption": "图1 名称"}`。默认放在小节末尾；`"afterParagraph": 2` 表示放在该小节第 2 段后面 |
| `tables` | 按正文里表格出现的顺序，一项对应一张表。`{"layout": "cards", "icons": ["ic_m1", …]}` 做成卡片，每行一个图标；`{"layout": "table", "widths": [3.1, 6.3]}` 指定列宽（厘米，最后一列不写，占剩余宽度）。不指定列宽时按内容自动分配 |
| `chapters` | 某一章的整章版式，键是章序号：`{"2": {"layout": "iconRows", "icons": […], "tight": true}}`。`layout` 可取 `iconRows`、`cards`；图标数等于小节数。`tight` 压缩图标行的间距，用于只差一点排不进一页的情况。这两种版式要求该章各小节里只有段落 |
| `breakBefore` | 在这些小节前分页，写小节标题原文。少用，见 `layout-and-compat.md` |
| `lead` | 哪些章的开头段落用引言样式：`"first"`（默认，只有第一章）、`"all"`、`"none"` |
| `numbering` | `"chapter"`：自动编"第X章"和"X.Y"。`"none"`：保留标题自带的编号。默认自动判断：多数章标题以"第X部分""一、""1."开头时用 `none` |
| `unnumbered` | 不参与编号的章标题列表（如附录） |
| `toc` | `{"compact": true}` 强制紧凑目录；`{"sections": false}` 目录只列章名 |

生成时引擎会打印 `NOTE:`。每一条都要看：它说的是引擎替你做了什么决定，或哪一项配置没有生效（例如 `after` 的 `match` 没匹配到任何段落）。

## art.py

`art.py` 只需要定义一个 `build(art)`。`make_art.py` 调用它，把每张图渲染成 PNG 并记进 `art/manifest.json`。`spec.json` 里用图的名字引用它们。

```python
from artlib import icon

def build(art):
    media = art.media                         # content/media，原稿里的图片
    art.cover(media / 'image1.png')           # 封面
    art.decos(6)                              # 章首的淡色数字，参数是编号章的个数
    art.flow('flow', '核心流程', [...])        # 这份文档自己的图
    art.stage('fig1', media / 'image2.png')   # 截图
    art.tiles({'sc1': 'megaphone'})           # 图标
    art.common()                              # 页眉 logo、公司页图标，必须调用
```

### 函数

**`art.cover(hero=None, title=None, sub='', company='', date='', hero_pos='50% 50%')`**
封面底图（logo、面板、主图）。标题等文字由引擎用真实文字叠在上面，所以这里的 `title` 等参数只用来另外出一张带文字的 `cover_preview`，方便先看效果，可以不传。`hero` 是一张图片路径，按 16:9 完整显示；不是 16:9 的图会被裁切，用 `hero_pos` 调整保留哪一部分。没有合适的图就传 `None`。

**`art.decos(n)`**
章首数字 `deco_01` 到 `deco_NN`，以及目录页和公司页的装饰。

**`art.flow(name, eyebrow, steps, groups=None, height=None)`**
步骤流程图。`eyebrow` 是左上角的小标题。`steps` 的每一项是 `(名称, 图标, 类型)` 或 `(名称, 图标, 类型, 小标签)`。类型：`''` 普通；`'key'` 强调（琥珀色，一张图最多一个）；`'opt'` 可选（虚线）；`'dark'` 深蓝。`groups` 把连续的几步框成一组：`[('客户端', 1, 2, ''), ('工作站', 3, 4, 'dark')]`，序号从 1 开始，含两端。

```python
art.flow('flow', '核心流程', [
    ('上传课件', 'file-up', ''), ('生成讲稿', 'file-text', ''), ('教师确认', 'user-check', 'key'),
    ('配音与课件视频', 'mic', ''), ('数字人成片', 'square-user-round', 'opt', '可按需加入'), ('资源输出', 'folder-output', '')])
```

**`art.card_flow(name, eyebrow, cards, footer=None, height=None)`**
阶段卡片图。每张卡片是一个字典：`tag`（小标签，纯数字会用斜体数字样式）、`title`，再加 `desc`（一行说明）或 `items`（几个短词，排成两列的小格）。`footer=('贯穿业务节点', ['…', '…'])` 在底部加一行。

```python
art.card_flow('progress', '递进方式', [
    {'tag': '01', 'title': '标准解析', 'desc': '理解任务依据'},
    {'tag': '02', 'title': '案例推演', 'desc': '分析有明确输入和成果的案例'},
    {'tag': '03', 'title': '项目实践', 'desc': '完成可检查的实践任务'}])
```

**`art.stage(name, img, win_w_cm=13.6, pad_v=.5)`**
截图加窗口框。`win_w_cm` 是窗口宽度。形状相近的截图用同一个宽度；竖长的截图（弹窗、表单）用明显更窄的宽度，让它的高度不超过半页。不要出现 13.2 和 14.8 这样相近却不相同的宽度。

**`art.frame(name, img, w_cm=None, pad_v=.4)`**
其它图片加浅底框。不传宽度时按图片分辨率自动定，小图不会被放大。

**`art.tiles({'sc1': 'megaphone', …})`**
图标块，生成 `ic_sc1` 等，供 `spec.json` 的 `icons` 引用。

**`art.common()`**
页眉和色带用的 logo、公司介绍页的图标。每份文档都要调用。

**`art.render(name, body, w_cm, h_cm, css='')`**
把一段 HTML 渲染成图，自绘图用它。

### 图标

用 Lucide 图标库的名字。`<skill>/assets/icons/` 里已有这些：

app-window, arrow-left-right, audio-lines, award, blocks, book-open, bot, brush, cable, captions, clapperboard, cloud, corner-down-left, cpu, database, download, file-check-2, file-text, file-up, file-video, file-video-2, film, folder-open, folder-output, gallery-horizontal-end, globe, graduation-cap, hard-drive, image-play, images, languages, layers, layout-grid, library, lightbulb, list-checks, megaphone, message-square-text, mic, monitor, monitor-play, package-check, palette, panels-top-left, pen-tool, picture-in-picture-2, presentation, refresh-cw, school, scissors, send, server, share-2, shield-check, sparkles, square-user-round, trophy, tv-minimal-play, undo-2, user-check, users, video, wand-sparkles, workflow

用到别的名字时，脚本会联网下载一次并存进这个目录。名字在 lucide.dev 上查。

### 引擎认识的图名

| 名字 | 来自 | 用处 |
|---|---|---|
| `cover_bg` | `art.cover` | 封面底图 |
| `deco_01`…、`deco_toc`、`deco_about` | `art.decos` | 章首、目录、公司页的装饰 |
| `logo_dark`、`logo_light`、`ic_about1`… | `art.common` | 页眉、色带、公司页 |
| `fig_<原图文件名>` | 你自己渲染 | 原稿图片的默认对应图 |

其它名字随意，在 `spec.json` 里引用即可。引用了不存在的图，生成时会报错并指出是哪一个。

## 自己画图

架构图这类内容没有现成组件，用 `art.render` 写。`examples/` 里三份文档的 `arch()` 都是这样画的，可以照着改。约定：

- 单位用 cm，宽度固定 16.4，高度自己定。渲染后看图：内容离底边的距离应该和左右留白差不多（约 0.5cm），既不贴底也不空一大块。
- 最外层是浅底圆角块：`background:var(--bg); border-radius:.28cm; padding:.5cm`。
- 里面的框：白底，`1px solid var(--line)`，圆角 `.18cm`，阴影 `0 .04cm .12cm rgba(var(--ink-rgb),.05)`。
- 框里的小格：`background:var(--bg)`，`1px solid var(--line)`，圆角 `.12cm`，字号 9 到 9.5pt，高约 `.8cm`。
- 要突出的框用深蓝渐变 `linear-gradient(100deg,var(--brand-light),var(--deep))` 配白字；要强调的小格用 `background:var(--amber); border-color:var(--amber-shade); font-weight:700`。
- 字号：框标题 10.5pt，小格 9 到 9.5pt，说明小字 8.5pt，左上角小标题 9pt 加粗、字距 `.12em`。不要小于 8pt，打印出来看不清。
- 文字加 `white-space:nowrap`，然后在图上确认没有被截断或撑宽。
- 箭头用内联 SVG，线色 `var(--mid)`，线宽 1.5。箭头两端和框之间留出空隙，不要顶着边框。`artlib` 里有现成的 `ARROW` 和 `CHEV`。
- 图标：`icon('server', art.c['brand'], 1.7)` 返回内联 SVG，用 CSS 设宽高（约 `.46cm`）。
- 可用的颜色变量：`--ink --brand --brand-light --deep --deeper --mid --soft --line --tint --bg --paper --amber --amber-shade --amber-light --amber-soft --muted --body`，以及给 `rgba()` 用的 `--<名字>-rgb`。在 SVG 属性里用 `art.c['mid']` 这样的色值。
- CSS 放在普通字符串里，不要放进 f-string，否则每个花括号都要写两遍。

重画原稿的架构图时，先把原图里所有的框、文字和连线列出来，逐个对上，再动手。

## 引擎自动做的事

- 封面文字从原稿取；标题过长时缩小字号或折成两行。
- 判断标题是否自带编号，决定用不用自动编号。
- 目录一页排不下时换紧凑排法。
- 保留原稿的项目符号和编号列表（两级）、段内加粗、三级标题。
- 表格列宽按内容分配，表头跨页重复，行不跨页断开。
- 弯引号用窄字形，避免引号后面空半格。
- 原稿第一章之前除封面信息和目录以外的内容（前言、说明）排在目录后面单独一页。

## 引擎不处理的内容

提取时会有 WARNING。遇到时先告诉用户，再决定是手工补还是扩展引擎。

- 文本框里的文字、脚注和尾注、批注和修订：不会带过来。
- 合并单元格的表格：按不合并处理，生成后要检查。
- 表格里的图片、公式、嵌入对象：不会带过来。
- 三级以上的列表按二级处理；四级以下的标题按三级处理。
- 横向页面、分栏、多个不同页面设置的节：统一成 A4 纵向单栏。
- 下划线、文字颜色、高亮等段内格式：只保留加粗。
