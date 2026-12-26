# AI War 2 UI 覆盖扫描

扫描时间：本报告由 `tools/scan_ui_coverage.py` 生成，根目录 `D:\GamePlatform\Steam\steamapps\common\AI War 2`。

## 结果摘要

- XML 文件：**1361**，解析错误：**0**
- `game_text text=` 含拉丁字母的静态候选：**6567**，分布于 **15** 个文件
- 可见属性候选：**15154**，其中按菜单/战役/设置/HUD 关键词筛出的高优先级候选：**3069**
- 所有 XML 属性含拉丁字母计数：**254430**。这个数包含内部 ID、文件名和非 UI 数据，不能直接当作待翻译数量。
- 占位符命中（`??` 或 U+FFFD）：**2**
- 历史运行捕获：唯一文本 **3596**，纯英文候选 **223**，中英混合候选 **3373**，占位符候选 **2**

## 静态 `game_text` 文件分布

- `GameData\Configuration\GameText\Interface.xml`：2302
- `GameData\Configuration\GameText\UnitTooltips.xml`：733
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

- `text`：6595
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

- `1x` <align=left><line-height=0><color=#888888>10th HRU</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>11st HRU</color>\n<align=right><line-height=1em><size=60%><color=#888888>4 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>12st</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>1st HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>2 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>2st HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>1 save, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>3rd HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>4th HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>5th HRF</color>\n<align=right><line-height=1em><size=60%><color=#888888>1 save, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>6th HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>1 save, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>7th HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>8th HFU</color>\n<align=right><line-height=1em><size=60%><color=#888888>5 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>8th</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>9th HRU</color>\n<align=right><line-height=1em><size=60%><color=#888888>3 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#888888>Tutorial</color>\n<align=right><line-height=1em><size=60%><color=#888888>6 saves, Feb 2025</color></size>
- `1x` <align=left><line-height=0><color=#fff36f>13st</color>\n<align=right><line-height=1em><size=60%><color=#AAAAAA>4 saves, Feb 2025</color></size>
- `1x` <color=#7f9cb0>Hide Unexplored Planets</color><color=#999999> set; map concealed.</color>
- `1x` <color=#eeeeee>AI Difficulty:  Typically 8 \n\n更难 Quick次开始 have additional elements to challenge experienced players;  harder AI types, higher difficulty AIs, and more hostile factions are just a few common examples.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#5ed9fb>TSR</color> <color=#ff7748>ZO</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>AI Difficulty:  Usually 9+\n\nSome player submissions are made to test your skills at the highest level.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#5ed9fb>TSR</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>As a 人类帝国, you are beginning to see the Malware's influence on this region. The AI has begun a Civil War, which happens periodically in the galaxy, but not like this. Hopefully your Human 抵抗军 Fighter allies can help you face down the Malware vanguard.\n\nPart of the 断裂点 campaign. Playing on Humanity Ascendant is recommended.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#add8e6>人类帝国</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#66ffce>简单+</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ffe066>中等</color>  Deepstriker</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Double</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>As your fleets face the Malware, you detect an anomaly in multi-phasic space. The Apkallu would make an excellent ally against the Malware, and might give you a way to put an end to the Malware and the warring AIs, once and for all!\n\nThe finale of the 断裂点 campaign. Playing on Humanity Ascendant is recommended.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#ffffff>阿帕卡鲁帝国</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#ffe066>中等+</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ff3fd9>残暴</color>  Miskatonic</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Ziggurat</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The AI in this region of the galaxy is getting strange. You've seen some really advanced Malware ships as part of the AI fleets. The AI has also begun fighting itself; even some Spire forces have joined in the battle, each supporting a different AI army.\n\nFour scenarios, numbered in suggested order but each playable on its own: three as the Human Empire facing the new Malware menace, and a finale as the Apkallu Infused Empire facing an epic battle.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The AI in this region of the galaxy is getting strange. You've seen some really advanced Malware ships as part of the AI fleets. The AI has also begun fighting itself; even some Spire forces have joined in the battle, each supporting a different AI army.\n\nFour scenarios, numbered in suggested order but each playable on its own: three as the 人类帝国 facing the new Malware menace, and a finale as the Apkallu Infused Empire facing an epic battle.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The AI's Civil Wars continue to rage. But they've also recruited Spire mercenaries, which you've never seen before. Face their forces, and a low-intensity Malware.\n\nThis is a significant difficulty step up from 第一道裂痕.\n\nPart of the 断裂点 campaign. Playing on Humanity Ascendant is recommended.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#add8e6>人类帝国</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#ff3232>困难+</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ff3fd9>残暴</color>  自适应 Turtle</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Circuit Board</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The Dark Alliance is invading the galaxy! Four scenarios, each playable from either the Dark Alliance (Dark Zenith Empire and Dark Spire Svikari, invading) or the Resistance (Human Empire and Dark Zenith Svikari, defending) -- the 'a' missions follow the Empire's canon path, the 'b' missions the Resistance's optional one, both against the same AI opposition each time.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#ff7748>ZO</color> <color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The Dark Alliance is invading the galaxy! Four scenarios, each playable from either the Dark Alliance (黑暗天顶星 Empire and Dark Spire Svikari, invading) or the Resistance (Human Empire and 黑暗天顶星 Svikari, defending) -- the 'a' missions follow the Empire's canon path, the 'b' missions the Resistance's optional one, both against the same AI opposition each time.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#ff7748>ZO</color> <color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The 舰队帝国 faces a variety of challenges in this campaign. Three scenarios, numbered in suggested order but each playable on its own, culminating in a fight against the Hateful AI type.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>The 黑暗联盟 is invading the galaxy! Four scenarios, each playable from either the 黑暗联盟 (黑暗天顶星 Empire and 黑暗尖塔斯维卡里, invading) or the 抵抗军 (人类帝国 and 黑暗天顶星 斯维卡里, defending) -- the 'a' missions follow the Empire's canon path, the 'b' missions the 抵抗军's optional one, both against the same AI opposition each time.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#ff7748>ZO</color> <color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>This scenario is a great introduction to the new Zenith factions. \n\nBoth the Dark Zenith Svikari and the Zenith Architrave are allied to the player. The Svikari need help to expand while the Architrave is self-sufficient.\n\nThe AI is a random "easier" AI type at difficulty 5. \n\nThere are a couple of nomad planets roaming the galaxy. These will connect to nearby planets and disconnect when too far away.</color><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>You play the 人类帝国, trying to hold ground while three Zenith Architraves tear each other apart around you and the 黑暗联盟 closes in. Heavy Zenith Miners are on the move, and the local AI presence is a three-way civil war of its own; Adaptive Onslaught, Shadowen, and Huntrix, each carving out its own corner.\n\nPart of the Dark Is Rising campaign. This is the optional path: the weak, suffering what they must.\n\nPlaying on Humanity Ascendant is recommended.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#add8e6>人类帝国</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#ffe066>中等+6</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ff3232>困难</color>  Shadowen</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Compass</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#ff7748>ZO</color> <color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>You play the 人类帝国. This AI Civil War is coming to an end, with the Malware having chosen a side to support. A weak Ghost AI stands no chance against its powerful opponent. This isn't your fight to 开始, but it's yours to survive; the winner of the AI battle will surely come for you as well.\n\nPart of the 断裂点 campaign. Playing on Humanity Ascendant is recommended.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#add8e6>人类帝国</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#ffe066>中等+</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ff3232>困难</color>  Lernaean</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Terran Regions</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>You play the 黑暗天顶星 Empire, pushing into contested ground that neither the Humans nor AI intend to share. A Zenith Architrave has staked its own claim here, backed by Malware and a rival minor power; they must be pushed aside for you to consolidate power. Medium Zenith Miners are also devouring planets.\n\nPart of the Dark Is Rising campaign. This is the canon path: the 黑暗联盟 asserting its claim.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#e1ebee>黑暗天顶星</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#ffe066>中等+++</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#66ffce>简单</color>  One-Way Doormaster</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Terran Regions</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#ff7748>ZO</color> <color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>You play the 黑暗天顶星 Empire, watching three Zenith Architraves tear each other apart while the 黑暗联盟 consolidates. Human Marauders scrape by on what's left. Heavy Zenith Miners are on the move, and the local AI presence is a three-way civil war of its own; Adaptive Onslaught, Shadowen, and Huntrix, each carving out its own corner.\n\nPart of the Dark Is Rising campaign. This is the canon path: the strong doing what they can.\n\nPlaying on Humanity Ascendant is recommended.</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>Player Type</color></smallcaps></size><indent=5.5em><color=#e1ebee>黑暗天顶星</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>Difficulty</color></smallcaps></size><indent=5.5em><color=#ffe066>中等+5</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ff3232>困难</color>  Shadowen</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Compass</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#ff7748>ZO</color> <color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>作为人类帝国，你开始看到灾祸对这一地区的影响。 AI 已开始一场内战，这种情况虽会周期性地出现在银河系，却从未如此异常。 希望你的人类抵抗战士盟友能帮助你击退灾祸先锋。\n\nPart of the 断裂点 campaign. 建议使用“人类崛起”难度。</color>\n</indent>\n<size=80%><smallcaps><color=#AAAAAA>玩家类型</color></smallcaps></size><indent=5.5em><color=#add8e6>人类帝国</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>难度</color></smallcaps></size><indent=5.5em><color=#66ffce>简单+</color></indent>\n<size=80%><smallcaps><color=#AAAAAA>AI</color></smallcaps></size><indent=5.5em><color=#ffe066>中等</color>  Deepstriker</indent>\n<size=80%><smallcaps><color=#AAAAAA>地图</color></smallcaps></size><indent=5.5em>Double</indent>\n<size=80%><smallcaps><color=#AAAAAA>DLC</color></smallcaps></size><indent=5.5em><color=#e7e86e>FOT</color></indent><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <color=#eeeeee>已归档 Quick次开始 are those deemed obsolete/unbalanced or otherwhise no longer fitting for the current versions of the game.  They had their time, but it has now passed.  Now they reside here, in no particular order, for any who wish to enjoy them.</color><color=#aaaaaa><size=80%><smallcaps>\n[<color=#e8f3fc>右键</color>] 标记为已完成</smallcaps></size></color>
- `1x` <size=13><color=#AAAAAA>Autosave at 1h 20m 0s</color><size=12><pos=320><color=#AAAAAA>2/9/2025  5:11 PM</color><pos=530><color=#AAAAAA>1h 20m 0s</color>
- `1x` <size=13><color=#AAAAAA>Autosave at 1h 30m 0s</color><size=12><pos=320><color=#AAAAAA>2/9/2025  5:30 PM</color><pos=530><color=#AAAAAA>1h 30m 0s</color>
- `1x` <size=13><color=#AAAAAA>Autosave at 1h 40m 0s</color><size=12><pos=320><color=#AAAAAA>2/9/2025  5:46 PM</color><pos=530><color=#AAAAAA>1h 40m 1s</color>
- `1x` ????<size=0.5em><line-height=0.5em>\n </line-height></size><size=50%>\nExp: <color=#e7e86e>FOT</color></size><size=0.5em><line-height=0.5em>\n </line-height></size>
- `1x` ????\n设置 for the Malware and Apkallu.<size=0.5em><line-height=0.5em>\n </line-height></size><size=50%>\nExp: <color=#e7e86e>FOT</color></size><size=0.5em><line-height=0.5em>\n </line-height></size>
- `1x` A general reference where you can find information on every unit in the game.  Any mods that are enabled will automatically populate in here, as well.
- `1x` Available Tutorial Scenarios In 基础
- `1x` Check For Extra Modules (0.5s)\nBring Cloaking Systems Online\nLoading Timer: 0.9s
- `1x` Check For Extra Modules (0.5s)\nEject Trash Into Hyperspace\nLoading Timer: 0.9s
- `1x` Check For Extra Modules (0.6s)\nBring Cloaking Systems Online\nLoading Timer: 0.9s
- `1x` Check For Extra Modules (0.6s)\nBring Cloaking Systems Online\nLoading Timer: 1.0s
- `1x` Check For Extra Modules (0.6s)\nEject Trash Into Hyperspace\nLoading Timer: 0.9s
- `1x` Check For Extra Modules (0.6s)\nEject Trash Into Hyperspace\nLoading Timer: 1.0s
- `1x` Check For Extra Modules (0.7s)\nBring Cloaking Systems Online\nLoading Timer: 1.0s
- `1x` Check For Extra Modules (0.7s)\nEject Trash Into Hyperspace\nLoading Timer: 1.0s
- `1x` Check System 日志s For Rogue Intelligence (1.0s)\nCheck For Extra Modules (0.7s)\nBring Cloaking Systems Online\nLoading Timer: 1.9s
- `1x` Check System 日志s For Rogue Intelligence (1.0s)\nCheck For Extra Modules (0.7s)\nEject Trash Into Hyperspace\nLoading Timer: 1.9s
- `1x` Check System 日志s For Rogue Intelligence (1.0s)\nCheck For Extra Modules\nLoading Timer: 1.2s
- `1x` Check System 日志s For Rogue Intelligence (1.0s)\nInspect Aft Hatches\nLoading Timer: 1.1s
- `1x` Choose from pre-made scenarios instead of going through the campaign setup process by hand.
- `1x` Delete
- `1x` Delete Campaign
- `1x` Desired Planets<size=80%> (80 Actual)</size>
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 7.2s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 7.3s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 7.4s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 8.0s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 8.4s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 8.5s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:05:28 PM\tDELAYED17 TID30 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.bak\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 7.2s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:05:28 PM\tDELAYED17 TID30 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.bak\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 7.4s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:05:28 PM\tDELAYED17 TID30 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.bak\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 7.9s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:05:28 PM\tDELAYED17 TID30 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.bak\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 8.4s
- `1x` Error!  Cannot continue loading game: 12/26/2026 8:05:28 PM\tDELAYED17 TID30 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.bak\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\r\n\nLoading Timer: 8.5s
- `1x` Errors Since Start: 1\r\n12/26/2026 8:03:48 PM\tDELAYED17 TID12 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.dat\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\n\n\n\n\n \n
- `1x` Errors Since Start: 1\r\n12/26/2026 8:05:28 PM\tDELAYED17 TID30 Error reading : \r\nFilename: D:/GamePlatform/Steam/steamapps/common/AI War 2/PlayerData/inputmappings.bak\r\nTrying to Get Enum: Unknown enum 'Arcen.Universal.ArcenInputCode' 'key'' (返回space)\r\n\n\n\n\n\n \n
- `1x` Expansion 4\nDesigner and Programmer\nProduction and Art\nAlpha and Beta Tester\nAlpha and Beta Tester\n戴森 Empire Unit Design\n戴森 Empire Test Lead\nBeta Tester\nBeta Tester\nBeta Tester\nBeta Tester\nBeta Tester\nBeta Tester\nBeta Tester\nSpire Consultant\n\nExpansion 3\nLead Designer and Programmer\nProduction and Art, Additional Programming And Design\nProgrammer and Designer\nBalance And Xml Design Lead\nAdditional Programming\nAdditional Programming and Unit Design\nAdditional XML and Unit Design\nAdditional Art\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nAlpha Necromancer Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\n\nExpansion 2\nLead Designer and Programmer\nProduction and Art, Additional Programming And Design\nBalance And Xml Design Lead\nAdditional XML and Unit Design\nGolem Wrangler\nAdditional Art\nSurprise Music Track\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nTrailer Video, Concepting, And Implementation\nTrailer Music Editing\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\nAdditional Beta Tester\n\nExpansion 1\nScourge Programming And Design\nFallen Spire Programming And Design Lead\nBalance And Xml Design Lead\nProduction and Art, Additional Programming And Design\nMusic\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nKey Beta Tester\nAdditional Beta Tester
- `1x` Load: 10.0s FPS: 10
- `1x` Load: 10.0s FPS: 11
- `1x` Load: 10.0s FPS: 19
- `1x` Load: 10.0s FPS: 20
- `1x` Load: 10.0s FPS: 21
- `1x` Load: 10.0s FPS: 22
- `1x` Load: 10.0s FPS: 23
- `1x` Load: 10.0s FPS: 24
- `1x` Load: 10.0s FPS: 25

