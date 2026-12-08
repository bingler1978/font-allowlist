# font-allowlist

字体授权合规与选型 skill。给 AI Agent 用，覆盖视频、网页、App、海报、印刷、Logo 场景。

## 为什么需要

三个常见误区：

- **「免费下载」≠「免费商用」** —— 很多字体个人免费、商用收费
- **「系统自带」≠「可商用」** —— 微软雅黑、苹方、macOS 的 Songti SC / Heiti SC 商用均需授权
- **「软件会员」≠「字体授权」** —— 剪映会员不等于内嵌字体的商用授权

## 安装

```bash
# 装到共享源（推荐，多 Agent 共用）
git clone https://github.com/bingler1978/font-allowlist.git ~/.agents/skills/font-allowlist

# WorkBuddy
ln -s ~/.agents/skills/font-allowlist ~/.workbuddy/skills/font-allowlist

# Claude Code
ln -s ~/.agents/skills/font-allowlist ~/.claude/skills/font-allowlist
```

装好后，Agent 遇到「用什么字体」「这个字体能商用吗」「网站字体怎么加载」会自动加载本 skill。

## 核心结论

### 三类许可

| 类型 | 代表 | 可商用 | 可修改 | 可拆子集 |
|---|---|---|---|---|
| **OFL** | 思源黑体、Montserrat、霞鹜文楷 | ✅ | ✅ | ✅ 须改名+保留声明 |
| **Apache/MIT** | 部分 Google Fonts | ✅ | ✅ | ✅ |


**白名单只收 OFL。** 厂商免费字体（手机厂商、电商平台发布）条款可改版、普遍禁止修改、无法脚本核查，不纳入白名单，风险说明见 `references/danger-list.md`。

### 网页字体的关键点

- 不配 `@font-face`，用户看到的是系统默认字体（雅黑/苹方）—— 设计白做
- 必须加 `font-display: swap`，否则加载期间文字不可见
- 转 WOFF2 压缩**不算**修改，可保留原名（原始数据不变 + 元数据完整）
- 拆子集**一定算**修改 → 有 RFN 必须改名（文件名 + 内部名称表 + CSS `font-family` 三处一致）+ 保留 OFL.txt

### 剪映的三个坑

1. 会员 ≠ 字体授权。默认字体华康金刚黑，官方曾确认不支持商用
2. 协议 3.5 条：作品混用个人素材和商业素材，**整件作品只能按个人用途使用**
3. 协议 3.4 条：素材拿到其他平台编辑（抠元素、改字形、剪裁），**无法确保仍获授权**

## 一键安装白名单字体

```bash
./scripts/install_fonts.sh --list          # 预览
./scripts/install_fonts.sh                 # 核心 3 款
./scripts/install_fonts.sh --scene video   # 视频场景
./scripts/install_fonts.sh --tier all      # 全部 18 款（20 个文件）
```

| 场景 | 包含 |
|---|---|
| **core**（默认） | Inter、Montserrat、Noto Sans SC |
| **video** | Bebas Neue、Anton、Oswald、得意黑 |
| **web** | Geist、IBM Plex Sans、Lato、Playfair Display、Nunito、Poppins、JetBrains Mono |
| **app** | Space Grotesk |
| **print** | 霞鹜文楷、站酷庆科黄油体、站酷快乐体 |

场景模式始终包含 core。全部为 OFL 字体，可商用、可修改、可再分发。

**体积**：拉丁合计约 4.2MB（秒下）；Noto Sans SC 约 17MB、霞鹜文楷约 25MB，慢网络下需数分钟。

**白名单 18 款全部是 OFL**，脚本可全自动下载。

## 跨主机：海外节点下载 → 本地安装

国内直连 GitHub raw 常只有几十 KB/s，中文字体 17-25MB 会非常慢。可以在海外主机下载好再拷回来。

**在海外主机：**

```bash
git clone https://github.com/bingler1978/font-allowlist.git
cd font-allowlist
./scripts/install_fonts.sh --tier all --dir ./font-bundle
tar czf font-bundle.tar.gz font-bundle
```

打包模式（`--dir`）会额外生成三样东西：

