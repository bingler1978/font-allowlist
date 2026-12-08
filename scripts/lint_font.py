#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
lint_font.py — 扫描项目里的字体声明，揪出非白名单与高风险字体。

纯标准库实现，无第三方依赖。白名单来自 references/fonts.json（唯一事实来源），
禁用规则来自 references/danger-list.md 的「危险字体 → 白名单替代对照表」。

用法:
  python3 scripts/lint_font.py                        # 扫当前目录
  python3 scripts/lint_font.py src/ index.html        # 指定路径
  python3 scripts/lint_font.py . --scene video        # 按场景判定（系统字体栈在视频/印刷里算问题）
  python3 scripts/lint_font.py . --fix                # 打印建议替换（不改文件）
  python3 scripts/lint_font.py . --fix --write        # 直接改写高风险字体（默认留 .bak）
  python3 scripts/lint_font.py . --json               # 机器可读输出
  python3 scripts/lint_font.py . --strict             # WARN 也算失败
  python3 scripts/lint_font.py . --allow "Foo,Bar"    # 临时放行项目自有的 OFL 字体

退出码:
  0  无 ERROR（--strict 下也无 WARN）
  1  有 ERROR（--strict 下或有 WARN）
  2  用法或读取错误
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

SCRIPT_DIR = Path(__file__).resolve().parent
FONTS_JSON = SCRIPT_DIR.parent / "references" / "fonts.json"

DEFAULT_EXTS = {
    ".css", ".scss", ".sass", ".less", ".styl",
    ".html", ".htm", ".vue", ".svelte", ".astro", ".ejs", ".hbs",
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".json",
}
DEFAULT_EXCLUDE_DIRS = {
    "node_modules", ".git", "dist", "build", "out", ".next", ".nuxt", ".output",
    "vendor", "coverage", "__pycache__", ".venv", "venv", "target", ".cache",
    ".turbo", ".svelte-kit", ".idea", ".vscode",
}
MAX_FILE_BYTES = 5 * 1024 * 1024

# ---------------------------------------------------------------- 判定数据

GENERIC = {
    "serif", "sans-serif", "monospace", "cursive", "fantasy", "fangsong",
    "inherit", "initial", "unset", "revert", "revert-layer", "none",
}
SYSTEM_STACK = {
    "system-ui", "-apple-system", "blinkmacsystemfont", "ui-serif",
    "ui-sans-serif", "ui-monospace", "ui-rounded", "emoji", "math",
}
WEIGHT_WORDS = {
    "thin", "extralight", "ultralight", "light", "regular", "book", "normal",
    "medium", "semibold", "demibold", "bold", "extrabold", "ultrabold",
    "black", "heavy", "hairline", "italic", "oblique", "condensed", "expanded",
}

