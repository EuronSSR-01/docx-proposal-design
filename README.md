# Word 方案文档设计技能

将已有 Word 方案、报告或培训手册重新排版为可继续编辑的 `.docx`。提供封面、目录、章节头、流程图、卡片、截图框和原生表格，并支持原文比对与 Word/WPS 渲染检查。

## 使用

将仓库放进智能体支持的技能目录，目录名为 `docx-proposal-design`。让智能体阅读 [SKILL.md](SKILL.md)，再提供原稿与获授权的素材。

> 使用 docx-proposal-design 美化这份 Word 文档。正文不改，交付新的可编辑文件，并检查实际版面。

完整流程需要 Windows、Microsoft Word、WPS Office、Chrome 或 Edge、Python 和 Node.js。

```sh
pip install python-docx pymupdf pillow numpy pywin32
npm install -g docx@9.7.1
python <skill>/scripts/check_env.py
python <skill>/scripts/init_doc.py "原稿.docx" _work/proposal
# 阅读原稿，调整 _work/proposal/spec.json 与 art.py
python <skill>/scripts/make_art.py _work/proposal
python <skill>/scripts/pipeline.py _work/proposal --wps
python <skill>/scripts/verify_text.py _work/proposal
```

`<skill>` 替换为技能目录。默认使用无标识的中性灰预设；自有品牌在文档工作目录单独配置，见 [品牌配置](references/brand.md)。字体由本机提供。XML 校验器可选，环境检查会报告是否可用。

## 文档

- [视觉规范与组件](references/design-system.md)
- [配置字段与绘图接口](references/spec-and-art.md)
- [分页与 Word/WPS 兼容](references/layout-and-compat.md)
- [特殊文档与截图处理](references/special-cases.md)
- [交付检查](references/handoff.md)

自测使用脚本生成的虚构内容：

```sh
python <skill>/scripts/smoke_test.py _work/smoke
```

真实文稿、截图、客户案例、品牌资产与生成的预览应保存在私有工作目录，不随技能发布。分享前检查全部文件、图片及 Git 历史；凭据扫描不能代替项目资料审核。

Lucide 图标许可见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
