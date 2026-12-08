---
name: font-allowlist
description: 字体授权合规与选型。**做任何含文字的内容前都应加载**——写 CSS/HTML 的 font-family、做视频封面字幕、生成设计稿海报、改别人代码模板时，字体决策已经发生，必须先查白名单，不要凭记忆写字体名。当任务涉及为视频、网页、海报、印刷、Logo、App 界面选择或使用字体，或需要确认某款字体能否商用、能否做网页字体、能否拆子集，或要排查已装字体/存量视频/项目代码里的侵权风险时使用。也用于回答"用什么字体""这个字体能商用吗""网站字体怎么加载""扫一下项目里的字体"这类问题。触发词：字体、商用字体、免费字体、字库、font-family、@font-face、woff2、子集化、字体授权、字体侵权、律师函、剪映字体、微软雅黑、苹方、思源黑体、Google Fonts、OFL、字体 lint、扫描字体。
---

# 字体白名单与授权合规

给视频、网页、设计任务选字体时用。核心原则：**「免费下载」不等于「免费商用」，「系统自带」不等于「可商用」，「软件会员」不等于「字体授权」。**

## 强制检查点（先看这节）

**以下时刻必须停下来查白名单，不要凭记忆写字体名。** 这是本 skill 存在的核心原因——字体决策常常是隐性的，写 CSS 时顺手一句 `font-family`、做视频时用软件默认字体，都是决策点。

| 触发时刻 | 必须做什么 |
|---|---|
| **写 `font-family` / `@font-face` / CSS 变量** | 从 `references/css-snippets.md` 抄片段，不要凭记忆写字体名。**绝不能出现苹方、微软雅黑、Arial、Helvetica** |
| **做视频封面 / 字幕 / 包装** | 明确指定白名单字体。**剪映默认字体是华康金刚黑，不能商用**，必须手动换 |
| **生成设计稿 / 海报 / 配图** | 文字图层指定白名单字体，不用软件默认 |
| **用户提到任何具体字体名** | 立刻查 `references/fonts.json` 或跑 `check_font.py`，确认能不能用 |
| **改别人的代码 / 模板** | 跑 `scripts/lint_font.py` 扫现有 `font-family` 声明，非白名单的按对照表替换 |
| **写文档、PPT、报告** | 同视频场景，系统默认字体也要确认 |

**判断依据不是「用户有没有问字体」**。用户说「做个落地页」「剪个产品视频」「改一下这个 CSS」时，字体决策已经在发生了。

## 先判断场景

不同场景的字体机制完全不同，先确定在哪个场景：

| 场景 | 字体怎么到达终端 | 关键约束 |
|---|---|---|
| **视频 / 海报 / 印刷** | 装到本机，渲染成像素输出 | 用户不下载字体；但所用字体必须有商用授权 |
| **网页** | 浏览器下载字体文件到用户机器 | 必须配 `@font-face`；中文字体需子集化（触发改名义务） |
| **App / 游戏内嵌** | 打包进应用 | OFL 允许；厂商字体需逐条确认 |
| **Logo / 商标注册** | 单独使用字形 | 很多免费字体**不覆盖商标注册**，需另行确认 |

## 选字体：查白名单

白名单在 `references/fonts.json`，是唯一事实来源。**只从白名单里选。**

快速查询：

```bash
# 看全部拉丁字体
python3 -c "import json;d=json.load(open('references/fonts.json'));[print(f\"{x['name']:32} {x['license']:12} {','.join(x['use_for'])}\") for x in d['latin']]"

# 看全部中文字体
python3 -c "import json;d=json.load(open('references/fonts.json'));[print(f\"{x['name']:40} {x['license']:12} web_subset={x['web_subset_ok']}\") for x in d['cjk']]"
```

### 常用推荐（省事版）

**英文标题**：Montserrat、Oswald、Bebas Neue、Anton、Poppins
**英文正文**：Inter、Lato、IBM Plex Sans、Geist
**英文等宽**：JetBrains Mono
**中文兜底**：Noto Sans SC（=思源黑体，OFL，字重 100-900，小程序内嵌首选）
**中文标题**：得意黑（OFL）、站酷庆科黄油体（OFL）、站酷快乐体（OFL）
**中文文艺**：霞鹜文楷（OFL）

