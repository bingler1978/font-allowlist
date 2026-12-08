#!/usr/bin/env bash
# 字体白名单一键下载与安装
#
# 用法:
#   ./install_fonts.sh                    # Tier 1 核心（拉丁 2 款 + 中文 1 款）
#   ./install_fonts.sh --scene video      # 按场景装：视频
#   ./install_fonts.sh --scene web        # 按场景装：网页
#   ./install_fonts.sh --scene app        # 按场景装：小程序/App
#   ./install_fonts.sh --scene print      # 按场景装：印刷/海报
#   ./install_fonts.sh --tier all         # 全部可自动下载的字体
#   ./install_fonts.sh --list             # 只列出，不下载
#   ./install_fonts.sh --dir ~/Fonts      # 只下载不安装
#   ./install_fonts.sh --force            # 已存在也重下
#
# 全部字体均为 SIL OFL 1.1 授权，可商用、可修改、可再分发。
# vendor-free 字体（阿里普惠体/HarmonyOS Sans/MiSans 等）无法自动下载，
# 见 --list 输出的官网指引。

set -uo pipefail

TIER=""
SCENE=""
DRY_RUN=0
FORCE=0
INSTALL=1
DEST=""

# ── 字体清单 ──────────────────────────────────────────────
# 格式: 层级|场景标签|文件名|URL|说明
# 场景标签: core video web app print
FONTS=(
  # ── 核心：覆盖 80% 场景 ──
  "1|core|Inter.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf|Inter 可变字体，网页正文/UI 首选"
  "1|core|Montserrat.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf|Montserrat 可变字体，视频标题/封面首选"
  "1|core|NotoSansSC.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf|Noto Sans SC 可变字体（=思源黑体），中文兜底，唯一可安全做小程序子集化的中文黑体"

  # ── 视频标题与封面 ──
  "2|video|BebasNeue-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/bebasneue/BebasNeue-Regular.ttf|Bebas Neue，全大写窄体，冲击感封面"
  "2|video|Anton-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf|Anton，超粗窄体，封面压字"
  "2|video|Oswald.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/oswald/Oswald%5Bwght%5D.ttf|Oswald 可变字体，窄体新闻标题"
  "2|video|SmileySans.zip|https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.1/smiley-sans-v2.0.1.zip|得意黑，窄斜体标题，视频封面海报感"

  # ── 网页 ──
  "2|web|Geist.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/geist/Geist%5Bwght%5D.ttf|Geist 可变字体，SaaS/开发者产品"
  "2|web|IBMPlexSans.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/ibmplexsans/IBMPlexSans%5Bwdth%2Cwght%5D.ttf|IBM Plex Sans 可变字体，企业感"
  "2|web|Lato-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/lato/Lato-Regular.ttf|Lato Regular，温暖无衬线正文"
  "2|web|PlayfairDisplay.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/playfairdisplay/PlayfairDisplay%5Bwght%5D.ttf|Playfair Display 可变字体，优雅衬线标题"
  "2|web|Nunito.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/nunito/Nunito%5Bwght%5D.ttf|Nunito 可变字体，圆润亲和"
  "2|web|Poppins-Bold.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Bold.ttf|Poppins Bold，现代品牌感标题"
  "2|web|Poppins-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/poppins/Poppins-Regular.ttf|Poppins Regular，品牌正文"
  "2|web|JetBrainsMono.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf|JetBrains Mono 可变字体，代码/等宽数字"

  # ── 小程序 / App UI ──
  "3|app|SpaceGrotesk.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf|Space Grotesk 可变字体，小程序/App UI 拉丁"

  # ── 印刷 / 海报 ──
  "3|print|LXGWWenKai-Regular.ttf|https://github.com/lxgw/LxgwWenKai/releases/download/v1.530/LXGWWenKai-Regular.ttf|霞鹜文楷 Regular，文艺调性"
  "3|print|ZCOOLQingKeHuangYou-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/zcoolqingkehuangyou/ZCOOLQingKeHuangYou-Regular.ttf|站酷高端黑，标题力量感"
  "3|print|ZCOOLKuaiLe-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/zcoolkuaile/ZCOOLKuaiLe-Regular.ttf|站酷酷黑，卡通圆润"
)

# ── 无法自动下载的 vendor-free 字体（仅提示）──
VENDOR_HINTS=(
  "阿里巴巴普惠体|https://www.alibabafonts.com/|电商/印刷，官方声明永久免费商用，非 OFL"
  "HarmonyOS Sans|https://developer.huawei.com/consumer/cn/design/resource/|App UI，禁止修改→不可子集化"
  "MiSans|https://hyperos.mi.com/font/zh/|App UI，禁止改编→不可子集化"
  "OPPO Sans|https://open.oppomobile.com/|标题/海报，禁止修改"
  "优设标题黑|https://www.ziti163.com/|视频标题，条款未完全公开"
  "阿里妈妈数黑体|https://www.alibabafonts.com/|电商价格数字"
)

# ── 参数解析 ──────────────────────────────────────────────
while [ $# -gt 0 ]; do
  case "$1" in
    --tier)  TIER="${2:?需要层级参数}"; shift 2 ;;
    --scene) SCENE="${2:?需要场景参数}"; shift 2 ;;
    --dir)   DEST="${2:?需要目录参数}"; INSTALL=0; shift 2 ;;
    --list)  DRY_RUN=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) sed -n '2,19p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "未知参数: $1" >&2; exit 1 ;;
  esac
