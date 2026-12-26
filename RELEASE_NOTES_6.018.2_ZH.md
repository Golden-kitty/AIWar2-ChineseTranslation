# AI War 2 简体中文汉化 v6.018.2

## 本次交付

- 目标版本为 `6.018`，Payload 包含 776 个文件，其中 745 个 XML 和 31 个附加文件。
- 运行时插件按稳定句式处理菜单、设置、战役、DLC 说明和场景详情中的混合中英文。
- 已处理 `???` 占位符、数字范围文本、Steam 状态和地图设置标签。
- 安装器按清单对已安装且命中的 XMLMods 模组同步汉化。

## 模组智能侦测

- 清单包含 66 个有实际译文文件的 `XMLMods` 模组。
- 安装时只同步游戏目录中已经存在、且命中清单的模组目录。
- 当前实机验证命中 66/66 个清单模组，清单外模组未修改。
- 安装器会报告 Steam Workshop 内容目录数量。当前验证机器没有 `appworkshop_573410.acf`，Workshop 目录数量为 0，因此没有把未知 Workshop 数字目录当作已确认模组覆盖。

## 验证

- 安装器自检通过，目标版本为 `6018`，Payload 清单为 776 个文件。
- 本体和四个 DLC 均显示为 `Installed And Enabled!`。
- 已检查主菜单、个人设置、战役列表、四个 DLC 说明、场景详情和地图设置。
- 最终复核未观察到 `??` 占位符，也未在已检查页面复现数字重叠。

## 已知边界

- 地图名、AI 类型名、DLC 代码和背景宣传牌纹理中的部分英文属于原游戏专有内容。
- 真实战斗地图 HUD 的所有单位名称、资源栏和数字组合仍需要更多场景覆盖。
- 未进入运行时或 XML 扫描范围的长句仍可能存在术语漂移，详见 `audit/terminology_glossary_6018.md`。
- Steam 更新或验证会恢复覆盖文件。当前包未注册为 Workshop Mod，完成后需要重新运行安装器。
- 上游公开仓库没有明确声明再分发许可证，发布前应确认译文作者的许可。

## 动态状态栏修复

- `Logged into Steam as <用户>`、`Last Updated`、`Load: 10.9s FPS: 319` 等动态文本现在分别显示为 `已登录 Steam：<用户>`、`最后更新`、`加载：10.9秒 帧率：319`。
- `Campaigns are grouped quick starts...`、`Harder Quick Starts...` 等混合句在通用子串替换前先按整句处理，避免再次生成“战役 are grouped quick次开始”一类结果。
- 状态栏只保留单个 wrapper 追踪器，移除了高频全局 TMP setter hook。初次直接部署截图达到约 319 FPS，final21 安装器重装并启用不受限制的 UI 更新后达到 349–360 FPS，日志没有 Harmony patch 失败或异常。
- 新增 `tools/scan_ui_coverage.py`。当前静态扫描到 1361 个 XML、 0 个解析错误、 6567 条含拉丁字母的 `game_text text` 候选和 15154 条可见属性候选。这些是审计候选数，不等于已确认未翻译数量。

## 性能验证边界

- final21 安装器重装后，窗口定向截图在 `UseUnrestricteUIUpdateSpeeds=true` 下显示 349–360 FPS。将该游戏选项设为 `false` 会回到约 31–32 FPS，这是游戏自己的 UI 更新频率限制，不是汉化 DLL 的全局 hook 开销。
- 安装器不改写 `PlayerData/graphicssettings.graphics`，避免替用户强制改变性能偏好。发布包的性能结论必须同时记录该设置值。
