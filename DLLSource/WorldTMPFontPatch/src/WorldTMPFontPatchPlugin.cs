using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Text.RegularExpressions;
using Arcen.Universal;
using BepInEx;
using HarmonyLib;
using TMPro;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;
using UnityEngine.UI;

namespace WorldTMPFontPatch;

[BepInPlugin("aiwar2.chinesetranslation.worldtmpfont", "World TMP Font Patch", "1.0.0")]
public class WorldTMPFontPatchPlugin : BaseUnityPlugin
{
    private static Font cachedLegacyFont;
    private static TMP_FontAsset cachedTMPFont;
    private static bool fontInitialized;

    private static readonly object captureLock = new object();
    private static System.Collections.Generic.List<string> capturedMessages = new System.Collections.Generic.List<string>();
    private const int MaxCaptures = 500;
    private static string LogPath;
    private static int renderCounter = 0;
    // TextCapture is a development aid.  Keeping it enabled in a release build
    // adds a global TMP setter hook and disk writes to the render loop.
    private const bool EnableTextCapture = false;
    private static readonly System.Collections.Generic.Dictionary<int, string> LastTranslatedTMPText =
        new System.Collections.Generic.Dictionary<int, string>();
    private static readonly System.Collections.Generic.Dictionary<object, string> LastTranslatedWrapperText =
        new System.Collections.Generic.Dictionary<object, string>();

    private void Awake()
    {
        LogPath = Path.Combine(Paths.BepInExRootPath, "ChatLogRestore.txt");
        PatchCharMapping.Ensure();
        try { Harmony.CreateAndPatchAll(typeof(WorldTMPFontPatchPlugin)); }
        catch (Exception ex) { Debug.LogError("[WorldTMPFontPatch] Harmony patch failed: " + ex.Message); }
        if (EnableTextCapture) TextCapture.Init();
        RuntimeZh.Init();
        EnsureFonts();
    }

    private void OnApplicationQuit()
    {
        if (EnableTextCapture) TextCapture.Flush();
    }

    private float _nextCaptureFlush;
    private float _nextDamageModifierTry;
    private float _nextRuntimeUiScan;
    private float _nextArcenUiScan;
    private int _damageModifierTries;
    private bool _damageModifierReady;
    private float _nextDynamicStatusScan;
    private static bool DynamicStatusTrackerAttached;

    private void Update()
    {
        if (!DynamicStatusTrackerAttached && Time.unscaledTime >= _nextDynamicStatusScan)
        {
            _nextDynamicStatusScan = Time.unscaledTime + 0.5f;
            ScanDynamicStatusCandidates();
        }
        // 定期落盘：强杀进程时 OnApplicationQuit 不会执行，靠这个保住数据
        if (EnableTextCapture && Time.unscaledTime >= _nextCaptureFlush)
        {
            _nextCaptureFlush = Time.unscaledTime + 15f;
            TextCapture.Flush();
        }

        // Some Arcen panels assign serialized TMP text after OnEnable and bypass
        // the normal setters. Scan live UI once per second to translate those labels.
        if (Time.unscaledTime >= _nextRuntimeUiScan)
        {
            _nextRuntimeUiScan = Time.unscaledTime + 1f;
            try
            {
                foreach (TMP_Text text in Resources.FindObjectsOfTypeAll<TMP_Text>())
                    TranslateCurrentTMPText(text);
                foreach (UnityEngine.UI.Text text in Resources.FindObjectsOfTypeAll<UnityEngine.UI.Text>())
                {
                    string value = text.text;
                    TranslateRuntimeUiText(ref value);
                    if (!string.Equals(text.text, value, StringComparison.Ordinal)) text.text = value;
                }
            }
            catch { }
        }

        if (Time.unscaledTime >= _nextArcenUiScan)
        {
            _nextArcenUiScan = Time.unscaledTime + 1f;
            try
            {
                FieldInfo buttonText = AccessTools.Field(typeof(ArcenUI_Button), "Text");
                foreach (ArcenUI_Button button in Resources.FindObjectsOfTypeAll<ArcenUI_Button>())
                {
                    if (button == null || buttonText == null) continue;
                    TranslateCurrentTMPText(button.ReferenceText);
                    var wrapper = buttonText.GetValue(button) as ArcenUIWrapperedTMProText;
                    if (wrapper == null) continue;
                    TranslateArcenWrapperInstance(wrapper);
                }
                FieldInfo textText = AccessTools.Field(typeof(ArcenUI_Text), "Text");
                foreach (ArcenUI_Text text in Resources.FindObjectsOfTypeAll<ArcenUI_Text>())
                {
                    if (text == null || textText == null) continue;
                    TranslateCurrentTMPText(text.ReferenceText);
                    var wrapper = textText.GetValue(text) as ArcenUIWrapperedTMProText;
                    if (wrapper == null) continue;
                    TranslateArcenWrapperInstance(wrapper);
                }
            }
            catch { }
        }

        // AIWarExternalCode 由游戏稍后加载，等它出现后再挂伤害修正转写
        if (!_damageModifierReady && _damageModifierTries < 15 && Time.unscaledTime >= _nextDamageModifierTry)
        {
            _nextDamageModifierTry = Time.unscaledTime + 2f;
            _damageModifierTries++;
            try
            {
                if (Type.GetType("Arcen.AIW2.External.Window_PrototypeInGameHoverEntityInfo, AIWarExternalCode") != null)
                {
                    if (DamageModifierZh.Init()) _damageModifierReady = true;
                }
            }
            catch { }
        }
    }

    private static void Log(string msg)
    {
        try { File.AppendAllText(LogPath, $"[{DateTime.Now:HH:mm:ss}] {msg}\n"); }
        catch { }
    }

    private static void EnsureFonts()
    {
        if (fontInitialized) return;
        fontInitialized = true;
        try
        {
            // Legacy font for overlay
            try
            {
                Font sysFont = Font.CreateDynamicFontFromOSFont("Microsoft YaHei", 48);
                if (sysFont != null) { cachedLegacyFont = sysFont; Log("Font: Microsoft YaHei 48pt"); }
            }
            catch { }

            // TMP font for world-space / canvas text (loading screen, map, planet names)
            string fontName = "mi_sans";
            string configPath = Path.Combine(Paths.ConfigPath, "xiaoye97.I18NFont4UnityGame.cfg");
            if (File.Exists(configPath))
            {
                foreach (string line in File.ReadAllLines(configPath))
                {
                    string t = line.Trim();
                    if (t.StartsWith("FontName", StringComparison.OrdinalIgnoreCase))
                    {
                        int eq = t.IndexOf('=');
                        if (eq > 0) fontName = t.Substring(eq + 1).Trim();
                        break;
                    }
                }
            }

            string fontPath = Path.Combine(Paths.PluginPath, "I18NFont4UnityGame", fontName);
            string privatePath = Path.Combine(Paths.PluginPath, "ChineseTranslation", fontName + ".bundle");
            if (File.Exists(privatePath)) fontPath = privatePath;
            Log($"STEP fontName={fontName} path={fontPath} exists={File.Exists(fontPath)}");

            // 先复用已经加载的字体包（FontMetricsFix 会先加载 mi_sans）。若先调 LoadFromFile，
            // Unity 会按文件内容判定重复并往控制台刷红字
            // "can't be loaded because another AssetBundle with the same files is already loaded"。
            AssetBundle bundle = null;
            bool ownsBundle = false;
            Font bundleFont = null;
            foreach (AssetBundle b in AssetBundle.GetAllLoadedAssetBundles())
            {
                if (b == null) continue;
                Font f = null;
                try { f = b.LoadAsset<Font>(fontName); } catch { }
                if (f != null) { bundleFont = f; bundle = b; Log("STEP reused already-loaded bundle"); break; }
            }

            if (bundle == null)
            {
                if (!File.Exists(fontPath))
                {
                    Debug.LogWarning($"[WorldTMPFontPatch] Font bundle not found: {fontPath}");
                    return;
                }
                bundle = AssetBundle.LoadFromFile(fontPath);
                if (bundle != null)
                {
                    ownsBundle = true;
                    bundleFont = bundle.LoadAsset<Font>(fontName);
                    Log($"STEP bundle loaded from file, font={(bundleFont == null ? "null" : "ok")}");
                }
            }

            if (bundle == null)
            {
                Debug.LogError($"[WorldTMPFontPatch] no AssetBundle available for font '{fontName}'");
                return;
            }

            if (bundleFont == null)
                Log($"WARN: bundle font '{fontName}' is null");
            if (cachedLegacyFont == null && bundleFont != null) cachedLegacyFont = bundleFont;

            // 运行时用 TMP_FontAsset.CreateFontAsset 重建动态字体的 5 组参数在 Unity 6 上全部失败
            // （每次尝试都打印一条红色 "Texture must have width greater than 0." 并抛异常），
            // 已确认死路；直接使用包内的旧 SDF 资产，避免启动时刷红字。
            cachedTMPFont = bundle.LoadAsset<TMP_FontAsset>($"{fontName} SDF");
            if (cachedTMPFont != null) Log($"TMP Font: {fontName} SDF loaded");
            else Debug.LogWarning($"[WorldTMPFontPatch] TMP_FontAsset '{fontName} SDF' not found");

            // 只卸载自己 LoadFromFile 拿到的包；复用的是别人的包，卸载会把对方弄坏
            if (ownsBundle) bundle.Unload(false);
        }
        catch (Exception ex) { Debug.LogError($"[WorldTMPFontPatch] Font error: {ex.Message}"); }
    }

