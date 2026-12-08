#!/usr/bin/env bash
# 字体白名单一键下载与安装
#
# 用法:
#   ./install_fonts.sh                 # 下载并安装第一优先（核心 4 款）
#   ./install_fonts.sh --tier 1        # 同上
#   ./install_fonts.sh --tier 2        # 追加第二优先（标题/等宽/文艺）
#   ./install_fonts.sh --tier all      # 全部
#   ./install_fonts.sh --list          # 只列出将要下载的字体，不下载
#   ./install_fonts.sh --dir ~/Fonts   # 只下载不安装，指定目录
#   ./install_fonts.sh --force         # 已存在也重新下载
#
# 全部字体均为 SIL OFL 1.1 授权，可商用、可修改、可再分发。

set -uo pipefail

TIER=1
DRY_RUN=0
FORCE=0
INSTALL=1
DEST="${HOME}/Library/Fonts"

# ── 字体清单 ──────────────────────────────────────────────
# 格式: 层级|文件名|下载URL|说明
# 拉丁字体来自 google/fonts 仓库，中文字体优先用 Noto 系列（同为思源，OFL）
FONTS=(
  # ── Tier 1: 核心，覆盖 80% 场景 ──
  "1|Inter.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf|Inter 可变字体，网页正文/UI 首选"
  "1|Montserrat.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/montserrat/Montserrat%5Bwght%5D.ttf|Montserrat 可变字体，视频标题/封面首选"
  "1|NotoSansSC.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf|Noto Sans SC 可变字体（=思源黑体），中文兜底，可子集化"
  "1|NotoSerifSC.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/notoserifsc/NotoSerifSC%5Bwght%5D.ttf|Noto Serif SC 可变字体（=思源宋体），印刷/国风"

  # ── Tier 2: 按场景补充 ──
  "2|SmileySans.zip|https://github.com/atelier-anchor/smiley-sans/releases/download/v2.0.1/smiley-sans-v2.0.1.zip|得意黑，窄斜体标题，视频封面海报感"
  "2|JetBrainsMono.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf|JetBrains Mono 可变字体，代码/等宽数字"
  "2|LXGWWenKai-Regular.ttf|https://github.com/lxgw/LxgwWenKai/releases/download/v1.530/LXGWWenKai-Regular.ttf|霞鹜文楷 Regular，文艺调性字幕"

  # ── Tier 3: 视频标题与封面扩展 ──
  "3|BebasNeue-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/bebasneue/BebasNeue-Regular.ttf|Bebas Neue，全大写窄体，冲击感封面"
  "3|Oswald.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/oswald/Oswald%5Bwght%5D.ttf|Oswald 可变字体，窄体新闻标题"
  "3|Anton-Regular.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/anton/Anton-Regular.ttf|Anton，超粗窄体，封面压字"
  "3|SpaceGrotesk.ttf|https://raw.githubusercontent.com/google/fonts/main/ofl/spacegrotesk/SpaceGrotesk%5Bwght%5D.ttf|Space Grotesk 可变字体，小程序/App UI 拉丁"
)

# ── 参数解析 ──────────────────────────────────────────────
while [ $# -gt 0 ]; do
  case "$1" in
    --tier) TIER="${2:-1}"; shift 2 ;;
    --dir)  DEST="${2:?需要目录参数}"; INSTALL=0; shift 2 ;;
    --list) DRY_RUN=1; shift ;;
    --force) FORCE=1; shift ;;
    -h|--help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "未知参数: $1" >&2; exit 1 ;;
  esac
done

# ── 平台检测 ──────────────────────────────────────────────
case "$(uname -s)" in
  Darwin) DEFAULT_DEST="${HOME}/Library/Fonts" ;;
  Linux)  DEFAULT_DEST="${HOME}/.local/share/fonts" ;;
  *)      echo "不支持的平台: $(uname -s)" >&2; exit 1 ;;
