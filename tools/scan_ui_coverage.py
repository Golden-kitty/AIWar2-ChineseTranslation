#!/usr/bin/env python3
"""Build a reproducible static/runtime UI coverage report for AI War 2.

The report deliberately keeps static candidates separate from confirmed visible
UI.  GameText tables contain tooltips, diagnostics, tutorial text, and internal
strings in addition to labels that are rendered on screen.
"""
from __future__ import annotations

import argparse
import csv
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

LATIN_RE = re.compile(r"[A-Za-z]")
CHINESE_RE = re.compile(r"[\u3400-\u9fff]")
PLACEHOLDER_RE = re.compile(r"\?{2,}|\ufffd{2,}")
VISIBLE_ATTRS = {
    "text", "display_name", "display_name_for_sidebar", "description",
    "description_short", "full_text", "sidebar_text", "default_display_name",
    "short_name", "name_for_city_sockets", "column_label", "column_short_label",
}
HIGH_PRIORITY_WORDS = re.compile(
    r"menu|load|save|campaign|tutorial|quick|start|settings|option|mod|planet|"
    r"faction|unit|fleet|map|pause|error|lobby|delete|sort|language|difficulty",
    re.I,
)


def is_english_fragment(value: str) -> bool:
    return bool(LATIN_RE.search(value))


