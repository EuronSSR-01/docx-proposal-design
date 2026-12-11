# 品牌配置

默认 `assets/brands/default/brand.json` 为中性灰主题，不含公司名、Logo 或公司介绍。可直接用于无品牌文档。

## 使用自己的品牌

把获授权的素材放在文档工作目录，例如：

```
_work/proposal/
  spec.json
  custom-brand/
    brand.json
    logo_dark.png
    logo_light.png
    symbol_ghost.png
    about.json
```

在 `spec.json` 设置 `"brand": "custom-brand"`。复制默认 `brand.json` 后，按正式品牌手册或用户提供的素材修改。真实品牌文件不放入公开技能仓库。

- `name`：品牌简称。
- `company`：原稿未写公司名称时使用的封面名称。无品牌文档保持空字符串。
- `source`：素材出处，留在私有工作配置中。
- `colors`：保留全部键，按同一套颜色体系修改。`amber` 系列只是强调色的字段名，不要求使用琥珀色。
- `fonts`：`body` 正文与标题、`light` 副标题、`number` 数字、`header` 页眉、`quote` 弯引号。使用交付环境已有的字体。
- `logo`：可选。`dark`、`light`、`symbolGhost` 分别为深色 Logo、浅色 Logo、淡色标志的 PNG 文件名。未设置的标识不显示。
- `about`：可选公司介绍配置；只有用户要求添加公司页时启用。

## 颜色字段

| 字段 | 用途 |
|---|---|
| `ink`、`body`、`muted` | 标题、正文、辅助文字 |
| `brand`、`brandLight`、`deep`、`deeper`、`tileDeep`、`coverFade`、`glow` | 主色、渐变与封面 |
| `mid`、`soft`、`softLine`、`line` | 箭头、连线与分隔线 |
| `bg`、`paper`、`tint`、`tintLine`、`ghost` | 浅底、卡片和淡色章序号 |
| `amber`、`amberShade`、`amberLight`、`amberSoft`、`amberSoftLine` | 强调色及其明暗变化 |
| `white`、`bandMuted` | 深底上的文字 |

所有颜色使用 `#RRGGBB`。保证正文、表头和图形标签的对比度。

## 可选公司介绍页

`brand.json` 中设置：

```json
{"about": {"file": "about.json", "title": "机构介绍", "icons": ["book-open", "blocks"]}}
```

`about.json` 为内容列表：

```json
[
  {"type": "company", "text": "获授权的机构名称"},
  {"type": "p", "text": "用户确认的介绍原文"},
  {"type": "bizhead", "text": "业务名称"},
  {"type": "p", "text": "用户确认的业务说明"}
]
```

设置 `spec.about = "brand"` 才会在原稿没有公司介绍时补入。业务卡片按 `bizhead` 分组，`icons` 按顺序对应；最后一组的第二段可作为底部联系方式。未获授权时不要补写公司介绍、联系方式或宣传结论。

## 检查

重新生成文档，检查封面、页眉、表头和可选介绍页。查看真实标识的清晰度、色彩对比与字体替代情况。检查结果仅针对本次所用品牌和素材。
