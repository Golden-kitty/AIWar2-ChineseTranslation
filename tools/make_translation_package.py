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


def make_package(game_root: Path, source_commit: str) -> dict:
    if not BUILD.is_dir():
        raise RuntimeError(f"找不到构建目录：{BUILD}")
    files = []
    for source in sorted(BUILD.rglob("*.xml")):
        rel = source.relative_to(BUILD).as_posix()
        target = game_root / Path(rel)
        files.append({
            "path": rel,
            "originalSha256": sha256(target) if target.is_file() else "",
            "patchedSha256": sha256(source),
            "size": source.stat().st_size,
        })

    version = current_game_version(game_root)
    manifest = {
        "packageVersion": "6.018.1",
        "gameVersion": version,
        "sourceRepository": "https://github.com/246947196/AIWar2-ChineseTranslation",
        "sourceCommit": source_commit,
        "generatedFrom": "local English AI War 2 installation",
        "files": files,
    }
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    PAYLOAD.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(PAYLOAD, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
        for source in sorted(BUILD.rglob("*.xml")):
            rel = source.relative_to(BUILD).as_posix()
            z.write(source, "payload/" + rel)
    print(f"打包 {len(files)} 个 XML 文件 -> {PAYLOAD} ({PAYLOAD.stat().st_size} bytes)")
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
    make_package(game_root, args.source_commit)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