## 占位符样例

- `GameData\Configuration\GameText\UnitTooltips.xml` `game_text.text`：`{0} Incoming Shots: {1} (But Their Calculated Damage Is Zero??)`
- `GameData\Configuration\GameText\UnitTooltips.xml` `game_text.text`：`{0} Incoming Shots: {1} (But Their Calculated Damage Is Zero??)`

## 解释与门禁

1. 静态候选必须先按面板层级分类，再进入翻译或保留英文的决定。单位百科、调试项、内部名称和可见菜单不能混用同一覆盖率分母。
2. 历史捕获只表示过去运行中出现过的字符串。当前关闭 TextCapture 后，它是回归候选基线，不代表本次运行已经显示或已翻译。
3. 发布前必须同时通过 XML 解析、占位符、混合句模板、性能 A/B 和定向 HWND 截图门禁。
4. `game_text` 静态扫描发现的英文不会被自动宣称为遗漏。报告保留它们，直到对应面板被确认、翻译或明确标记为内部/专名。

## 证据边界

- 本报告是静态 XML 与历史运行捕获的主动扫描，不能单独证明某条文本一定会在当前界面显示，也不能单独证明某条候选已经完成翻译。
- 当前 `???`/U+FFFD 计数为 2。复核后它们位于 XML 注释或调试注释，不是已解析的可见文本。`??` 句尾标点不能和 `???` 占位符混为一谈。
- 历史捕获中的 223 条纯英文和 3373 条中英混合文本保留为候选基线。它们包含存档日期、DLC 场景描述和运行时拼接句，需按面板/模板分层处理。
