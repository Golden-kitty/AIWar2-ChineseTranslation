# Runtime text harvest contract

`aggregate_runtime_text.py` is the merge point between PID screenshots and the
review/fix worker. It does not make translation decisions. It preserves every
capture and marks rows for review.

## Capture layout

The PID capture worker writes an image and an optional sidecar with the same
basename.

```text
captures/
  000001_main_menu.png
  000001_main_menu.png.json
```

The sidecar is UTF-8 JSON. These keys are recognised.

```json
{
  "capture_id": "000001-main-menu",
  "pid": 39996,
  "hwnd": 1710390,
  "window_title": "AIWar2",
  "state": "main_menu",
  "action_path": "main",
  "timestamp": "2026-12-30T09:20:00Z"
}
```

## OCR worker contract

The OCR worker writes one JSON object per line. `image` or `image_path` may be
absolute or relative to the OCR file. The aggregator matches both the exact
path and the image filename.

```json
{"image":"000001_main_menu.png","text":"Single Player","confidence":0.98,"ocr_engine":"windows-media-ocr","ocr_status":"OK"}
```

The worker may add `review_status`, `reviewer`, `decision`, and `notes`. Rows
without OCR output remain `ocr_status=NOT_RUN` and `review_status=pending`.

## Run

```powershell
python tools/aggregate_runtime_text.py `
  --captures audit/runtime_captures `
  --ocr-jsonl audit/runtime_ocr.jsonl `
  --output audit/runtime_text
```

This writes four files with the same basename.

- `.jsonl` keeps Unicode and one complete object per line for workers.
- `.csv` is convenient for spreadsheet review.
- `.tsv` preserves tabs more safely for translation tools.
- `.md` gives counts and review backlog size.

## Review priority

Rows with `ocr_status=ERROR`, `has_placeholder=1`, or `language=latin` should be
reviewed first. `language=mixed` is retained because mixed labels often expose
partial translations. `text_key` is a stable SHA-256 prefix of normalized text
and lets a worker review the same visible string once while retaining every
image path as evidence. `dedup_key` additionally incorporates `state_id` and
`screen_hash` when present, so the worker can distinguish the same text rendered
in different screens.

The aggregator intentionally does not label every English token as an error.
Proper names, texture text, IDs, and debug output require a worker decision.