> **站酷字体名称陷阱**：白名单里的两款是 Google Fonts 的 OFL 版——**站酷庆科黄油体**（ZCOOL QingKe HuangYou）和**站酷快乐体**（ZCOOL KuaiLe）。站酷官网另发的「站酷高端黑」「站酷酷黑」是**不同字体且非 OFL**，官网限定企业用途仅限自媒体/短视频/直播，其他企业用途需另行授权。别混淆。

### 许可差别（重要）

| 类型 | 可商用 | 可修改 | 可拆子集 | 网页子集化 |
|---|---|---|---|---|
| **OFL**（白名单只收这类） | ✅ | ✅ | ✅ | ✅ 但须改名+保留声明 |
| **Apache/MIT** | ✅ | ✅ | ✅ | ✅ |

**白名单只收 OFL 字体。** 厂商免费字体（手机厂商、电商平台发布的"免费商用"字体）虽然免费，但条款可改版、普遍禁止修改、无法用脚本核查许可字段，**不纳入白名单**。

这类字体的风险详见 `references/danger-list.md` 的「厂商免费字体」章节。用户主动问起某款厂商字体时，去那里查判断依据，不要凭印象回答。

## 绝不使用的字体

完整清单见 `references/danger-list.md`。速记版：

- **付费字库**：方正系、汉仪系、华康系、造字工房、文鼎系、华文系、蒙纳
- **系统自带**：微软雅黑、苹方、macOS 的 Songti SC / Heiti SC、Arial Unicode MS
- **剪映内嵌**带 `Aa` 前缀或厂商标识的字体

### 剪映的三个坑

1. **会员 ≠ 字体授权。** 剪映默认字体是华康金刚黑，官方曾确认不支持商用。
2. **协议 3.5 条**：作品里混用个人素材和商业素材，**整件作品只能按个人用途使用**。不能"大部分合规"。
3. **协议 3.4 条**：把素材拿到其他平台编辑（抠元素、改字形、剪裁），**无法确保仍获得授权**。

## 一键安装白名单字体

`scripts/install_fonts.sh` 按场景或优先级下载安装，全部为 OFL 字体。

```bash
./scripts/install_fonts.sh --list          # 预览
./scripts/install_fonts.sh                 # Tier 1 核心 3 款
./scripts/install_fonts.sh --scene video   # 视频场景（core + 视频标题封面）
./scripts/install_fonts.sh --scene web     # 网页场景
./scripts/install_fonts.sh --scene app     # 小程序/App 场景
./scripts/install_fonts.sh --scene print   # 印刷/海报场景
./scripts/install_fonts.sh --tier all      # 全部 18 款（20 个文件）
./scripts/install_fonts.sh --dir ~/Fonts   # 只下载不安装（打包模式）
```

| 场景 | 包含 |
|---|---|
| **core**（默认） | Inter、Montserrat、Noto Sans SC |
| **video** | Bebas Neue、Anton、Oswald、得意黑 |
| **web** | Geist、IBM Plex Sans、Lato、Playfair Display、Nunito、Poppins、JetBrains Mono |
| **app** | Space Grotesk |
| **print** | 霞鹜文楷、站酷庆科黄油体、站酷快乐体 |

**场景模式始终包含 core 3 款**，不用重复指定。

**体积参考**：拉丁字体合计约 4.2MB（秒下）；Noto Sans SC 约 17MB、霞鹜文楷约 25MB，慢网络下单个文件可能需要数分钟——脚本已对中文设 900s 超时。仍失败时用浏览器从 Google Fonts 下载更快。

**白名单 18 款全部是 OFL**，脚本可全自动下载，无需手动去厂商官网。

## 跨主机：海外节点下载 → 本地安装

用户在国内直连 GitHub raw 常只有几十 KB/s，中文字体下不动。**遇到这种情况，主动建议走海外节点打包再拷贝**，不要让用户干等。

**海外主机上：**

