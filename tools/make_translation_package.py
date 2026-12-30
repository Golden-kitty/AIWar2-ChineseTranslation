#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build a version-guarded XML translation payload for AI War 2.

The source files are read from the current English installation through
``AIW2_GAME_ROOT``.  ``tools/localize_xml.py`` keeps gameplay attributes from
that installation and replaces only translated text, so a Steam update cannot
silently turn the package into an old data fork.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile


PROJECT = Path(__file__).resolve().parents[1]
BUILD = PROJECT / "build_output_6018"
PAYLOAD = PROJECT / "installer" / "Payload.zip"
MANIFEST = PROJECT / "installer" / "PackageManifest.json"
MOD_ALLOWLIST = PROJECT / "installer" / "ModTranslationAllowlist.json"


def patched_reference_translation(game_root: Path) -> Path | None:
    source = game_root / "GameData" / "ReferenceTranslation" / "AIWar2Text.xml"
    if not source.is_file():
        return None
    text = source.read_text(encoding="utf-8", errors="replace")
    mapping = {
        "Tutorials": "教程",
        "How To Play": "玩法指南",
        "Unit Encyclopedia{0}": "单位百科{0}",
        "Unit\nEncyclopedia": "单位\n百科",
        "Campaigns": "战役",
        "Mods": "模组",
        "Settings": "设置",
        "Multiplayer": "多人游戏",
        "Single Player": "单人游戏",
        "Controls": "控制",
        "More": "更多",
        "Exit Game": "退出游戏",
        "Continue Last Save": "继续上次存档",
        "Load Game": "加载游戏",
        "Quick Start": "快速开始",
        "Custom Start": "自定义开始",
        "Start Options": "开始选项",
        "Campaign Name:": "战役名称：",
        "Campaign Type:": "战役类型：",
        "Start Game": "开始游戏",
        "Quit": "退出",
        "Reset To Defaults": "重置为默认",
        "Intel Reports": "情报报告",
        "Personal Settings": "个人设置",
        "Set Defaults": "恢复默认设置",
        "Start New Tutorial Campaign": "开始新教程战役",
        "??? Type": "未知类型",
        "??? MODE": "未知模式",
        "??? we had key {0}": "未知键 {0}",
        "Incoming Shots: {1} (But Their Calculated Damage Is Zero??)": "来袭射击：{1}（但计算伤害为零）",
    }
    # 部分面板标题使用稳定的翻译键，但文本值随版本或上下文变化。
    # 按键覆盖，避免只替换一个英文显示值后漏掉同一面板的变体。
    key_mapping = {
        "GameText|StoryCampaignsForSinglePlayer|text": "单人战役",
        "GameText|StoryCampaignsForMultiplayer|text": "多人战役",
        "GameText|QuickStartANewCampaignForSingle|text": "快速开始新战役：单人",
        "GameText|QuickStartANewCampaignForMultiplayer|text": "快速开始新战役：多人",
        "GameText|Categories|text": "分类",
        "GameText|Back|text": "返回",
        "GameText|EditSetup|text": "编辑设置",
        "GameText|StartOptions|text": "开始选项",
        "GameText|Campaigns|text": "战役",
        "GameText|Completed|text": "已完成",
        "GameText|Cleared|text": "{0}/{1} 已完成",
        "GameText|Starts|text": "次开始",
        "GameText|Start_2|text": "开始",
        "GameText|Next_4|text": "下一步",
        "GameText|Type_2|text": "未知类型",
        "GameText|MODE|text": "未知模式",
        "GameText|WeHadKey|text": "未知键 {0}",
        "GameText|ViewEditFactionsChangesAreImmediate|text": "查看 / 编辑阵营（更改立即生效）",
        "GameText|SearchInMods|text": "在模组中搜索……",
        "GameText|NoMatchingMods|text": "<i>没有匹配的模组</i>",
        "GameText|ModsUsed|text": "已使用的模组",
        "GameText|ModsInUse|text": "{0}<b>已使用的模组：</b>",
        "GameText|HowToPlayTipsAndStrategies|text": "玩法指南：提示与策略",
        "GameText|ViewTutorials|text": "查看教程",
        "GameText|AvailableTutorials|text": "可用教程",
        "GameText|StartNewTutorialCampaign|text": "开始新教程战役",
        "Tooltip|Campaigns/10-Fracture Point/_folder": "这个星系区域的 AI 变得诡异。你已经在 AI 舰队中见过一些非常先进的 Malware 舰船。AI 也开始自相残杀，甚至一些尖塔部队加入了战斗，分别支援不同的 AI 军队。\n\n四个场景按建议顺序编号，但每个都可独立游玩：前三个以人类帝国对抗新出现的 Malware 威胁，最后一个则由阿帕卡鲁浸染帝国面对一场史诗般的战斗。",
        "Tooltip|Campaigns/12-Heart of the Armada/_folder": "舰队帝国在本战役中面临各种挑战。三个场景按建议顺序编号，但每个都可独立游玩，最终将迎战“憎恨”AI 类型。",
        "Tooltip|Campaigns/13-Scourge Reckoning/_folder": "你被派往银河系的一角，调查有关 AI 研究项目的传言。该项目正在开发一个强大的新派系——灾祸，一种潜在的 AI 超级武器。你的任务是击败这个象限中的 AI，并消灭灾祸的所有残余。三个场景按建议顺序编号，但每个都可独立游玩，最终在第三个任务结束时面临选择。你会与尖塔一起分散并摧毁灾祸，还是夺取灾祸并将其作为武器？两者都是胜利，但你愿意付出什么代价？",
        "Tooltip|Campaigns/14-The Dark Is Rising/_folder": "黑暗联盟正在入侵银河系！四个场景都可从黑暗联盟（入侵中的黑暗天顶星帝国和黑暗尖塔斯维卡里）或抵抗军（防守中的人类帝国和黑暗天顶星斯维卡里）一方游玩——“a”任务遵循帝国的正史路线，“b”任务遵循抵抗军的可选路线，每次面对相同的 AI 对手。",
        "Tooltip|Campaigns/15-The Abyss Stirs/_folder": "银河系深处有某种远古存在正在苏醒，两个截然不同的帝国响应了召唤。三个场景都可选择死灵法师帝国一方（对手是圣殿骑士、长者和一个弱小的叛变尖塔盟友）或戴森帝国一方（对抗一次带有死灵法师特色的收割者入侵）。你会凝视深渊，还是成为深渊？",
        "GameText|TheUnitEncyclopediaIsVeryHelpfulIt|text": "单位百科非常实用，可用于排序、筛选和分类单位，快速找到所需内容。启用的模组也会自动填充其中。",
        "Tips|QT_EditFactions|display_name": "编辑阵营菜单",
    }
    for old, new in mapping.items():
        pattern = re.compile(r"(<t\s+[^>]*>)" + re.escape(old) + r"(</t>)", re.S)
        text = pattern.sub(lambda m: m.group(1) + new + m.group(2), text)
    for key, new in key_mapping.items():
        pattern = re.compile(r'(<t\b[^>]*\bk="' + re.escape(key) + r'"[^>]*>)(.*?)(</t>)', re.S)
        text, _ = pattern.subn(lambda m: m.group(1) + new + m.group(3), text, count=1)
    out = PROJECT / "dist" / "reference_translation_zh.xml"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding="utf-8", newline="")
    return out


