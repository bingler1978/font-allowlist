# 网页字体使用规范

视频/设计场景和网页场景的机制完全不同，不要混用同一套判断。

## 核心区别

| | 视频 / 设计 / 印刷 | 网站 |
|---|---|---|
| 字体文件去哪 | 装到本机字体库 | 放自己服务器（或 CDN） |
| 终端用户会下载吗 | 不会，看到的是渲染后的像素 | **会**，浏览器自动下载字体文件 |
| 不配置会怎样 | 软件里根本选不到这款字 | 回退到用户系统默认字体（雅黑/苹方） |
| 格式 | TTF / OTF | WOFF2（体积小 30-50%） |
| 中文字体注意 | 无 | 体积大，通常需要拆子集 |

关键点：**网页上"我装了这款字体"没用，字体文件必须能被浏览器下载到用户机器上。**

## 加载方式

### 方式一：Google Fonts CDN（省事，国内不稳）

```html
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;700&display=swap" rel="stylesheet">
```

优点：零配置、自动子集化。缺点：国内访问不稳定，可能导致字体加载失败回退。

### 方式二：自托管（推荐，稳定可控）

```css
@font-face {
  font-family: 'Montserrat';
  src: url('/fonts/Montserrat-Regular.woff2') format('woff2');
  font-weight: 400;
  font-display: swap;   /* 关键：避免文字长时间不可见 */
}
@font-face {
  font-family: 'Montserrat';
  src: url('/fonts/Montserrat-Bold.woff2') format('woff2');
  font-weight: 700;
  font-display: swap;
}

body {
  font-family: 'Montserrat', -apple-system, 'PingFang SC', 'Microsoft YaHei', sans-serif;
}
```

`font-display: swap` 一定要加——否则字体加载期间文字不可见（FOIT），用户会看到空白。

## OFL 字体做网页字体的三条规则

### 1. `@font-face` 分发是明确允许的

SIL 官方 FAQ 2.1：字体文件随网页组件一起分发、通过 URL 引用，这是许可模型推荐的做法。

### 2. 只转 WOFF2 压缩不算修改，可以保留原名

但必须同时满足：
- 除 WOFF 压缩外，原始字体数据保持不变
- WOFF 特定元数据要么完全省略，要么完整且不加改变地包含原字体所有等效元数据

### 3. 拆子集一定算修改

**这一条对中文字体最关键。** 中文字体动辄 8-16 MB，网页上必须按用到的字拆子集。拆完之后：

- 如果原字体声明了 Reserved Font Name（RFN），**子集版必须改名**
- 改名要改三处，且必须一致：文件名、内部名称表（family/full/PostScript name）、CSS 里的 `font-family`
- 必须保留原始版权声明和 OFL 许可文件
- 建议在网站「关于」或页脚注明所用字体与许可（不强制，但对作者友好）

改名的边界：只有原始作者能使用 RFN。子集版建议用与你的域名或应用对应的名字。

### 4. 网站条款不能收紧 OFL

你可以对字体文件做防盗链，但**不能宣称别人不能按 OFL 使用这款字体**。

## 厂商免费字体做网页字体：高度谨慎

这是最容易踩雷的地方。**鸿蒙 HarmonyOS Sans、小米 MiSans、OPPO Sans、阿里巴巴普惠体等都不是 OFL**，是厂商自定义许可，普遍写死了「禁止修改字体软件或其任何单个组件」。

| 字体 | 网页原样嵌入 | 拆子集 |
|---|---|---|
| 思源黑体/宋体、霞鹜文楷、得意黑（OFL） | 允许 | 允许，但须改名 + 保留声明 |
| HarmonyOS Sans | 允许原样随非字体软件嵌入，须在软件中突出显示使用了该字体 | **禁止**（条款明确不得做任何修改） |
| MiSans | 允许嵌入，须注明出处 | **禁止**（禁止改编和再分发） |
| OPPO Sans | 发布页授权商业使用 | 随软件分发前应另核对应版本条款 |

结论：**做网页字体优先选 OFL 字体。** 如果一定要用厂商字体做网页，必须逐款去官网读原文，不能套用 OFL 规则。

## 性能建议

- 英文单个 woff2 通常 20-100 KB，直接全量引入问题不大
- 中文字体必须子集化。常用做法：用 `pyftsubset`（fontTools 自带）按页面实际用字裁剪
- 子集化时加 `--name-IDs='*'` 保留名称表，避免丢失版权信息
- 给字体加 `preload` 提示：`rel="preload" as="font" type="font/woff2" crossorigin`

```bash
# 子集化示例
pyftsubset SourceHanSansSC-Regular.otf \
  --text-file=used-chars.txt \
  --output-file=SourceHanSansSC-Subset.woff2 \
  --flavor=woff2 \
  --name-IDs='*' \
  --name-legacy \
  --name-languages='*'
```

注意：子集化后如果原字体有 RFN，记得改内部名称表。

## 落地检查清单

- [ ] 选的是 OFL 字体（优先）或已逐条确认过厂商条款
- [ ] 有 `@font-face` 声明，且 `font-display: swap`
- [ ] 字体文件实际可访问（打开 DevTools Network 看 200，不是 404）
- [ ] 回退栈写了系统字体兜底
- [ ] 中文已子集化，首屏字体总体积控制在合理范围
- [ ] 若子集化了 OFL 字体：已改名 + 保留了 OFL.txt 和版权声明
- [ ] 若用厂商字体：未做任何修改，且按条款要求署名
