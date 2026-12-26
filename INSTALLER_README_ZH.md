# AI War 2 简体中文汉化安装包

## 当前构建

- 发布版本：`6.018.2`
- 目标游戏版本：`6.018`（`6018_Translations`）
- 覆盖范围：本体、The Spire Rises、Zenith Onslaught、The Neinzul Abyss、Forge Of Titans
- Payload 文件：776 个，其中 XML 745 个、附加文件 31 个
- XML 解析自检：0 失败
- 安装器：`AIWar2_ChineseTranslation_Installer.exe`
- 模组清单：`installer/ModTranslationAllowlist.json`，当前包含 66 个有译文文件的 `XMLMods` 模组

本构建读取当前英文游戏目录，再只替换玩家可见文本。游戏数值、实体标识、选项逻辑值和新版本字段来自当前安装，不从旧版本复制。

## 安装

1. 退出 AI War 2。
2. 运行 `AIWar2_ChineseTranslation_Installer.exe`。
3. 安装器会扫描 Steam 库目录。未找到时点击“浏览...”选择含有 `AIWar2.exe` 的文件夹。
4. 点击“安装汉化”，完成后重启游戏。

安装器会为每个被替换文件生成备份，并把安装记录写入游戏目录的 `AIW2_ChineseTranslation.install.json`。游戏目录中的文件如果已经被用户或其他工具修改，安装器会跳过该文件并写入日志，不会覆盖它。

安装时会启用模组智能侦测。安装器只对游戏目录下已经存在、且命中 `ModTranslationAllowlist.json` 的 `XMLMods/<模组目录>` 写入对应汉化文件。清单外的模组不会被修改，未安装的清单模组会被跳过。安装器也会扫描 Steam 的 `steamapps/workshop/content/573410` 目录并在日志中显示数量，便于诊断订阅状态；当前发布包不会把未确认映射关系的 Workshop 数字目录直接当作 `XMLMods` 目录覆盖。

## 卸载

运行同一个 EXE，选择相同的游戏目录，点击“卸载并恢复备份”。当前文件已经被再次修改时，安装器会保留该文件并报告跳过原因。

## 更新游戏后

Steam 更新游戏或执行文件验证后，重新运行最新安装器。安装器只接受清单中记录的游戏版本，并通过原始 SHA-256 检查防止把旧版翻译写入新文件。

`v6.018.1` 已被 `v6.018.2` 取代。旧版本曾写入 6.018 不支持的 `arbitrary_options_display` XML 属性，可能在启动时产生 `Unrequested attribute` 报错。6.018.2 已移除该属性，并保留游戏原有的选项逻辑值。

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
- 当前审计已实际启动游戏并检查主菜单、Personal Settings、DLC 状态和 Campaign 页面。已检查页面没有复现数字互相覆盖，但尚未覆盖真实战斗地图 HUD。
- 运行时已覆盖主菜单、设置、战役、DLC 说明和场景详情中的主要硬编码面板文本。静态未命中报告仍会列出未进入当前运行场景的文本，需要继续定位 DLL、AssetBundle 或新的 XML 入口。
- `audit/terminology_glossary_6018.md` 记录了 DLC 之间的术语漂移。当前高优先级统一建议为 `Spire=尖塔`、`Fallen Spire=堕落尖塔`、`Zenith=天顶`、`Neinzul=奈因祖尔`、`Forge=熔炉`、`Scourge=天灾`、`Science=科研点数`、`Hacking Points=入侵点数`。报告区分了已确认的译文变体和需要人工审校的长句，不会把静态候选误报成已修复。
- 当前机器没有 `appworkshop_573410.acf`，Workshop 内容目录数量为 0。因此本次实际安装验证的是 66/66 个已存在且命中清单的 `XMLMods` 模组，不能据此声称已经覆盖某个未下载的 Steam 订阅模组。

## 状态栏刷新与性能

- 底部状态栏由 ArcenUI wrapper 持续重写。低频扫描只能短暂替换文本，随后会被游戏写回英文，因此会出现标签闪回或中英混排。
- WorldTMPFontPatch 现在只给这个 wrapper 的 ReferenceText 加轻量追踪器，固定标签使用 加载：{秒数}秒 帧率：{数字}，不再全局拦截 TMP/UI 文本 setter。
- 当前工作树 DLL 冷启动定向截图 C:\\Users\\Administrator\\AppData\\Local\\Temp\\status_current_latest.png 显示 加载：10.9秒 帧率：319。本次运行日志没有 Harmony patch failed、Exception 或 Error。
- 之前出现的约 144 FPS 还包含游戏设置页的帧率上限配置。当前未锁定运行在不受限制 UI 更新下的截图约为 349–360 FPS，性能证据必须和帧率设置一起解读。

## 300 FPS 验证条件

- 游戏设置中的 `UseUnrestricteUIUpdateSpeeds` 控制 UI 更新频率。它为 `false` 时，主菜单状态栏通常只显示约 30 FPS，即使 `FramerateType="0"` 仍是未锁帧。它为 `true` 时，final21 安装包冷启动截图显示 349–360 FPS。
- 安装器不会强制覆盖 `PlayerData/graphicssettings.graphics`，因此会保留用户自己的帧率和 UI 更新频率选择。要复现本次 300+ FPS 验证，请在游戏设置中启用“不受限制的 UI 更新速度”，并确认帧率类型为“未锁定”。
