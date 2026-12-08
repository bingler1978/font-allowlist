# CSS 片段库（可直接复制）

**所有片段只用白名单 OFL 字体。** 抄这些，不要凭记忆写字体名。

## 先看：可变字体的家族名陷阱

Google Fonts 的可变字体文件，默认实例是**最细字重**，所以 name 表里的家族名带后缀：

| 文件 | CSS 里必须写 | 写错会怎样 |
|---|---|---|
| `Montserrat.ttf` | `'Montserrat Thin'` | 写 `'Montserrat'` 匹配不到 |
| `NotoSansSC.ttf` | `'Noto Sans SC Thin'` | 同上 |
| `Nunito.ttf` | `'Nunito ExtraLight'` | 同上 |
| `SpaceGrotesk.ttf` | `'Space Grotesk Light'` | 同上 |
| `Geist.ttf` / `Inter.ttf` / `Oswald.ttf` | `'Geist'` / `'Inter'` / `'Oswald'` | 默认实例就是 Regular，无后缀 |

**用 `font-weight` 调字重，不要靠家族名选字重。** 可变字体一个文件覆盖全字重范围。

```css
/* 对：家族名 + font-weight */
h1 { font-family: 'Montserrat Thin', sans-serif; font-weight: 800; }

/* 错：靠家族名选字重，可变字体做不到 */
h1 { font-family: 'Montserrat Bold', sans-serif; }
```

各字体可用字重范围：

| 字体 | 字重范围 |
|---|---|
| Inter | 100-900（另有 opsz 14-32 光学尺寸轴） |
| Montserrat | 100-900 |
| Noto Sans SC | 100-900 |
| Geist | 100-900 |
| JetBrains Mono | 100-800 |
| Nunito | 200-1000 |
| Oswald | 200-700 |
| Playfair Display | 400-900 |
| IBM Plex Sans | 100-700（另有 wdth 75-100 宽度轴） |
| Space Grotesk | 300-700 |

---

## 1. 网页正文（中英混排，最常用）

```css
body {
  font-family: 'Inter', 'Noto Sans SC Thin', sans-serif;
  font-weight: 400;
  font-size: 16px;
  line-height: 1.6;
}
```

拉丁用 Inter，中文回退到 Noto Sans SC。**顺序很重要**——浏览器按顺序匹配，前面的字体缺字才往后找。

## 2. 网页标题

```css
h1, h2, h3 {
  font-family: 'Montserrat Thin', 'Noto Sans SC Thin', sans-serif;
  font-weight: 700;
  letter-spacing: -0.02em;
}
```

## 3. 代码 / 等宽数字

```css
code, pre, .mono {
  font-family: 'JetBrains Mono', monospace;
  font-weight: 400;
  font-variant-numeric: tabular-nums;  /* 数字等宽，表格对齐 */
}
```

## 4. 优雅衬线标题

```css
.serif-heading {
  font-family: 'Playfair Display', 'Noto Sans SC Thin', serif;
  font-weight: 600;
}
```

## 5. 现代 SaaS 界面

```css
:root {
  --font-sans: 'Geist', 'Noto Sans SC Thin', sans-serif;
  --font-mono: 'JetBrains Mono', monospace;
}
body { font-family: var(--font-sans); }
```

## 6. 窄体新闻标题

```css
.condensed {
  font-family: 'Oswald', 'Noto Sans SC Thin', sans-serif;
  font-weight: 600;
  text-transform: uppercase;
}
```

## 7. 圆润亲和（儿童、教育、消费品）

```css
.rounded {
  font-family: 'Nunito ExtraLight', 'Noto Sans SC Thin', sans-serif;
  font-weight: 600;
}
```

---

## 8. 完整网页字体加载（@font-face）

**装到系统 ≠ 网页能用。** 网页必须单独准备字体文件并配 `@font-face`，否则用户看到的是他自己系统的默认字体（雅黑/苹方）。

### 拉丁字体：Google Fonts CDN（最省事）

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap" rel="stylesheet">
```

国内访问不稳时改自托管（见下）。

### 自托管（推荐，可控）

```css
@font-face {
  font-family: 'Inter';
  src: url('/fonts/Inter.woff2') format('woff2');
  font-weight: 100 900;      /* 可变字体声明范围 */
  font-display: swap;        /* 必须加，否则加载期间文字不可见 */
}
```

**`font-display: swap` 别漏。** 不加的话字体加载期间文字空白，用户会看到闪烁。

### 中文字体：必须子集化 + 改名

中文字体 8-16MB，直接丢服务器首屏会卡死。拆子集后：

```css
/* 子集化后 RFN 要求改名，'Noto Sans SC' 是保留字体名，不能再用 */
@font-face {
  font-family: 'BrandSans SC';              /* 改名后的新名字 */
  src: url('/fonts/brand-sans-sc-subset.woff2') format('woff2');
  font-weight: 100 900;
  font-display: swap;
  unicode-range: U+4E00-9FFF, U+3000-303F;  /* 只含中文，减小体积 */
}
```

**改名是 OFL 硬要求**：Noto 系列 RFN 是 `Source`，子集版必须在三处同时改名——文件名、内部名称表、CSS `font-family`。且必须保留原始版权声明和 OFL.txt。

详见 `references/web-fonts.md`。

---

## 9. 禁止出现的字体名

写 CSS 时看到这些，立刻换成白名单字体：

| 危险 | 换成 |
|---|---|
| `PingFang SC`（苹方） | `'Noto Sans SC Thin'` |
| `Microsoft YaHei`（微软雅黑） | `'Noto Sans SC Thin'` |
| `SimSun` / `SimHei` | `'Noto Sans SC Thin'` |
| `Helvetica` / `Arial` | `'Inter'` |
| `Times New Roman` | `'Playfair Display'` |
| `Songti SC` / `Heiti SC`（macOS 自带） | `'Noto Sans SC Thin'` |
| 剪映默认华康金刚黑 | 得意黑 / 站酷庆科黄油体（视频场景） |

完整对照表见 `references/danger-list.md`。

---

## 10. 快速自检

改完 CSS 扫一遍，确认没有危险字体名：

```bash
grep -rn "PingFang\|Microsoft YaHei\|SimSun\|SimHei\|Helvetica\|Arial\|Times New Roman\|Songti\|Heiti" --include="*.css" --include="*.html" --include="*.jsx" --include="*.tsx" --include="*.vue" .
```

有命中就按对照表替换。