```bash
git clone https://github.com/bingler1978/font-allowlist.git
cd font-allowlist
./scripts/install_fonts.sh --tier all --dir ./font-bundle
tar czf font-bundle.tar.gz font-bundle
```

`--dir` 是打包模式，额外生成 `SHA256SUMS`（每个文件的哈希）、`licenses/`（各字体 OFL.txt 原文）、`BUNDLE.md`（包内说明）。

**拷回本地后：**

```bash
./scripts/install_fonts.sh --verify ./font-bundle        # 只校验，不安装
./scripts/install_fonts.sh --install-from ./font-bundle  # 校验 + 装到系统字体目录
./scripts/install_fonts.sh --install-from ./font-bundle --to ~/Fonts  # 装到指定目录
```

**校验别跳过**：损坏的字体文件不会报错，但渲染时字形异常、缺字、字重错乱。校验失败会中止并列出损坏文件，确认无碍可加 `--skip-verify`。

**打包必须带 licenses/**：字体包在主机间流转属于再分发，OFL 要求保留版权声明和许可文本。这是合规义务，不是可选项。

## 核查风险：跑脚本

`scripts/check_font.py` 读字体文件 name 表，判定 PASS / FAIL / UNKNOWN。

```bash
# 核查单个文件
python3 scripts/check_font.py /path/to/font.ttf

# 核查目录
python3 scripts/check_font.py ~/Library/Fonts/

# 扫描 macOS 系统字体，只看中文
python3 scripts/check_font.py --system --cjk-only

# 只看有问题的
python3 scripts/check_font.py --system --fail-only

# 输出 JSON（供 CI 或程序消费）
python3 scripts/check_font.py ~/Library/Fonts/ --json
```

判定逻辑：
- **FAIL** — 命中高风险厂商标识（方正/汉仪/华康/造字工房/文鼎/华文/蒙纳/雅黑/苹方）
- **PASS** — 许可字段声明为 OFL/Apache/MIT/BSD/GPL，或白名单命中
- **UNKNOWN** — 无许可字段或非已知协议，需人工核实

`UNKNOWN` 不是"安全"，是"不知道"。必须人工确认或直接替换。

## 代码里的字体：跑 lint_font.py

`scripts/check_font.py` 查的是**字体文件**，`scripts/lint_font.py` 查的是**代码里写了什么字体**。改别人项目、写完网页、交付前扫一遍，比事后收到律师函便宜。

```bash
# 扫当前项目
python3 scripts/lint_font.py

# 指定路径 + 按场景判定（视频/印刷里 system-ui 也算问题）
python3 scripts/lint_font.py src/ index.html --scene video

# 打印建议替换（不改文件）
python3 scripts/lint_font.py . --fix

# 直接改写高风险字体（默认留 .bak 备份）
python3 scripts/lint_font.py . --fix --write

# CI / 程序消费
python3 scripts/lint_font.py . --json --strict
```

覆盖的写法：`font-family`、`font` 简写、`--*font*` CSS 变量、HTML `style` 属性、JSX `fontFamily:`、Tailwind 配置 `fontFamily`、Tailwind 任意值 `font-[...]`、`@font-face`（含 `src` 文件是否存在、是否第三方 CDN）、Google Fonts 链接与 `@import`。

判定级别：

| 级别 | 含义 | 例子 |
|---|---|---|
| **ERROR** | 命中禁用清单，必须换 | 微软雅黑、苹方、方正/汉仪/华康/造字工房/文鼎/华文、Arial、Helvetica、Times New Roman、站酷高端黑 |
| **WARN** | 授权未知或厂商免费字体，需人工确认 | 不在白名单的字体、阿里巴巴普惠体 / MiSans / HarmonyOS Sans、`@font-face` 指向缺失文件 |
| **INFO** | 已知开源但未纳入白名单 | Roboto、Open Sans、Noto Serif SC |

退出码：0 无 ERROR；1 有 ERROR（`--strict` 下有 WARN 也算）；2 用法错误。纯标准库，无需安装依赖。

**改写是安全的**：`--write` 只动 CSS / HTML `style` / JSX `fontFamily` 声明，按声明整体重写并去重，保留原引号风格，注释不动；Tailwind 配置、任意值、Google Fonts 链接、`@font-face` 只报告不改写。

**自定义 `@font-face` 家族名报 WARN 是正常的**：子集化后改名本身就是 OFL 的合规做法，只需用 `check_font.py` 确认源字体文件授权。

## 网页场景：写 CSS 先抄 references/css-snippets.md

**写 `font-family` 时不要凭记忆写字体名。** `references/css-snippets.md` 有 10 段可直接复制的片段（正文/标题/代码/混排/@font-face/子集化），全部用白名单字体。

**特别注意可变字体家族名**：Montserrat / Noto Sans SC / Nunito / Space Grotesk 的默认实例是最细字重，CSS 里必须写 `'Montserrat Thin'`、`'Noto Sans SC Thin'` 这样的完整名，写 `'Montserrat'` 匹配不到。字重用 `font-weight` 调，不要靠家族名选。

## 网页原理：读 references/web-fonts.md

要点：
- 不配 `@font-face`，用户看到的是系统默认字体（雅黑/苹方）——设计白做
- 必须加 `font-display: swap`，否则字体加载期间文字不可见
- 转 WOFF2 压缩**不算**修改，可保留原名（前提：原始数据不变、元数据完整）
- 拆子集**一定算**修改 → 有 RFN 必须改名（文件名 + 内部名称表 + CSS font-family 三处一致）+ 保留 OFL.txt
- 网站条款不能收紧 OFL（可以防盗链，但不能宣称别人不能按 OFL 使用）

## 存量排查流程

拿到一堆旧视频/设计稿要查风险时：

1. **盘点**：逐条记录所用字体名（剪映里点文字素材可看字体名）
2. **脚本扫**：把字体文件丢给 `check_font.py`，或对系统字体全量扫
3. **分级**：FAIL 立即替换；UNKNOWN 去官网查条款；PASS 保留
4. **替换**：查 `references/danger-list.md` 的「危险字体 → 白名单替代对照表」直接换，不用推理该换什么。苹方/雅黑/Arial/华康金刚黑都有明确对应
5. **留证**：记录每款字体的授权来源，建立台账

优先级：绑定企业账号的、带链接引流的、涉及电商转化的视频优先排查。

## 回答用户问题时的做法

**用户问"用什么字体"** → 先问场景（视频/网页/印刷/Logo）和调性，再从白名单推荐 2-3 款，说明各自许可和限制。

**用户问"这个字体能商用吗"** → 用脚本扫字体文件，或查 fonts.json / danger-list。答不出就明说"需要去官网确认"，不要猜。

**用户问"网站字体怎么加载"** → 读 web-fonts.md，给 `@font-face` 示例，提醒子集化改名义务。

**用户要做视频/网页任务** → 主动提示所用字体必须在白名单内，不要静默使用系统字体。

## 边界

- 本 skill 基于字体文件声明字段和公开信息，**不构成法律意见**
- 涉及大额商业项目、商标注册、公开发行时，建议咨询执业律师
- 白名单只收 OFL（条款不可撤销、可脚本核查）。厂商免费字体不纳入，风险见 danger-list.md
- 白名单只覆盖已知字体。团队成员从别处装了新字体会被扫成 `UNKNOWN`，这是要关注的信号
- 新增字体走 `references/onboarding.md` 的核验流程，不要凭印象添加

## 文件

- `references/fonts.json` — 白名单数据（唯一事实来源）
- `references/web-fonts.md` — 网页字体加载与子集化规范
- `references/danger-list.md` — 禁用清单、剪映陷阱、律师函应对、存量排查
- `references/css-snippets.md` — 可直接复制的 CSS 片段库（写 font-family 先抄这里）
- `references/onboarding.md` — 新增字体的核验流程
- `scripts/check_font.py` — 字体授权核查工具（依赖 fonttools）
- `scripts/lint_font.py` — 扫描项目代码里的字体声明（纯标准库）
- `scripts/install_fonts.sh` — 一键下载安装白名单字体