def parse_capture(path: Path):
    rows = []
    if not path or not path.exists():
        return rows
    with path.open("r", encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            parts = line.split("\t")
            # Historical captures have either key/count/text or a commented
            # header.  The final text-bearing column is the useful one.
            text = parts[3] if len(parts) >= 4 else parts[-1]
            try:
                count = int(parts[2]) if len(parts) >= 3 else 1
            except ValueError:
                count = 1
            rows.append((text, count))
    return rows


def scan_xml(roots):
    files = []
    for root in roots:
        if root.exists():
            files.extend(root.rglob("*.xml"))
    parse_errors = []
    latin_game_text = []
    visible_candidates = []
    placeholder_hits = []
    attr_latin = 0
    for path in files:
        try:
            tree = ET.parse(path)
        except (ET.ParseError, OSError) as exc:
            parse_errors.append((path, str(exc)))
            continue
        for elem in tree.getroot().iter():
            for key, value in elem.attrib.items():
                if is_english_fragment(value):
                    attr_latin += 1
                if key in VISIBLE_ATTRS and is_english_fragment(value):
                    item = (path, elem.tag, key, value)
                    visible_candidates.append(item)
                if key in VISIBLE_ATTRS and PLACEHOLDER_RE.search(value):
                    placeholder_hits.append((path, elem.tag, key, value))
            if elem.tag == "game_text":
                value = elem.attrib.get("text", "")
                if is_english_fragment(value):
                    latin_game_text.append((path, value))
                if PLACEHOLDER_RE.search(value):
                    placeholder_hits.append((path, elem.tag, "text", value))
    return files, parse_errors, latin_game_text, visible_candidates, placeholder_hits, attr_latin


def count_by_file(items):
    counts = Counter(str(p) for p, *_ in items)
    return counts


def make_report(args):
    game_root = args.game_root.resolve()
    scan_roots = [game_root / "GameData", game_root / "Expansions", game_root / "XMLMods"]
    files, parse_errors, game_text, visible, placeholders, attr_latin = scan_xml(scan_roots)

    captures = parse_capture(args.captured)
    capture_unique = {text for text, _ in captures}
    capture_pure = [x for x in capture_unique if LATIN_RE.search(x) and not CHINESE_RE.search(x)]
    capture_mixed = [x for x in capture_unique if LATIN_RE.search(x) and CHINESE_RE.search(x)]
    capture_placeholders = [x for x in capture_unique if PLACEHOLDER_RE.search(x)]
    high_capture = sorted(
        (x for x in capture_unique if HIGH_PRIORITY_WORDS.search(x) or PLACEHOLDER_RE.search(x)),
        key=lambda x: (-next((n for t, n in captures if t == x), 0), x),
    )

    by_file = count_by_file(game_text)
    visible_by_attr = Counter(attr for _, _, attr, _ in visible)
    relevant_visible = [x for x in visible if HIGH_PRIORITY_WORDS.search(x[3])]
    out = args.output.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    lines.append("# AI War 2 UI 覆盖扫描")
    lines.append("")
    lines.append(f"扫描时间：本报告由 `tools/scan_ui_coverage.py` 生成，根目录 `{game_root}`。")
    lines.append("")
    lines.append("## 结果摘要")
    lines.append("")
    lines.append(f"- XML 文件：**{len(files)}**，解析错误：**{len(parse_errors)}**")
    lines.append(f"- `game_text text=` 含拉丁字母的静态候选：**{len(game_text)}**，分布于 **{len(by_file)}** 个文件")
    lines.append(f"- 可见属性候选：**{len(visible)}**，其中按菜单/战役/设置/HUD 关键词筛出的高优先级候选：**{len(relevant_visible)}**")
    lines.append(f"- 所有 XML 属性含拉丁字母计数：**{attr_latin}**。这个数包含内部 ID、文件名和非 UI 数据，不能直接当作待翻译数量。")
    lines.append(f"- 占位符命中（`??` 或 U+FFFD）：**{len(placeholders)}**")
    if args.captured:
        lines.append(f"- 历史运行捕获：唯一文本 **{len(capture_unique)}**，纯英文候选 **{len(capture_pure)}**，中英混合候选 **{len(capture_mixed)}**，占位符候选 **{len(capture_placeholders)}**")
    else:
        lines.append("- 历史运行捕获：未提供。静态结果仍然有效，但不能代表运行时可见覆盖率。")
    lines.append("")
    lines.append("## 静态 `game_text` 文件分布")
    lines.append("")
    for path, count in by_file.most_common():
        lines.append(f"- `{Path(path).relative_to(game_root)}`：{count}")
    lines.append("")
    lines.append("## 可见属性分布")
    lines.append("")
    for attr, count in visible_by_attr.most_common():
        lines.append(f"- `{attr}`：{count}")
    lines.append("")
    lines.append("## 历史捕获高优先级样例")
    lines.append("")
    for text in high_capture[:80]:
        count = next((n for t, n in captures if t == text), 0)
        safe = text.replace("\n", " ")
        lines.append(f"- `{count}x` {safe}")
    lines.append("")
    lines.append("## 占位符样例")
    lines.append("")
    for path, tag, attr, text in placeholders[:40]:
        lines.append(f"- `{Path(path).relative_to(game_root)}` `{tag}.{attr}`：`{text[:180]}`")
    lines.append("")
    lines.append("## 解释与门禁")
    lines.append("")
    lines.append("1. 静态候选必须先按面板层级分类，再进入翻译或保留英文的决定。单位百科、调试项、内部名称和可见菜单不能混用同一覆盖率分母。")
    lines.append("2. 历史捕获只表示过去运行中出现过的字符串。当前关闭 TextCapture 后，它是回归候选基线，不代表本次运行已经显示或已翻译。")
    lines.append("3. 发布前必须同时通过 XML 解析、占位符、混合句模板、性能 A/B 和定向 HWND 截图门禁。")
    lines.append("4. `game_text` 静态扫描发现的英文不会被自动宣称为遗漏。报告保留它们，直到对应面板被确认、翻译或明确标记为内部/专名。")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    print(f"xml_files={len(files)} parse_errors={len(parse_errors)} game_text_latin={len(game_text)} visible={len(visible)} placeholders={len(placeholders)} capture_unique={len(capture_unique)} capture_pure={len(capture_pure)} capture_mixed={len(capture_mixed)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game-root", type=Path, required=True)
    parser.add_argument("--captured", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    make_report(args)


if __name__ == "__main__":
    main()
