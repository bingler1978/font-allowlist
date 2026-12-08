#!/usr/bin/env python3
"""字体授权核查工具

读取本地字体文件的 name 表，输出家族名、版权、许可字段、是否含 Reserved Font Name，
并与白名单比对，给出 PASS / FAIL / UNKNOWN 判定。

用法:
  # 核查单个字体文件
  python3 check_font.py /path/to/font.ttf

  # 核查整个目录
  python3 check_font.py ~/Library/Fonts/

  # 核查系统已装字体（macOS），只看中文字体
  python3 check_font.py --system --cjk-only

  # 输出 JSON，便于 CI 或 Agent 消费
  python3 check_font.py ~/Library/Fonts/ --json

依赖: fontTools (pip install fonttools)
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

try:
    from fontTools.ttLib import TTFont, TTCollection
except ImportError:
    sys.stderr.write("缺少依赖: pip install fonttools\n")
    sys.exit(2)

FONT_EXT = {".ttf", ".otf", ".ttc", ".otc"}

# name 表关键 ID
NAME_FAMILY = 1
NAME_SUBFAMILY = 2
NAME_FULL = 4
NAME_POSTSCRIPT = 6
NAME_COPYRIGHT = 0
NAME_MANUFACTURER = 8
NAME_DESIGNER = 9
NAME_LICENSE_DESC = 13
NAME_LICENSE_URL = 14

# 高风险厂商关键词——命中即 FAIL
HIGH_RISK_VENDORS = [
    ("方正", "FangZheng"),
    ("汉仪", "HanYi"),
    ("华康", "DynaComware"),
    ("造字工房", "MakeFont"),
    ("文鼎", "Arphic"),
    ("华文", "SinoType"),
    ("蒙纳", "Monotype"),
    ("微软雅黑", "Microsoft YaHei"),
    ("苹方", "PingFang"),
]

# 明确可商用的许可标识
SAFE_LICENSE_PATTERNS = [
    (r"SIL Open Font License", "OFL"),
    (r"Open Font License", "OFL"),
    (r"OFL[- ]?1\.1", "OFL"),
    (r"Apache License", "Apache-2.0"),
    (r"Apache[- ]2\.0", "Apache-2.0"),
    (r"MIT License", "MIT"),
    (r"BSD", "BSD"),
    (r"GNU General Public License", "GPL"),
]

CJK_RE = re.compile(r"[\u4e00-\u9fff]")

# 用于判断字体是否实际包含中文字形（而非只看 name 表）
CJK_CODEPOINTS = (0x4E00, 0x9FFF)


def has_cjk_glyphs(font):
    """检查 cmap 是否包含 CJK 统一表意文字，判断字体是否真的能排中文。"""
    try:
        cmap = font.getBestCmap()
    except Exception:
        return False
    if not cmap:
        return False
    start, end = CJK_CODEPOINTS
    # 抽样检查，避免遍历整个 cmap
    for cp in (0x4E00, 0x4E2D, 0x6587, 0x5B57, 0x9FA5):
        if cp in cmap:
            return True
    return False


def is_cjk(names, font=None):
    """name 表含中文，或字体实际含中文字形。"""
    blob = " ".join(str(v) for v in names.values())
    if CJK_RE.search(blob):
        return True
    if font is not None:
        return has_cjk_glyphs(font)
    return False


def decode_name(record):
    """name 记录可能是 bytes 或 str，统一成 str。"""
    try:
        value = record.toUnicode()
    except Exception:
        value = str(record)
    return (value or "").strip()


def extract_names(font):
    """从字体 name 表提取关键字段，英文优先，中文兜底。"""
    out = {}
    name_table = font.get("name")
    if name_table is None:
        return out

    wanted = {
        NAME_COPYRIGHT: "copyright",
        NAME_FAMILY: "family",
        NAME_SUBFAMILY: "subfamily",
        NAME_FULL: "full_name",
        NAME_POSTSCRIPT: "postscript_name",
        NAME_MANUFACTURER: "manufacturer",
        NAME_DESIGNER: "designer",
        NAME_LICENSE_DESC: "license_desc",
        NAME_LICENSE_URL: "license_url",
    }

    # 先收集所有语言版本，再按英文优先挑选
    collected = {}
    for record in name_table.names:
        key = wanted.get(record.nameID)
        if key is None:
            continue
        value = decode_name(record)
        if not value:
            continue
        lang = (record.langID, record.platformID)
        collected.setdefault(key, []).append((lang, value))

    for key, items in collected.items():
        # 英文记录 (langID 0x409) 优先，其次任意非空
        items.sort(key=lambda x: (0 if x[0][0] == 0x409 else 1, x[0][1]))
        out[key] = items[0][1]
    return out


def detect_license(names):
    """从许可字段推断许可类型。"""
    blob = " ".join([
        names.get("license_desc", ""),
        names.get("license_url", ""),
        names.get("copyright", ""),
    ])
    for pattern, label in SAFE_LICENSE_PATTERNS:
        if re.search(pattern, blob, re.IGNORECASE):
            return label, blob
    return None, blob


def detect_rfn(names):
    """检测是否声明 Reserved Font Name。"""
    blob = " ".join([names.get("copyright", ""), names.get("license_desc", "")])
    match = re.search(r"Reserved Font Name[s]?\s*[:\s]\s*['\"]?([^'\"\n.;]+)", blob, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def judge(names):
    """给出判定结果与理由。"""
    reasons = []
    blob = " ".join(str(v) for v in names.values())

    for cn, en in HIGH_RISK_VENDORS:
        if cn in blob or en.lower() in blob.lower():
            reasons.append(f"命中高风险厂商标识: {cn}/{en}")

    if reasons:
        return "FAIL", reasons

    license_type, _ = detect_license(names)
    if license_type:
        reasons.append(f"许可字段声明为 {license_type}，可商用")
        return "PASS", reasons

    if names.get("license_desc") or names.get("license_url"):
        reasons.append("有许可字段但非已知开源协议，需人工阅读原文确认")
        return "UNKNOWN", reasons

    reasons.append("无许可字段，无法判断授权，建议替换或人工核实")
    return "UNKNOWN", reasons


def load_allowlist(skill_dir):
    path = skill_dir / "references" / "fonts.json"
    if not path.exists():
        return [], []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        sys.stderr.write(f"白名单读取失败: {exc}\n")
        return [], []
    allowed, denied = [], []
    for group in ("latin", "cjk"):
        for item in data.get(group, []):
            allowed.append(item)
    for item in data.get("denied", []):
        denied.append(item)
    return allowed, denied


def match_allowlist(names, allowed):
    """在白名单里找匹配项。"""
    candidates = " ".join([
        names.get("family", ""),
        names.get("full_name", ""),
        names.get("postscript_name", ""),
    ]).lower()
    for item in allowed:
        key = item["name"].split("/")[0].strip().lower()
        if key and key in candidates:
            return item
        # 英文别名匹配
        for part in item["name"].split("/"):
            part = part.strip().lower()
            if len(part) > 3 and part in candidates:
                return item
    return None


def inspect_file(path):
    """检查单个字体文件，返回结果字典。"""
    result = {"path": str(path), "status": "ERROR", "reasons": []}
    try:
        if path.suffix.lower() in {".ttc", ".otc"}:
            collection = TTCollection(str(path), lazy=True)
            fonts = list(collection.fonts)
        else:
            fonts = [TTFont(str(path), lazy=True, fontNumber=0)]
    except Exception as exc:
        result["reasons"].append(f"无法解析: {exc}")
        return result

    names = extract_names(fonts[0])
    result.update({
        "family": names.get("family", ""),
        "full_name": names.get("full_name", ""),
        "postscript_name": names.get("postscript_name", ""),
        "copyright": names.get("copyright", ""),
        "manufacturer": names.get("manufacturer", ""),
        "designer": names.get("designer", ""),
        "license_desc": names.get("license_desc", ""),
        "license_url": names.get("license_url", ""),
        "is_cjk": is_cjk(names, fonts[0]),
    })

    license_type, _ = detect_license(names)
    result["license_detected"] = license_type
    result["reserved_font_name"] = detect_rfn(names)

    status, reasons = judge(names)
    result["status"] = status
    result["reasons"] = reasons
    return result


def collect_system_fonts(cjk_only=False):
    """收集 macOS 系统字体路径。"""
    dirs = [
        Path.home() / "Library" / "Fonts",
        Path("/Library/Fonts"),
        Path("/System/Library/Fonts"),
        Path("/System/Library/Fonts/Supplemental"),
    ]
    files = []
    for d in dirs:
        if not d.exists():
            continue
        for p in d.rglob("*"):
            if p.suffix.lower() in FONT_EXT:
                files.append(p)
    return files


def main():
    parser = argparse.ArgumentParser(description="字体授权核查工具")
    parser.add_argument("paths", nargs="*", help="字体文件或目录")
    parser.add_argument("--system", action="store_true", help="扫描 macOS 系统字体目录")
    parser.add_argument("--cjk-only", action="store_true", help="只看含中文的字体")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--fail-only", action="store_true", help="只输出 FAIL/UNKNOWN")
    args = parser.parse_args()

    if not args.paths and not args.system:
        parser.print_help()
        sys.exit(1)

    skill_dir = Path(__file__).resolve().parent.parent
    allowed, _ = load_allowlist(skill_dir)

    targets = []
    if args.system:
        targets.extend(collect_system_fonts())
    for raw in args.paths:
        p = Path(raw).expanduser()
        if p.is_dir():
            targets.extend(f for f in p.rglob("*") if f.suffix.lower() in FONT_EXT)
        elif p.is_file():
            targets.append(p)
        else:
            sys.stderr.write(f"路径不存在: {raw}\n")

    results = []
    for path in targets:
        r = inspect_file(path)
        if args.cjk_only and not r.get("is_cjk"):
            continue
        matched = match_allowlist(r, allowed) if r["status"] != "ERROR" else None
        if matched:
            r["allowlist_match"] = matched["name"]
            r["allowlist_license"] = matched["license"]
            r["web_subset_ok"] = matched.get("web_subset_ok")
            if r["status"] != "FAIL":
                r["status"] = "PASS"
                r["reasons"].append(f"白名单命中: {matched['name']} ({matched['license']})")
        results.append(r)

    if args.fail_only:
        results = [r for r in results if r["status"] in {"FAIL", "UNKNOWN", "ERROR"}]

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return

    if not results:
        print("未找到符合条件的字体文件。")
        return

    buckets = {"FAIL": [], "UNKNOWN": [], "PASS": [], "ERROR": []}
    for r in results:
        buckets[r["status"]].append(r)

    for status in ("FAIL", "UNKNOWN", "ERROR", "PASS"):
        items = buckets[status]
        if not items:
            continue
        print(f"\n{'=' * 60}")
        print(f"{status}  ({len(items)})")
        print("=" * 60)
        for r in items:
            label = r.get("full_name") or r.get("family") or Path(r["path"]).name
            print(f"\n[{label}]")
            print(f"  文件: {r['path']}")
            if r.get("license_detected"):
                print(f"  许可: {r['license_detected']}")
            if r.get("reserved_font_name"):
                print(f"  保留字体名: {r['reserved_font_name']}")
            if r.get("allowlist_match"):
                print(f"  白名单: {r['allowlist_match']}")
            for reason in r["reasons"]:
                print(f"  - {reason}")

    print(f"\n{'=' * 60}")
    print("汇总: " + "  ".join(f"{k}={len(v)}" for k, v in buckets.items() if v))
    print("=" * 60)


if __name__ == "__main__":
    main()
