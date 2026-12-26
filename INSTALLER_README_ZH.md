# AI War 2 简体中文汉化安装包

## 当前构建

- 目标游戏版本：`6.018`（`6018_Translations`）
- 覆盖范围：本体、The Spire Rises、Zenith Onslaught、The Neinzul Abyss、Forge Of Titans
- XML 文件：739 个
- 文本替换：27,994 处
- XML 解析自检：0 失败
- 安装器：`AIWar2_ChineseTranslation_Installer.exe`

本构建读取当前英文游戏目录，再只替换玩家可见文本。游戏数值、实体标识、选项逻辑值和新版本字段来自当前安装，不从旧版本复制。

## 安装

1. 退出 AI War 2。
2. 运行 `AIWar2_ChineseTranslation_Installer.exe`。
3. 安装器会扫描 Steam 库目录。未找到时点击“浏览...”选择含有 `AIWar2.exe` 的文件夹。
4. 点击“安装汉化”，完成后重启游戏。

安装器会为每个被替换文件生成备份，并把安装记录写入游戏目录的 `AIW2_ChineseTranslation.install.json`。游戏目录中的文件如果已经被用户或其他工具修改，安装器会跳过该文件并写入日志，不会覆盖它。

## 卸载

运行同一个 EXE，选择相同的游戏目录，点击“卸载并恢复备份”。当前文件已经被再次修改时，安装器会保留该文件并报告跳过原因。

## 更新游戏后

Steam 更新游戏或执行文件验证后，重新运行最新安装器。安装器只接受清单中记录的游戏版本，并通过原始 SHA-256 检查防止把旧版翻译写入新文件。

## 构建

在包含本体英文文件的 Windows 机器上运行：

```powershell
$env:AIW2_GAME_ROOT = 'D:\GamePlatform\Steam\steamapps\common\AI War 2'
python tools\make_translation_package.py --game-root $env:AIW2_GAME_ROOT --source-commit (git rev-parse HEAD)
dotnet publish installer\Installer.csproj -c Release -r win-x64 --self-contained true `
  -p:PublishSingleFile=true -p:IncludeNativeLibrariesForSelfExtract=true `
  -p:EnableCompressionInSingleFile=true -o dist\installer
```

生成的单文件 EXE 不需要目标电脑预装 .NET 运行时。构建验证可运行：

```powershell
dist\installer\AIWar2_ChineseTranslation_Installer.exe --self-test $env:AIW2_GAME_ROOT
```

## 译文来源和发布边界

译文记忆来自公开项目 [246947196/AIWar2-ChineseTranslation](https://github.com/246947196/AIWar2-ChineseTranslation)，本 fork 保留上游地址和提交号。该上游仓库页面未声明明确开源许可证，因此在公开分发二次翻译内容或安装器前，应取得译文作者的再分发许可。代码和构建修改由本 fork 记录，许可证状态不会被本文件推断。

## 已知限制

- 仍有一部分文本位于 DLL 或 Unity AssetBundle 中，本构建没有把与 6.018 不匹配的旧版 DLL 强行打入安装器。
- `localize_xml.py` 的缺口报告会列出当前版本新增或尚未进入译文记忆的文本。它们保留英文，游戏仍可正常运行。
- 未在当前会话中启动游戏完成 UI、运行时和人工验收。安装器的版本检查、清单哈希和 XML 解析已完成静态验证。