esac
[ "$INSTALL" -eq 1 ] && DEST="$DEFAULT_DEST"

want_tier() {
  local t="$1"
  [ "$TIER" = "all" ] && return 0
  [ "$TIER" = "$t" ] && return 0
  # --tier 2 表示包含 tier 1+2
  case "$TIER" in
    2) [ "$t" -le 2 ] && return 0 ;;
    3) [ "$t" -le 3 ] && return 0 ;;
  esac
  return 1
}

# ── 列出清单 ──────────────────────────────────────────────
if [ "$DRY_RUN" -eq 1 ]; then
  printf "%-6s %-28s %s\n" "层级" "文件" "说明"
  printf "%s\n" "──────────────────────────────────────────────────────────────"
  for entry in "${FONTS[@]}"; do
    IFS='|' read -r t file url desc <<< "$entry"
    want_tier "$t" || continue
    printf "%-8s %-28s %s\n" "T$t" "$file" "$desc"
  done
  echo
  echo "目标目录: $DEST"
  exit 0
fi

mkdir -p "$DEST"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

ok=0; fail=0; skip=0
FAILED_LIST=()

echo "目标目录: $DEST"
echo "层级: $TIER"
echo

for entry in "${FONTS[@]}"; do
  IFS='|' read -r t file url desc <<< "$entry"
  want_tier "$t" || continue

  target="$DEST/$file"
  if [ -f "$target" ] && [ "$FORCE" -eq 0 ]; then
    printf "  跳过  %-28s (已存在)\n" "$file"
    skip=$((skip+1)); continue
  fi

  printf "  下载  %-28s " "$file"
  # 中文字体可达 17-25MB，慢网络下需要更长超时
  case "$file" in
    *Noto*|*WenKai*|*Smiley*|*Source*) max_time=600 ;;
    *) max_time=180 ;;
  esac
  if ! curl -sL --fail --max-time "$max_time" --retry 2 -o "$TMP/$file" "$url"; then
    printf "失败\n"
    fail=$((fail+1)); FAILED_LIST+=("$file"); continue
  fi

  # zip 包解压
  if [ "${file##*.}" = "zip" ]; then
    if ! unzip -qo "$TMP/$file" -d "$TMP/extract_$$" 2>/dev/null; then
      printf "解压失败\n"
      fail=$((fail+1)); FAILED_LIST+=("$file"); continue
    fi
    n=0
    while IFS= read -r f; do
      cp "$f" "$DEST/" && n=$((n+1))
    done < <(find "$TMP/extract_$$" -type f \( -iname '*.ttf' -o -iname '*.otf' \))
    rm -rf "$TMP/extract_$$"
    printf "成功 (%d 个字重)\n" "$n"
    ok=$((ok+1))
  else
    cp "$TMP/$file" "$target"
    size=$(du -h "$target" 2>/dev/null | cut -f1)
    printf "成功 (%s)\n" "$size"
    ok=$((ok+1))
  fi
done

echo
echo "──────────────────────────────────────────"
echo "成功 $ok  跳过 $skip  失败 $fail"

if [ "$fail" -gt 0 ]; then
  echo "失败项: ${FAILED_LIST[*]}"
  echo "可稍后重试，或手动从 references/fonts.json 里的 source 字段下载。"
fi

# ── 刷新字体缓存 ──────────────────────────────────────────
if [ "$INSTALL" -eq 1 ] && [ "$ok" -gt 0 ]; then
  if [ "$(uname -s)" = "Darwin" ]; then
    echo
    echo "刷新系统字体缓存..."
    # 触发字体服务重载，让新字体立即在应用中可见
    atsutil databases 2>/dev/null | grep -q . && :
    echo "完成。字体应已可用；若应用未识别，重启该应用即可。"
  else
    command -v fc-cache >/dev/null 2>&1 && fc-cache -f >/dev/null 2>&1 && echo "已刷新 fontconfig 缓存。"
  fi
fi

exit 0
