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
| XML 合计 | 744 |
| 附加文件 | 31 |
| Payload 合计 | 775 |

- 未命中文本：静态报告保留当前扫描未命中的英文
- 因代码比较而保留英文：1,369 处
- 新增选项显示名：0 处。6.018 不接受 `arbitrary_options_display` 属性
- 日期转换：891 处
- XML 解析失败：0

安装包清单包含 739 个输出文件，并为每个文件记录原始和修补后 SHA-256。目标文件哈希不等于原始值时，安装器会跳过该文件。

## 安装器验证

- `Payload.zip`：775 个条目，其中 744 个 XML 和 31 个附加文件
- `AIWar2_ChineseTranslation_Installer.exe`：自包含 `win-x64` 单文件，版本 6.018.2
- `--self-test`：目标版本 `6018`，清单包含 773 个文件，失败数为 0
- 最终 EXE SHA-256 `B5A3C60740C5546B7397FE9921836C50000F1849CEE744FDE527157D3B9A34E3`
- 最终 Payload SHA-256 `EE056F80B6518E104321CCB67B4B50A2DB8510672D6DC2BA13FE4C30B5E39911`
- `PackageManifest.json` SHA-256 `80A7686658E2AFD8F1D49894D6F0EB8FD6A844CAB574C43881A8855651FF65D8`
- Manifest source commit `61e5b7d3b02a14b689c1ac6afaba4dea4587e9cc`

## 模组智能侦测

- 译文清单：66 个有实际汉化文件的 `XMLMods` 目录
- 当前实际目录：83 个 `XMLMods` 目录
- 最新安装命中：66/66 个清单模组，写入模组译文文件；清单外的 17 个目录没有被修改
- Steam Workshop 检测：当前机器没有 `appworkshop_573410.acf`，`steamapps/workshop/content/573410` 数量为 0
- 由于当前没有可验证的 Workshop 数字 ID 到 `XMLMods` 目录映射，安装器只同步已安装且命中清单的游戏目录模组，不把未知 Workshop 内容直接覆盖

## 证据边界

本轮完成了版本检查、清单哈希检查、Payload 完整性检查、XML 解析检查和 EXE 自检。旧版包曾在运行时触发 `arbitrary_options_display` 未知属性，已移除该属性并重新安装。修正版启动日志显示本体和四个 DLC 均为 `Installed And Enabled!`，并已检查主菜单、设置、战役、四个 DLC 说明、场景详情和地图设置。真实战斗地图 HUD 仍未逐项覆盖。与 6.018 不匹配的旧版 DLL、AssetBundle 和字体补丁没有放进安装器。