    // ========== LAYER: Capture serialization ==========
    // Disabled in release build. Global setter hooks run for thousands of text updates per frame.

    private static void OnAddStringCondensed(string Item, string FieldNameForErrors)
    {
        if (FieldNameForErrors != "RelatedString") return;
        if (Item == null || Item.Length < 3) return;

        // Check for non-ASCII
        bool hasNonAscii = false;
        int nonAsciiCount = 0;
        for (int i = 0; i < Item.Length; i++)
        {
            if (Item[i] > 127) { hasNonAscii = true; nonAsciiCount++; }
        }
        if (!hasNonAscii) return;

        lock (captureLock)
        {
            capturedMessages.Add(Item);
            if (capturedMessages.Count > MaxCaptures)
                capturedMessages.RemoveRange(0, capturedMessages.Count - MaxCaptures);
            Log($"SERIALIZE(CAPTURE) #{capturedMessages.Count} len={Item.Length} nonAscii={nonAsciiCount}: {Item}");
        }
    }

    // ========== Content matching ==========
    private static bool IsContentMatch(string original, string damaged)
    {
        if (string.IsNullOrEmpty(original) || string.IsNullOrEmpty(damaged)) return false;
        if (original.Length != damaged.Length) return false;
        bool hasDiff = false;
        for (int i = 0; i < original.Length; i++)
        {
            if (damaged[i] != original[i])
            {
                // Character differs: original must be non-ASCII (Chinese/punctuation that got mangled)
                if (original[i] <= 127) return false;
                hasDiff = true;
            }
        }

        return hasDiff;
    }

    private static string Truncate(string s, int max = 80)
    {
        if (s == null) return "null";
        return s.Length <= max ? s : s.Substring(0, max) + "...";
    }

    // ========== Rich text stripping ==========
    private static readonly Regex StripRichTextRegex = new Regex(
          @"</?(?:color|link|u|s|mark|size|voffset|cspace|mspace|sub|sup)[^>]*>",
        RegexOptions.Compiled | RegexOptions.IgnoreCase);