# (正则, 显示名, 建议替换, 原因) —— 顺序即优先级，长名在前
DENY_RULES = [
    (r"arial unicode ms", "Arial Unicode MS", "Noto Sans SC", "蒙纳 Monotype 字体，商用需授权"),
    (r"microsoft yahei|微软雅黑|msyh|yahei", "微软雅黑", "Noto Sans SC",
     "方正授权给微软，仅限 Windows 系统内使用；视频/印刷/设计稿均属侵权"),
    (r"pingfang|苹方", "苹方 PingFang SC", "Noto Sans SC", "苹果系统字体，商用需另购授权"),
    (r"helvetica", "Helvetica", "Inter", "商业字体，商用需授权"),
    (r"\barial\b", "Arial", "Inter", "商业字体（Monotype），商用需授权"),
    (r"times new roman|\btimes\b", "Times New Roman", "Playfair Display", "商业字体，商用需授权"),
    (r"segoe ui", "Segoe UI", "Inter", "微软自有字体，商用需授权"),
    (r"georgia|verdana|tahoma|trebuchet ms|impact|comic sans|courier new|consolas|"
     r"candara|corbel|constantia|calibri|cambria",
     "常见商业西文字体", "Inter", "微软 / Monotype 商业字体，商用需授权"),
    (r"palatino|garamond|book antiqua|century gothic|futura|gill sans|optima|"
     r"lucida grande|lucida console",
     "常见商业西文字体", "Inter", "商业字体，商用需授权"),
    (r"songti|simsun|宋体", "宋体 / Songti SC", "Noto Sans SC",
     "系统字体，实测命中华文 SinoType，商用需授权"),
    (r"heiti|simhei|黑体", "黑体 / Heiti SC", "Noto Sans SC", "系统字体，商用需授权"),
    (r"kaiti|楷体", "楷体 / Kaiti SC", "霞鹜文楷", "系统字体，商用需授权"),
    (r"fangsong|仿宋", "仿宋", "Noto Sans SC", "系统字体，商用需授权"),
    (r"华文|sino ?type|\bst(song|heiti|kaiti|fangsong|xihei|zhongsong)\b",
     "华文系", "Noto Sans SC", "常州华文开发，商用须获官方授权"),
    (r"方正|兰亭|\bfz[a-z]{2,}", "方正系", "Noto Sans SC",
     "方正字库无免费商用，短视频一条 3000 起"),
    (r"汉仪|\bhy[a-z]{2,}", "汉仪系", "Noto Sans SC", "使用前须向汉仪字库购买正式授权"),
    (r"华康|金刚黑|俪金黑|少女体|\bdf[a-z]{2,}", "华康系", "得意黑",
     "剪映默认字体，官方曾确认不支持商用，已有索赔案例"),
    (r"造字工房|悦黑|尚黑|情书体|童心体|\bmf[a-z]{2,}", "造字工房", "得意黑",
     "个人非商用免费，商用必须购买授权"),
    (r"文鼎|\bar pl\b", "文鼎系", "Noto Sans SC", "商用须向文鼎官方申请授权"),
    (r"蒙纳|monotype", "蒙纳 Monotype", "Inter", "商用需授权"),
    (r"站酷高端黑|站酷酷黑", "站酷官网版", "站酷庆科黄油体",
     "站酷官网自有许可，企业用途仅限自媒体/短视频/直播；白名单收录的是 Google Fonts 的 OFL 版"),
]

VENDOR_FREE_RULES = [
    (r"阿里巴巴普惠体|alibaba puhuiti", "阿里巴巴普惠体"),
    (r"harmonyos sans|鸿蒙", "HarmonyOS Sans"),
    (r"\bmisans\b|mi sans", "MiSans"),
    (r"oppo sans", "OPPO Sans"),
    (r"vivo sans", "vivo Sans"),
    (r"抖音美好体|douyin sans", "抖音美好体"),
    (r"优设标题黑|youshe biaotihei", "优设标题黑"),
    (r"庞门正道|pangmen zhengdao", "庞门正道标题体"),
]

KNOWN_SAFE = {
    "roboto": "Apache-2.0", "open sans": "OFL", "source sans pro": "OFL",
    "source sans 3": "OFL", "source serif pro": "OFL", "noto sans": "OFL",
    "noto serif": "OFL", "noto sans jp": "OFL", "noto sans kr": "OFL",
    "noto sans tc": "OFL", "noto sans hk": "OFL", "noto serif sc": "OFL",
    "noto color emoji": "OFL", "fira code": "OFL", "fira sans": "OFL",
    "source code pro": "OFL", "ubuntu": "UFL", "ubuntu mono": "UFL",
    "merriweather": "OFL", "raleway": "OFL", "work sans": "OFL",
    "dm sans": "OFL", "manrope": "OFL", "plus jakarta sans": "OFL",
    "outfit": "OFL", "sora": "OFL", "jost": "OFL", "urbanist": "OFL",
    "ibm plex mono": "OFL", "ibm plex serif": "OFL", "cascadia code": "OFL",
    "red hat display": "OFL", "archivo": "OFL", "barlow": "OFL",
    "mulish": "OFL", "rubik": "OFL", "karla": "OFL",
    "libre baskerville": "OFL", "crimson pro": "OFL", "eb garamond": "OFL",
    "lora": "OFL", "pt sans": "OFL", "pt serif": "OFL",
}

