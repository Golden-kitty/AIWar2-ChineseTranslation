#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PID/HWND 定向截图和交互采集器。

这个工具不依赖窗口在前台。它先由 PID 枚举目标 HWND，再用
PrintWindow(PW_RENDERFULLCONTENT) 把窗口渲染到 PNG。可选的 tesseract OCR
会把每一帧的全部识别文本写入 live_text.csv，同时把包含拉丁字母、?? 或
替换字符的候选聚合到 candidate_summary.csv，供其他 worker 审核。

示例：
    python tools/pid_ui_capture.py capture --pid 39996 --count 1 --out audit/pid_capture
    python tools/pid_ui_capture.py capture --pid 39996 --count 120 --interval-ms 500 \
        --ocr auto --out audit/nightly_capture
    python tools/pid_ui_capture.py flow --pid 39996 --manifest tools/pid_ui_flow.sample.json \
        --out audit/nightly_flow

交互默认使用 PostMessage 发送到目标 HWND，不主动切换前台窗口。若 Unity
界面不接受后台消息，应改用 tools/runtime_automation/runtime_automation.py
的 sendinput 模式。截图部分仍然固定使用 PID→HWND→PrintWindow。
"""

from __future__ import annotations

import argparse
import csv
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple


if os.name != "nt":
    raise SystemExit("pid_ui_capture.py 仅支持 Windows")


PROJECT = Path(__file__).resolve().parents[1]
USER32 = ctypes.WinDLL("user32", use_last_error=True)
GDI32 = ctypes.WinDLL("gdi32", use_last_error=True)
KERNEL32 = ctypes.WinDLL("kernel32", use_last_error=True)

HWND = wintypes.HWND
HDC = wintypes.HDC
HBITMAP = wintypes.HBITMAP
HGDIOBJ = wintypes.HGDIOBJ


class RECT(ctypes.Structure):
    _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                ("right", ctypes.c_long), ("bottom", ctypes.c_long)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", ctypes.c_uint32), ("biWidth", ctypes.c_int32),
                ("biHeight", ctypes.c_int32), ("biPlanes", ctypes.c_uint16),
                ("biBitCount", ctypes.c_uint16), ("biCompression", ctypes.c_uint32),
                ("biSizeImage", ctypes.c_uint32), ("biXPelsPerMeter", ctypes.c_int32),
                ("biYPelsPerMeter", ctypes.c_int32), ("biClrUsed", ctypes.c_uint32),
                ("biClrImportant", ctypes.c_uint32)]


class RGBQUAD(ctypes.Structure):
    _fields_ = [("rgbBlue", ctypes.c_ubyte), ("rgbGreen", ctypes.c_ubyte),
                ("rgbRed", ctypes.c_ubyte), ("rgbReserved", ctypes.c_ubyte)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", RGBQUAD * 1)]


USER32.GetWindowRect.argtypes = [HWND, ctypes.POINTER(RECT)]
USER32.GetWindowRect.restype = wintypes.BOOL
USER32.IsWindowVisible.argtypes = [HWND]
USER32.IsWindowVisible.restype = wintypes.BOOL
USER32.IsIconic.argtypes = [HWND]
USER32.IsIconic.restype = wintypes.BOOL
USER32.GetWindowTextLengthW.argtypes = [HWND]
USER32.GetWindowTextLengthW.restype = ctypes.c_int
USER32.GetWindowTextW.argtypes = [HWND, wintypes.LPWSTR, ctypes.c_int]
USER32.GetWindowTextW.restype = ctypes.c_int
USER32.GetWindowThreadProcessId.argtypes = [HWND, ctypes.POINTER(wintypes.DWORD)]
USER32.GetWindowThreadProcessId.restype = wintypes.DWORD
USER32.GetDC.argtypes = [HWND]
USER32.GetDC.restype = HDC
USER32.ReleaseDC.argtypes = [HWND, HDC]
USER32.ReleaseDC.restype = ctypes.c_int
USER32.PrintWindow.argtypes = [HWND, HDC, wintypes.UINT]
USER32.PrintWindow.restype = wintypes.BOOL
USER32.PostMessageW.argtypes = [HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
USER32.PostMessageW.restype = wintypes.BOOL
USER32.SetForegroundWindow.argtypes = [HWND]
USER32.SetForegroundWindow.restype = wintypes.BOOL
USER32.EnumWindows.restype = wintypes.BOOL

GDI32.CreateCompatibleDC.argtypes = [HDC]
GDI32.CreateCompatibleDC.restype = HDC
GDI32.DeleteDC.argtypes = [HDC]
GDI32.DeleteDC.restype = wintypes.BOOL
GDI32.CreateCompatibleBitmap.argtypes = [HDC, ctypes.c_int, ctypes.c_int]
GDI32.CreateCompatibleBitmap.restype = HBITMAP
GDI32.SelectObject.argtypes = [HDC, HGDIOBJ]
GDI32.SelectObject.restype = HGDIOBJ
GDI32.DeleteObject.argtypes = [HGDIOBJ]
GDI32.DeleteObject.restype = wintypes.BOOL
GDI32.GetDIBits.argtypes = [HDC, HBITMAP, wintypes.UINT, wintypes.UINT,
                            ctypes.c_void_p, ctypes.POINTER(BITMAPINFO), wintypes.UINT]
GDI32.GetDIBits.restype = ctypes.c_int

WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_LBUTTONDOWN = 0x0201
WM_LBUTTONUP = 0x0202
WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
WM_MOUSEMOVE = 0x0200
WM_MOUSEWHEEL = 0x020A
MK_LBUTTON = 0x0001
MK_RBUTTON = 0x0002
PW_RENDERFULLCONTENT = 0x00000002
SRCCOPY = 0x00CC0020
DIB_RGB_COLORS = 0
BI_RGB = 0


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def hwnd_text(hwnd: int) -> str:
    n = USER32.GetWindowTextLengthW(HWND(hwnd))
    buf = ctypes.create_unicode_buffer(n + 1)
    USER32.GetWindowTextW(HWND(hwnd), buf, n + 1)
    return buf.value


def window_rect(hwnd: int) -> Tuple[int, int, int, int]:
    rect = RECT()
    if not USER32.GetWindowRect(HWND(hwnd), ctypes.byref(rect)):
        raise ctypes.WinError(ctypes.get_last_error())
    return rect.left, rect.top, rect.right, rect.bottom


def enum_windows_for_pid(pid: int, include_hidden: bool = False) -> List[Dict[str, Any]]:
    found: List[Dict[str, Any]] = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, HWND, wintypes.LPARAM)

    @callback_type
    def callback(hwnd: int, _lparam: int) -> bool:
        owner_pid = wintypes.DWORD()
        USER32.GetWindowThreadProcessId(HWND(hwnd), ctypes.byref(owner_pid))
        if int(owner_pid.value) != pid:
            return True
        visible = bool(USER32.IsWindowVisible(HWND(hwnd)))
        if not include_hidden and not visible:
            return True
        try:
            left, top, right, bottom = window_rect(hwnd)
        except OSError:
            return True
        found.append({
            "hwnd": int(hwnd),
            "hwnd_hex": hex(int(hwnd)),
            "title": hwnd_text(hwnd),
            "visible": visible,
            "minimized": bool(USER32.IsIconic(HWND(hwnd))),
            "rect": [left, top, right, bottom],
            "width": max(0, right - left),
            "height": max(0, bottom - top),
        })
        return True

    USER32.EnumWindows(callback, 0)
    found.sort(key=lambda x: (x["minimized"], -(x["width"] * x["height"]), x["hwnd"]))
    return found


def process_name(pid: int) -> str:
    # QueryFullProcessImageNameW avoids shelling out to tasklist for PID mode.
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    KERNEL32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    KERNEL32.OpenProcess.restype = wintypes.HANDLE
    KERNEL32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                      wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    KERNEL32.QueryFullProcessImageNameW.restype = wintypes.BOOL
    KERNEL32.CloseHandle.argtypes = [wintypes.HANDLE]
    KERNEL32.CloseHandle.restype = wintypes.BOOL
    handle = KERNEL32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return ""
    try:
        size = wintypes.DWORD(32768)
        buf = ctypes.create_unicode_buffer(size.value)
        if not KERNEL32.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)):
            return ""
        return Path(buf.value).name
    finally:
        KERNEL32.CloseHandle(handle)


def find_pid_by_name(name: str) -> int:
    wanted = name.lower()
    if not wanted.endswith(".exe"):
        wanted += ".exe"
    try:
        rows = subprocess.check_output(["tasklist", "/FO", "CSV", "/NH"], text=True,
                                       encoding="mbcs", errors="replace")
    except (OSError, subprocess.CalledProcessError) as exc:
        raise SystemExit(f"无法按进程名查找 {name}: {exc}")
    for row in csv.reader(rows.splitlines()):
        if len(row) >= 2 and row[0].lower() == wanted:
            return int(row[1])
    raise SystemExit(f"找不到进程 {name}")


def select_target(pid: Optional[int], process: Optional[str], hwnd: Optional[int]) -> Tuple[int, Dict[str, Any]]:
    if hwnd:
        owner = wintypes.DWORD()
        USER32.GetWindowThreadProcessId(HWND(hwnd), ctypes.byref(owner))
        if not owner.value:
            raise SystemExit(f"HWND 无效: {hwnd}")
        pid = int(owner.value)
    if pid is None:
        if not process:
            raise SystemExit("必须提供 --pid、--process 或 --hwnd")
        pid = find_pid_by_name(process)
    windows = enum_windows_for_pid(pid)
    if hwnd:
        windows = [w for w in windows if w["hwnd"] == hwnd]
    if not windows:
        raise SystemExit(f"PID {pid} 没有可见顶层窗口")
    target = windows[0]
    target["pid"] = pid
    target["process_name"] = process_name(pid)
    target["captured_at_utc"] = utc_now()
    return pid, target


def capture_printwindow(hwnd: int, output: Path) -> Tuple[bool, Tuple[int, int]]:
    """用 PrintWindow 捕获后台窗口并保存 PNG，返回成功标记和尺寸。"""
    try:
        from PIL import Image
    except ImportError as exc:
        raise SystemExit("截图需要 Pillow。运行 python -m pip install pillow") from exc

    left, top, right, bottom = window_rect(hwnd)
    width, height = right - left, bottom - top
    if width <= 0 or height <= 0:
        raise RuntimeError(f"窗口尺寸无效: {width}x{height}")
    window_dc = USER32.GetDC(HWND(hwnd))
    if not window_dc:
        raise ctypes.WinError(ctypes.get_last_error())
    mem_dc = None
    bitmap = None
    previous = None
    try:
        mem_dc = GDI32.CreateCompatibleDC(window_dc)
        bitmap = GDI32.CreateCompatibleBitmap(window_dc, width, height)
        if not mem_dc or not bitmap:
            raise ctypes.WinError(ctypes.get_last_error())
        previous = GDI32.SelectObject(mem_dc, bitmap)
        if not USER32.PrintWindow(HWND(hwnd), mem_dc, PW_RENDERFULLCONTENT):
            # PrintWindow 返回 False 时仍可能写入部分内容，因此仍读取并记录失败标志。
            print(f"warning: PrintWindow 返回 False, hwnd={hwnd}", file=sys.stderr)
            ok = False
        else:
            ok = True
        info = BITMAPINFO()
        info.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        info.bmiHeader.biWidth = width
        info.bmiHeader.biHeight = -height  # top-down，避免额外翻转
        info.bmiHeader.biPlanes = 1
        info.bmiHeader.biBitCount = 32
        info.bmiHeader.biCompression = BI_RGB
        raw = (ctypes.c_ubyte * (width * height * 4))()
        rows = GDI32.GetDIBits(mem_dc, bitmap, 0, height, raw, ctypes.byref(info), DIB_RGB_COLORS)
        if rows != height:
            raise RuntimeError(f"GetDIBits 返回 {rows}/{height} 行")
        output.parent.mkdir(parents=True, exist_ok=True)
        image = Image.frombuffer("RGBA", (width, height), bytes(raw), "raw", "BGRA", 0, 1)
        image.convert("RGB").save(output, format="PNG", optimize=False)
        return ok, (width, height)
    finally:
        if previous and mem_dc:
            GDI32.SelectObject(mem_dc, previous)
        if bitmap:
            GDI32.DeleteObject(bitmap)
        if mem_dc:
            GDI32.DeleteDC(mem_dc)
        USER32.ReleaseDC(HWND(hwnd), window_dc)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


LATIN_RE = re.compile(r"[A-Za-z]{2,}")
PLACEHOLDER_RE = re.compile(r"\?{2,}|�|□")


def candidate_category(text: str) -> str:
    latin = bool(LATIN_RE.search(text))
    placeholder = bool(PLACEHOLDER_RE.search(text))
    if latin and placeholder:
        return "latin+placeholder"
    if placeholder:
        return "placeholder"
    if latin:
        return "latin"
    return ""


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower()


def locate_ocr_anchor(rows: List[Dict[str, Any]], target: str) -> Optional[Dict[str, Any]]:
    wanted = normalize_text(target)
    for row in rows:
        if normalize_text(str(row.get("text", ""))) == wanted:
            return row
    for row in rows:
        value = normalize_text(str(row.get("text", "")))
        if wanted and wanted in value:
            return row
    return None


def tesseract_ocr(image: Path, mode: str, lang: str, psm: int) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    if mode == "none":
        return {"status": "disabled", "text": "", "engine": ""}, []
    exe = shutil.which("tesseract")
    if not exe:
        return {"status": "unavailable", "text": "", "engine": "tesseract"}, []
    try:
        proc = subprocess.run([exe, str(image), "stdout", "--psm", str(psm), "-l", lang,
                               "tsv"], capture_output=True, text=True, encoding="utf-8",
                              errors="replace", check=False)
    except OSError as exc:
        return {"status": "error", "text": "", "engine": "tesseract", "error": str(exc)}, []
    if proc.returncode != 0:
        return {"status": "error", "text": "", "engine": "tesseract",
                "error": proc.stderr[-1000:]}, []
    rows: List[Dict[str, Any]] = []
    reader = csv.DictReader(proc.stdout.splitlines(), delimiter="\t")
    for row in reader:
        text = (row.get("text") or "").strip()
        if not text:
            continue
        try:
            conf = float(row.get("conf") or -1)
        except ValueError:
            conf = -1
        item = {"text": text, "confidence": conf,
                "left": int(row.get("left") or 0), "top": int(row.get("top") or 0),
                "width": int(row.get("width") or 0), "height": int(row.get("height") or 0)}
        item["category"] = candidate_category(text)
        rows.append(item)
    plain = " ".join(r["text"] for r in rows)
    return {"status": "ok", "text": plain, "engine": "tesseract", "lang": lang, "psm": psm}, rows


def post_message_click(hwnd: int, x: int, y: int, button: str = "left") -> bool:
    lparam = (y & 0xFFFF) << 16 | (x & 0xFFFF)
    if button == "right":
        down, up, mask = WM_RBUTTONDOWN, WM_RBUTTONUP, MK_RBUTTON
    else:
        down, up, mask = WM_LBUTTONDOWN, WM_LBUTTONUP, MK_LBUTTON
    USER32.PostMessageW(HWND(hwnd), WM_MOUSEMOVE, mask, lparam)
    ok1 = USER32.PostMessageW(HWND(hwnd), down, mask, lparam)
    ok2 = USER32.PostMessageW(HWND(hwnd), up, 0, lparam)
    return bool(ok1 and ok2)


def post_message_scroll(hwnd: int, x: int, y: int, delta: int) -> bool:
    lparam = ((int(y) & 0xFFFF) << 16) | (int(x) & 0xFFFF)
    wparam = (int(delta) & 0xFFFF) << 16
    USER32.PostMessageW(HWND(hwnd), WM_MOUSEMOVE, 0, lparam)
    return bool(USER32.PostMessageW(HWND(hwnd), WM_MOUSEWHEEL, wparam, lparam))


KEYS = {"ESC": 0x1B, "ENTER": 0x0D, "RETURN": 0x0D, "SPACE": 0x20,
        "TAB": 0x09, "LEFT": 0x25, "UP": 0x26, "RIGHT": 0x27, "DOWN": 0x28,
        "BACKSPACE": 0x08, "DELETE": 0x2E}
for _i in range(1, 13):
    KEYS[f"F{_i}"] = 0x6F + _i


def post_message_key(hwnd: int, key: str) -> bool:
    key_u = str(key).upper()
    if len(key_u) == 1:
        vk = ord(key_u)
    else:
        vk = KEYS.get(key_u)
    if vk is None:
        raise ValueError(f"不支持的按键: {key}")
    lparam = 1
    ok1 = USER32.PostMessageW(HWND(hwnd), WM_KEYDOWN, vk, lparam)
    ok2 = USER32.PostMessageW(HWND(hwnd), WM_KEYUP, vk, lparam | (1 << 30) | (1 << 31))
    return bool(ok1 and ok2)


def write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run_capture(args: argparse.Namespace, steps: Optional[Iterable[Dict[str, Any]]] = None) -> Path:
    pid, target = select_target(args.pid, args.process, args.hwnd)
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    (out / "screenshots").mkdir(exist_ok=True)
    write_json(out / "target.json", target)
    metadata_path = out / "frames.jsonl"
    text_rows: List[Dict[str, Any]] = []
    candidates: Dict[str, Dict[str, Any]] = {}
    frame_id = 0
    sequence = list(steps) if steps is not None else None
    if sequence is None:
        sequence = [{"id": "capture", "wait_ms": 0, "capture": True}
                    for _ in range(max(1, args.count))]
    with metadata_path.open("w", encoding="utf-8", newline="\n") as meta:
        for step in sequence:
            wait_ms = int(step.get("wait_ms", args.interval_ms if frame_id else 0))
            if wait_ms > 0:
                time.sleep(wait_ms / 1000.0)
            if step.get("click"):
                click = step["click"]
                success = post_message_click(int(target["hwnd"]), int(click["x"]), int(click["y"]),
                                             str(click.get("button", "left")))
                event = {"at_utc": utc_now(), "type": "click", "step_id": step.get("id"),
                         "x": click["x"], "y": click["y"], "button": click.get("button", "left"),
                         "postmessage_ok": success}
                with (out / "events.jsonl").open("a", encoding="utf-8") as ef:
                    ef.write(json.dumps(event, ensure_ascii=False) + "\n")
            if step.get("click_text"):
                wanted = str(step["click_text"])
                pre_image = out / "screenshots" / f"pre_{step.get('id', 'step')}.png"
                pre_ok, _ = capture_printwindow(int(target["hwnd"]), pre_image)
                pre_ocr, pre_rows = tesseract_ocr(pre_image, "tesseract", args.lang, args.psm)
                anchor = locate_ocr_anchor(pre_rows, wanted)
                if not anchor:
                    raise RuntimeError(f"OCR 未找到点击锚点 {wanted!r}, status={pre_ocr.get('status')}")
                ax = int(anchor.get("left", 0)) + int(anchor.get("width", 0)) // 2
                ay = int(anchor.get("top", 0)) + int(anchor.get("height", 0)) // 2
                success = post_message_click(int(target["hwnd"]), ax, ay, str(step.get("button", "left")))
                event = {"at_utc": utc_now(), "type": "click_text", "step_id": step.get("id"),
                         "target": wanted, "x": ax, "y": ay, "anchor": anchor,
                         "pre_capture": str(pre_image.relative_to(out)), "printwindow_ok": pre_ok,
                         "ocr_status": pre_ocr.get("status"), "postmessage_ok": success}
                with (out / "events.jsonl").open("a", encoding="utf-8") as ef:
                    ef.write(json.dumps(event, ensure_ascii=False) + "\n")
            if step.get("key"):
                success = post_message_key(int(target["hwnd"]), str(step["key"]))
                event = {"at_utc": utc_now(), "type": "key", "step_id": step.get("id"),
                         "key": step["key"], "postmessage_ok": success}
                with (out / "events.jsonl").open("a", encoding="utf-8") as ef:
                    ef.write(json.dumps(event, ensure_ascii=False) + "\n")
            if step.get("scroll"):
                scroll = step["scroll"]
                x = int(scroll.get("x", target["width"] // 2))
                y = int(scroll.get("y", target["height"] // 2))
                delta = int(scroll.get("delta", -720))
                success = post_message_scroll(int(target["hwnd"]), x, y, delta)
                event = {"at_utc": utc_now(), "type": "scroll", "step_id": step.get("id"),
                         "x": x, "y": y, "delta": delta, "postmessage_ok": success}
                with (out / "events.jsonl").open("a", encoding="utf-8") as ef:
                    ef.write(json.dumps(event, ensure_ascii=False) + "\n")
            if not step.get("capture", True):
                continue
            frame_id += 1
            filename = f"frame_{frame_id:05d}_{step.get('id', 'capture')}.png"
            image_path = out / "screenshots" / filename
            ok, (width, height) = capture_printwindow(int(target["hwnd"]), image_path)
            ocr_info, rows = tesseract_ocr(image_path, args.ocr, args.lang, args.psm)
            record = {"frame_id": frame_id, "captured_at_utc": utc_now(), "pid": pid,
                      "hwnd": target["hwnd"], "hwnd_hex": target["hwnd_hex"],
                      "title": target["title"], "process_name": target["process_name"],
                      "minimized": target["minimized"], "visible": target["visible"],
                      "rect": target["rect"], "width": width, "height": height,
                      "printwindow_ok": ok, "image": str(image_path.relative_to(out)),
                      "sha256": sha256_file(image_path), "step_id": step.get("id", "capture"),
                      "ocr": ocr_info}
            meta.write(json.dumps(record, ensure_ascii=False) + "\n")
            meta.flush()
            # 兼容 aggregate_runtime_text.py 的逐图 sidecar 合同。保留完整
            # frames.jsonl 的同时，让后续 worker 可以只扫描 screenshots/。
            sidecar = image_path.with_suffix(image_path.suffix + ".json")
            sidecar.write_text(json.dumps({
                "capture_id": image_path.stem,
                "image": str(image_path),
                "pid": pid,
                "hwnd": target["hwnd"],
                "window_title": target["title"],
                "state": step.get("id", "capture"),
                "state_id": f"{out.name}:{step.get('id', 'capture')}",
                "action_path": step.get("id", "capture"),
                "timestamp": record["captured_at_utc"],
                "ocr_engine": ocr_info.get("engine", "none"),
                "ocr_status": ocr_info.get("status", "NOT_RUN"),
                "printwindow_ok": ok,
                "sha256": record["sha256"],
            }, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            for row in rows:
                row_out = {"frame_id": frame_id, "step_id": step.get("id", "capture"),
                           "image": str(image_path.relative_to(out)), **row}
                text_rows.append(row_out)
                cat = row.get("category") or ""
                if cat:
                    key = normalize_text(row["text"])
                    if not key:
                        continue
                    item = candidates.setdefault(key, {"normalized": key, "text": row["text"],
                                                       "category": cat, "first_frame": frame_id,
                                                       "last_frame": frame_id, "occurrences": 0,
                                                       "images": set()})
                    item["last_frame"] = frame_id
                    item["occurrences"] += 1
                    item["images"].add(str(image_path.relative_to(out)))
    with (out / "live_text.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["frame_id", "step_id", "image", "text", "confidence", "left", "top",
                  "width", "height", "category"]
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(text_rows)
    with (out / "candidate_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        fields = ["normalized", "text", "category", "first_frame", "last_frame",
                  "occurrences", "images"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for item in sorted(candidates.values(), key=lambda x: (x["first_frame"], x["text"])):
            item = dict(item)
            item["images"] = "|".join(sorted(item.pop("images")))
            writer.writerow(item)
    write_json(out / "run_summary.json", {"completed_at_utc": utc_now(), "pid": pid,
                                           "hwnd": target["hwnd"], "frames": frame_id,
                                           "candidate_count": len(candidates),
                                           "ocr_mode": args.ocr, "output": str(out)})
    print(f"完成 {frame_id} 帧，候选 {len(candidates)} 条")
    print(f"输出目录: {out}")
    return out


def load_flow(path: Path) -> List[Dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        steps = data.get("steps", [])
    else:
        steps = data
    if not isinstance(steps, list) or not steps:
        raise SystemExit(f"流程文件没有 steps: {path}")
    for i, step in enumerate(steps, 1):
        if not isinstance(step, dict):
            raise SystemExit(f"流程第 {i} 步不是对象")
        step.setdefault("id", f"step_{i:03d}")
    return steps


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="AI War 2 PID/HWND 后台截图、OCR 和点击流程采集器")
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("capture", "flow"):
        q = sub.add_parser(name, help="capture 连续截图，flow 按 manifest 点击/按键并截图")
        q.add_argument("--pid", type=int)
        q.add_argument("--process", help="进程名，例如 AIWar2")
        q.add_argument("--hwnd", type=int)
        q.add_argument("--out", default="audit/pid_ui_capture")
        q.add_argument("--ocr", choices=("auto", "tesseract", "none"), default="auto")
        q.add_argument("--lang", default="chi_sim+eng")
        q.add_argument("--psm", type=int, default=6)
        q.add_argument("--interval-ms", type=int, default=500)
        q.add_argument("--count", type=int, default=1)
        if name == "flow":
            q.add_argument("--manifest", required=True)
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "capture":
        run_capture(args)
    else:
        steps = load_flow(Path(args.manifest))
        run_capture(args, steps=steps)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
