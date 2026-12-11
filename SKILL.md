---
name: docx-proposal-design
description: 把内容已定的 Word 文档（解决方案、建设方案、培训手册、报告）重新设计成品牌化、可继续编辑的 .docx：封面、目录、章节头、流程图、卡片、截图框、表格，原文逐字保留，并用 Word 和 WPS 渲染逐页核对。用户说 Word 文档"不好看"、要美化、排版、重新设计、做成正式方案，或要按已有版式再做一份时使用。不用于写内容、做 PPT 或排 PDF。
argument-hint: "<原稿.docx>"
---

# Word 方案文档重新设计

把一份内容已经写好、版面还是 Word 默认样子的文档，做成可以直接发给客户的正式文档。产出是一份新的 .docx：文字一个字不动，用户仍然可以在 Word 或 WPS 里编辑。

这套做法来自三份已交付的售前方案，成品和原稿的对比图在 `examples/`，动手前先看一眼，那是要达到的水平。

脚本保证的是下限：版式统一、不丢字、Word 和 WPS 里不走样。成品好不好取决于你读了内容以后的判断：每一章该不该加图、加什么图。只跑脚本不做设计，得到的是一份干净但平淡的文档。

下文的 `<skill>` 指本文件所在的目录。命令在项目目录下运行，每份文档的工作文件放在 `_work/<key>/`（key 是你给这份文档起的短名）。

## 用户要的是什么

这几条是用户在三份文档里反复确认过的，哪一条没做到都会返工。

1. **文字不改。** 内容是用户定的，交给你的是设计。原文用脚本提取后原样使用，做完再用脚本逐条比对。你可以自己做主的改动只有两种，交付时都要说明：图片挪到封面后去掉它的图注；增减图片后图注顺延编号。其它增删改一律先问。
2. **设计跟着内容走。** 同一家公司的文档共用一套视觉规范，但每一章用什么图形，取决于这一章讲的是什么。看不出含义的图标、每章都一样的卡片，都算没做到。
3. **交付可编辑的 Word，PDF 用户自己转。** 标题用标题样式，章节号是自动编号，页码是域，表格是真表格。流程图和架构图可以是图片，正文不行。
4. **Word 和 WPS 里都不走样。** 用户多半用 WPS 改。两个软件各渲染一遍，逐页对照。
5. **不覆盖用户的文件。** 交付新文件 `原名-新版设计.docx`，再改一轮用 `-v2`。用户自己改过的那一份是定稿，之后以它为准。
6. **先说理解和方案，用户同意再动手。** 第一次给这位用户做，或用户这样要求时照做；用户说直接做就直接做。
7. **用户提过的意见，后面每一份都照办。** 记进项目的 `AGENTS.md`，不要让用户说第二遍。已经定下来的意见写在 `references/design-system.md` 的"固定版式"一节，引擎已经照此实现。

## 流程

### 1. 检查环境

```bash
python <skill>/scripts/check_env.py      # 缺什么会给出安装命令
python <skill>/scripts/smoke_test.py     # 这台机器第一次用时跑：生成一份示例文档并渲染，约两分钟
```

需要 Windows、Word 或 WPS（两个都装才能互相核对）、Node 和全局 `docx` 包、Chrome 或 Edge、Python。没有 Word 也没有 WPS 时可以生成文件，但无法检查，不要交付没检查过的文档。

### 2. 建工作目录，看原稿

```bash
python <skill>/scripts/init_doc.py "原稿.docx" _work/<key>
```

脚本提取文字和图片（`content/`），把原稿渲染成图（`source_pages/`），并写好起步用的 `spec.json` 和 `art.py`。然后：

- 看 `source_pages/sheet_*.png`，说得出现在的版面具体差在哪里。
- 读 `content/content.json`，弄清每章讲什么，哪些话适合画成图。
- 看脚本输出的结构报告。有 WARNING（没有标题样式、文本框、合并单元格等）时按 `references/special-cases.md` 处理。

### 3. 问清楚

只问自己查不到、又会改变结果的事，一次问完：

- 文档给谁看，会不会再转给别人。这决定风格的轻重。
- 品牌素材从哪里取（官网、已有文档）。品牌已有预设时不用问，见下一步。
- 有没有产品截图或其它要放进去的图。
- 成套文档里别的几份是否已经做过，要不要保持一致。

### 4. 定品牌

`assets/brands/hanyuan/` 是翰渊智能的预设（颜色、字体、logo、公司介绍页）。给别的公司做时，按 `references/brand.md` 从对方官网取素材，新建一个预设，在 `spec.json` 里写 `"brand": "<名字>"`。不要凭印象配色。

### 5. 把方案说给用户

按章列出打算怎么做，把需要用户决定的事单独列出，并写明用户不回复时你的默认做法。格式见 `references/handoff.md`。这一步也是在逼自己把每章想清楚：如果某一章只写得出"正常排版"，就老实这么写，不要硬加图。

### 6. 设计

两个文件决定这份文档和别的文档哪里不一样：

- `_work/<key>/art.py` 画图：封面、章节数字、流程图、重绘的架构图、截图框、图标。
- `_work/<key>/spec.json` 排版：哪句话后面放哪张图，哪张表做成卡片，哪一章用图标行。

每章该用什么，查 `references/design-system.md` 的"内容对应的组件"。字段和函数的写法查 `references/spec-and-art.md`。三份成品的这两个文件在 `examples/`，可以直接参照。

### 7. 生成、看、改