def extra_sources(game_root: Path) -> list[tuple[Path, str]]:
    """Return non-XML translation files that are safe to deploy with 6.018.

    Core game DLLs are intentionally excluded here.  The checked-in IL DLLs
    were built against a different managed-DLL hash than the current 6.018
    installation.  UI plugins, BepInEx bootstrap files, and the generated
    arcenui bundle are version-independent enough to deploy and are covered
    by their own runtime checks.
    """
    result: list[tuple[Path, str]] = []

    def add(source: Path, target: str) -> None:
        if source.is_file():
            result.append((source, target.replace('\\', '/')))

    add(PROJECT / "winhttp.dll", "winhttp.dll")
    add(PROJECT / "doorstop_config.ini", "doorstop_config.ini")
    for source in sorted((PROJECT / "BepInEx" / "core").glob("*.dll")):
        add(source, f"BepInEx/core/{source.name}")
    for source in sorted((PROJECT / "BepInEx" / "config").glob("*")):
        add(source, f"BepInEx/config/{source.name}")
    add(PROJECT / "BepInEx" / "patchers" / "AssemblyRedirector.dll", "BepInEx/patchers/AssemblyRedirector.dll")
    plugin_dir = PROJECT / "BepInEx" / "plugins" / "ChineseTranslation"
    for source in sorted(plugin_dir.glob("*")):
        if source.is_file():
            add(source, f"BepInEx/plugins/ChineseTranslation/{source.name}")
    for name in ("ArcenUIAssetRedirect.dll", "GalaxySettingDisplayPatch.dll", "AITypeDisplayPatch.dll",
                 "OptionDisplayPatch.dll", "display_zh.tsv", "option_display_zh.tsv"):
        add(PROJECT / "DLLBin" / name, f"BepInEx/plugins/ChineseTranslation/{name}")
    # ArcenUI 在游戏启动早期加载，BepInEx 插件的 Harmony 重定向可能赶不上
    # 首次加载。直接替换根目录 Bundle 才能覆盖主菜单、教程、模组面板等静态 UI。
    arcenui = Path(os.environ.get("AIW2_ARCENUI_PACKAGE", str(PROJECT / "dist" / "arcenui_zh" / "arcenui")))
    add(arcenui, "AssetBundles_Win/arcenui")
    reference = patched_reference_translation(game_root)
    if reference is not None:
        add(reference, "GameData/ReferenceTranslation/AIWar2Text.xml")
    return result


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def current_game_version(game_root: Path) -> str:
    p = game_root / "GameData" / "Configuration" / "GameVersion" / "KDL_GameVersions.xml"
    text = p.read_text(encoding="utf-8", errors="replace")
    versions = re.findall(r'major_version="(\d+)"[^>]*minor_version="(\d+)"', text)
    if not versions:
        versions = re.findall(r'minor_version="(\d+)"', text)
        if not versions:
            raise RuntimeError(f"无法读取游戏版本：{p}")
        return versions[-1]
    major, minor = versions[-1]
    return major + minor.zfill(3)