| 文件 | 作用 |
|---|---|
| `SHA256SUMS` | 每个字体和许可文件的 SHA256，拷贝后校验用 |
| `licenses/` | 各字体的 OFL.txt 原文 |
| `BUNDLE.md` | 包内使用说明 |

**拷回本地后：**

```bash
./scripts/install_fonts.sh --verify ./font-bundle        # 只校验，不安装
./scripts/install_fonts.sh --install-from ./font-bundle  # 校验 + 安装到系统字体目录
./scripts/install_fonts.sh --install-from ./font-bundle --to ~/Fonts  # 装到指定目录，不污染系统
```

**校验这一步别跳过。** 传输损坏的字体文件不会报错，但渲染时会出现字形异常、缺字、字重错乱。校验失败会中止安装并列出损坏文件；确认文件没问题可加 `--skip-verify` 强行继续。

**为什么打包要带 licenses/**：OFL 要求再分发时保留版权声明和许可文本。字体包在主机之间流转属于再分发，保留许可文件是合规义务，不是可选项。

## 核查工具

```bash
# 核查单个文件
python3 scripts/check_font.py /path/to/font.ttf

# 扫描 macOS 系统字体，只看中文
python3 scripts/check_font.py --system --cjk-only

# 只看有问题的
python3 scripts/check_font.py --system --fail-only

# 输出 JSON（供 CI 消费）
python3 scripts/check_font.py ~/Library/Fonts/ --json
```

判定：`PASS`（OFL/Apache/MIT 或白名单命中）/ `FAIL`（命中高风险厂商）/ `UNKNOWN`（无许可字段，需人工核实）。

依赖：`pip install fonttools`

## 代码字体 lint

`check_font.py` 查字体文件，`lint_font.py` 查代码里写了什么字体。纯标准库，无需依赖。

```bash
python3 scripts/lint_font.py                          # 扫当前项目
python3 scripts/lint_font.py src/ --scene video       # 按场景判定
python3 scripts/lint_font.py . --fix                  # 打印建议替换
python3 scripts/lint_font.py . --fix --write          # 改写高风险字体（留 .bak）
python3 scripts/lint_font.py . --json --strict        # CI 用
```

覆盖 `font-family`、`font` 简写、`--*font*` 变量、HTML `style`、JSX `fontFamily`、Tailwind 配置与任意值、`@font-face`（含 `src` 缺失与第三方 CDN）、Google Fonts 链接。

| 级别 | 含义 |
|---|---|
| ERROR | 命中禁用清单：微软雅黑、苹方、方正/汉仪/华康/造字工房/文鼎/华文、Arial、Helvetica、站酷高端黑等 |
| WARN | 授权未知或厂商免费字体（阿里巴巴普惠体、MiSans、HarmonyOS Sans…），需人工确认 |
| INFO | 已知开源但未纳入白名单（Roboto、Open Sans…） |

退出码：0 无 ERROR / 1 有 ERROR（`--strict` 下有 WARN 也算）/ 2 用法错误。

`--write` 只改写 CSS、HTML `style`、JSX `fontFamily` 声明，按声明整体重写并去重，保留引号风格，注释不动；Tailwind 配置、任意值、Google Fonts 链接、`@font-face` 只报告不改写。

## 文件结构

```
├── SKILL.md                      总入口：场景路由 + 许可分类 + 选型
├── references/
│   ├── fonts.json                白名单数据（唯一事实来源）
│   ├── web-fonts.md              网页字体加载与子集化规范
│   ├── danger-list.md            禁用清单、剪映陷阱、律师函应对
│   ├── css-snippets.md           可直接复制的 CSS 片段库
│   └── onboarding.md             新增字体的核验流程
├── scripts/
│   ├── check_font.py             字体授权核查工具（查字体文件）
│   ├── lint_font.py              代码字体 lint（查项目里的 font-family）
│   └── install_fonts.sh          一键下载安装白名单字体
```

## 维护

新增字体走 `references/onboarding.md` 的核验流程，不要凭印象添加。

白名单只收 OFL 字体。OFL 一旦发布不可撤销，且可用 `check_font.py` 读 name 表核查；厂商免费字体两者都不具备。

## 免责声明

本 skill 基于字体文件声明字段和公开信息整理，**不构成法律意见**。涉及大额商业项目、商标注册、公开发行时，请咨询执业律师。

## License

MIT
