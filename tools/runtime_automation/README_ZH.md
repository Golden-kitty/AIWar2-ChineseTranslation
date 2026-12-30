# AI War 2 全量运行时文本采集

这个工具用于夜间无人值守的运行时覆盖采集。它不会自动修改汉化文件，输出交给后续 worker 做整理、判断和修复。

## 核心保证

1. 截图通过进程 PID 找到 HWND，再调用 `PrintWindow(PW_RENDERFULLCONTENT)`。不依赖前台桌面截图。
2. 点击使用客户区比例，动作序列在 `scenarios.json` 中配置。
3. 每个动作都会保存截图和 `run_manifest.json`，截图失败会记录错误，不会伪造成功。
4. 游戏已有的 `BepInEx/plugins/ChineseTranslation/captured_en.tsv` 会被增量读取，候选写入 `runtime_candidates.tsv`。
5. 初始状态统一为 `Needs More Evidence`，不会把英文字符串直接自动写进安装包。

## 预演

```powershell
python tools/runtime_automation/runtime_automation.py run `
  --pid 39996 `
  --runtime-capture "D:\GamePlatform\Steam\steamapps\common\AI War 2\BepInEx\plugins\ChineseTranslation\captured_en.tsv" `
  --dry-run
```

## 夜间采集

```powershell
python tools/runtime_automation/runtime_automation.py run `
  --process AIWar2 `
  --runtime-capture "D:\GamePlatform\Steam\steamapps\common\AI War 2\BepInEx\plugins\ChineseTranslation\captured_en.tsv" `
  --output audit/runtime_runs `
  --fail-on-error
```

若必须使用真实输入而不是 `PostMessage`，再明确指定 `--input-mode sendinput`。截图路径仍然走 PID→HWND，不会因为输入模式改变截图证据链。

## 汇总给 worker

```powershell
python tools/runtime_automation/runtime_automation.py aggregate `
  --input audit/runtime_runs `
  --output audit/runtime_candidates.tsv
```

表格字段包括 `candidate_id`、运行步骤、截图路径、PID/HWND、原文、标准化文本、语言分类、优先级、调用方和审核状态。worker 可以按 `candidate_id` 去重，并把 `status` 更新为 `translated`、`keep_english`、`texture`、`internal_id` 或 `blocked`。

## OCR

如果系统安装了 `tesseract.exe`，增加 `--ocr --ocr-lang eng` 会把截图 OCR 写入步骤日志。没有 OCR 引擎时，脚本仍然使用游戏内 `captured_en.tsv`，并把 OCR 状态记录为 `NOT_AVAILABLE`，不会把“没有 OCR”误报成“没有漏项”。

## 覆盖边界

`scenarios.json` 是可扩展种子，不应被视为已经证明覆盖了所有游戏状态。要达到全量闭环，worker 需要继续补充战役、DLC、滚动列表、装载/保存、模组界面、多人大厅和游戏内 HUD 的场景，并以 `run_manifest.json` 和截图证据逐项确认。