EXTRA_ALIASES = {
    "noto sans sc": ["noto sans cjk sc", "source han sans sc", "source han sans cn"],
    "霞鹜文楷": ["lxgw wenkai gb", "lxgw wenkai tc", "lxgw wenkai mono"],
    "得意黑": ["smiley sans oblique"],
}

SCENE_TAGS = {
    "video": {"video-subtitle", "video-title", "video-tech"},
    "web": {"web-body", "web-heading", "web-ui", "web-code"},
    "app": {"app-ui"},
    "print": {"print", "poster", "logo"},
}

GOOGLE_CDN = {"fonts.googleapis.com", "fonts.gstatic.com"}
GOOGLE_MIRRORS = {"fonts.loli.net", "fonts.font.im", "gstatic.loli.net", "fonts.geekzu.org"}


# ---------------------------------------------------------------- 工具函数

def norm(token: str) -> str:
    t = token.strip().strip("\"'").strip()
    t = re.sub(r"\s+", " ", t)
    return t.strip(" ,").lower()


def load_allowlist():
    if not FONTS_JSON.exists():
        print(f"[error] 找不到白名单文件: {FONTS_JSON}", file=sys.stderr)
        sys.exit(2)
    data = json.loads(FONTS_JSON.read_text(encoding="utf-8"))
    entries = []
    for group in ("latin", "cjk"):
        for item in data.get(group, []):
            names = [p.strip() for p in str(item.get("name", "")).split("/") if p.strip()]
            entries.append({
                "names": names,
                "use_for": set(item.get("use_for") or []),
                "license": item.get("license", ""),
                "group": group,
            })
    return entries


def match_allowlist(name: str, allow: list):
    """返回命中的白名单条目；支持 'Montserrat SemiBold' 这类完整家族名。"""
    for entry in allow:
        candidates = list(entry["names"])
        for n in entry["names"]:
            candidates.extend(EXTRA_ALIASES.get(norm(n), []))
        for alias in candidates:
            a = norm(alias)
            if name == a:
                return entry
            if name.startswith(a + " "):
                rest = name[len(a) + 1:].split(" ")
                if rest and all(w in WEIGHT_WORDS for w in rest):
                    return entry
    return None


