#!/usr/bin/env python3
"""AI War 2 unattended runtime text coverage harness.

The harness deliberately separates input from capture. Input may use Win32
PostMessage, while screenshots always use PID -> HWND -> PrintWindow. This
means a minimized or background window can be captured without relying on the
foreground desktop image.

The game is not patched by this tool. It writes screenshots, a run manifest,
and a worker queue. Candidate rows remain reviewable until another worker
decides whether they are translatable, an internal identifier, a texture, or a
false positive.
"""
from __future__ import annotations

import argparse
import csv
import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import uuid
from collections import Counter, defaultdict
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SCENARIOS = ROOT / "tools" / "runtime_automation" / "scenarios.json"

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WM_MOUSEMOVE = 0x0200
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_MOUSEWHEEL = 0x020A
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
MK_LBUTTON = 0x0001
VK_ESCAPE = 0x1B
VK_RETURN = 0x0D
VK_SPACE = 0x20


class RECT(ctypes.Structure):
    _fields_ = [("left", wintypes.LONG), ("top", wintypes.LONG),
                ("right", wintypes.LONG), ("bottom", wintypes.LONG)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", wintypes.ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", wintypes.ULONG_PTR)]


class INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", INPUT_UNION)]


MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_WHEEL = 0x0800
KEYEVENTF_KEYUP = 0x0002


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def enum_windows_for_pid(pid: int) -> list[int]:
    result: list[int] = []
    CALLBACK = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)

    def callback(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindow(hwnd):
            result.append(int(hwnd))
        return True

    user32.EnumWindows(CALLBACK(callback), 0)
    return result


def window_title(hwnd: int) -> str:
    length = user32.GetWindowTextLengthW(hwnd)
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value


def find_target(pid: int | None, process_name: str | None) -> tuple[int, int, str]:
    if pid is None:
        if not process_name:
            process_name = "AIWar2"
        import subprocess as _sp
        query = _sp.check_output(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-Process -Name '{process_name}' -ErrorAction Stop | Select-Object -First 1).Id"],
            text=True,
        ).strip()
        pid = int(query)
    windows = enum_windows_for_pid(pid)
    if not windows:
        raise RuntimeError(f"PID {pid} 没有可捕获的窗口句柄")
    preferred = [h for h in windows if window_title(h) == "AIWar2"]
    hwnd = preferred[0] if preferred else windows[0]
    return pid, hwnd, window_title(hwnd)


def window_info(pid: int, hwnd: int) -> dict:
    rect = RECT()
    ok = bool(user32.GetWindowRect(hwnd, ctypes.byref(rect)))
    return {
        "pid": pid,
        "hwnd": hwnd,
        "title": window_title(hwnd),
        "visible": bool(user32.IsWindowVisible(hwnd)),
        "minimized": bool(user32.IsIconic(hwnd)),
        "responding": True,
        "rect": {
            "left": rect.left, "top": rect.top,
            "right": rect.right, "bottom": rect.bottom,
            "width": rect.right - rect.left, "height": rect.bottom - rect.top,
        } if ok else None,
    }