    // 运行时创建的 TMP 面板标题不会经过 ReferenceTranslation。仅替换完整匹配的
    // 固定 UI 文本，避免改动玩家名称、战役名称和模组自定义内容。
        private static readonly System.Collections.Generic.Dictionary<string, string> RuntimeUiTranslations = new System.Collections.Generic.Dictionary<string, string>(StringComparer.Ordinal)
    {
        ["Tutorials"] = "教程",
        ["UnitEncyclopedia"] = "单位百科",
        ["HowToPlay"] = "玩法指南",
        ["Next_4"] = "下一步",
        ["QuickStartANewCampaignForSingle"] = "快速开始新战役：单人",
        ["QuickStartANewCampaignForMultiplayer"] = "快速开始新战役：多人",
        ["Categories"] = "分类",
        ["EditSetup"] = "编辑设置",
        ["StartGame"] = "开始游戏",
        ["Unit Encyclopedia"] = "单位百科",
        ["Encyclopedia"] = "百科",
        ["How To Play"] = "玩法指南",
        ["Mods"] = "模组",
        ["Search"] = "搜索",
        ["Search settings..."] = "搜索设置……",
        ["Meet the Neighbors"] = "会见邻居",
        ["The Least of our Problems"] = "我们最不需要担心的问题",
        ["The Gathering Storm"] = "风暴将至",
        ["The Grand Alliance"] = "大联盟",
        ["Beachhead"] = "滩头阵地",
        ["Rival Claims"] = "争夺地盘",
        ["Dominion"] = "霸权",
        ["Dark Zenith"] = "黑暗天顶星",
        ["Ark Empire"] = "方舟帝国",
        ["Armada Empire"] = "舰队帝国",
        ["Armada"] = "舰队",
        ["The AI in this region of the galaxy is getting strange. You've seen some really advanced Malware ships as part of the AI fleets. The AI has also begun fighting itself; even some Spire forces have joined in the battle, each supporting a different AI army. Four scenarios, numbered in suggested order but each playable on its own: three as the Human Empire facing the new Malware menace, and a finale as the Apkallu Infused Empire facing an epic battle."] = "这个星系区域的 AI 变得诡异。你已经在 AI 舰队中见过一些非常先进的 Malware 舰船。AI 也开始自相残杀，甚至一些尖塔部队加入了战斗，分别支援不同的 AI 军队。四个场景按建议顺序编号，但每个都可独立游玩：前三个以人类帝国对抗新出现的 Malware 威胁，最后一个则由阿帕卡鲁浸染帝国面对一场史诗般的战斗。",
        ["From the Deep"] = "来自深渊",
        ["Heart of the 舰队"] = "舰队之心",
        ["Facing the Crusade"] = "面对十字军",
        ["The Abyss Gazes Back"] = "深渊回望",
        ["Dyson"] = "戴森",
        ["Necro Empire"] = "死灵法师帝国",
        ["Something ancient stirs in the depths of the galaxy, and two very different empires answer the call. Three scenarios, each playable from the side of the Necromancer Empire (opposed by Templar, Elderlings, and a weak Renegade Spire ally) or the Dyson Empire (fighting the Reapers, a Necromancer-flavored incursion). Will you gaze into the abyss, or become it?"] = "银河系深处有某种远古存在正在苏醒，两个截然不同的帝国响应了召唤。三个场景都可选择死灵法师帝国一方（对手是圣殿骑士、长者和一个弱小的叛变尖塔盟友）或戴森帝国一方（对抗一次带有死灵法师特色的收割者入侵）。你会凝视深渊，还是成为深渊？",
        ["Something ancient stirs in the depths of the galaxy, and two very different empires answer the call. Three scenarios, each playable from the side of the Necromancer Empire (opposed by Templar, Elderlings, and a weak Renegade Spire ally) or the 戴森 Empire (fighting the Reapers, a Necromancer-flavored incursion). Will you gaze into the abyss, or become it?"] = "银河系深处有某种远古存在正在苏醒，两个截然不同的帝国响应了召唤。三个场景都可选择死灵法师帝国一方（对手是圣殿骑士、长者和一个弱小的叛变尖塔盟友）或戴森帝国一方（对抗一次带有死灵法师特色的收割者入侵）。你会凝视深渊，还是成为深渊？",
        ["The Armada Empire faces a variety of challenges in this campaign. Three scenarios, numbered in suggested order but each playable on its own, culminating in a fight against the Hateful AI type."] = "舰队帝国在本战役中面临各种挑战。三个场景按建议顺序编号，但每个都可独立游玩，最终将迎战“憎恨”AI 类型。",
        ["You've been sent to a corner of the galaxy to deal with rumors of an AI Research Project developing a powerful new faction: the Scourge, a potential AI superweapon. Your mission is to defeat the AI in this quadrant and eliminate any remnant of the Scourge. Three scenarios, numbered in suggested order but each playable on its own, build toward a choice at the end of the third mision. Do you scatter and destroy the Scourge alongside the Spire, or seize the Scourge for yourself and use it as a weapon. Both are victories; what costs are you willing to pay?"] = "你被派往银河系的一角，调查有关 AI 研究项目的传言。该项目正在开发一个强大的新派系——灾祸，一种潜在的 AI 超级武器。你的任务是击败这个象限中的 AI，并消灭灾祸的所有残余。三个场景按建议顺序编号，但每个都可独立游玩，最终在第三个任务结束时面临选择。你会与尖塔一起分散并摧毁灾祸，还是夺取灾祸并将其作为武器？两者都是胜利，但你愿意付出什么代价？",
        ["Actual"] = "实际",
        ["Dark Alliance"] = "黑暗联盟",
        ["Resistance"] = "抵抗军",
        ["Dark Spire Svikari"] = "黑暗尖塔斯维卡里",
        ["Dark Zenith Empire"] = "黑暗天顶星帝国",
        ["Dark Zenith Svikari"] = "黑暗天顶星斯维卡里",
        ["Human Empire"] = "人类帝国",
        ["Necromancer Empire"] = "死灵法师帝国",
        ["Reapers"] = "收割者",
        ["Svikari"] = "斯维卡里",
        ["The Dark Alliance is invading the galaxy! Four scenarios, each playable from either the Dark Alliance (黑暗天顶星 Empire and Dark Spire Svikari, invading) or the Resistance (Human Empire and 黑暗天顶星 Svikari, defending) -- the 'a' missions follow the Empire's canon path, the 'b' missions the Resistance's optional one, both against the same AI opposition each time."] = "黑暗联盟正在入侵银河系！四个场景都可从黑暗联盟（入侵中的黑暗天顶星帝国和黑暗尖塔斯维卡里）或抵抗军（防守中的人类帝国和黑暗天顶星斯维卡里）一方游玩——“a”任务遵循帝国的正史路线，“b”任务遵循抵抗军的可选路线，每次面对相同的 AI 对手。",
        ["The Dark Alliance is invading the galaxy! Four scenarios, each playable from either the Dark Alliance (Dark Zenith Empire and Dark Spire Svikari, invading) or the Resistance (Human Empire and Dark Zenith Svikari, defending) -- the 'a' missions follow the Empire's canon path, the 'b' missions the Resistance's optional one, both against the same AI opposition each time."] = "黑暗联盟正在入侵银河系！四个场景都可从黑暗联盟（入侵中的黑暗天顶星帝国和黑暗尖塔斯维卡里）或抵抗军（防守中的人类帝国和黑暗天顶星斯维卡里）一方游玩——“a”任务遵循帝国的正史路线，“b”任务遵循抵抗军的可选路线，每次面对相同的 AI 对手。",
        ["Logged into Steam as"] = "已登录 Steam：",
        ["Not logged into Steam."] = "未登录 Steam。",
        ["Load:"] = "加载：",
        ["FPS:"] = "帧率：",
        ["Network: Steam M-Port Relay"] = "网络：Steam M-Port 中继",
        ["Questions? Wiki Answers!"] = "有问题？Wiki 有答案！",
        ["Debug Details"] = "调试详情",
        ["Random Galaxy Type"] = "随机星系类型",
        ["Automatic"] = "自动",
        ["A general reference where you can find information on every unit in the game.  Any mods that are enabled will automatically populate in here, as well."] = "这里是所有游戏单位的信息索引。已启用的模组也会自动填充到这里。",
        ["Available Tutorial Scenarios In ����"] = "可用教程场景",
        ["Campaigns are grouped quick starts with thematic or story connections."] = "战役按主题或故事联系分组。",
        ["AI Difficulty: Typically 8"] = "AI 难度：通常为 8",
        ["Harder Quick Starts have additional elements to challenge experienced players; harder AI types, higher difficulty AIs, and more hostile factions are just a few common examples."] = "更难快速开始包含额外内容，用于挑战有经验的玩家；更难的 AI 类型、更高难度的 AI，以及更多敌对派系只是几个常见例子。",
        ["Bonus Extreme 2"] = "额外极难 2",
        ["Zenith Friends"] = "天顶星之友",
        ["This scenario is a great introduction to the new Zenith factions."] = "这个场景非常适合用来认识新的天顶星派系。",
        ["Both the Dark Zenith Svikari and the Zenith Architrave are allied to the player."] = "黑暗天顶星斯维卡里和天顶星拱顶都与玩家结盟。",
        ["The Svikari need help to expand while the Architrave is self-sufficient."] = "斯维卡里需要帮助来扩张，而拱顶可以自给自足。",
        ["The AI is a random \"easier\" AI type at difficulty 5."] = "AI 是难度 5 的随机“较简单”AI 类型。",
        ["There are a couple of nomad planets roaming the galaxy."] = "银河系中有几颗游荡的游牧行星。",
        ["These will connect to nearby planets and shouldn't be chosen too far away."] = "它们会连接到附近的行星，因此不应选择距离过远的起始位置。",
        ["AI Difficulty: Usually 9+ Some player submissions are made to test your skills at the highest level. DLC TSR"] = "AI 难度：通常为 9+。部分玩家提交内容用于在最高难度下测试你的能力。DLC TSR",
        ["Archived Quick Starts are those deemed obsolete/unbalanced or otherwise no longer fitting for the current versions of the game..."] = "已归档的快速开始是被认为已过时、失衡，或不再适合当前游戏版本的内容……",
        ["Quick Starts"] = "快速开始",
        ["quick starts"] = "快速开始",
        ["Bonus "] = "额外 ",
        ["Personal Settings"] = "个人设置",
        ["Set Defaults"] = "恢复默认设置",
        ["Save"] = "保存",
        ["Cancel"] = "取消",
        ["On"] = "开",
        ["Off"] = "关",
        ["Game Hints"] = "游戏提示",
        ["Auto-Save"] = "自动保存",
        ["Advanced Fields Are Hidden"] = "高级字段已隐藏",
        ["Hidden Fields In This Subcategory"] = "个子分类隐藏字段",
        ["Start New Tutorial Campaign"] = "开始新教程战役",
        ["Playable scenarios that guide you through one or more parts of the game with you actually playing (and able to lose!)."] = "通过实际游玩来引导你体验游戏一个或多个部分的可玩场景（也可能输掉！）",
        ["Choose from pre-made scenarios instead of going through the campaign setup process by hand."] = "从预制场景中选择，无需手动完成战役设置流程。",
        ["Story Campaigns For Single-player"] = "单人战役",
        ["Story Campaigns For Single-player Campaigns"] = "单人战役",
        ["Quick Start A New Campaign For Single-player"] = "单人新战役快速开始",
        ["Quick Start A New Campaign For Multiplayer"] = "多人新战役快速开始",
        ["Start Options"] = "开始选项",
        ["Back"] = "返回",
        ["Edit Setup"] = "编辑设置",
        ["Start Game"] = "开始游戏",
        ["Delete Campaign"] = "删除战役",
        ["Sort: Date"] = "排序：日期",
        ["Lobby"] = "大厅",
        ["Start"] = "开始",
        ["Delete"] = "删除",
        ["Basic"] = "基础",
        ["Moderate"] = "中等",
        ["Expansions Intro"] = "扩展包介绍",
        ["Necromancer Intro"] = "死灵法师介绍",
        ["Moderate (Community)"] = "中等（社区）",
        ["Harder"] = "更难",
        ["Harder (Community)"] = "更难（社区）",
        ["Extreme"] = "极难",
        ["Extreme (Community)"] = "极难（社区）",
        ["Archived"] = "已归档",
        ["Community"] = "社区",
        ["starts"] = "次开始",
        ["start"] = "开始",
        ["Helping Hands"] = "援助之手",
        ["Faction Name"] = "阵营名称",
        ["Faction Color"] = "阵营颜色",
        ["Log"] = "日志",
        ["Add Faction"] = "添加阵营",
        ["Remove Faction"] = "移除阵营",
        ["New Tip:"] = "新提示：",
        ["Next"] = "下一步",
        ["next"] = "下一步",
        ["Enabled"] = "已启用",
        ["Expansion:"] = "扩展包：",
        ["Difficulty 4 - Single AI"] = "难度 4 - 单个 AI",
        ["Difficulty 5 - Double AIs"] = "难度 5 - 双 AI",
        ["Difficulty 6 + Human Resistance Fighters"] = "难度 6 + 人类抵抗战士",
        ["Difficulty 6 - Double AIs + Marauders"] = "难度 6 - 双 AI + 掠夺者",
        ["Continue Last Save"] = "继续上次存档",
        ["Load Game"] = "加载游戏",
        ["Load Game For Single-player"] = "加载游戏：单人",
        ["Campaigns"] = "战役",
        ["Custom Start"] = "自定义开始",
        ["Single Player"] = "单人游戏",
        ["Multiplayer"] = "多人游戏",
        ["Settings"] = "设置",
        ["Controls"] = "控制",
        ["More"] = "更多",
        ["Exit Game"] = "退出游戏",
        ["Patch Notes"] = "更新说明",
        ["Profile:"] = "档案：",
        ["Game Setup - Map Options"] = "游戏设置 - 地图选项",
        ["Game Setup - 地图 选项"] = "游戏设置 - 地图选项",
        ["Map Type"] = "地图类型",
        ["地图 Type"] = "地图类型",
        ["Planet Naming Style"] = "行星命名样式",
        ["Desired Planets"] = "目标行星数",
        ["Map Seed"] = "地图种子",
        ["地图 Seed"] = "地图种子",
        ["Randomize"] = "随机化",
        ["PRIOR"] = "上一个",
        ["Regenerate Map"] = "重新生成地图",
        ["Regenerate 地图"] = "重新生成地图",
        ["Hide Unexplored Planets set; map concealed."] = "已设置隐藏未探索行星；地图已隐藏。",
        ["Map"] = "地图",
        ["Factions"] = "阵营",
        ["Options"] = "选项",
        ["Game Setup - Factions"] = "游戏设置 - 阵营",
        ["Quit"] = "退出",
        ["Reset To Defaults"] = "恢复默认设置",
        ["Campaign Type"] = "战役类型",
        ["Campaign Name"] = "战役名称",
        ["Enter name..."] = "输入名称……",
        ["Very Low Load"] = "极低负载",
        ["Last Updated"] = "最后更新",
        ["Choose the pool of names from which planet names will be picked."] = "选择行星名称的命名池。",
        ["Internal-Network"] = "内部网络",
        ["01 - The First Cracks"] = "01 - 第一道裂痕",
        ["Remote-Access"] = "远程访问",
        ["Permanently Watched"] = "永久监视",
        ["Owner:"] = "所有者：",
        ["None Known"] = "未知",
        ["Fracture Point"] = "断裂点",
        ["Heart of the Armada"] = "舰队之心",
        ["Scourge Reckoning"] = "天灾清算",
        ["The Dark Is Rising"] = "黑暗崛起",
        ["The Abyss Stirs"] = "深渊苏醒",
        ["The First Cracks"] = "第一道裂痕",
        ["A House Divided"] = "分裂之家",
        ["Ghost in the Crossfire"] = "交火中的幽灵",
        ["Ziggurat's Reckoning"] = "金字塔清算",
        ["Apkallu Empire"] = "阿帕卡鲁帝国",
        ["NEXT"] = "下一步",
        ["Hard+"] = "困难+",
        ["Moderate+"] = "中等+",
        ["Easy+"] = "简单+",
        ["Easier+"] = "简单+",
        ["??? Type"] = "未知类型",
        ["??? MODE"] = "未知模式",
        ["??? we had key {0}"] = "未知键 {0}",
        ["????"] = "未知",
    };