def split_spans(value: str, seps: str):
    """按分隔符切分，保留每个 token 的 (start, end) 偏移；引号内的分隔符不切。"""
    spans, cur, quote, i, n = [], None, None, 0, len(value)
    while i < n:
        ch = value[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            if cur is None:
                cur = i
            quote = ch
        elif ch in seps:
            if cur is not None:
                spans.append((cur, i))
                cur = None
        else:
            if cur is None:
                cur = i
        i += 1
    if cur is not None:
        spans.append((cur, n))
    out = []
    for s, e in spans:
        while s < e and value[s].isspace():
            s += 1
        while e > s and value[e - 1].isspace():
            e -= 1
        if e > s:
            out.append((s, e))
    return out


def match_block(text: str, open_idx: int) -> int:
    """从 '{' 位置开始做括号配对，返回闭合 '}' 的下标；失败返回 -1。"""
    depth, quote, i, n = 0, None, open_idx, len(text)
    while i < n:
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def mask_comments(text: str) -> str:
    """把 /* */ 与 // 注释替换成等长空格，保持偏移不变。"""
    out = list(text)
    for m in re.finditer(r"/\*.*?\*/", text, re.S):
        for i in range(m.start(), m.end()):
            if out[i] != "\n":
                out[i] = " "
    for m in re.finditer(r"(?<![:'\"])//[^\n]*", text):
        for i in range(m.start(), m.end()):
            out[i] = " "
    return "".join(out)


SIZE_RE = re.compile(
    r"^(?:\d*\.?\d+)(?:px|em|rem|%|pt|pc|in|cm|mm|q|ex|ch|vw|vh|vmin|vmax)$"
    r"|^(?:xx-small|x-small|small|medium|large|x-large|xx-large|smaller|larger)$",
    re.I,
)

DECL_RE = re.compile(
    r"(?P<prop>--[\w-]*font[\w-]*|font-family|font)\s*:\s*(?P<value>[^;{}\n]+)",
    re.I,
)
JS_FAMILY_RE = re.compile(r"fontFamily\s*:\s*(?P<q>[\"'])(?P<value>[^\"']*)(?P=q)")
TW_BLOCK_RE = re.compile(r"fontFamily\s*:\s*\{")
TW_ARBITRARY_RE = re.compile(r"font-\[(?P<v>[^\]\s]+)\]|font-\((?P<w>[\"'][^\"']+[\"'])\)")
SRC_RE = re.compile(r"src\s*:\s*(?P<value>[^;}]+)", re.I)
URL_RE = re.compile(r"url\(\s*[\"']?(?P<u>[^)\"']+)[\"']?\s*\)", re.I)
IMPORT_RE = re.compile(r"@import\s+(?:url\(\s*)?[\"'](?P<u>[^\"']+)[\"']", re.I)
LINK_RE = re.compile(r"<link[^>]+href=[\"'](?P<u>[^\"']+)[\"']", re.I)
FAMILY_PARAM_RE = re.compile(r"[?&]family=([^&]+)")


# ---------------------------------------------------------------- 分类

def classify(name: str, ctx: dict):
    """返回 dict(level, rule, reason, suggest) 或 None（跳过）。"""
    if not name or name.startswith(("var(", "calc(", "local(", "url(", "env(")):
        return None
    if name in GENERIC:
        return None
    if name in SYSTEM_STACK:
        if ctx["scene"] in (None, "web"):
            return None
        return {
            "level": "warn", "rule": "系统字体栈",
            "reason": f"{ctx['scene']} 场景会渲染成系统字体（苹方/雅黑等），必须显式指定白名单字体",
            "suggest": None,
        }
    entry = match_allowlist(name, ctx["allow"])
    if entry:
        if ctx["scene"]:
            tags = SCENE_TAGS[ctx["scene"]]
            if not (entry["use_for"] & tags):
                return {
                    "level": "info", "rule": "场景不匹配",
                    "reason": f"白名单字体，但 use_for 未标注 {ctx['scene']} 场景",
                    "suggest": None,
                }
        return None
    for pat, disp, suggest, reason in DENY_RULES:
        if re.search(pat, name):
            return {"level": "error", "rule": disp, "reason": reason, "suggest": suggest}
    for pat, disp in VENDOR_FREE_RULES:
        if re.search(pat, name):
            return {
                "level": "warn", "rule": disp,
                "reason": "厂商免费字体，非 OFL：条款可改版、普遍禁止修改，网页子集化与小程序内嵌不可用",
                "suggest": "Noto Sans SC",
            }
    if name in KNOWN_SAFE:
        return {
            "level": "info", "rule": "已知开源字体",
            "reason": f"{KNOWN_SAFE[name]}，通常可商用，但未纳入白名单；建议走 onboarding 核验或换白名单款",
            "suggest": None,
        }
    return {
        "level": "warn", "rule": "不在白名单",
        "reason": "授权未知，需人工核实；确认是 OFL 后可走 references/onboarding.md 加入白名单",
        "suggest": None,
    }


# ---------------------------------------------------------------- 扫描

def line_col(line_starts, offset):
    lo, hi = 0, len(line_starts) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if line_starts[mid] <= offset:
            lo = mid
        else:
            hi = mid - 1
    return lo + 1, offset - line_starts[lo] + 1


def build_line_starts(text):
    starts, pos = [0], text.find("\n")
    while pos != -1:
        starts.append(pos + 1)
        pos = text.find("\n", pos + 1)
    return starts


def add_finding(findings, ctx, path, text, line_starts, offset, prop, token_raw,
                token_norm, verdict, extra=None, decl=None):
    line, col = line_col(line_starts, offset)
    item = {
        "file": str(path), "line": line, "col": col, "prop": prop,
        "value": token_raw.strip(), "font": token_norm,
        "level": verdict["level"], "rule": verdict["rule"],
        "reason": verdict["reason"], "suggest": verdict.get("suggest"),
        "offset": offset, "length": len(token_raw),
    }
    if decl:
        item["decl_start"], item["decl_end"] = decl
    if extra:
        item.update(extra)
    findings.append(item)


def family_tokens(prop, value):
    """返回 [(start, end, raw)]，偏移相对 value 起点。"""
    if prop.lower() == "font":
        spans = split_spans(value, " \t")
        idx = None
        for i, (s, e) in enumerate(spans):
            base = value[s:e].split("/")[0].strip("\"'")
            if SIZE_RE.match(base):
                idx = i
                break
        if idx is None:
            return []
        rest = spans[idx + 1:]
        fam_start = None
        for s, e in rest:
            if value[s:e].startswith("/"):
                continue
            fam_start = s
            break
        if fam_start is None:
            return []
        sub = value[fam_start:]
        return [(s + fam_start, e + fam_start, sub[s:e]) for s, e in split_spans(sub, ",")]
    return [(s, e, value[s:e]) for s, e in split_spans(value, ",")]


def scan_text(text, path, ctx):
    findings = []
    masked = mask_comments(text)
    line_starts = build_line_starts(text)

    # 1) @font-face 块
    face_spans = []
    for m in re.finditer(r"@font-face\s*\{", masked, re.I):
        open_idx = m.end() - 1
        close = match_block(masked, open_idx)
        if close == -1:
            continue
        face_spans.append((open_idx, close))
        block = masked[open_idx:close]
        base = open_idx
        declared = None
        fm = re.search(r"font-family\s*:\s*([^;}]+)", block, re.I)
        if fm:
            declared = fm.group(1).strip().strip("\"'")
        for sm in SRC_RE.finditer(block):
            for um in URL_RE.finditer(sm.group("value")):
                u = um.group("u").strip()
                off = base + sm.start("value") + um.start("u")
                verdict = check_src(u, path, ctx)
                if verdict:
                    add_finding(findings, ctx, path, text, line_starts, off,
                                "@font-face src", u, u, verdict)
        if declared:
            nm = norm(declared)
            verdict = classify(nm, ctx)
            if verdict is None:
                continue
            if verdict["level"] == "warn" and verdict["rule"] == "不在白名单":
                verdict = {
                    "level": "warn", "rule": "自定义 @font-face",
                    "reason": "子集化改名是合规做法，但需确认源字体授权；用 check_font.py 核查字体文件",
                    "suggest": None,
                }
            elif verdict["level"] == "info":
                continue
            add_finding(findings, ctx, path, text, line_starts,
                        base + block.find(declared), "@font-face font-family",
                        declared, nm, verdict, {"declared": True})

    def in_face(off):
        return any(s <= off <= e for s, e in face_spans)

    # 1b) HTML style="..." 属性（值不能越过属性引号）
    style_spans = []
    for m in re.finditer(r"style\s*=\s*([\"'])(?P<inner>.*?)\1", masked, re.S):
        inner = m.group("inner")
        base = m.start("inner")
        style_spans.append((base, base + len(inner)))
        for dm in re.finditer(
            r"(?P<prop>--[\w-]*font[\w-]*|font-family|font)\s*:\s*(?P<value>[^;{}]+)",
            inner, re.I,
        ):
            prop = dm.group("prop")
            value = re.sub(r"\s*!important\s*$", "", dm.group("value"))
            vstart = base + dm.start("value")
            decl = (vstart, base + dm.end("value"))
            for s, e, raw in family_tokens(prop, value):
                nm = norm(raw)
                verdict = classify(nm, ctx)
                if verdict is None:
                    continue
                add_finding(findings, ctx, path, text, line_starts, vstart + s,
                            f"style {prop}", raw, nm, verdict, decl=decl)

    def in_style(off):
        return any(s <= off <= e for s, e in style_spans)

    # 2) font-family / font / --*font* 声明
    for m in DECL_RE.finditer(masked):
        prop = m.group("prop")
        value = m.group("value")
        vstart = m.start("value")
        decl = (vstart, m.end("value"))
        value = re.sub(r"\s*!important\s*$", "", value)
        for s, e, raw in family_tokens(prop, value):
            off = vstart + s
            if in_face(off) or in_style(off):
                continue
            nm = norm(raw)
            verdict = classify(nm, ctx)
            if verdict is None:
                continue
            add_finding(findings, ctx, path, text, line_starts, off, prop, raw, nm,
                        verdict, decl=decl)

    # 3) JS/JSX fontFamily: '...'
    for m in JS_FAMILY_RE.finditer(masked):
        value = m.group("value")
        vstart = m.start("value")
        decl = (vstart, m.end("value"))
        for s, e, raw in family_tokens("font-family", value):
            nm = norm(raw)
            verdict = classify(nm, ctx)
            if verdict is None:
                continue
            add_finding(findings, ctx, path, text, line_starts, vstart + s,
                        "fontFamily", raw, nm, verdict, decl=decl)

    # 4) Tailwind 配置 fontFamily: { sans: ['Inter', ...] }
    for m in TW_BLOCK_RE.finditer(masked):
        open_idx = m.end() - 1
        close = match_block(masked, open_idx)
        if close == -1:
            continue
        block = masked[open_idx:close]
        for qm in re.finditer(r"[\"']([^\"']+)[\"']", block):
            nm = norm(qm.group(1))
            verdict = classify(nm, ctx)
            if verdict is None:
                continue
            add_finding(findings, ctx, path, text, line_starts,
                        open_idx + qm.start(1), "tailwind fontFamily",
                        qm.group(1), nm, verdict)

    # 5) Tailwind 任意值 font-[Inter] / font-['Inter']
    for m in TW_ARBITRARY_RE.finditer(masked):
        raw = (m.group("v") or m.group("w") or "").replace("_", " ")
        vstart = m.start("v") if m.group("v") else m.start("w")
        for s, e, tok in family_tokens("font-family", raw):
            nm = norm(tok)
            verdict = classify(nm, ctx)
            if verdict is None:
                continue
            add_finding(findings, ctx, path, text, line_starts, vstart + s,
                        "tailwind font-[]", tok, nm, verdict)

    # 6) Google Fonts 链接 / @import 里的 family=
    for rx in (IMPORT_RE, LINK_RE):
        for m in rx.finditer(masked):
            u = m.group("u")
            if "family=" not in u:
                continue
            for fm in FAMILY_PARAM_RE.finditer(u):
                for part in unquote(fm.group(1)).replace("+", " ").split("|"):
                    nm = norm(part.split(":")[0])
                    verdict = classify(nm, ctx)
                    if verdict is None:
                        continue
                    add_finding(findings, ctx, path, text, line_starts,
                                m.start("u"), "google-fonts link",
                                part.split(":")[0], nm, verdict)
    return findings


def check_src(url, path, ctx):
    if url.startswith("data:"):
        return None
    if re.match(r"^[a-z][a-z0-9+.-]*://", url, re.I):
        host = re.sub(r"^[a-z]+://", "", url, flags=re.I).split("/")[0].lower()
        if host in GOOGLE_CDN:
            return None
        if host in GOOGLE_MIRRORS:
            return {"level": "info", "rule": "Google Fonts 镜像",
                    "reason": "国内镜像可用，但建议自托管字体文件，避免第三方可用性风险",
                    "suggest": None}
        return {"level": "warn", "rule": "第三方 CDN 字体",
                "reason": f"来自 {host}，需确认授权与可用性；建议自托管",
                "suggest": None}
    rel = url.split("?")[0].split("#")[0]
    if not re.search(r"\.(woff2?|ttf|otf|eot)$", rel, re.I):
        return None
    cands = [(path.parent / rel), (ctx["root"] / rel.lstrip("/"))]
    if any(c.exists() for c in cands):
        return None
    return {"level": "warn", "rule": "字体文件缺失",
            "reason": f"src 指向 {rel}，但项目里找不到该文件",
            "suggest": None}


def iter_files(paths, exts, exclude_dirs):
    for p in paths:
        p = Path(p)
        if not p.exists():
            print(f"[error] 路径不存在: {p}", file=sys.stderr)
            sys.exit(2)
        if p.is_file():
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = [d for d in dirs if d not in exclude_dirs and not d.startswith(".")]
            for f in files:
                fp = Path(root) / f
                if fp.suffix.lower() in exts:
                    yield fp


# ---------------------------------------------------------------- 修复

def build_replacement(raw: str, new_name: str) -> str:
    q = ""
    if len(raw) >= 2 and raw[0] in "\"'" and raw[-1] == raw[0]:
        q = raw[0]
    if not q and re.search(r"[\s,]", new_name):
        q = '"'
    return f"{q}{new_name}{q}"


def apply_fixes(text, findings):
    """按声明整体重写：替换高风险字体、去重、保留原有引号风格。

    只改写带 decl 范围的声明（CSS / HTML style / JSX fontFamily）。
    Tailwind 配置、Tailwind 任意值、Google Fonts 链接只报告不改写。
    """
    groups = {}
    for f in findings:
        if (f["level"] == "error" and f.get("suggest") and not f.get("declared")
                and f.get("decl_start") is not None):
            key = (f["decl_start"], f["decl_end"], f["prop"].replace("style ", ""))
            groups.setdefault(key, []).append(f)
    if not groups:
        return text, 0

    edits = []
    for (ds, de, prop), fs in groups.items():
        sub = text[ds:de]
        tail = ""
        tm = re.match(r"(?P<body>.*?)(?P<tail>\s*!important\s*)$", sub, re.S)
        if tm:
            sub, tail = tm.group("body"), tm.group("tail")
        toks = family_tokens(prop, sub)
        if not toks:
            continue
        fam_start = toks[0][0]
        repl = {norm(f["value"]): f["suggest"] for f in fs}
        seen, out = set(), []
        for _, _, raw in toks:
            nm = norm(raw)
            new = build_replacement(raw, repl[nm]) if nm in repl else raw.strip()
            key = norm(new)
            if key in seen:
                continue
            seen.add(key)
            out.append(new)
        new_sub = sub[:fam_start] + ", ".join(out) + tail
        if new_sub != text[ds:de]:
            edits.append((ds, de - ds, new_sub))

    out_text = text
    for off, length, new in sorted(edits, reverse=True):
        out_text = out_text[:off] + new + out_text[off + length:]
    return out_text, len(edits)


# ---------------------------------------------------------------- 输出

def render_text(findings, scanned, show_fix):
    by_file = {}
    for f in findings:
        by_file.setdefault(f["file"], []).append(f)
    icon = {"error": "✗", "warn": "!", "info": "i"}
    for path in sorted(by_file):
        print(f"\n{path}")
        for f in sorted(by_file[path], key=lambda x: (x["line"], x["col"])):
            print(f"  {icon[f['level']]} {f['line']}:{f['col']}  [{f['prop']}] {f['value']}")
            print(f"      {f['rule']} — {f['reason']}")
            if f.get("suggest"):
                print(f"      建议换成: {f['suggest']}")
                if show_fix:
                    if f.get("decl_start") is not None and not f.get("declared"):
                        print(f"      改后: {build_replacement(f['value'], f['suggest'])}"
                              f"（--write 会按声明整体重写并去重）")
                    else:
                        print("      需手动改（Tailwind 配置 / 任意值 / 链接 / @font-face 不自动改写）")
    err = sum(1 for f in findings if f["level"] == "error")
    warn = sum(1 for f in findings if f["level"] == "warn")
    info = sum(1 for f in findings if f["level"] == "info")
    print(f"\n扫描 {scanned} 个文件：{err} ERROR / {warn} WARN / {info} INFO")
    if err or warn:
        print("对照表见 references/danger-list.md；白名单见 references/fonts.json")
    return err, warn


def main():
    ap = argparse.ArgumentParser(
        description="扫描项目字体声明，检查是否落在白名单内",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("paths", nargs="*", default=["."], help="文件或目录（默认当前目录）")
    ap.add_argument("--scene", choices=sorted(SCENE_TAGS), help="按场景判定适用性")
    ap.add_argument("--ext", help="逗号分隔的扩展名，覆盖默认值")
    ap.add_argument("--exclude", help="逗号分隔的排除目录名")
    ap.add_argument("--allow", default="", help="逗号分隔的临时放行字体名")
    ap.add_argument("--fix", action="store_true", help="打印建议替换（不改文件）")
    ap.add_argument("--write", action="store_true", help="配合 --fix 直接改写高风险字体")
    ap.add_argument("--no-backup", action="store_true", help="--write 时不生成 .bak")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--strict", action="store_true", help="WARN 也算失败")
    ap.add_argument("--quiet", action="store_true", help="只输出有问题的文件")
    args = ap.parse_args()

    if args.write and not args.fix:
        ap.error("--write 需要同时加 --fix")

    exts = ({e if e.startswith(".") else "." + e for e in args.ext.split(",") if e.strip()}
            if args.ext else DEFAULT_EXTS)
    exclude = set(DEFAULT_EXCLUDE_DIRS)
    if args.exclude:
        exclude |= {d.strip() for d in args.exclude.split(",") if d.strip()}

    allow = load_allowlist()
    for extra in (x.strip() for x in args.allow.split(",")):
        if extra:
            allow.append({"names": [extra], "use_for": set(), "license": "user-allow", "group": "custom"})

    root = Path(args.paths[0]).resolve()
    root = root if root.is_dir() else root.parent
    ctx = {"allow": allow, "scene": args.scene, "root": root}

    findings, scanned, skipped = [], 0, []
    for fp in iter_files(args.paths, exts, exclude):
        try:
            if fp.stat().st_size > MAX_FILE_BYTES:
                skipped.append((str(fp), "超过 5MB，已跳过"))
                continue
            raw = fp.read_bytes()
            try:
                text = raw.decode("utf-8")
                writable = True
            except UnicodeDecodeError:
                text = raw.decode("utf-8", errors="replace")
                writable = False
        except OSError as exc:
            skipped.append((str(fp), f"读取失败: {exc}"))
            continue
        scanned += 1
        fs = scan_text(text, fp, ctx)
        if args.write and writable:
            fixed, n = apply_fixes(text, fs)
            if n:
                if not args.no_backup:
                    fp.with_suffix(fp.suffix + ".bak").write_bytes(raw)
                fp.write_text(fixed, encoding="utf-8")
                for f in fs:
                    if (f["level"] == "error" and f.get("suggest")
                            and not f.get("declared") and f.get("decl_start") is not None):
                        f["fixed"] = True
        findings.extend(fs)

    if args.json:
        print(json.dumps({
            "scanned": scanned,
            "skipped": [{"file": f, "reason": r} for f, r in skipped],
            "findings": [{k: v for k, v in f.items() if k not in ("offset", "length")}
                         for f in findings],
            "summary": {
                "error": sum(1 for f in findings if f["level"] == "error"),
                "warn": sum(1 for f in findings if f["level"] == "warn"),
                "info": sum(1 for f in findings if f["level"] == "info"),
            },
        }, ensure_ascii=False, indent=2))
        err = sum(1 for f in findings if f["level"] == "error")
        warn = sum(1 for f in findings if f["level"] == "warn")
    else:
        if args.quiet:
            for f in findings:
                if f["level"] in ("error", "warn"):
                    print(f"{f['file']}:{f['line']}:{f['col']} [{f['level']}] {f['value']} — {f['rule']}")
            err = sum(1 for f in findings if f["level"] == "error")
            warn = sum(1 for f in findings if f["level"] == "warn")
            print(f"\n扫描 {scanned} 个文件：{err} ERROR / {warn} WARN")
        else:
            err, warn = render_text(findings, scanned, args.fix)
        for f, r in skipped:
            print(f"[skip] {f}: {r}")
        if args.write:
            fixed_files = sorted({f["file"] for f in findings if f.get("fixed")})
            if fixed_files:
                print(f"\n已改写 {len(fixed_files)} 个文件"
                      + ("" if args.no_backup else "（同目录留有 .bak 备份）"))
                for f in fixed_files:
                    print(f"  {f}")

    if err or (args.strict and warn):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
