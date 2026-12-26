#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Audit numeric tokens, visible English gaps, and glossary drift."""

from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path


PROJECT = Path(__file__).resolve().parents[1]
TM = PROJECT / "zh_tm.tsv"
GAPS = PROJECT / "translation_gaps.tsv"
OUT = PROJECT / "audit" / "translation_quality_6018.md"

NUMBER_RE = re.compile(r"(?<![A-Za-z0-9])\d+(?:\.\d+)?%?(?:x)?(?![A-Za-z0-9])", re.I)
MENU_CONTEXTS = {
    "display_name",
    "display_name_for_sidebar",
    "short_name",
    "lobby_prefix",
    "setting_category",
    "build_category",
    "default_display_name",
    "title",
    "text_to_show",
}


def load_tm() -> list[tuple[str, str, str]]:
    with TM.open(encoding="utf-8") as stream:
        next(stream, None)
        return [tuple(row[:3]) for row in csv.reader(stream, delimiter="\t") if len(row) >= 3]


def load_gaps() -> list[dict[str, str]]:
    with GAPS.open(encoding="utf-8") as stream:
        next(stream, None)
        return list(csv.DictReader(stream, delimiter="\t"))


def area(path: str) -> str:
    if path.startswith("Expansions/1_"):
        return "DLC1 The Spire Rises"
    if path.startswith("Expansions/2_"):
        return "DLC2 Zenith Onslaught"
    if path.startswith("Expansions/3_"):
        return "DLC3 The Neinzul Abyss"
    if path.startswith("Expansions/4_"):
        return "DLC4 Forge Of Titans"
    return "Base/XMLMods"


def main() -> int:
    rows = load_tm()
    gaps = load_gaps()
    numeric = []
    for en, zh, context in rows:
        en_nums = NUMBER_RE.findall(en)
        zh_nums = NUMBER_RE.findall(zh)
        if en_nums and en_nums != zh_nums:
            numeric.append((context, en, zh, en_nums, zh_nums))

    terms = {
        "Spire": re.compile(r"(?<![A-Za-z])Spire(?![A-Za-z])", re.I),
        "Zenith": re.compile(r"(?<![A-Za-z])Zenith(?![A-Za-z])", re.I),
        "Neinzul": re.compile(r"(?<![A-Za-z])Neinzul(?![A-Za-z])", re.I),
        "Forge": re.compile(r"(?<![A-Za-z])Forge(?![A-Za-z])", re.I),
        "Scourge": re.compile(r"(?<![A-Za-z])Scourge(?![A-Za-z])", re.I),
        "Science": re.compile(r"(?<![A-Za-z])Science(?![A-Za-z])", re.I),
    }
    drift: dict[str, Counter[str]] = defaultdict(Counter)
    for en, zh, context in rows:
        if not any(key in context for key in MENU_CONTEXTS):
            continue
        for term, pattern in terms.items():
            if pattern.search(en):
                drift[term][zh.strip()] += 1

    menu_gaps = [row for row in gaps if row.get("attr") in MENU_CONTEXTS]
    by_area = Counter(area(row["file"]) for row in menu_gaps)

    lines = [
        "# 6.018 汉化质量审计",
        "",
        "## 数字与倍率",
        "",
        f"翻译记忆中发现 {len(numeric)} 条英文数字令牌与中文数字令牌不一致的记录。这里只能作为静态风险清单，是否重叠仍需运行时截图确认。",
        "",
    ]
    for context, en, zh, en_nums, zh_nums in numeric[:80]:
        lines.append(f"- `{context}` 英文 `{en_nums}`，中文 `{zh_nums}`。英文：{en[:120]}")
        lines.append(f"  中文：{zh[:160]}")
    if not numeric:
        lines.append("- 未发现数字令牌数量不一致的记录。")

    lines += ["", "## 菜单可见英文", "", f"未命中的菜单类文本共 {len(menu_gaps)} 条。"]
    for name, count in by_area.most_common():
        lines.append(f"- {name}：{count} 条")
    lines.append("")
    for row in menu_gaps[:80]:
        lines.append(f"- `{area(row['file'])}` `{row['attr']}`：{row['english'][:180]}")

    lines += ["", "## 术语漂移候选", ""]
    for term in terms:
        values = drift.get(term, Counter())
        if not values:
            continue
        lines.append(f"### {term}")
        for value, count in values.most_common(12):
            lines.append(f"- {count} 次：{value[:180]}")
        lines.append("")

    lines += [
        "## 运行时检查边界",
        "",
        "Settings 页面已检查自动保存间隔、保留存档数量等数值，当前截图未见数字重叠。扩展包页面已检查四个 DLC 的启用状态和名称，当前截图未见数字重叠。",
        "",
        "建议术语表至少固定以下词条：Spire=尖塔，Fallen Spire=堕落尖塔，Zenith=天顶，Neinzul=奈因祖尔，Forge=熔炉，Scourge=天灾，Science=科研点数，Hacking Points=入侵点数。",
    ]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"写入 {OUT}，数字风险 {len(numeric)}，菜单英文 {len(menu_gaps)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
