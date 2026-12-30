# AI War 2 UI 覆盖扫描

扫描时间：本报告由 `tools/scan_ui_coverage.py` 生成，根目录 `D:\GamePlatform\Steam\steamapps\common\AI War 2`。

## 结果摘要

- XML 文件：**1361**，解析错误：**0**
- `game_text text=` 含拉丁字母的静态候选：**6566**，分布于 **15** 个文件
- 可见属性候选：**15153**，其中按菜单/战役/设置/HUD 关键词筛出的高优先级候选：**3070**
- 所有 XML 属性含拉丁字母计数：**254427**。这个数包含内部 ID、文件名和非 UI 数据，不能直接当作待翻译数量。
- 占位符命中（`??` 或 U+FFFD）：**0**
- 历史运行捕获：未提供。静态结果仍然有效，但不能代表运行时可见覆盖率。

## 静态 `game_text` 文件分布

- `GameData\Configuration\GameText\Interface.xml`：2302
- `GameData\Configuration\GameText\UnitTooltips.xml`：732
- `GameData\Configuration\GameText\Objectives.xml`：577
- `GameData\Configuration\GameText\Factions.xml`：499
- `GameData\Configuration\GameText\Notifications.xml`：399
- `GameData\Configuration\GameText\UnitTooltips_Factions.xml`：384
- `GameData\Configuration\GameText\UnitTooltips_Info.xml`：374
- `GameData\Configuration\GameText\Hacking.xml`：323
- `GameData\Configuration\GameText\General.xml`：264
- `GameData\Configuration\GameText\FactionEvents.xml`：235
- `GameData\Configuration\GameText\WeaponTooltips.xml`：235
- `GameData\Configuration\GameText\Core.xml`：124
- `GameData\Configuration\GameText\Tutorial.xml`：53
- `GameData\Configuration\GameText\Terms.xml`：35
- `GameData\Configuration\GameText\UnitTooltips_Spawns.xml`：30

## 可见属性分布

- `text`：6594
- `description`：2988
- `display_name`：2646
- `display_name_for_sidebar`：1360
- `sidebar_text`：444
- `full_text`：441
- `description_short`：344
- `name_for_city_sockets`：181
- `short_name`：126
- `default_display_name`：29

## 历史捕获高优先级样例


## 占位符样例


## 解释与门禁

1. 静态候选必须先按面板层级分类，再进入翻译或保留英文的决定。单位百科、调试项、内部名称和可见菜单不能混用同一覆盖率分母。
2. 历史捕获只表示过去运行中出现过的字符串。当前关闭 TextCapture 后，它是回归候选基线，不代表本次运行已经显示或已翻译。
3. 发布前必须同时通过 XML 解析、占位符、混合句模板、性能 A/B 和定向 HWND 截图门禁。
4. `game_text` 静态扫描发现的英文不会被自动宣称为遗漏。报告保留它们，直到对应面板被确认、翻译或明确标记为内部/专名。