def capture_printwindow(hwnd: int, out: Path) -> dict:
    """Capture the target HWND with PrintWindow and save a 32-bit BGRA PNG.

    Pillow is intentionally optional. When it is absent, the function reports
    a clear dependency error instead of silently returning a blank image.
    """
    try:
        from PIL import Image
    except ImportError as exc:
        raise RuntimeError("截图需要 Pillow，请运行 python -m pip install Pillow") from exc

    rect = RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise ctypes.WinError()
    width = rect.right - rect.left
    height = rect.bottom - rect.top
    if width <= 0 or height <= 0:
        raise RuntimeError(f"窗口区域无效 {width}x{height}")

    hdc_window = user32.GetWindowDC(hwnd)
    hdc_mem = user32.CreateCompatibleDC(hdc_window)
    hbmp = user32.CreateCompatibleBitmap(hdc_window, width, height)
    if not hdc_window or not hdc_mem or not hbmp:
        raise ctypes.WinError()
    old = user32.SelectObject(hdc_mem, hbmp)
    try:
        ok = bool(user32.PrintWindow(hwnd, hdc_mem, 2))
        # DIB extraction is more reliable than BitBlt for background windows.
        bmi = BITMAPINFO()
        bmi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bmi.bmiHeader.biWidth = width
        bmi.bmiHeader.biHeight = -height
        bmi.bmiHeader.biPlanes = 1
        bmi.bmiHeader.biBitCount = 32
        bmi.bmiHeader.biCompression = 0
        raw = ctypes.create_string_buffer(width * height * 4)
        copied = user32.GetDIBits(hdc_mem, hbmp, 0, height, raw, ctypes.byref(bmi), 0)
        if copied != height:
            raise RuntimeError(f"GetDIBits 失败，返回 {copied}/{height}")
        out.parent.mkdir(parents=True, exist_ok=True)
        Image.frombuffer("RGBA", (width, height), raw, "raw", "BGRA", 0, 1).save(out)
    finally:
        user32.SelectObject(hdc_mem, old)
        user32.DeleteObject(hbmp)
        user32.DeleteDC(hdc_mem)
        user32.ReleaseDC(hwnd, hdc_window)
    return {"print_window": ok, "width": width, "height": height,
            "sha256": sha256(out), "path": str(out)}


def client_point(hwnd: int, x_ratio: float, y_ratio: float) -> tuple[int, int]:
    rect = RECT()
    user32.GetClientRect(hwnd, ctypes.byref(rect))
    width, height = rect.right - rect.left, rect.bottom - rect.top
    return int(width * x_ratio), int(height * y_ratio)


def post_click(hwnd: int, x: int, y: int) -> None:
    lparam = (y << 16) | (x & 0xFFFF)
    user32.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lparam)
    user32.PostMessageW(hwnd, WM_LBUTTONDOWN, MK_LBUTTON, lparam)
    user32.PostMessageW(hwnd, WM_LBUTTONUP, 0, lparam)


def post_key(hwnd: int, key: int) -> None:
    user32.PostMessageW(hwnd, WM_KEYDOWN, key, 0)
    user32.PostMessageW(hwnd, WM_KEYUP, key, 0)


def post_scroll(hwnd: int, x: int, y: int, clicks: int) -> None:
    lparam = (y << 16) | (x & 0xFFFF)
    delta = ctypes.c_short(clicks * 120).value
    wparam = (delta << 16)
    user32.PostMessageW(hwnd, WM_MOUSEMOVE, 0, lparam)
    user32.PostMessageW(hwnd, WM_MOUSEWHEEL, wparam, lparam)


def sendinput_point(hwnd: int, x: int, y: int) -> tuple[int, int]:
    point = POINT(x, y)
    if not user32.ClientToScreen(hwnd, ctypes.byref(point)):
        raise ctypes.WinError()
    return int(point.x), int(point.y)


def sendinput_mouse(hwnd: int, x: int, y: int, flags: int, data: int = 0) -> None:
    sx, sy = sendinput_point(hwnd, x, y)
    screen_w = user32.GetSystemMetrics(0)
    screen_h = user32.GetSystemMetrics(1)
    mx = int(sx * 65535 / max(1, screen_w - 1))
    my = int(sy * 65535 / max(1, screen_h - 1))
    item = INPUT(type=0, mi=MOUSEINPUT(mx, my, data, flags | MOUSEEVENTF_MOVE, 0, 0))
    if user32.SendInput(1, ctypes.byref(item), ctypes.sizeof(INPUT)) != 1:
        raise ctypes.WinError()


def sendinput_click(hwnd: int, x: int, y: int) -> None:
    user32.SetForegroundWindow(hwnd)
    sendinput_mouse(hwnd, x, y, MOUSEEVENTF_LEFTDOWN)
    sendinput_mouse(hwnd, x, y, MOUSEEVENTF_LEFTUP)


