#!/usr/bin/env python3
"""Aggregate PID-capture OCR into reviewable CSV/TSV/JSONL rows.

The collector is deliberately OCR-backend agnostic. It can consume JSONL
sidecars emitted by a Windows OCR worker, or run an installed Tesseract CLI.
Every row keeps image provenance, window metadata, normalized text, language
flags, a stable deduplication key, and an explicit human-review state.

Examples
--------
  python tools/aggregate_runtime_text.py --captures audit/runtime_captures \
      --output audit/runtime_text

  python tools/aggregate_runtime_text.py --captures audit/runtime_captures \
      --ocr-jsonl audit/runtime_ocr.jsonl --output audit/runtime_text

  python tools/aggregate_runtime_text.py --captures audit/runtime_captures \
      --tesseract C:/Program Files/Tesseract-OCR/tesseract.exe \
      --output audit/runtime_text

Capture metadata is read from ``<image>.json`` when present. The sidecar may
contain pid, hwnd, window_title, state, action_path, and any extra fields.
OCR JSONL accepts one object per line with ``image`` or ``image_path`` and
``text``. Existing rows can be merged by re-running the command. No network or
third-party Python package is required.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Iterable

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
LATIN_RE = re.compile(r"[A-Za-z]")
CJK_RE = re.compile(r"[\u3400-\u9fff]")
PLACEHOLDER_RE = re.compile(r"\?{2,}|\ufffd{1,}")
SPACE_RE = re.compile(r"\s+")
PUNCT_RE = re.compile(r"[\u200b\u200c\u200d\ufeff]")

FIELDS = [
    "capture_id", "image_path", "metadata_path", "pid", "hwnd",
    "window_title", "state", "state_id", "screen_hash", "action_path", "timestamp", "ocr_engine",
    "ocr_status", "confidence", "text", "normalized_text", "text_key", "language",
    "has_latin", "has_cjk", "has_placeholder", "dedup_key", "review_status",
    "reviewer", "decision", "notes",
]


def clean_text(value: Any) -> str:
    text = "" if value is None else str(value)
    text = PUNCT_RE.sub("", text).replace("\r\n", "\n").replace("\r", "\n")
    lines = [SPACE_RE.sub(" ", line).strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)


def normalize_text(value: str) -> str:
    return clean_text(value).casefold()


def language_for(text: str) -> str:
    has_latin = bool(LATIN_RE.search(text))
    has_cjk = bool(CJK_RE.search(text))
    if has_latin and has_cjk:
        return "mixed"
    if has_cjk:
        return "cjk"
    if has_latin:
        return "latin"
    return "other"


def dedup_key(text: str) -> str:
    """Stable key that ignores whitespace and case while preserving content."""
    normalized = normalize_text(text)
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def read_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        return value if isinstance(value, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def discover_images(root: Path) -> list[Path]:
    if root.is_file() and root.suffix.lower() in IMAGE_EXTS:
        return [root]
    return sorted(p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in IMAGE_EXTS)


def sidecar_for(image: Path) -> Path | None:
    candidate = image.with_suffix(image.suffix + ".json")
    if candidate.exists():
        return candidate
    candidate = image.with_suffix(".json")
    return candidate if candidate.exists() else None


def load_frame_metadata(root: Path) -> dict[str, dict[str, Any]]:
    """Load frames.jsonl emitted by tools/pid_ui_capture.py."""
    path = root / "frames.jsonl" if root.is_dir() else None
    if not path or not path.exists():
        return {}
    result: dict[str, dict[str, Any]] = {}
    with path.open("r", encoding="utf-8-sig", errors="replace") as fh:
        for line in fh:
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                continue
            image = str(item.get("image") or "").strip()
            if image:
                result[image] = item
                result[Path(image).name] = item
    return result


def run_tesseract(executable: str, image: Path, lang: str) -> tuple[str, str, str]:
    """Return text, status, engine. The executable may contain spaces."""
    try:
        result = subprocess.run(
            [executable, str(image), "stdout", "--psm", "6", "-l", lang],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return "", f"ERROR:{type(exc).__name__}", "tesseract"
    if result.returncode != 0:
        return result.stdout or "", f"ERROR:exit_{result.returncode}", "tesseract"
    return result.stdout or "", "OK", "tesseract"


def load_ocr_jsonl(path: Path | None) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    if not path:
        return rows
    with path.open("r", encoding="utf-8-sig", errors="replace") as fh:
        for line_no, line in enumerate(fh, 1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                print(f"warning: invalid OCR JSONL line {line_no}: {exc}", file=sys.stderr)
                continue
            if not isinstance(item, dict):
                continue
            key = str(item.get("image") or item.get("image_path") or "").strip()
            if key:
                rows[key] = item
                rows[Path(key).name] = item
    return rows


@dataclass
class RuntimeRow:
    capture_id: str
    image_path: str
    metadata_path: str
    pid: str = ""
    hwnd: str = ""
    window_title: str = ""
    state: str = ""
    state_id: str = ""
    screen_hash: str = ""
    action_path: str = ""
    timestamp: str = ""
    ocr_engine: str = "none"
    ocr_status: str = "NOT_RUN"
    confidence: str = ""
    text: str = ""
    normalized_text: str = ""
    text_key: str = ""
    language: str = "other"
    has_latin: bool = False
    has_cjk: bool = False
    has_placeholder: bool = False
    dedup_key: str = ""
    review_status: str = "pending"
    reviewer: str = ""
    decision: str = ""
    notes: str = ""

    def as_csv(self) -> dict[str, Any]:
        value = asdict(self)
        for key in ("has_latin", "has_cjk", "has_placeholder"):
            value[key] = "1" if value[key] else "0"
        return value


def build_row(image: Path, root: Path, ocr: dict[str, Any], tesseract: str | None,
              lang: str, frame_meta: dict[str, Any] | None = None,
              frame_metadata_path: Path | None = None) -> RuntimeRow:
    meta_path = sidecar_for(image)
    meta = read_json(meta_path) if meta_path else (frame_meta or {})
    supplied = ocr or {}
    text = supplied.get("text", "")
    engine = str(supplied.get("ocr_engine") or supplied.get("engine") or "none")
    status = str(supplied.get("ocr_status") or supplied.get("status") or "NOT_RUN")
    confidence = str(supplied.get("confidence", ""))
    if not text and tesseract:
        text, status, engine = run_tesseract(tesseract, image, lang)
    text = clean_text(text)
    normalized = normalize_text(text)
    return RuntimeRow(
        capture_id=str(meta.get("capture_id") or image.stem),
        image_path=str(image.resolve()),
        metadata_path=str(meta_path.resolve()) if meta_path else str(frame_metadata_path.resolve()) if frame_metadata_path else "",
        pid=str(meta.get("pid", "")), hwnd=str(meta.get("hwnd", "")),
        window_title=str(meta.get("window_title") or meta.get("title", "")),
        state=str(meta.get("state") or meta.get("screen_state") or meta.get("step_id", "")),
        state_id=str(meta.get("state_id") or meta.get("screen_id") or meta.get("step_id", "")),
        screen_hash=str(meta.get("screen_hash") or meta.get("sha256", "")),
        action_path=str(meta.get("action_path") or meta.get("actions") or meta.get("step_id", "")),
        timestamp=str(meta.get("timestamp") or meta.get("captured_at_utc", "")), ocr_engine=engine,
        ocr_status=status, confidence=confidence, text=text,
        normalized_text=normalized, text_key=dedup_key(text), language=language_for(text),
        has_latin=bool(LATIN_RE.search(text)), has_cjk=bool(CJK_RE.search(text)),
        has_placeholder=bool(PLACEHOLDER_RE.search(text)),
        dedup_key=dedup_key("|".join((normalized, str(meta.get("state_id") or meta.get("screen_id", "")), str(meta.get("screen_hash", ""))))) if text else "",
        review_status=str(supplied.get("review_status") or "pending"),
        reviewer=str(supplied.get("reviewer", "")),
        decision=str(supplied.get("decision", "")),
        notes=str(supplied.get("notes", "")),
    )


def write_outputs(rows: list[RuntimeRow], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    stem = output.with_suffix("") if output.suffix else output
    jsonl = stem.with_suffix(".jsonl")
    csv_path = stem.with_suffix(".csv")
    tsv_path = stem.with_suffix(".tsv")
    md_path = stem.with_suffix(".md")
    with jsonl.open("w", encoding="utf-8", newline="\n") as fh:
        for row in rows:
            fh.write(json.dumps(asdict(row), ensure_ascii=False) + "\n")
    for path, delimiter in ((csv_path, ","), (tsv_path, "\t")):
        with path.open("w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=FIELDS, delimiter=delimiter)
            writer.writeheader()
            writer.writerows(row.as_csv() for row in rows)
    unique = {r.dedup_key for r in rows if r.dedup_key}
    pure_latin = sum(r.language == "latin" for r in rows)
    mixed = sum(r.language == "mixed" for r in rows)
    placeholders = sum(r.has_placeholder for r in rows)
    pending = sum(r.review_status == "pending" for r in rows)
    lines = [
        "# Runtime text harvest",
        "",
        f"- rows: {len(rows)}",
        f"- unique text keys: {len(unique)}",
        f"- pure Latin rows: {pure_latin}",
        f"- mixed Latin/CJK rows: {mixed}",
        f"- placeholder rows: {placeholders}",
        f"- pending review: {pending}",
        "",
        "Rows with `ocr_status=NOT_RUN` are capture records awaiting an OCR worker.",
        "Rows with `has_placeholder=1` or `language=latin` should be prioritised by the review worker.",
        "The CSV/TSV files are UTF-8 and preserve image provenance for human verification.",
    ]
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"rows={len(rows)} unique={len(unique)} placeholders={placeholders} pending={pending}")
    print(f"jsonl={jsonl}\ncsv={csv_path}\ntsv={tsv_path}\nsummary={md_path}")


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--captures", type=Path, help="image or directory of PID-capture images")
    parser.add_argument("--output", type=Path, help="output basename, e.g. audit/runtime_text")
    parser.add_argument("--ocr-jsonl", type=Path, help="JSONL emitted by an OCR worker")
    parser.add_argument("--tesseract", help="optional path to tesseract.exe")
    parser.add_argument("--lang", default="eng", help="Tesseract language pack, default eng")
    parser.add_argument("--self-test", action="store_true", help="run standard-library checks without capture files")
    args = parser.parse_args(argv)
    if args.self_test:
        assert clean_text(" A\r\n B ") == "A\nB"
        assert language_for("单人游戏") == "cjk"
        assert language_for("Single Player 单人游戏") == "mixed"
        assert PLACEHOLDER_RE.search("Zero??")
        assert dedup_key("A  B") == dedup_key("a b")
        print("runtime text harvest self-test: PASS")
        return 0
    if not args.captures or not args.output:
        parser.error("--captures and --output are required unless --self-test is used")
    images = discover_images(args.captures)
    ocr = load_ocr_jsonl(args.ocr_jsonl)
    root = args.captures if args.captures.is_dir() else args.captures.parent
    frame_meta = load_frame_metadata(root)
    frame_metadata_path = root / "frames.jsonl" if (root / "frames.jsonl").exists() else None
    rows = []
    for image in images:
        item = ocr.get(str(image), ocr.get(str(image.resolve()), ocr.get(image.name, {})))
        rel = str(image.relative_to(root)) if root.is_dir() else image.name
        rows.append(build_row(image, root, item, args.tesseract, args.lang,
                              frame_meta.get(rel) or frame_meta.get(image.name),
                              frame_metadata_path))
    write_outputs(rows, args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
