---
name: docx-proposal-design
description: 将内容已定的 Word 方案、报告和培训手册重新设计为可编辑的 DOCX，包含封面、目录、章节头、流程图、卡片、截图与表格；保留原文，通过 Word 和 WPS 渲染核对版面。用户要求美化 Word、重新排版或统一成套文档风格时使用。不用于编写方案正文、制作 PPT 或 PDF 排版。
argument-hint: "<原稿.docx>"
---

# Word 文档设计

先读懂内容，再决定层级、配图与版式。交付新的可编辑 `.docx`，不覆盖用户原稿。`<skill>` 指本目录，文档工作文件放在项目的 `_work/<key>/`。

## 工作边界

- 保留原文。图注重编号、图片迁移或新增文字应在用户授权范围内，并通过文字比对记录。
- 标题、正文和表格保持可编辑；流程图、架构图可用图片。
- 以用户当前修改版为准。成套文档共用视觉规范，配图服从各自内容。
- 用户要求先讨论时，先给出设计建议，获得确认再制作。
- 默认中性灰主题，不带公司标识或介绍。获授权的品牌资料放在文档工作目录，不写入通用技能。
- 客户文件、项目截图、人物姓名、内部地址、商业资料和文档预览均不作为公开案例。对外发布需审核文件内容、图片和历史版本，不能仅检查密钥。

## 流程

### 1. 检查环境

```sh
python <skill>/scripts/check_env.py
```

首次使用或修改引擎后，可用虚构文档自测：

```sh
python <skill>/scripts/smoke_test.py _work/smoke
```

需要 Node、全局 `docx`、Python、Chrome 或 Edge，以及本机 Word/WPS。双端检查需要同时安装 Word 和 WPS。缺少渲染环境时说明验证缺口，不将未检查的版面称为已验证。

### 2. 提取并阅读原稿

```sh
python <skill>/scripts/init_doc.py "原稿.docx" _work/<key>
```

阅读 `content/content.json`，查看 `source_pages/`，处理提取时的 WARNING。脚手架生成 `spec.json` 与 `art.py`，仍需按内容设计。特殊结构见 `references/special-cases.md`。

### 3. 确定设计

仅询问会改变结果的缺失信息：读者、品牌、素材授权、内容修改范围和交付要求。根据 `references/design-system.md` 确定每章形式。参数和配置保留表格，有先后关系才用流程图，没有真实界面截图就不放截图。

品牌配置见 `references/brand.md`；配置字段和绘图接口见 `references/spec-and-art.md`。正文无公司信息时，不自动编造。

### 4. 生成并检查

```sh
python <skill>/scripts/make_art.py _work/<key>
python <skill>/scripts/pipeline.py _work/<key> --wps
python <skill>/scripts/verify_text.py _work/<key>
```

先看每张图，再看全部页面。修正标题换行、孤页、表格列宽、图文分离和截图不清晰的问题。以实际页面为准，不能只看报告。分页规则见 `references/layout-and-compat.md`。

### 5. 交付

文字比对必须 `MISSING: 0`，同时核对 `removed` 与 `captions` 仅包含已获授权的调整。目录页码与实际一致。检查 Word/WPS 渲染结果，说明未完成的必要验证。

复制 `out.docx` 为新的交付文件名；不要覆盖原稿或用户改过的版本。按 `references/handoff.md` 给出文件、实际变化及需要用户决定的问题。原稿和预览仅在授权范围内分享。

## 文件索引

| 文件 | 用途 |
|---|---|
| `references/design-system.md` | 页面、字体、组件选择 |
| `references/spec-and-art.md` | 配置字段与绘图接口 |
| `references/brand.md` | 配置获授权的品牌素材 |
| `references/layout-and-compat.md` | 分页、兼容与引擎修改 |
| `references/special-cases.md` | 用户修改版、增补内容、特殊结构、截图 |
| `references/handoff.md` | 交付检查与说明 |

主要脚本：`init_doc.py` 建立工作目录；`make_art.py` 生成图形；`pipeline.py` 生成并渲染文档；`verify_text.py` 比对文字；`compare_docx.py` 比较版本；`regress.py` 检查引擎变化；`preview.py` 生成私有预览。