def build_xml(game_root: Path) -> None:
    env = os.environ.copy()
    env["AIW2_GAME_ROOT"] = str(game_root)
    if BUILD.exists():
        # build 输出由 .gitignore 排除，使用 Python 递归删除避免 shell 差异。
        import shutil
        shutil.rmtree(BUILD)
    cmd = [sys.executable, str(PROJECT / "tools" / "localize_xml.py"),
           "build", "--out", str(BUILD)]
    subprocess.run(cmd, cwd=PROJECT, env=env, check=True)


def postprocess_build(game_root: Path) -> None:
    """Apply deterministic cleanup for unresolved placeholder labels.

    A few Xodians entities use the literal ``???`` suffix in the source
    display name.  It is a deliberate unknown-name marker in English, but it
    renders as an error-like label in the Chinese build.  Keep the meaning
    while removing the placeholder glyphs from the shipped UI.
    """
    replacements = {
        "克赛迪安 ???": "克赛迪安未知建筑",
        "??? Type": "未知类型",
        "??? MODE": "未知模式",
        "??? we had key {0}": "未知键 {0}",
        "Incoming Shots: {1} (But Their Calculated Damage Is Zero??)": "来袭射击：{1}（但计算伤害为零）",
    }
    for source in sorted(BUILD.rglob("*.xml")):
        text = source.read_text(encoding="utf-8", errors="replace")
        updated = text
        for old, new in replacements.items():
            updated = updated.replace(old, new)
        if updated != text:
            source.write_text(updated, encoding="utf-8", newline="")

    # These two files contain literal placeholder labels but otherwise have no
    # translation-table changes, so localize_xml.py does not emit them. Include
    # patched copies explicitly to remove the visible ??? labels from the game.
    for rel in (
        "GameData/Configuration/GameText/General.xml",
        "GameData/Configuration/GameText/Interface.xml",
        "GameData/Configuration/GameText/UnitTooltips.xml",
    ):
        source = game_root / Path(rel)
        target = BUILD / Path(rel)
        if not source.is_file():
            continue
        text = source.read_text(encoding="utf-8", errors="replace")
        updated = text
        for old, new in replacements.items():
            updated = updated.replace(old, new)
        if updated != text:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(updated, encoding="utf-8", newline="")


