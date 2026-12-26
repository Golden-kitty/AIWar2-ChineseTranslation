# AI War 2 6.018 运行时检查

## 安装状态

- 实际游戏目录：`D:/GamePlatform/Steam/steamapps/common/AI War 2`
- 修正版安装包：`6.018.2`
- 实际写入：776 个文件，其中 745 个 XML 和 31 个附加文件
- 安装记录：`AIW2_ChineseTranslation.install.json`
- 备份目录：`AIW2_ChineseTranslation_Backup/20261226_172834`
- 写入后 739/739 个目标文件匹配修补后 SHA-256

## 启动日志

`PlayerData/ArcenDebugLog.txt` 记录了：

- `1234 Xml Files Parsed`
- `Expansions: 尖塔崛起 (Installed And Enabled!) 天顶星攻势 (Installed And Enabled!) 奈因祖尔深渊 (Installed And Enabled!) 泰坦熔炉 (Installed And Enabled!)`
- 未再出现 `arbitrary_options_display` 或 `Unrequested attribute`
- 最新一次加载时间约 10.6 秒

安装器日志还记录了：`模组智能侦测：命中清单 66/66 个 XMLMods 模组，Steam Workshop 内容目录 0 个`，并写入 739 个文件、跳过 0 个文件。当前游戏目录实际有 83 个 XMLMods 目录，其中 66 个命中清单并获得汉化，清单外目录保持不变。

修正后的安装器自检通过，目标版本为 `6018`，清单包含 776 个文件。自检同时接受英文原文件和已安装的修补文件。

## 界面检查

- 主菜单：按钮、右侧教程面板、Steam 状态和加载信息已显示中文
- Personal Settings：自动保存间隔和保留存档数量显示为 `10`、`3`，范围文本没有重叠
- DLC 状态页面：四个 DLC 均为 `Installed And Enabled!`，名称已显示为“尖塔崛起”“天顶星攻势”“奈因祖尔深渊”“泰坦熔炉”
- Campaign 页面：本体和四个 DLC 关联战役均可显示，四个 DLC 关联标签分别出现 `TSR`、`ZO`、`NA`、`FOT`
- 场景详情卡中的玩家类型、难度、地图和 DLC 元数据已显示中文。当前截图未观察到数字互相覆盖或 `??` 占位符。

截图保存在 `audit/runtime_6018/`。

## 仍需处理

- 本轮运行检查覆盖主菜单、设置、战役、四个 DLC 说明、场景详情和地图设置。尚未完成真实战斗地图 HUD 的全组合视觉审计。
- 静态质量报告仍会列出未进入当前运行场景的 DLL、AssetBundle 或新增 XML 文本。
- 术语表对已扫描的本体和 DLC 已统一，未进入扫描范围的长句仍需要人工审校。

## 结论

修正版已通过启动和四 DLC 加载检查。之前的启动错误已修复。数字重叠和 `??` 在已检查页面中未复现，但不能据此覆盖所有地图和 HUD 场景。Steam 更新或验证后需要重新运行安装器，因为当前包没有注册为 Workshop Mod。

## 状态栏专项复核

- 采用窗口 HWND 定向 `PrintWindow(PW_RENDERFULLCONTENT)` 截图，证据文件为 `C:\Users\Administrator\AppData\Local\Temp\status_current_latest.png`。
- 主菜单底部状态栏显示 `加载：10.9秒 帧率：319`，固定标签和动态数字同时保持可读，没有恢复成英文。
- 本次运行的 `BepInEx/LogOutput.log` 未命中 `Harmony patch failed`、`Exception`、`Error`。追踪器只挂在状态栏 wrapper，避免全局文本 setter 带来的帧率损耗。
- 这项验证覆盖的是新编译 DLL 直接部署到游戏目录的冷启动。安装器重装后的最终复核仍需以最终 EXE 内嵌 DLL 的哈希为准。

## final21 安装器冷启动

- final21 安装器实际写入 776 个文件，模组智能侦测命中清单 66/66，跳过 0 个文件。安装后游戏 DLL SHA-256 为 `C98595A678D8964818DCB4688546042D01102FAD6BC76C1929AC2EE0F8B26706`。
- 最终窗口定向截图证据为 `C:\Users\Administrator\AppData\Local\Temp\status_final21_unrestricted.png`，SHA-256 `E23EB8A3AB8F1DDF5029ADEAC9CD38268C016CF62670FB32C8512B53F8ED32AC`。底部显示 `加载：11.3秒 帧率：360`，第二次采样显示 349，固定标签和动态数字保持中文。
- 该截图是在 `PlayerData/graphicssettings.graphics` 的 `UseUnrestricteUIUpdateSpeeds="true"` 下采集。设为 `false` 的对照截图为 `status_final21_installed.png`，底部约 31–32 FPS，说明低值来自游戏设置而非 DLL 全局文本拦截。