    private static string ReplaceCampaignDescription(string source, string translation)
    {
        var match = Regex.Match(source, @"(?s)<color=#eeeeee>.*?</color>");
        if (!match.Success) return translation;
        string replacement = "<color=#eeeeee>" + translation + "</color>";
        return source.Substring(0, match.Index) + replacement + source.Substring(match.Index + match.Length);
    }
    // Disabled in release build. Global setter hooks run for thousands of text updates per frame.

    private static void TranslateRuntimeUiText(ref string value)
    {
        if (string.IsNullOrEmpty(value)) return;
        string candidate = value.Trim();
        string plainCandidate = Regex.Replace(Regex.Replace(candidate, @"</?[^>]+>", ""), @"\s+", " ").Trim();
        // Some ArcenUI labels are assembled from several GameText keys before
        // this hook runs.  Match the resulting mixed English/Chinese strings
        // before the generic substring pass, which would otherwise turn
        // Logged into 日志ged and Quick Starts into Quick次开始.
        string mixedCampaign = @"(?:Campaigns|战役|鎴樺焦)\s+are grouped\s+quick(?:\s+starts?|次开始|娆″紑濮?)\s+with thematic or story connections\.";
        if (Regex.IsMatch(value, mixedCampaign, RegexOptions.IgnoreCase))
        {
            value = Regex.Replace(value, mixedCampaign, "战役按主题或故事联系分组。", RegexOptions.IgnoreCase);
            return;
        }
        string mixedSteam = @"(?:Logged|日志ged)\s+into Steam as\s*";
        if (Regex.IsMatch(value, mixedSteam, RegexOptions.IgnoreCase))
        {
            value = Regex.Replace(value, mixedSteam, "已登录 Steam：", RegexOptions.IgnoreCase);
            return;
        }
        // DLC 说明可能先经过专名子串替换，形成“英文句式 + 中文专名”。按稳定句首特征整体替换，避免残留英文。
        if (Regex.IsMatch(value, @"invading\s+the\s+galaxy!\s+Four\s+scenarios", RegexOptions.IgnoreCase))
        {
            value = ReplaceCampaignDescription(value, "黑暗联盟正在入侵银河系！四个场景都可从黑暗联盟（黑暗天顶星帝国和黑暗尖塔斯维卡里，进攻）或抵抗军（人类帝国和黑暗天顶星斯维卡里，防守）一方游玩——“a”任务遵循帝国的正史路线，“b”任务遵循抵抗军的可选路线，每次面对相同的 AI 对手。");
            return;
        }
        if (Regex.IsMatch(value, @"The AI in this region of the galaxy is getting strange\.", RegexOptions.IgnoreCase))
        {
            value = ReplaceCampaignDescription(value, "这个星系区域的 AI 变得异常。你已经见过一些非常先进的灾祸舰船混入 AI 舰队。AI 还开始互相战斗，甚至有一些尖塔势力加入战局，每支部队都支持不同的 AI 军队。\n\n四个场景按建议顺序编号，但都可以独立游玩：前三个场景由人类帝国对抗新的灾祸威胁，最后一个场景则是阿帕卡鲁融合帝国迎战一场史诗般的战斗。");
            return;
        }
        if (Regex.IsMatch(value, @"faces a variety of challenges in this campaign\.", RegexOptions.IgnoreCase))
        {
            value = ReplaceCampaignDescription(value, "舰队帝国在这场战役中会面对各种挑战。三个场景按建议顺序编号，但都可以独立游玩，最终将与“憎恨”AI 类型决战。");
            return;
        }
        // 场景详情卡会混入已经翻译的阵营名和英文句子。按稳定短语做批量替换，保留右侧的难度、地图和 DLC 元数据。
        if (value.Contains("Malware's influence", StringComparison.OrdinalIgnoreCase) && value.Contains("you are beginning", StringComparison.OrdinalIgnoreCase))
        {
            value = Regex.Replace(value, @"As a\s+[^,]+,\s+you are beginning to see the Malware's influence on this region\.", "作为人类帝国，你开始看到灾祸对这一地区的影响。", RegexOptions.IgnoreCase);
            value = value.Replace("The AI has begun a Civil War, which happens periodically in the galaxy, but not like this.", "AI 已开始一场内战，这种情况虽会周期性地出现在银河系，却从未如此异常。", StringComparison.OrdinalIgnoreCase);
            value = value.Replace("Hopefully your Human Resistance Fighter allies can help you face down the Malware vanguard.", "希望你的人类抵抗战士盟友能帮助你击退灾祸先锋。", StringComparison.OrdinalIgnoreCase);
            value = value.Replace("Part of the 断裂点 campaign.", "属于“断裂点”战役。", StringComparison.OrdinalIgnoreCase);
            value = value.Replace("Playing on Humanity Ascendant is recommended.", "建议使用“人类崛起”难度。", StringComparison.OrdinalIgnoreCase);
        }
        value = value.Replace("Player Type", "玩家类型", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Difficulty", "难度", StringComparison.OrdinalIgnoreCase);
        value = Regex.Replace(value, @"(?<![A-Za-z])Map(?=\s|$)", "地图", RegexOptions.IgnoreCase);
        // 星球悬停提示由多个 GameText 片段在运行时拼接，不能依赖静态 XML
        // 覆盖。统一处理单位数据面板中的固定标签，保留数值、颜色和专名。
        if (value.StartsWith("Planet ", StringComparison.OrdinalIgnoreCase))
            value = "行星 " + value["Planet ".Length..];
        value = Regex.Replace(value, @"Owner:\s*", "所有者：", RegexOptions.IgnoreCase);
        value = value.Replace("Permanently Watched", "永久监视", StringComparison.OrdinalIgnoreCase);
        value = Regex.Replace(value, @"Capturing cost:\s*", "占领成本：", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"Enemy Guard Strength:\s*", "敌方守备强度：", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"Enemy Threat Strength:\s*", "敌方威胁强度：", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"Metal Harvesters:\s*(\d+)\s*/\s*(\d+)", "金属采集器：$1/$2", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"AI Reinforcement Spots:\s*(\d+)\s*/\s*(\d+)", "AI 增援点：$1/$2", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"AI Sentinels Alert Level:\s*", "AI 哨兵警戒等级：", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"AI Sentinels Last Reinforced:\s*([^<\r\n]+?)\s+ago", "AI 哨兵上次增援：$1前", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"AI Sentinels Last Reinforced:\s*", "AI 哨兵上次增援：", RegexOptions.IgnoreCase);
        value = value.Replace("None Known", "未知", StringComparison.OrdinalIgnoreCase);
        value = Regex.Replace(value, @"Major AI Structures Here:\s*", "此处大型 AI 结构：", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"Gravity Well Scale:\s*", "重力井规模：", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"\bHigh Readiness\b", "高度戒备状态", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"\bMedium Readiness\b", "中度戒备状态", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"\bLow Readiness\b", "低度戒备状态", RegexOptions.IgnoreCase);
        value = Regex.Replace(value,
            @"BRIEF TOOLTIP:\s*Hold Ctrl or Alt to see medium detail, or both to see full detail\.\s*Hold Shift to hide all tooltips\.",
            "简要提示：按住 Ctrl 或 Alt 查看中等详细程度，同时按住两者查看完整详情。按住 Shift 隐藏所有提示。",
            RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"Part of the\s+([^\.\r\n]+)\s+campaign\.", "属于“$1”战役。", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"The finale of the\s+([^\.\r\n]+)\s+campaign\.", "“$1”战役的最终篇章。", RegexOptions.IgnoreCase);
        value = value.Replace("Playing on Humanity Ascendant is recommended.", "建议使用“人类崛起”难度。", StringComparison.OrdinalIgnoreCase);
        string mixedHarder = @"(?:Harder|更难)\s+Quick(?:\s+Starts|次开始)\s+have additional elements to challenge experienced players; harder AI types, higher difficulty AIs, and more hostile factions are just a few common examples\.";
        if (Regex.IsMatch(value, mixedHarder, RegexOptions.IgnoreCase))
        {
            value = Regex.Replace(value, mixedHarder, "更难快速开始包含额外内容，用于挑战有经验的玩家；更难的 AI 类型、更高难度的 AI，以及更多敌对派系只是几个常见例子。", RegexOptions.IgnoreCase);
            return;
        }
        // Runtime quick-start tooltips combine several translated keys with
        // English glue text.  Match the whole stable sentence before the
        // generic substring pass can produce mixed output such as quick开始.
        if (Regex.IsMatch(value,
            @"Similar to the\s+.+?\s+quick(?:\s+starts?|开始)\s+in the base game, but this one gives you Scourge allies instead of Marauder allies\.",
            RegexOptions.IgnoreCase))
        {
            value = Regex.Replace(value,
                @"Similar to the\s+.+?\s+quick(?:\s+starts?|开始)\s+in the base game, but this one gives you Scourge allies instead of Marauder allies\.",
                "与基础游戏中的“援助之手”快速开始类似，但这一项提供灾祸盟友，而不是掠夺者盟友。",
                RegexOptions.IgnoreCase);
            return;
        }
        if (Regex.IsMatch(value,
            @"The languages there are translations for:.*translation mods you have on\..*A change is used from the\s+(?:Next|下一步)\s+time you\s+(?:start|开始)\s+the game\.",
            RegexOptions.IgnoreCase | RegexOptions.Singleline))
        {
            value = Regex.Replace(value,
                @"The languages there are translations for:.*translation mods you have on\..*A change is used from the\s+(?:Next|下一步)\s+time you\s+(?:start|开始)\s+the game\.",
                "这里列出了游戏本体和已启用汉化模组所提供的语言。下一次启动游戏时会应用语言变更。",
                RegexOptions.IgnoreCase | RegexOptions.Singleline);
            return;
        }
        if (Regex.IsMatch(value,
            @"Automatic is the language of your store or computer if there is a translation for it, and otherwise the language of a translation mod you have on\.",
            RegexOptions.IgnoreCase))
        {
            value = Regex.Replace(value,
                @"Automatic is the language of your store or computer if there is a translation for it, and otherwise the language of a translation mod you have on\.",
                "自动会优先使用商店或电脑的语言（如果有对应翻译），否则使用已启用汉化模组的语言。",
                RegexOptions.IgnoreCase);
            return;
        }
        // 个别战役列表使用全大写的绘制串，既不经过 GameText，也不带可见富文本。
        // 先做大小写无关的精确匹配，避免依赖某个具体 UI 组件类型。
        if (plainCandidate.Equals("NEXT", StringComparison.OrdinalIgnoreCase))
        {
            value = "下一步";
            return;
        }
        if (RuntimeUiTranslations.TryGetValue(candidate, out var translated))
        {
            value = translated;
            return;
        }
        if (RuntimeUiTranslations.TryGetValue(plainCandidate, out translated))
        {
            string pattern = Regex.Replace(Regex.Escape(plainCandidate), @"\\ ", @"\\s+");
            string replaced = Regex.Replace(value, pattern, translated);
            value = replaced == value ? translated : replaced;
            return;
        }
        // 一些 ArcenUI 面板一次性写入带有标题、分类和条目的整段缓冲，
        // 这类值不会与上面的完整键相等。逐项替换固定面板词，保留战役作者自定义文本。
        foreach (var pair in RuntimeUiTranslations)
        {
            if (pair.Key.Length < 3 || !value.Contains(pair.Key, StringComparison.Ordinal)) continue;
            value = value.Replace(pair.Key, pair.Value);
        }
        if (value.StartsWith("Quick Start A New Campaign For ", StringComparison.Ordinal))
            value = value.Replace("Quick Start A New Campaign For ", "快速开始新战役：");
        else if (value.Contains("Last Updated", StringComparison.Ordinal))
            value = value.Replace("Last Updated", "最后更新");
        else if (value.Contains(" cleared", StringComparison.Ordinal))
            value = value.Replace(" cleared", " 已完成");

        // Save-list metadata is assembled at runtime and is not present in
        // the XML GameText tables.
        value = Regex.Replace(value,
            @"(?<n>\d+)\s+saves?,\s*(?<m>Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+(?<y>\d{4})",
            match =>
            {
                string month = match.Groups["m"].Value switch
                {
                    "Jan" => "1月", "Feb" => "2月", "Mar" => "3月", "Apr" => "4月",
                    "May" => "5月", "Jun" => "6月", "Jul" => "7月", "Aug" => "8月",
                    "Sep" => "9月", "Oct" => "10月", "Nov" => "11月", _ => "12月"
                };
                return $"{match.Groups["n"].Value} 个存档，{match.Groups["y"].Value}年{month}";
            }, RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"Autosave at\s+(?<h>\d+)h\s+(?<m>\d+)m\s+(?<s>\d+)s",
            "自动存档：${h}小时${m}分${s}秒", RegexOptions.IgnoreCase);
        value = Regex.Replace(value, @"(?<![A-Za-z])(?<h>\d+)h\s+(?<m>\d+)m\s+(?<s>\d+)s(?![A-Za-z])",
            "${h}小时${m}分${s}秒", RegexOptions.IgnoreCase);

        // 设置面板会将数值范围拼进同一段富文本，使用模式替换覆盖所有数字，
        // 避免只为 0-60、0-200 等单个截图增加词条。
        value = Regex.Replace(value, @"(?<n>\d+)\s+Hidden Fields In This Subcategory", "${n} 个子分类隐藏字段");
        value = Regex.Replace(value, @"(?<n>\d+)\s+Advanced Fields Are Hidden", "${n} 个高级字段已隐藏");
        value = Regex.Replace(value, @"\(0 to (?<n>[^)]+)\)", "（0 至 ${n}）");

        // Low-cost translations for frequent loading/status strings. These are
        // exact or single-regex matches and run only after the fast dictionary path.
        value = Regex.Replace(value, @"\bLoad:\s*(?<t>[0-9.]+)s\s+FPS:\s*(?<n>\d+)", "加载：${t}秒 帧率：${n}", RegexOptions.IgnoreCase);
        value = value.Replace("Check For Extra Modules", "检查额外模块", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Bring Cloaking Systems Online", "启用隐形系统", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Inspect Aft Hatches", "检查后舱门", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Eject Trash Into Hyperspace", "将废物弹射入超空间", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Loading Timer", "加载计时器", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Start New Tutorial Campaign", "开始新的教程战役", StringComparison.OrdinalIgnoreCase);
        value = Regex.Replace(value, @"Available Tutorial Scenarios In (?:\?{4}|�{4})", "可用教程场景", RegexOptions.IgnoreCase);
    }

    private static void TranslateCurrentTMPText(TMP_Text instance)
    {
        if (instance == null) return;
        string value = instance.text;
        int id = instance.GetInstanceID();
        if (LastTranslatedTMPText.TryGetValue(id, out var previous) &&
            string.Equals(previous, value, StringComparison.Ordinal))
            return;
        LastTranslatedTMPText[id] = value;
        string original = value;
        TranslateRuntimeUiText(ref value);
        if (!string.Equals(original, value, StringComparison.Ordinal))
        {
            LastTranslatedTMPText[id] = value;
            instance.text = value;
        }
    }
    // Disabled in release build. Global setter hooks run for thousands of text updates per frame.

    private static void TranslateLegacyRuntimeUiText(ref string value)
    {
        TranslateRuntimeUiText(ref value);
    }
    // Disabled in release build. Global setter hooks run for thousands of text updates per frame.

    private static void TranslateRuntimeUiSetTextBool(ref string sourceText)
    {
        TranslateRuntimeUiText(ref sourceText);
    }
    // Disabled in release build. Global setter hooks run for thousands of text updates per frame.

    private static void TranslateRuntimeUiSetTextFloat(ref string sourceText)
    {
        TranslateRuntimeUiText(ref sourceText);
    }

    // ArcenUI stores most menu labels in its own wrapper before forwarding them
    // to TMP. These hooks cover labels that never call TMP_Text.SetText.
    [HarmonyPrefix]
    [HarmonyPatch(typeof(ArcenUIWrapperedTMProText), "DirectlySetNextText")]
    private static void TranslateArcenWrapperText([HarmonyArgument(0)] ref string value)
    {
        string dynamic = TranslateDynamicStatusText(value);
        if (!string.Equals(dynamic, value, StringComparison.Ordinal))
        {
            value = dynamic;
            return;
        }
        TranslateRuntimeUiText(ref value);
    }

    private static void TranslateArcenWrapperOnUpdate(ArcenUIWrapperedTMProText __instance)
    {
        TranslateArcenWrapperInstance(__instance);
    }

    private static void TranslateArcenButtonOnUpdate(ArcenUI_Button __instance)
    {
        TranslateCurrentTMPText(__instance.ReferenceText);
        try
        {
            var field = AccessTools.Field(typeof(ArcenUI_Button), "Text");
            TranslateArcenWrapperInstance(field?.GetValue(__instance) as ArcenUIWrapperedTMProText);
        }
        catch { }
    }

    private static void TranslateArcenTextOnUpdate(ArcenUI_Text __instance)
    {
        TranslateCurrentTMPText(__instance.ReferenceText);
        try
        {
            var field = AccessTools.Field(typeof(ArcenUI_Text), "Text");
            TranslateArcenWrapperInstance(field?.GetValue(__instance) as ArcenUIWrapperedTMProText);
        }
        catch { }
    }

    private static void TranslateArcenWrapperResult(ref string __result)
    {
        TranslateRuntimeUiText(ref __result);
    }

    // GameText 是 ArcenUI 面板标题的集中取值入口。部分按钮直接使用这里的返回值，
    // 不会经过 TMP setter 或 ArcenUI wrapper，因此在返回值层做同一套固定词替换。
    [HarmonyPostfix]
    [HarmonyPatch(typeof(GameText), "Get")]
    private static void TranslateGameTextResult(ref string __result)
    {
        TranslateRuntimeUiText(ref __result);
    }

    [HarmonyPostfix]
    [HarmonyPatch(typeof(GameText), "GetOr")]
    private static void TranslateGameTextOrResult(ref string __result)
    {
        TranslateRuntimeUiText(ref __result);
    }

    private static void TranslateArcenTextResult(ref string __result)
    {
        TranslateRuntimeUiText(ref __result);
    }

    private static void TranslateArcenWrapperInstance(ArcenUIWrapperedTMProText wrapper)
    {
        if (wrapper == null) return;
        string value = wrapper.GetCurrentText();
        if (LastTranslatedWrapperText.TryGetValue(wrapper, out var previous) &&
            string.Equals(previous, value, StringComparison.Ordinal))
            return;
        LastTranslatedWrapperText[wrapper] = value;
        string original = value;
        string dynamic = TranslateDynamicStatusText(value);
        if (!string.Equals(dynamic, value, StringComparison.Ordinal))
        {
            value = dynamic;
        }
        else
        {
            TranslateRuntimeUiText(ref value);
        }
        if (!string.Equals(original, value, StringComparison.Ordinal))
        {
            LastTranslatedWrapperText[wrapper] = value;
            wrapper.DirectlySetNextText(value);
            // ?? wrapper ? ReferenceText ???????????????
            // ??? tracker??????? TMP setter?
            if (wrapper.ReferenceText != null)
            {
                if (wrapper.ReferenceText.text != value) wrapper.ReferenceText.text = value;
                if (wrapper.ReferenceText.GetComponent<DynamicStatusTracker>() == null)
                    wrapper.ReferenceText.gameObject.AddComponent<DynamicStatusTracker>();
            }
        }
    }

    private static void TranslateArcenComponentText(object instance, FieldInfo textField)
    {
        if (instance == null || textField == null) return;
        try { TranslateArcenWrapperInstance(textField.GetValue(instance) as ArcenUIWrapperedTMProText); }
        catch { }
    }

    private static void TranslateArcenButton(ArcenUI_Button __instance)
    {
        TranslateArcenComponentText(__instance, AccessTools.Field(typeof(ArcenUI_Button), "Text"));
    }

    private static void TranslateArcenText(ArcenUI_Text __instance)
    {
        TranslateArcenComponentText(__instance, AccessTools.Field(typeof(ArcenUI_Text), "Text"));
    }

    // ========== Target detection (matches ChatLog and OngoingMessage TMP components) ==========
    // OngoingMessage uses "BasicText" (NOT "BasicTextUnderlay" — that's the prefab name, not the instance)
    private static bool NeedsChineseOverlay(TMP_Text instance)
    {
        string name = instance.name;
        return name == "ChatLog" || name == "BasicText";
    }

    private static bool IsChatLogTarget(TMP_Text instance) => instance.name == "ChatLog";
    private static bool IsOngoingTarget(TMP_Text instance) => instance.name == "BasicText";

    // ========== Legacy Text font replacement ==========
    [HarmonyPostfix]
    [HarmonyPatch(typeof(UnityEngine.UI.Text), "OnEnable")]
    private static void OnLegacyTextEnable(UnityEngine.UI.Text __instance)
    {
        AttachDynamicStatusTracker(__instance);
        string value = __instance.text;
        TranslateRuntimeUiText(ref value);
        if (!string.Equals(__instance.text, value, StringComparison.Ordinal)) __instance.text = value;
        if (cachedLegacyFont == null) return;
        if (__instance.font == cachedLegacyFont) return;
        __instance.font = cachedLegacyFont;
    }

    // ========== TMP font replacement (world-space: planet names, loading screen) ==========
    private static string TranslateDynamicStatusText(string value)
    {
        if (string.IsNullOrEmpty(value)) return value;
        value = value.Replace("Loading Timer:", "\u52a0\u8f7d\u8ba1\u65f6\u5668\uff1a", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Check For Extra Modules", "\u68c0\u67e5\u989d\u5916\u6a21\u5757", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Bring Cloaking Systems Online", "\u542f\u7528\u9690\u5f62\u7cfb\u7edf", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Inspect Aft Hatches", "\u68c0\u67e5\u540e\u8231\u95e8", StringComparison.OrdinalIgnoreCase);
        value = value.Replace("Eject Trash Into Hyperspace", "\u5c06\u5e9f\u7269\u5f39\u5c04\u5165\u8d85\u7a7a\u95f4", StringComparison.OrdinalIgnoreCase);

        int load = value.IndexOf("Load:", StringComparison.OrdinalIgnoreCase);
        int fps = value.IndexOf("FPS:", StringComparison.OrdinalIgnoreCase);
        if (load >= 0 && fps > load)
        {
            int timeStart = load + 5;
            while (timeStart < fps && char.IsWhiteSpace(value[timeStart])) timeStart++;
            int secondsEnd = value.IndexOf('s', timeStart);
            if (secondsEnd >= 0 && secondsEnd <= fps)
            {
                int fpsStart = fps + 4;
                while (fpsStart < value.Length && char.IsWhiteSpace(value[fpsStart])) fpsStart++;
                int fpsEnd = fpsStart;
                while (fpsEnd < value.Length && char.IsDigit(value[fpsEnd])) fpsEnd++;
                if (fpsEnd > fpsStart)
                {
                    string seconds = value.Substring(timeStart, secondsEnd - timeStart).Trim();
                    value = value.Substring(0, load) + "\u52a0\u8f7d\uff1a" + seconds + "\u79d2 \u5e27\u7387\uff1a" +
                        value.Substring(fpsStart, fpsEnd - fpsStart) + value.Substring(fpsEnd);
                }
            }
        }
        return value;
    }

    private sealed class DynamicStatusTracker : MonoBehaviour
    {
        private TMP_Text _text;

        private void Awake() { _text = GetComponent<TMP_Text>(); }

        private void Update()
        {
            if (_text == null) { Destroy(this); return; }
            string current = _text.text;
            string translated = TranslateDynamicStatusText(current);
            if (!string.Equals(current, translated, StringComparison.Ordinal)) _text.text = translated;
        }
    }

    private sealed class DynamicLegacyStatusTracker : MonoBehaviour
    {
        private UnityEngine.UI.Text _text;

        private void Awake() { _text = GetComponent<UnityEngine.UI.Text>(); }

        private void Update()
        {
            if (_text == null) { Destroy(this); return; }
            string current = _text.text;
            string translated = TranslateDynamicStatusText(current);
            if (!string.Equals(current, translated, StringComparison.Ordinal)) _text.text = translated;
        }
    }

    private static void ScanDynamicStatusCandidates()
    {
        bool found = false;
        foreach (TMP_Text text in Resources.FindObjectsOfTypeAll<TMP_Text>())
        {
            string value = text == null ? string.Empty : text.text ?? string.Empty;
            if (value.IndexOf("Load:", StringComparison.OrdinalIgnoreCase) >= 0 ||
                value.IndexOf("FPS:", StringComparison.OrdinalIgnoreCase) >= 0 ||
                value.IndexOf("Loading Timer:", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                AttachDynamicStatusTracker(text);
                found = true;
            }
        }
        foreach (UnityEngine.UI.Text text in Resources.FindObjectsOfTypeAll<UnityEngine.UI.Text>())
        {
            string value = text == null ? string.Empty : text.text ?? string.Empty;
            if (value.IndexOf("Load:", StringComparison.OrdinalIgnoreCase) >= 0 ||
                value.IndexOf("FPS:", StringComparison.OrdinalIgnoreCase) >= 0 ||
                value.IndexOf("Loading Timer:", StringComparison.OrdinalIgnoreCase) >= 0)
            {
                AttachDynamicStatusTracker(text);
                found = true;
            }
        }
        if (found) DynamicStatusTrackerAttached = true;
    }

    private static void AttachDynamicStatusTracker(TMP_Text instance)
    {
        if (instance == null) return;
        string value = instance.text ?? string.Empty;
        string objectName = instance.gameObject == null ? string.Empty : instance.gameObject.name;
        bool likelyStatus = objectName.IndexOf("load", StringComparison.OrdinalIgnoreCase) >= 0 ||
            objectName.IndexOf("fps", StringComparison.OrdinalIgnoreCase) >= 0 ||
            objectName.IndexOf("timer", StringComparison.OrdinalIgnoreCase) >= 0 ||
            objectName.IndexOf("status", StringComparison.OrdinalIgnoreCase) >= 0;
        if (!likelyStatus && value.IndexOf("Load:", StringComparison.OrdinalIgnoreCase) < 0 &&
            value.IndexOf("FPS:", StringComparison.OrdinalIgnoreCase) < 0 &&
            value.IndexOf("Loading Timer:", StringComparison.OrdinalIgnoreCase) < 0) return;
        if (instance.GetComponent<DynamicStatusTracker>() == null)
            instance.gameObject.AddComponent<DynamicStatusTracker>();
    }

    private static void AttachDynamicStatusTracker(UnityEngine.UI.Text instance)
    {
        if (instance == null) return;
        string value = instance.text ?? string.Empty;
        string objectName = instance.gameObject == null ? string.Empty : instance.gameObject.name;
        bool likelyStatus = objectName.IndexOf("load", StringComparison.OrdinalIgnoreCase) >= 0 ||
            objectName.IndexOf("fps", StringComparison.OrdinalIgnoreCase) >= 0 ||
            objectName.IndexOf("timer", StringComparison.OrdinalIgnoreCase) >= 0 ||
            objectName.IndexOf("status", StringComparison.OrdinalIgnoreCase) >= 0;
        if (!likelyStatus && value.IndexOf("Load:", StringComparison.OrdinalIgnoreCase) < 0 &&
            value.IndexOf("FPS:", StringComparison.OrdinalIgnoreCase) < 0 &&
            value.IndexOf("Loading Timer:", StringComparison.OrdinalIgnoreCase) < 0) return;
        if (instance.GetComponent<DynamicLegacyStatusTracker>() == null)
            instance.gameObject.AddComponent<DynamicLegacyStatusTracker>();
    }

    private static void OnTextMeshProEnable(TextMeshPro __instance)
    {
        AttachDynamicStatusTracker(__instance);
        TranslateCurrentTMPText(__instance);
        if (cachedTMPFont == null) return;
        if (__instance.font == cachedTMPFont) return;
        __instance.font = cachedTMPFont;
        __instance.UpdateFontAsset();
    }

    // ========== TMP font fallback (canvas UI, catches I18NFont4UnityGame timing gap) ==========
    private static void OnTextMeshProUGUIInternalUpdate(TextMeshProUGUI __instance)
    {
        TranslateCurrentTMPText(__instance);
        if (cachedTMPFont == null) return;
        if (__instance.font == cachedTMPFont) return;
        if (NeedsChineseOverlay(__instance)) return;
        __instance.font = cachedTMPFont;
        __instance.UpdateFontAsset();
    }

    // ========== ChatLog overlay (child of TMP, pixelation accepted) ==========
    private static void OnChatLogOverlay(TextMeshProUGUI __instance)
    {
        AttachDynamicStatusTracker(__instance);
        if (cachedLegacyFont == null) return;
        if (!NeedsChineseOverlay(__instance)) return;

        Transform existing = __instance.transform.Find("TMP_LegacyOverlay");
        if (existing != null) { Log("OVERLAY: already exists"); return; }

        __instance.color = new Color(0, 0, 0, 0);

        int fontSize = Math.Max(11, (int)(__instance.fontSize * 0.65f));

        var go = new GameObject("TMP_LegacyOverlay", typeof(RectTransform));
        go.transform.SetParent(__instance.transform, false);

        UnityEngine.UI.Text t = null;
        try { t = go.AddComponent<UnityEngine.UI.Text>(); }
        catch { t = go.GetComponent<UnityEngine.UI.Text>(); }
        if (t == null) { UnityEngine.Object.Destroy(go); Log("OVERLAY: AddComponent FAILED"); return; }

        // 2x render resolution to combat CanvasScaler pixelation
        Rect parentRect = __instance.rectTransform.rect;
        var rt = t.rectTransform;
        // [FIX] keep horizontal centered (x=0.5, same as original) but anchor vertical to
        // top (y=1) so the overlay top aligns with TMP's UpperLeft text origin. This fixes the
        // vertical drift on new messages without disturbing the horizontal position.
        rt.anchorMin = new Vector2(0.5f, 1f);
        rt.anchorMax = new Vector2(0.5f, 1f);
        rt.pivot = new Vector2(0.5f, 1f);   // 顶部枢轴：行数变化时向下长，字不跳
        rt.sizeDelta = new Vector2(parentRect.width * 2f, parentRect.height * 2f);
        rt.anchoredPosition = new Vector2(0f, 0f);
        rt.localScale = new Vector3(0.5f, 0.5f, 1f);

        t.font = cachedLegacyFont;
        t.fontSize = fontSize * 2;
        t.lineSpacing = 0.9664f;
        t.alignment = TextAnchor.UpperLeft;
        t.supportRichText = true;
        t.color = Color.white;
        t.verticalOverflow = VerticalWrapMode.Overflow;
        t.horizontalOverflow = HorizontalWrapMode.Wrap;
        t.raycastTarget = false;

        Log($"OVERLAY: created as child, fontSize={fontSize * 2} (2x), parent={parentRect.width}x{parentRect.height}");
        Log($"OVERLAY: anchor=(0.5,1) anchoredPos=({rt.anchoredPosition.x},{rt.anchoredPosition.y}) localPos=({rt.localPosition.x},{rt.localPosition.y}) parentRect=({parentRect.x},{parentRect.y},{parentRect.width},{parentRect.height})");
    }

    // ========== Message type classification ==========
    private static string ClassifyEntry(string content)
    {
        if (content.Contains("#3BF6D7")) return "JOURNAL";
        if (content.Contains("#ffba36")) return "TIP";
        if (content.Contains("#d35800")) return "WARDEN";
        if (content.Contains("#ffba00")) return "PLAYER_CHAT";
        if (content.Contains("#")) return "COLORED";
        return "PLAIN";
    }

    // ========== Overlay creation helper ==========
    private static UnityEngine.UI.Text EnsureOverlay(TMP_Text tmp)
    {
        Transform existing = tmp.transform.Find("TMP_LegacyOverlay");
        UnityEngine.UI.Text legacy = existing?.GetComponent<UnityEngine.UI.Text>();

        if (legacy == null)
        {
            // Create on-demand
            tmp.color = new Color(0, 0, 0, 0);
            int fontSize = Math.Max(11, (int)(tmp.fontSize * 0.65f));

            var go = new GameObject("TMP_LegacyOverlay", typeof(RectTransform));
            go.transform.SetParent(tmp.transform, false);

            try { legacy = go.AddComponent<UnityEngine.UI.Text>(); }
            catch { legacy = go.GetComponent<UnityEngine.UI.Text>(); }
            if (legacy == null) { UnityEngine.Object.Destroy(go); return null; }

            var rt = legacy.rectTransform;
            // [FIX] same anchor as OnChatLogOverlay: horizontal centered, vertical top.
            rt.anchorMin = new Vector2(0.5f, 1f);
            rt.anchorMax = new Vector2(0.5f, 1f);
            // pivot 必须在顶部：sizeDelta 随行数变化时，若 pivot 在中心，
            // 文本框会以中心为轴上下扩张，字就跟着上下跳（聊天框的抖动就是这个）
            rt.pivot = new Vector2(0.5f, 1f);
            rt.localScale = new Vector3(0.5f, 0.5f, 1f);

            legacy.font = cachedLegacyFont;
            legacy.fontSize = fontSize * 2;
            legacy.lineSpacing = 0.9664f;
            legacy.alignment = TextAnchor.UpperLeft;
            legacy.supportRichText = true;
            legacy.color = Color.white;
            legacy.verticalOverflow = VerticalWrapMode.Overflow;
            legacy.horizontalOverflow = HorizontalWrapMode.Wrap;
            legacy.raycastTarget = false;

            Log($"OVERLAY: on-demand created for '{tmp.name}', fontSize={fontSize * 2} (2x)");
        }

        // [FIX] Refresh sizeDelta from current parent rect. BasicText's height changes with
        // content and its on-demand creation path has no initial sizeDelta, so it MUST be set
        // here. For ChatLog this is a stable re-apply (size set at OnEnable). The vertical drift
        // was fixed by the top anchor (y=1), not by removing this line.
        Rect parentRect = tmp.rectTransform.rect;
        legacy.rectTransform.sizeDelta = new Vector2(parentRect.width * 2f, parentRect.height * 2f);
        Vector3 ap = legacy.rectTransform.anchoredPosition;
        Vector3 lp = legacy.rectTransform.localPosition;
        Log($"ENSURE: name='{tmp.name}' parentRect=({parentRect.x},{parentRect.y},{parentRect.width},{parentRect.height}) anchoredPos=({ap.x},{ap.y}) localPos=({lp.x},{lp.y}) sizeDelta=({legacy.rectTransform.sizeDelta.x},{legacy.rectTransform.sizeDelta.y})");

        return legacy;
    }

    // ========== LAYER: set_text display interception ==========
    // Disabled in release build. Global setter hooks run for thousands of text updates per frame.

    private static void OnTMPTextSetText(TMP_Text __instance, string value)
    {
        if (cachedLegacyFont == null) return;
        string text = value ?? "";
        bool hasDamage = text.Contains("_") || text.Contains("?");

        // Fast path: known targets
        if (NeedsChineseOverlay(__instance))
        {
            UnityEngine.UI.Text legacy = EnsureOverlay(__instance);
            if (legacy == null) return;

            renderCounter++;
            if (hasDamage)
            {
                string restored = IsChatLogTarget(__instance)
                    ? RestoreChatLogText(text) : RestoreOngoingText(text);
                if (restored == text)
                    Log($"RENDER#{renderCounter}: NO_RESTORE_NEEDED (or failed)");
                legacy.text = StripRichTextRegex.Replace(restored, "");
            }
            else
            {
                legacy.text = StripRichTextRegex.Replace(text, "");
            }
            return;
        }
    }

    private static readonly Regex EntryContentRegex = new Regex(
        @"<link=\d+><u>[^<]+</u>\s+(?<content>.*?)</link>",
        RegexOptions.Compiled | RegexOptions.Singleline);

    // OngoingMessage format: <link=N>content</link> (no <u> time prefix)
    private static readonly Regex OngoingEntryRegex = new Regex(
        @"<link=\d+>(?<content>.*?)</link>",
        RegexOptions.Compiled | RegexOptions.Singleline);

    private static string RestoreChatLogText(string fullText)
    {
        int matchCount = 0, underscoreCount = 0, restoredCount = 0;
        string result = EntryContentRegex.Replace(fullText, match =>
        {
            matchCount++;
            string rawContent = match.Groups["content"].Value;
            string content = StripRichTextRegex.Replace(rawContent, "");
            if (!content.Contains("_") && !content.Contains("?")) return match.Value;
            underscoreCount++;

            string restored = TryRestoreContent(content);
            if (restored == content)
            {
                Log($"RENDER#{renderCounter}: MATCH_FAILED raw=\"{Truncate(rawContent, 120)}\" stripped=\"{Truncate(content, 80)}\"");
                return match.Value;
            }

            restoredCount++;
            string type = ClassifyEntry(content);
            int prefixLen = match.Value.Length - rawContent.Length;
            string prefix = match.Value.Substring(0, prefixLen);
            string assembled = prefix + restored;
            // Fix duplicate <color= from regex eating it into prefix
            if (prefix.Length >= 7 && prefix.EndsWith("<color=") && restored.StartsWith("<color="))
                assembled = prefix.Substring(0, prefixLen - 7) + restored;
            Log($"RENDER#{renderCounter}: MATCH_OK type={type}");
            Log($"RENDER#{renderCounter}:  prefix[{prefixLen}]=\"{prefix}\"");
            Log($"RENDER#{renderCounter}:  content[{content.Length}]->\"{Truncate(restored, 80)}\"");
            Log($"RENDER#{renderCounter}:  assembled=\"{Truncate(assembled, 120)}\"");
            return assembled;
        });

        Log($"RENDER#{renderCounter}: RESTORE_SUMMARY matches={matchCount} underscored={underscoreCount} restored={restoredCount} captures_in_list={capturedMessages.Count}");
        return result;
    }

    private static string RestoreOngoingText(string fullText)
    {
        int matchCount = 0, underscoreCount = 0, restoredCount = 0;
        string result = OngoingEntryRegex.Replace(fullText, match =>
        {
            matchCount++;
            string rawContent = match.Groups["content"].Value;
            string content = StripRichTextRegex.Replace(rawContent, "");
            if (!content.Contains("_") && !content.Contains("?")) return match.Value;
            underscoreCount++;

            string restored = TryRestoreContent(content);
            if (restored == content) return match.Value;

            restoredCount++;
            int prefixLen = match.Value.Length - rawContent.Length;
            string prefix = match.Value.Substring(0, prefixLen);
            Log($"RENDER#{renderCounter}: ONGOING_MATCH_OK content->\"{Truncate(restored, 80)}\"");
            return prefix + restored;
        });

        Log($"RENDER#{renderCounter}: ONGOING_RESTORE_SUMMARY matches={matchCount} underscored={underscoreCount} restored={restoredCount} captures_in_list={capturedMessages.Count}");
        return result;
    }

    private static string TryRestoreContent(string content)
    {
        lock (captureLock)
        {
            // Log what we're searching with
            Log($"RENDER#{renderCounter}:  TRY_MATCH for content=\"{Truncate(content, 80)}\"");
            for (int i = capturedMessages.Count - 1; i >= 0; i--)
            {
                bool match = IsContentMatch(capturedMessages[i], content);
                if (match)
                {
                    Log($"RENDER#{renderCounter}:  FOUND_MATCH at index {i}: \"{Truncate(capturedMessages[i], 80)}\"");
                    return capturedMessages[i];
                }
            }
            Log($"RENDER#{renderCounter}:  NO_MATCH in {capturedMessages.Count} captures");
        }
        return content;
    }
}
