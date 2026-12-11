# 品牌预设

一个品牌预设是 `<skill>/assets/brands/<名字>/` 下的一个目录。只给某一份文档用的，也可以放在那份文档的工作目录里，`spec.json` 的 `brand` 写这个子目录的名字。

```
assets/brands/<名字>/
  brand.json          颜色、字体、logo 文件名、公司介绍页的设置
  logo_navy.png       深色 logo，用在白底上（封面、页眉）
  logo_white.png      白色 logo，用在深色色带上
  symbol_ghost.png    标志图形的极淡版本，透明底，用作封面和公司页的水印
  about.json          公司介绍页的文字
```

## 素材从哪里取

取官方来源，并在 `brand.json` 的 `source` 里记下来：

- 颜色：官网样式表里的颜色变量，或品牌手册。打开官网的 CSS，找 `:root` 下的变量和按钮、标题用的颜色。
- logo：官网上的 SVG。用 `scripts/shot.py` 渲染成高分辨率 PNG（宽 3000 像素左右，透明底）。白色版和淡色版把 SVG 里的填充色替换后再渲染。
- 公司介绍：用户已有文档里的公司介绍页，逐字使用。没有就问用户要，不要自己写。

不要凭印象配色，也不要用生成的 logo。

## brand.json

```json
{
 "name": "翰渊智能",
 "company": "福州翰渊智能科技有限公司",
 "source": "https://hanyuanai.com，颜色取自站点 CSS 变量，logo 取自官网 SVG",
 "colors": { "ink": "#162941", "brand": "#223F69", "…": "…" },
 "fonts": { "body": "微软雅黑", "light": "微软雅黑 Light", "number": "Cambria", "header": "华文细黑", "quote": "Segoe UI" },
 "logo": { "dark": "logo_navy.png", "light": "logo_white.png", "symbolGhost": "symbol_ghost.png" },
 "about": { "file": "about.json", "title": "关于翰渊", "icons": ["book-open", "clapperboard", "bot"] }
}
```

`name` 是品牌简称，`company` 是封面上的公司全称（原稿里没有公司名时使用）。

### 颜色

所有键都要有。键名沿用了翰渊的配色（amber 是琥珀色），在别的品牌里把 amber 系列理解为"强调色"。最省事的做法是复制 `hanyuan/brand.json`，再按下表替换。

| 键 | 含义 | 怎么定 |
|---|---|---|
| `brand` | 品牌主色，偏深 | 官网的主色。要能做白字的底色 |
| `brandLight` `deep` `deeper` `tileDeep` `coverFade` | 主色的浅一档和深几档 | 封面面板和图标底的渐变用。从主色调亮、调暗得到 |
| `ink` | 标题色 | 接近黑的主色 |
| `body` `muted` | 正文色、说明文字色 | 带一点主色调的深灰和中灰 |
| `mid` `soft` `softLine` `line` | 箭头、连线、分隔线 | 主色的浅灰调，由深到浅 |
| `bg` `paper` `tint` `tintLine` `ghost` | 浅底、表格隔行底、分组底、淡色数字 | 很浅的主色调灰 |
| `glow` | 封面面板右上角的光晕 | 主色的浅亮色 |
| `amber` | 强调色 | 官网的强调色 |
| `amberShade` | 强调色的深一档 | 用作白底上的数字和小标签，要看得清 |
| `amberLight` | 强调色的浅一档 | 用作深色面板上的副标题 |
| `amberSoft` `amberSoftLine` | 强调色的淡底和它的边线 | |
| `white` `bandMuted` | 白；深色色带上的次要文字 | |

品牌只有一种主色、没有强调色时，强调色用主色的互补色或品牌手册里的辅助色，并让用户确认。

### 字体

只用用户机器上一定有的字体，即 Windows 和 Office 自带的。

| 键 | 用处 | 翰渊的取值 |
|---|---|---|
| `body` | 正文和标题 | 微软雅黑 |
| `light` | 封面副标题 | 微软雅黑 Light |
| `number` | 页码、章节号、目录数字（粗斜体） | Cambria |
| `header` | 页眉里的方案名（斜体） | 华文细黑 |
| `quote` | 弯引号 | Segoe UI |

### 公司介绍页

`about.json` 是一个列表，按顺序是：

```json
[
 {"type": "company", "text": "公司全称"},
 {"type": "p", "text": "一段介绍"},
 {"type": "bizhead", "text": "业务一的名称"},
 {"type": "p", "text": "业务一的说明"},
 {"type": "bizhead", "text": "业务二的名称"},
 {"type": "p", "text": "业务二的说明"},
 {"type": "p", "text": "官网　example.com"}
]
```

- 每个 `bizhead` 和它后面的段落是一张卡片，两到四张为宜。`brand.json` 的 `about.icons` 按顺序给每张卡片一个图标。
- 最后一个 `bizhead` 后面如果有两段，第二段是页面底部色带上的联系方式，格式是"标签、空白、内容"。
- `about.title` 是这一页的标题。
- 原稿自己带公司介绍页时用原稿的，不用预设里的。

## 检查

```bash
python <skill>/scripts/smoke_test.py _work/brand_test --brand=<名字>
```

看生成的页面：封面面板上白色标题和浅色副标题是否清晰；页眉 logo 是否清楚；表头白字是否清晰；强调色的数字在白底上是否看得清；公司页色带上的 logo 和文字是否清晰。
