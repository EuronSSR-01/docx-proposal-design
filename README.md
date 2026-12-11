# Word 方案文档设计技能

把内容已经确定的 Word 方案、报告和培训手册，重新设计成品牌统一、可以继续编辑的 `.docx`。保留原文，通过 Word 与 WPS 实际渲染检查版面。

![方案重新设计前后对比](examples/aigc/before_after.jpg)

## 包含什么

- **完整工作流程**：原稿提取、设计、配图、生成、逐页检查和交付。
- **文档组件**：封面、目录、章节头、流程图、架构图、卡片、截图框和原生表格。
- **品牌预设**：翰渊智能的配色、字体配置、Logo 和公司介绍页；支持添加其他品牌。
- **质量检查**：原文逐条比对、分页报告、Word/WPS 对照、新旧版本比较。
- **三份案例**：数字人课程平台、AIGC 视频工厂、OPC 课程及实践平台的配置、图形脚本和版面对比。

这是一套供编码智能体使用的技能与本地脚本，不是在线编辑器。正文、标题和表格保持可编辑；流程图与架构图可以是图片。

## 安装与使用

将本仓库放到你的智能体所支持的技能目录中，目录名保持为 `docx-proposal-design`。例如，在项目内使用：

```powershell
git clone https://github.com/EuronSSR-01/docx-proposal-design.git .devin/skills/docx-proposal-design
```

让智能体先阅读 [SKILL.md](SKILL.md)，再提供原始 Word 文档、品牌信息和产品截图。可以这样提出需求：

> 使用 docx-proposal-design 技能美化这份 Word 方案。正文不改，输出新的可编辑文档，并检查 Word 和 WPS 的版面。先说设计思路，确认后开始。

### 本地环境

完整流程使用 **Windows、Microsoft Word、WPS Office、Chrome 或 Edge、Python 和 Node.js**。跨软件核对需要同时安装 Word 与 WPS。

```powershell
pip install python-docx pymupdf pillow numpy pywin32
npm install -g docx@9.7.1
python .devin/skills/docx-proposal-design/scripts/check_env.py
```

正文默认使用微软雅黑，封面使用微软雅黑 Light，数字使用 Cambria，页眉使用华文细黑。环境检查会提示缺失字体；字体文件不随仓库分发。通用 `docx` 技能的 XML 校验器可选，配置见脚本说明。

### 常用命令

在项目目录运行，将 `<skill>` 替换为技能所在路径：

```powershell
python <skill>/scripts/init_doc.py "原稿.docx" _work/proposal
# 阅读原稿，按内容调整 _work/proposal/spec.json 和 art.py
python <skill>/scripts/make_art.py _work/proposal
python <skill>/scripts/pipeline.py _work/proposal --wps
python <skill>/scripts/verify_text.py _work/proposal
```

生成后必须检查实际页面，文字比对需达到 `MISSING: 0`。完整流程和交付要求见 [SKILL.md](SKILL.md)。

## 查看案例与规范

- [三份案例说明](examples/README.md)
- [视觉规范与组件选择](references/design-system.md)
- [配置与图形函数](references/spec-and-art.md)
- [分页与 Word/WPS 兼容处理](references/layout-and-compat.md)
- [特殊文档、增补内容与截图处理](references/special-cases.md)

`examples/` 提供设计参考和配置，不包含原始 Word、完整正文素材或产品源码，不能直接重建原项目成品。使用时请换成自己的文稿与获授权素材。

## 素材说明

Lucide 图标的许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。翰渊智能标志与示例产品界面用于品牌和版式展示；使用其他品牌时，请替换为对应的授权素材。
