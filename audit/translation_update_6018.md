# 6.018 汉化更新与安装器审计

## 输入

- 游戏版本：`6018_Translations`
- `GameData/Configuration/GameVersion/KDL_GameVersions.xml`
  - SHA-256 `22B517BF5EF561AD72D541953C44AB0F4C44219D138201C0563E491EC31B328E`
- `GameData/ReferenceTranslation/AIWar2Text.xml`
  - SHA-256 `BA5DF2BDE06144F32274A52C87E1B0ECBDF8067BCF00058B02ACBEABB407F2EA`
- 上游译文提交：`e8556696c07899435f315b06c5989061f9590edf`

## 构建结果（6.018.2）

命令使用 `AIW2_GAME_ROOT` 指向当前英文游戏目录，然后运行 `tools/localize_xml.py build`。

| 区域 | Payload XML 文件 |
| --- | ---: |
| GameData | 175 |
| Expansions | 236 |
| XMLMods | 332 |
| XML 合计 | 745 |
| 附加文件 | 31 |
| Payload 合计 | 776 |

- 未命中文本：静态报告保留当前扫描未命中的英文
- 因代码比较而保留英文：1,369 处
- 新增选项显示名：0 处。6.018 不接受 `arbitrary_options_display` 属性
- 日期转换：891 处
- XML 解析失败：0

安装包清单包含 739 个输出文件，并为每个文件记录原始和修补后 SHA-256。目标文件哈希不等于原始值时，安装器会跳过该文件。

## 安装器验证

- `Payload.zip`：776 个条目，其中 745 个 XML 和 31 个附加文件
- `AIWar2_ChineseTranslation_Installer.exe`：自包含 `win-x64` 单文件，版本 6.018.2
- `--self-test`：目标版本 `6018`，清单包含 776 个文件，失败数为 0
- 最终 EXE SHA-256 `C331BB43EF069926C24662D4DFAB889A91D9A7369C48C97939D118BF74FA59B6`
- 最终 Payload SHA-256 `C33C75891325B817802D0E3691466E8CE491EC1ABCD8F9AFF6520EC6ABDFF6F1`
- `PackageManifest.json` SHA-256 `5EC0D8D39122067FE09EC1DC954F0D68BF6AA3F2884A297F51ED8A1E90444936`
- Manifest source commit `22502e8ff13dd093073ef283b5e0d0fca4a42fed`

## 模组智能侦测

- 译文清单：66 个有实际汉化文件的 `XMLMods` 目录
- 当前实际目录：83 个 `XMLMods` 目录
- 最新安装命中：66/66 个清单模组，写入模组译文文件；清单外的 17 个目录没有被修改
- Steam Workshop 检测：当前机器没有 `appworkshop_573410.acf`，`steamapps/workshop/content/573410` 数量为 0
- 由于当前没有可验证的 Workshop 数字 ID 到 `XMLMods` 目录映射，安装器只同步已安装且命中清单的游戏目录模组，不把未知 Workshop 内容直接覆盖

## 证据边界

本轮完成了版本检查、清单哈希检查、Payload 完整性检查、XML 解析检查和 EXE 自检。旧版包曾在运行时触发 `arbitrary_options_display` 未知属性，已移除该属性并重新安装。修正版启动日志显示本体和四个 DLC 均为 `Installed And Enabled!`，并已检查主菜单、设置、战役、四个 DLC 说明、场景详情和地图设置。真实战斗地图 HUD 仍未逐项覆盖。与 6.018 不匹配的旧版 DLL、AssetBundle 和字体补丁没有放进安装器。

## 状态栏补丁打包校验

- 当前插件源代码构建成功，`WorldTMPFontPatch.dll` SHA-256 为 `C98595A678D8964818DCB4688546042D01102FAD6BC76C1929AC2EE0F8B26706`。
- `Payload.zip` 已重新生成并包含同一 DLL。安装器发布后还要复核 EXE 内嵌 Payload、Payload 条目和安装后文件三者哈希一致。
- 全量静态扫描报告见 `audit/ui_scan_6018.md`。扫描结果用于主动发现英文候选，不能替代逐场景运行验证，也不能把 6567 条候选直接表述为 6567 条确定漏译。

## final21 发布物哈希

- `AIWar2_ChineseTranslation_Installer.exe` SHA-256 `66A297D2FBFE2D7B03956EF022B8624CA3FA325CEFD377E29B78E3AB3961045C`，文件位于 `dist/installer-v60182-final21/`。
- `Payload.zip` SHA-256 `AB85AF506EC0867C4DA13E71648ECB004484460046A9CF0B0A1A998022C61A1F`。
- `PackageManifest.json` SHA-256 `5263481CE48DCCCE92353E0A75E45F4EF7F5357664C5E9F1C6B7EBD74C1FF4D0`。
- Payload 条目、仓库插件和安装后插件均为 `C98595A678D8964818DCB4688546042D01102FAD6BC76C1929AC2EE0F8B26706`。