def make_package(game_root: Path, source_commit: str) -> dict:
    if not BUILD.is_dir():
        raise RuntimeError(f"找不到构建目录：{BUILD}")
    files = []
    mod_roots = set()
    for source in sorted(BUILD.rglob("*.xml")):
        rel = source.relative_to(BUILD).as_posix()
        target = game_root / Path(rel)
        parts = rel.split('/')
        mod_id = parts[1] if len(parts) >= 3 and parts[0] == 'XMLMods' else ''
        if mod_id:
            mod_roots.add(mod_id)
        files.append({
            "path": rel,
            "originalSha256": sha256(target) if target.is_file() else "",
            "patchedSha256": sha256(source),
            "size": source.stat().st_size,
            "modId": mod_id,
        })

    extras = extra_sources(game_root)
    for source, rel in extras:
        target = game_root / Path(rel)
        files.append({
            "path": rel,
            "originalSha256": sha256(target) if target.is_file() else "",
            "patchedSha256": sha256(source),
            "size": source.stat().st_size,
            "modId": "",
        })

    version = current_game_version(game_root)
    manifest = {
        "packageVersion": "6.018.2",
        "gameVersion": version,
        "sourceRepository": "https://github.com/246947196/AIWar2-ChineseTranslation",
        "sourceCommit": source_commit,
        "generatedFrom": "local English AI War 2 installation",
        "modTranslationAllowlist": sorted(mod_roots),
        "files": files,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    MOD_ALLOWLIST.write_text(
        json.dumps({
            "gameVersion": version,
            "sourceCommit": source_commit,
            "mods": sorted(mod_roots),
            "detection": "Only installed XMLMods directories matching this list are synchronized",
        }, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    PAYLOAD.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(PAYLOAD, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        z.writestr("mod_allowlist.json", MOD_ALLOWLIST.read_text(encoding="utf-8"))
        for source in sorted(BUILD.rglob("*.xml")):
            rel = source.relative_to(BUILD).as_posix()
            z.write(source, "payload/" + rel)
        for source, rel in extras:
            z.write(source, "payload/" + rel)
    print(f"打包 {len(files)} 个文件（XML {len(files) - len(extras)}，附加 {len(extras)}） -> {PAYLOAD} ({PAYLOAD.stat().st_size} bytes)")
    return manifest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-root", required=True, help="英文原版 AI War 2 安装目录")
    ap.add_argument("--source-commit", default="unknown")
    ap.add_argument("--skip-build", action="store_true")
    args = ap.parse_args()
    game_root = Path(args.game_root).resolve()
    if not (game_root / "AIWar2.exe").is_file():
        raise SystemExit(f"不是 AI War 2 安装目录：{game_root}")
    if not args.skip_build:
        build_xml(game_root)
    postprocess_build(game_root)
    make_package(game_root, args.source_commit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
