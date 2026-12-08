# 新增字体到白名单

白名单不是一次性清单，是需要维护的活文档。新增字体必须走完下面的核验流程，不能凭印象添加。

## 核验流程

### 第 1 步：确认许可类型

去**官方渠道**（厂商官网或 GitHub 仓库）找许可文件，按这个优先级：

1. 仓库根目录的 `LICENSE` / `OFL.txt` / `LICENSE.txt`
2. 字体文件内部的 name 表（用脚本读）
3. 官方下载页的授权说明

**注意**：
- 不要看 README 的宣传语，要看 LICENSE 原文
- GitHub 右侧显示 `NOASSERTION` 不代表授权有问题，只是自动识别失败（思源黑体就是这样，实际是明确的 OFL）
- 「免费下载」和「免费商用」是两件事，页面上通常分开标注

### 第 2 步：区分三种许可类型

| 类型 | 判断 | 关键限制 |
|---|---|---|
| **OFL** | 许可文件是 SIL Open Font License 1.1 | 可商用/修改/再分发；不能单独卖字体文件；修改版若原字体有 RFN 必须改名 |
| **Apache/MIT/BSD** | 通用开源协议 | 可商用/修改/再分发；需保留版权声明与 NOTICE |
| **vendor-free** | 厂商自定义「免费商用声明」 | **条款各异**，常见禁止修改、禁止单独再分发。必须逐条读 |

### 第 3 步：检查关键字段

- [ ] 有没有声明 **Reserved Font Name**？声明了什么名字？
- [ ] 允许的用途是否覆盖你的场景：印刷 / 网页嵌入 / App 内嵌 / 视频 / 商标注册 / 修改字形
- [ ] 有没有额外限制？常见的有：禁止用于加密货币、禁止用于特定行业、LOGO 注册需另行确认
- [ ] 需不需要署名？在哪署名？（软件内 / 文件内 / 页面）

### 第 4 步：用脚本验证

```bash
python3 scripts/check_font.py /path/to/font.ttf
```

看输出里的 `license_detected`、`reserved_font_name`、`copyright` 字段，和官方声明交叉验证。

### 第 5 步：写入 fonts.json

在 `references/fonts.json` 的 `latin` 或 `cjk` 数组里追加条目，必填字段：

```json
{
  "name": "字体名（中文名 / 英文名）",
  "license": "OFL | Apache-2.0 | vendor-free | custom",
  "source": "官方下载页 URL",
  "repo": "GitHub 仓库 URL（可选）",
  "style": "一句话风格描述",
  "use_for": ["video-title", "video-subtitle", "web-body", "web-heading", "poster", "print", "logo", "app-ui", "ecommerce", "web-code", "web-ui"],
  "web_subset_ok": true,
  "rfn": "保留字体名，没有则填 null",
  "note": "关键限制和注意事项"
}
```

`web_subset_ok` 判断标准：
- OFL / Apache / MIT → `true`
- vendor-free 且条款写了「禁止修改」→ `false`
- 拿不准 → `false`，并在 note 里写明原因

### 第 6 步：记录核验日期

许可条款会改版。在 note 里写上核验日期，例：

```json
"note": "许可条款核验于 2026-12-08。官方声明永久免费商用，但非 OFL，网页子集化前须确认。"
```

## 什么字体不该进白名单

- 只有第三方"字体打包站"来源、找不到官方出处的
- 个人免费、商用收费的（除非明确只用于非商用场景）
- 授权条款含糊、官网说不清的
- 已停止维护且授权状态不明的

## 定期复审

建议每半年复审一次：
1. 抽查白名单里 vendor-free 字体的官方条款有没有变化
2. 检查有没有字体停止维护或改了许可
3. 补充新出现的好字体

## 重要提醒

- 白名单只覆盖**已知字体**。团队成员从别处装了新字体不在白名单里，脚本扫出来会是 `UNKNOWN`——这正是要关注的信号
- 本 skill 的判断基于字体文件内的声明字段，**不能替代法律意见**
- 涉及大额商业项目、商标注册、公开发行时，建议咨询执业律师