done

if [ -z "$TIER" ] && [ -z "$SCENE" ]; then
  TIER=1
fi

case "$(uname -s)" in
  Darwin) DEFAULT_DEST="${HOME}/Library/Fonts" ;;
  Linux)  DEFAULT_DEST="${HOME}/.local/share/fonts" ;;
  *)      echo "不支持的平台: $(uname -s)" >&2; exit 1 ;;
esac
[ "$INSTALL" -eq 1 ] && DEST="$DEFAULT_DEST"

# 场景模式始终包含 core
match() {
  local t="$1" tag="$2"
  if [ -n "$SCENE" ]; then
    [ "$tag" = "core" ] && return 0
    [ "$tag" = "$SCENE" ] && return 0
    return 1
  fi
  case "$TIER" in
    all) return 0 ;;
    1) [ "$t" = "1" ] ;;
    2) [ "$t" -le 2 ] ;;
    3) [ "$t" -le 3 ] ;;
    *) return 1 ;;
  esac
}

# ── 列出清单 ──────────────────────────────────────────────
if [ "$DRY_RUN" -eq 1 ]; then
  mode=$([ -n "$SCENE" ] && echo "场景=$SCENE" || echo "层级=$TIER")
  echo "模式: $mode"
  echo "目标目录: $DEST"
  echo
  printf "%-5s %-7s %-30s %s\n" "层级" "场景" "文件" "说明"
  printf "%s\n" "──────────────────────────────────────────────────────────────"
  total=0
  for entry in "${FONTS[@]}"; do
    IFS='|' read -r t tag file url desc <<< "$entry"
    match "$t" "$tag" || continue
    printf "%-6s %-8s %-30s %s\n" "T$t" "$tag" "$file" "$desc"
    total=$((total+1))
  done
  echo
  echo "共 $total 个文件"
  echo
  echo "── 需手动从官网下载的 vendor-free 字体 ──"
  for h in "${VENDOR_HINTS[@]}"; do
    IFS='|' read -r name url note <<< "$h"
    printf "  %-18s %s\n" "$name" "$url"
    printf "  %-18s   %s\n" "" "$note"
  done
  exit 0
fi

mkdir -p "$DEST"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

ok=0; fail=0; skip=0
FAILED_LIST=()

mode=$([ -n "$SCENE" ] && echo "场景=$SCENE" || echo "层级=$TIER")
echo "模式: $mode"
echo "目标目录: $DEST"
echo

for entry in "${FONTS[@]}"; do
  IFS='|' read -r t tag file url desc <<< "$entry"
  match "$t" "$tag" || continue

  target="$DEST/$file"
  if [ -f "$target" ] && [ "$FORCE" -eq 0 ]; then
    printf "  跳过  %-30s (已存在)\n" "$file"
    skip=$((skip+1)); continue
  fi

  printf "  下载  %-30s " "$file"
  # 中文字体可达 17-25MB，慢网络需要更长超时
  case "$file" in
    *Noto*|*WenKai*|*Smiley*|*ZCOOL*) max_time=900 ;;
    *) max_time=180 ;;
  esac

  if ! curl -sL --fail --max-time "$max_time" --retry 2 -o "$TMP/$file" "$url"; then
    printf "失败\n"
    fail=$((fail+1)); FAILED_LIST+=("$file"); continue
  fi

  if [ "${file##*.}" = "zip" ]; then
    if ! unzip -qo "$TMP/$file" -d "$TMP/ex_$$" 2>/dev/null; then
      printf "解压失败\n"
      fail=$((fail+1)); FAILED_LIST+=("$file"); continue
    fi
    n=0
    while IFS= read -r f; do
      cp "$f" "$DEST/" 2>/dev/null && n=$((n+1))
    done < <(find "$TMP/ex_$$" -type f \( -iname '*.ttf' -o -iname '*.otf' \))
    rm -rf "$TMP/ex_$$"
    printf "成功 (%d 个字重)\n" "$n"
    ok=$((ok+1))
  else
    cp "$TMP/$file" "$target"
    printf "成功 (%s)\n" "$(du -h "$target" 2>/dev/null | cut -f1)"
    ok=$((ok+1))
  fi
done

echo
echo "──────────────────────────────────────────"
echo "成功 $ok  跳过 $skip  失败 $fail"

if [ "$fail" -gt 0 ]; then
  echo
  echo "失败项: ${FAILED_LIST[*]}"
  echo "中文字体体积大（17-25MB），慢网络下可能超时。"
  echo "建议用浏览器直接从 Google Fonts 下载后双击安装："
  echo "  https://fonts.google.com/noto/specimen/Noto+Sans+SC"
fi

if [ "$INSTALL" -eq 1 ] && [ "$ok" -gt 0 ]; then
  echo
  if [ "$(uname -s)" = "Darwin" ]; then
    echo "已安装到 $DEST。若应用未识别新字体，重启该应用即可。"
  else
    command -v fc-cache >/dev/null 2>&1 && fc-cache -f >/dev/null 2>&1 && echo "已刷新 fontconfig 缓存。"
  fi
fi

exit 0
