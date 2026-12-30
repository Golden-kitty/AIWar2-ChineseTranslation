# PID 定向 UI 自动化采集

`pid_ui_capture.py` 用进程 ID 找到 AI War 2 的顶层窗口，调用
`PrintWindow(PW_RENDERFULLCONTENT)` 捕获窗口内容。采集过程不需要窗口处于前台，
不会依赖桌面截图，也不会把其他应用的窗口混入结果。

## 输出内容

每次运行会生成一个独立目录，默认包含以下文件。

| 文件 | 用途 |
|---|---|
| `target.json` | PID、HWND、标题、可见性、最小化状态和窗口区域 |
| `frames.jsonl` | 每一帧的捕获返回值、尺寸、SHA-256、步骤 ID 和 OCR 状态 |
| `screenshots/*.png` | 按步骤命名的原始截图 |
| `live_text.csv` | OCR 识别出的每个文本片段、置信度和坐标 |
| `candidate_summary.csv` | 去重后的英文、`??`、替换字符候选，交给审核 worker |
| `run_summary.json` | 总帧数、候选数量、结束时间和输出路径 |
| `events.jsonl` | flow 模式下发送的点击和按键，以及 PostMessage 返回值 |

## 安装 OCR

截图本身只需要 Pillow。要把图片转成文本，需要安装 Tesseract，并准备
`chi_sim` 和 `eng` 语言包。脚本找不到 Tesseract 时不会中断，会把 OCR 状态写成
`unavailable`，截图和窗口元数据仍然保留。

```powershell
python -m pip install pillow
tesseract --list-langs
```

## 连续截图

```powershell
python tools/pid_ui_capture.py capture `
  --pid 39996 `
  --count 120 `
  --interval-ms 500 `
  --ocr auto `
  --out audit/nightly_capture
```

也可以使用进程名。PID 优先，因为它避免同名进程误选。

```powershell
python tools/pid_ui_capture.py capture --process AIWar2 --count 1 --out audit/pid_smoke
```

## 点击和按键流程

`flow` 模式读取 JSON manifest。点击坐标以目标窗口客户区左上角为原点，默认使用
`PostMessage` 投递到目标 HWND，因此不会切换前台。每一步默认截图，可用
`"capture": false` 关闭。

```powershell
Copy-Item tools/pid_ui_flow.sample.json audit/nightly_flow.json
python tools/pid_ui_capture.py flow `
  --pid 39996 `
  --manifest audit/nightly_flow.json `
  --ocr auto `
  --out audit/nightly_flow
```

manifest 的最小结构如下。

```json
{
  "steps": [
    {"id": "main_menu", "wait_ms": 1000, "capture": true},
    {"id": "single_player", "click": {"x": 250, "y": 980}, "wait_ms": 1500},
    {"id": "back", "key": "ESC", "wait_ms": 1000}
  ]
}
```

## 交给审核 worker 的闭环

1. 运行 `flow` 覆盖一个面板或一个 DLC 路径。
2. worker 读取 `candidate_summary.csv`，按 `category` 和截图核对是否是真正的可见文本。
3. 已确认的漏项写入项目翻译表或运行时规则，然后重新构建汉化包。
4. 重新运行相同 manifest。用 `normalized` 字段比对前后候选，保留仍然出现的项。
5. 当候选为空时，再结合静态 XML 扫描、日志和安装包自测作为发布门槛。

## 证据边界

- `PrintWindow=True` 只证明窗口捕获成功，不能证明所有界面已经打开。
- OCR 是候选生成器，不能自动判断专名、纹理文字、调试文本或合法英文。
- 未被流程点击到的面板不会出现在 `live_text.csv`。应维护覆盖清单，逐个加入 manifest。
- 游戏在失焦时可能主动降低自己的 FPS。截图方法不把窗口置前，因此截图中的 FPS
  不能单独作为性能结论。
