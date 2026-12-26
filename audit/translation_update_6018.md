# 6.018 汉化更新与安装器审计

## 输入

- 游戏版本：`6018_Translations`
- `GameData/Configuration/GameVersion/KDL_GameVersions.xml`
  - SHA-256 `22B517BF5EF561AD72D541953C44AB0F4C44219D138201C0563E491EC31B328E`
- `GameData/ReferenceTranslation/AIWar2Text.xml`
  - SHA-256 `BA5DF2BDE06144F32274A52C87E1B0ECBDF8067BCF00058B02ACBEABB407F2EA`
- 上游译文提交：`e8556696c07899435f315b06c5989061f9590edf`

## 构建结果

命令使用 `AIW2_GAME_ROOT` 指向当前英文游戏目录，然后运行 `tools/localize_xml.py build`。

| 区域 | 输出文件 | 替换文本 |
| --- | ---: | ---: |
| 本体 | 174 | 7,951 |
| The Spire Rises | 34 | 1,489 |
| Zenith Onslaught | 41 | 2,022 |
| The Neinzul Abyss | 53 | 2,814 |
| Forge Of Titans | 105 | 4,666 |
| XMLMods | 332 | 9,946 |
| 合计 | 739 | 27,994 |

- 未命中文本：2,947 处，保留英文
- 因代码比较而保留英文：1,366 处
- 新增选项显示名：3 处
- 日期转换：891 处
- XML 解析失败：0

安装包清单包含 739 个输出文件，并为每个文件记录原始和修补后 SHA-256。目标文件哈希不等于原始值时，安装器会跳过该文件。

## 安装器验证

- `Payload.zip`：739 个 XML 条目
- `AIWar2_ChineseTranslation_Installer.exe`：自包含 `win-x64` 单文件
- `--self-test` 结果：`files=739 failures=0 version=6018`
- Payload SHA-256 `E0F424AFC85178871C8EA21A18C5C70DE2868074AB46668735A82D79F0F06AC1`
- EXE SHA-256 `886B1D07046A44AD54F2E2E1781C74A62B55BCB9B5D332941D86F4538BAFBF03`

## 证据边界

本轮完成了版本检查、清单哈希检查、Payload 完整性检查、XML 解析检查和 EXE 自检。没有在当前会话启动 AI War 2 做运行时、画面或人工验收，因此这些层级保持 `NOT_RUN`。与 6.018 不匹配的旧版 DLL、AssetBundle 和字体补丁没有放进安装器。