```bash
python <skill>/scripts/make_art.py _work/<key> [图形名 | 前缀*]   # 画图；不带名字就全部重画
python <skill>/scripts/pipeline.py _work/<key> --wps              # 生成、渲染、校验、出预览图和版面报告
```

每次都要用眼睛看，脚本的报告不能代替：

- 新画的每张图（`art/*.png`）单独打开看一遍，再生成文档。
- `out_pages/sheet_*.png` 是每三页一张的预览，全部看完。有疑问的页看 `out_pages/pNN.png` 原图。
- 版面报告里标出的页逐个处理。处理的先后顺序和常见原因在 `references/layout-and-compat.md`。

一般要三到六轮。改了 `art.py` 只需重画改动的那几张图。

### 8. 校验

```bash
python <skill>/scripts/verify_text.py _work/<key>     # 必须是 MISSING: 0
```

交付前逐项过一遍 `references/handoff.md` 里的检查清单。其中四项是硬指标：原文 MISSING 为 0；校验通过；Word 和 WPS 页数相同、每页结束位置一致；目录页的页码是 01。

### 9. 交付

```bash
cp _work/<key>/out.docx "原名-新版设计.docx"
python <skill>/scripts/verify_text.py _work/<key> "原名-新版设计.docx"   # 对交付的那个文件再比对一次
python <skill>/scripts/preview.py _work/<key> --before                  # 全篇预览图 + 新旧对比图，放进汇报
```

汇报按 `references/handoff.md` 的格式写：文件、对比图、每部分怎么做的、你替用户定了哪些事、检查结果、需要用户看一眼的地方。然后把这份文档的状态和用户新提的意见记进项目的 `AGENTS.md`。

## 后续常见情况

| 情况 | 做法 |
|---|---|
| 用户在 WPS 里改了文件发回来 | `compare_docx.py` 找出他改了什么，把这些改动落实到 `spec.json` 或引擎，之后的文档都照此做。他改过的文件是定稿，不要覆盖。见 `references/special-cases.md` |
| 用户提了修改意见 | 改 `spec.json` 或 `art.py`，全部重跑，出 `-v2`，把意见记进 `AGENTS.md` |
| 用户给了产品截图 | `art.stage()` 加窗口框，`spec.sectionFigures` 放进讲这个功能的小节。只放正文提到的功能 |
| 截图里有真人姓名 | 先问用户；要改名时用 `retext.py`，见 `references/special-cases.md` |
| 让你检查或整合别人做的版本 | 先比对原稿，再分清哪些是新增内容并核实出处，见 `references/special-cases.md` |
| 用户要求加内容 | `add_content.py`，原文和新增分开存、分开比对，见 `references/special-cases.md` |
| 原稿没用标题样式，或标题自带编号 | 见 `references/special-cases.md` |
| 现有组件表达不了某个内容 | 在 `art.py` 里用 `art.render()` 自己画，约定见 `references/spec-and-art.md`；需要新的版式时改 `scripts/build.js`，规则见 `references/layout-and-compat.md` |

## 最容易出的问题

这些都在这三份文档里发生过，或者被用户指出过。

- 标题上方加装饰短横线。用户明确不要。
- 给没有先后顺序的内容画流程图；图里出现原文没有的词。图里的文字必须取自原文。
- 把原文说是"参考"的数值做成大数字。放大了会被读成承诺，保留为表格。
- 没有截图就画一张假的界面，或者编数据。没有就不放，用流程图说明业务过程。
- 为了让每页看起来整齐而到处强制分页。结果是好几页各空三成。只有章首另起一页。
- 形状相近的截图宽窄不一；图和讲它的那段话分在两页。
- 一张图里强调好几处。琥珀色一张图只用在一个地方：读者最不该漏掉的那一步。
- 只跑完脚本就交付，没有逐页看。

## 文件索引

| 文件 | 什么时候读 |
|---|---|
| `references/design-system.md` | 定每章怎么做之前。视觉规范、固定版式、组件、内容对应的组件 |
| `references/spec-and-art.md` | 写 `spec.json` 和 `art.py` 时。全部字段、图形函数、自己画图的约定 |
| `references/layout-and-compat.md` | 版面报告有标记、两个软件渲染不一致、或要改引擎时 |
| `references/handoff.md` | 给用户写方案和交付汇报时。两份模板和交付前检查清单 |
| `references/special-cases.md` | 遇到上表里的后续情况时 |
| `references/brand.md` | 给另一家公司做，需要新建品牌预设时 |
| `examples/README.md` | 想看三份成品各自怎么做的、用户提过哪些意见时 |

脚本（都在 `scripts/`，每个文件开头有用法）：

| 脚本 | 作用 |
|---|---|
| `check_env.py`、`smoke_test.py` | 检查环境；端到端自测 |
| `init_doc.py` | 建工作目录：提取、渲染原稿、写起步配置 |
| `extract.py`、`inspect_doc.py` | 单独提取原稿；打印原稿结构 |
| `make_art.py`、`artlib.py` | 画图；图形组件库 |
| `pipeline.py`、`build.js` | 生成文档、渲染、校验、预览、版面报告；排版引擎 |
| `verify_text.py` | 原文逐条比对 |
| `preview.py` | 全篇预览图和新旧对比图 |
| `compare_docx.py` | 比较两个版本：版面、文字、格式 |
| `add_content.py` | 在不动原文的前提下加内容 |
| `retext.py` | 替换截图里的一小段文字 |