def sendinput_scroll(hwnd: int, x: int, y: int, clicks: int) -> None:
    user32.SetForegroundWindow(hwnd)
    sendinput_mouse(hwnd, x, y, MOUSEEVENTF_WHEEL, int(clicks) * 120)


def sendinput_key(hwnd: int, key: int) -> None:
    user32.SetForegroundWindow(hwnd)
    down = INPUT(type=1, ki=KEYBDINPUT(key, 0, 0, 0, 0))
    up = INPUT(type=1, ki=KEYBDINPUT(key, 0, KEYEVENTF_KEYUP, 0, 0))
    if user32.SendInput(2, (INPUT * 2)(down, up), ctypes.sizeof(INPUT)) != 2:
        raise ctypes.WinError()


def read_runtime_capture(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8-sig", errors="replace") as fh:
        reader = csv.reader(fh, delimiter="\t")
        for row in reader:
            if not row or row[0].startswith("#") or len(row) < 4:
                continue
            try:
                count = int(row[0])
            except ValueError:
                count = 1
            rows.append({"count": count, "src": row[1], "caller": row[2], "text": row[3]})
    return rows


def normalize_text(text: str) -> str:
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def classify_text(text: str) -> tuple[str, str, int]:
    plain = normalize_text(text)
    has_latin = bool(re.search(r"[A-Za-z]", plain))
    has_cjk = bool(re.search(r"[\u3400-\u9fff]", plain))
    placeholder = bool(re.search(r"\?{2,}|\ufffd", plain))
    dynamic = bool(re.search(r"\b(?:FPS|Load|Time|Date|\d{1,3}[,.]\d{3})\b", plain, re.I))
    if placeholder:
        return "placeholder", "疑似占位符或乱码", 100
    if has_latin and has_cjk:
        return "mixed", "中英混排，需人工判断", 80
    if has_latin:
        return ("dynamic_english" if dynamic else "english"), "包含拉丁字符", 70 if dynamic else 90
    if has_cjk:
        return "translated", "已含中文", 0
    return "other", "无拉丁或中文字符", 10


def find_ocr() -> str | None:
    return shutil.which("tesseract") or shutil.which("tesseract.exe")


def ocr_image(path: Path, lang: str = "eng") -> tuple[str, str]:
    exe = find_ocr()
    if not exe:
        return "", "NOT_AVAILABLE"
    cmd = [exe, str(path), "stdout", "--psm", "6", "-l", lang]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode:
        return "", f"ERROR_{proc.returncode}"
    return proc.stdout.strip(), "OK"


def append_tsv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["candidate_id", "run_id", "step_id", "source", "screenshot",
              "pid", "hwnd", "count", "text", "normalized_text", "language",
              "priority", "status", "reason", "caller", "first_seen_utc"]
    new = not path.exists()
    with path.open("a", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        if new:
            writer.writeheader()
        writer.writerows(rows)


def capture_with_sidecar(hwnd: int, image: Path, *, run_id: str, step_id: str,
                         pid: int, title: str, action_path: str) -> dict:
    cap = capture_printwindow(hwnd, image)
    sidecar = image.with_suffix(image.suffix + ".json")
    sidecar.write_text(json.dumps({
        "capture_id": image.stem,
        "image": str(image),
        "pid": pid,
        "hwnd": hwnd,
        "window_title": title,
        "state": step_id,
        "state_id": f"{run_id}:{step_id}",
        "action_path": action_path,
        "timestamp": utc_now(),
        "ocr_status": "NOT_RUN",
        **cap,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    cap["metadata_path"] = str(sidecar)
    return cap


def run_capture(args: argparse.Namespace) -> int:
    scenario = json.loads(Path(args.scenario).read_text(encoding="utf-8")) if args.scenario else {"name": "manual", "actions": []}
    if args.dry_run:
        target = None
        try:
            pid, hwnd, title = find_target(args.pid, args.process)
            target = window_info(pid, hwnd)
        except Exception as exc:
            target = {"unavailable": f"{type(exc).__name__}: {exc}"}
        print(json.dumps({"target": target, "scenario": scenario.get("name", "unnamed"),
                          "actions": len(scenario.get("actions", [])), "dry_run": True},
                         ensure_ascii=False, indent=2))
        return 0
    pid, hwnd, title = find_target(args.pid, args.process)
    out_root = Path(args.output).resolve()
    run_id = args.run_id or datetime.now().strftime("%Y%m%d_%H%M%S") + "_" + uuid.uuid4().hex[:8]
    run_dir = out_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    info = window_info(pid, hwnd)
    runtime_path = Path(args.runtime_capture) if args.runtime_capture else None
    before = {r["text"] for r in read_runtime_capture(runtime_path)} if runtime_path else set()
    manifest = {"run_id": run_id, "started_utc": utc_now(), "target": info,
                "input_mode": args.input_mode, "ocr_engine": find_ocr() or "NOT_AVAILABLE",
                "steps": [], "errors": []}
    actions = scenario.get("actions", [])

    for index, action in enumerate(actions, 1):
        step_id = action.get("id", f"step_{index:03d}")
        started = utc_now()
        result = {"step_id": step_id, "action": action, "started_utc": started}
        try:
            kind = action.get("type", "capture")
            if kind == "sleep":
                time.sleep(float(action.get("seconds", 1)))
            elif kind == "click":
                x, y = client_point(hwnd, float(action["x"]), float(action["y"]))
                if args.input_mode == "sendinput":
                    sendinput_click(hwnd, x, y)
                else:
                    post_click(hwnd, x, y)
                time.sleep(float(action.get("after", 0.8)))
                result["client_point"] = [x, y]
            elif kind == "scroll":
                x, y = client_point(hwnd, float(action.get("x", .5)), float(action.get("y", .5)))
                clicks = int(action.get("clicks", -5))
                if args.input_mode == "sendinput":
                    sendinput_scroll(hwnd, x, y, clicks)
                else:
                    post_scroll(hwnd, x, y, clicks)
                time.sleep(float(action.get("after", 0.8)))
                result["client_point"] = [x, y]
            elif kind == "key":
                key = int(action.get("vk", VK_ESCAPE))
                if args.input_mode == "sendinput":
                    sendinput_key(hwnd, key)
                else:
                    post_key(hwnd, key)
                time.sleep(float(action.get("after", 0.5)))
            elif kind == "capture":
                image = run_dir / f"{index:03d}_{step_id}.png"
                result.update(capture_with_sidecar(hwnd, image, run_id=run_id, step_id=step_id,
                                                   pid=pid, title=title, action_path=step_id))
                if args.ocr:
                    text, status = ocr_image(image, args.ocr_lang)
                    result["ocr_status"] = status
                    result["ocr_text"] = text
            else:
                raise ValueError(f"未知 action type {kind}")
        except Exception as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"
            manifest["errors"].append(result["error"])
            if args.fail_fast:
                manifest["steps"].append(result)
                break
        result["finished_utc"] = utc_now()
        manifest["steps"].append(result)

        # A capture after each action is the default evidence boundary.
        if kind != "capture" and action.get("capture_after", True):
            image = run_dir / f"{index:03d}_{step_id}_after.png"
            try:
                cap = capture_with_sidecar(hwnd, image, run_id=run_id, step_id=step_id,
                                           pid=pid, title=title, action_path=step_id)
                result.update({"capture": cap})
            except Exception as exc:
                result["capture_error"] = f"{type(exc).__name__}: {exc}"

        if runtime_path:
            now_rows = read_runtime_capture(runtime_path)
            seen = Counter()
            for row in now_rows:
                if row["text"] not in before:
                    seen[row["text"]] += row["count"]
            candidate_rows = []
            screenshot = result.get("capture", {}).get("path", "")
            for text, count in seen.items():
                language, reason, priority = classify_text(text)
                if language in {"translated", "other"}:
                    continue
                candidate_rows.append({
                    "candidate_id": hashlib.sha1(normalize_text(text).encode("utf-8")).hexdigest()[:16],
                    "run_id": run_id, "step_id": step_id, "source": "captured_en.tsv",
                    "screenshot": screenshot, "pid": pid, "hwnd": hwnd, "count": count,
                    "text": text, "normalized_text": normalize_text(text), "language": language,
                    "priority": priority, "status": "Needs More Evidence",
                    "reason": reason, "caller": next((r["caller"] for r in now_rows if r["text"] == text), ""),
                    "first_seen_utc": utc_now(),
                })
            append_tsv(run_dir / "runtime_candidates.tsv", candidate_rows)
            before = {r["text"] for r in now_rows}

    manifest["finished_utc"] = utc_now()
    manifest["scenario"] = scenario.get("name", "unnamed")
    manifest["git_head"] = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    (run_dir / "run_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"run_id": run_id, "run_dir": str(run_dir), "steps": len(manifest["steps"]),
                      "errors": len(manifest["errors"]), "ocr": manifest["ocr_engine"]}, ensure_ascii=False))
    return 1 if manifest["errors"] and args.fail_on_error else 0


def aggregate(args: argparse.Namespace) -> int:
    root = Path(args.input).resolve()
    out = Path(args.output).resolve()
    files = sorted(root.rglob("runtime_candidates.tsv"))
    rows: dict[str, dict] = {}
    for path in files:
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh, delimiter="\t"):
                key = row.get("candidate_id") or hashlib.sha1(row.get("normalized_text", "").encode()).hexdigest()[:16]
                if key not in rows:
                    rows[key] = row
                else:
                    rows[key]["count"] = str(int(rows[key].get("count", 0)) + int(row.get("count", 0)))
                    if not rows[key].get("screenshot"):
                        rows[key]["screenshot"] = row.get("screenshot", "")
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["candidate_id", "run_id", "step_id", "source", "screenshot", "pid", "hwnd",
              "count", "text", "normalized_text", "language", "priority", "status", "reason", "caller", "first_seen_utc"]
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, delimiter="\t", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows.values(), key=lambda r: (-int(r.get("priority", 0)), r.get("normalized_text", ""))))
    print(json.dumps({"input_runs": len(files), "unique_candidates": len(rows), "output": str(out)}, ensure_ascii=False))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="PID 定向截图和运行时文本覆盖采集器")
    sub = ap.add_subparsers(dest="command", required=True)
    cap = sub.add_parser("run", help="按场景执行点击、截图和运行时文本采集")
    cap.add_argument("--pid", type=int)
    cap.add_argument("--process", default="AIWar2")
    cap.add_argument("--scenario", type=Path, default=DEFAULT_SCENARIOS)
    cap.add_argument("--runtime-capture", type=Path)
    cap.add_argument("--output", type=Path, default=ROOT / "audit" / "runtime_runs")
    cap.add_argument("--run-id")
    cap.add_argument("--input-mode", choices=["postmessage", "sendinput"], default="postmessage")
    cap.add_argument("--ocr", action="store_true")
    cap.add_argument("--ocr-lang", default="eng")
    cap.add_argument("--dry-run", action="store_true")
    cap.add_argument("--fail-fast", action="store_true")
    cap.add_argument("--fail-on-error", action="store_true")
    agg = sub.add_parser("aggregate", help="合并多次运行候选为一个 TSV")
    agg.add_argument("--input", type=Path, default=ROOT / "audit" / "runtime_runs")
    agg.add_argument("--output", type=Path, default=ROOT / "audit" / "runtime_candidates.tsv")
    args = ap.parse_args()
    return run_capture(args) if args.command == "run" else aggregate(args)


if __name__ == "__main__":
    raise SystemExit(main())
