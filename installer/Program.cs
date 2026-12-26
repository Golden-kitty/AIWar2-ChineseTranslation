using System.Diagnostics;
using System.IO.Compression;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using Microsoft.Win32;

namespace AIWar2ChineseTranslation;

internal sealed class PackageManifest
{
    public string packageVersion { get; set; } = "";
    public string gameVersion { get; set; } = "";
    public string sourceRepository { get; set; } = "";
    public string sourceCommit { get; set; } = "";
    public List<string> modTranslationAllowlist { get; set; } = new();
    public List<PackageFile> files { get; set; } = new();
}

internal sealed class PackageFile
{
    public string path { get; set; } = "";
    public string originalSha256 { get; set; } = "";
    public string patchedSha256 { get; set; } = "";
    public long size { get; set; }
    public string modId { get; set; } = "";
}

internal sealed class InstallRecord
{
    public string packageVersion { get; set; } = "";
    public string gameRoot { get; set; } = "";
    public string backupDirectory { get; set; } = "";
    public List<PackageFile> files { get; set; } = new();
}

internal static class Program
{
    [STAThread]
    private static void Main(string[] args)
    {
        if (args.Length == 2 && string.Equals(args[0], "--self-test", StringComparison.OrdinalIgnoreCase))
        {
            Environment.ExitCode = SelfTest(args[1]) ? 0 : 2;
            return;
        }
        ApplicationConfiguration.Initialize();
        Application.Run(new InstallerForm());
    }

    private static bool SelfTest(string root)
    {
        try
        {
            var assembly = Assembly.GetExecutingAssembly();
            using var stream = assembly.GetManifestResourceStream("AIWar2ChineseTranslation.Payload.zip");
            if (stream is null) throw new InvalidDataException("Payload.zip missing; resources=" + string.Join(",", assembly.GetManifestResourceNames()));
            using var zip = new ZipArchive(stream, ZipArchiveMode.Read);
            using var reader = new StreamReader(zip.GetEntry("manifest.json")!.Open(), Encoding.UTF8);
            var manifest = JsonSerializer.Deserialize<PackageManifest>(reader.ReadToEnd(), new JsonSerializerOptions { PropertyNameCaseInsensitive = true })!;
            var versionPath = Path.Combine(root, "GameData", "Configuration", "GameVersion", "KDL_GameVersions.xml");
            var versionText = File.ReadAllText(versionPath, Encoding.UTF8);
            var matches = Regex.Matches(versionText, @"major_version=""(\d+)""[^>]*minor_version=""(\d+)""", RegexOptions.IgnoreCase);
            var version = matches.Count == 0 ? "" : matches[^1].Groups[1].Value + matches[^1].Groups[2].Value.PadLeft(3, '0');
            if (!string.Equals(version, manifest.gameVersion, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException($"version {version} != {manifest.gameVersion}");
            var original = 0;
            var patched = 0;
            var optionalModified = 0;
            var bad = 0;
            foreach (var file in manifest.files)
            {
                var path = Path.Combine(root, file.path.Replace('/', Path.DirectorySeparatorChar));
                if (!File.Exists(path))
                {
                    // Optional bootstrap/plugin files are expected to be absent
                    // before the first installation. XML files always carry an
                    // original hash and remain mandatory for the version check.
                    if (!string.IsNullOrEmpty(file.originalSha256)) bad++;
                }
                else
                {
                    var hash = HashFile(path);
                    if (hash == file.originalSha256) original++;
                    else if (hash == file.patchedSha256) patched++;
                    else if (string.IsNullOrEmpty(file.originalSha256)) optionalModified++;
                    else bad++;
                }
                if (zip.GetEntry("payload/" + file.path) is null) bad++;
            }
            Console.WriteLine($"SELF_TEST files={manifest.files.Count} original={original} patched={patched} optionalModified={optionalModified} failures={bad} version={version}");
            return bad == 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("SELF_TEST failed: " + ex.Message);
            return false;
        }
    }

    private static string HashFile(string path)
    {
        using var sha = SHA256.Create();
        using var stream = File.OpenRead(path);
        return Convert.ToHexString(sha.ComputeHash(stream)).ToLowerInvariant();
    }

}

internal sealed class InstallerForm : Form
{
    private readonly TextBox _pathBox = new();
    private readonly RichTextBox _log = new();
    private readonly Button _install = new();
    private readonly Button _uninstall = new();
    private static readonly JsonSerializerOptions JsonOptions = new() { PropertyNameCaseInsensitive = true };

    public InstallerForm()
    {
        Text = "AI War 2 简体中文汉化安装器";
        Width = 760;
        Height = 520;
        MinimumSize = new Size(680, 430);
        StartPosition = FormStartPosition.CenterScreen;

        var title = new Label { Text = "AI War 2 简体中文汉化", AutoSize = true, Font = new Font("Microsoft YaHei UI", 16, FontStyle.Bold), Location = new Point(18, 16) };
        var hint = new Label { Text = "包含本体与 4 个 DLC。安装器只替换版本匹配且未被用户改动的 XML 文件。", AutoSize = true, Location = new Point(20, 53) };
        var pathLabel = new Label { Text = "游戏目录", AutoSize = true, Location = new Point(20, 91) };
        _pathBox.Location = new Point(85, 87);
        _pathBox.Anchor = AnchorStyles.Top | AnchorStyles.Left | AnchorStyles.Right;
        _pathBox.Width = 535;
        var browse = new Button { Text = "浏览...", Location = new Point(630, 85), Width = 90, Anchor = AnchorStyles.Top | AnchorStyles.Right };
        browse.Click += (_, _) => BrowseGame();
        var detect = new Button { Text = "自动检测", Location = new Point(20, 124), Width = 100 };
        detect.Click += (_, _) => DetectGame();
        _install.Text = "安装汉化";
        _install.Location = new Point(130, 124);
        _install.Width = 120;
        _install.Click += (_, _) => Install();
        _uninstall.Text = "卸载并恢复备份";
        _uninstall.Location = new Point(260, 124);
        _uninstall.Width = 150;
        _uninstall.Click += (_, _) => Uninstall();
        var close = new Button { Text = "关闭", Location = new Point(630, 124), Width = 90, Anchor = AnchorStyles.Top | AnchorStyles.Right };
        close.Click += (_, _) => Close();
        _log.Location = new Point(20, 170);
        _log.Size = new Size(700, 295);
        _log.Anchor = AnchorStyles.Top | AnchorStyles.Bottom | AnchorStyles.Left | AnchorStyles.Right;
        _log.ReadOnly = true;
        _log.Font = new Font("Consolas", 9);
        Controls.AddRange(new Control[] { title, hint, pathLabel, _pathBox, browse, detect, _install, _uninstall, close, _log });
        Shown += (_, _) => DetectGame();
    }

    private void WriteLog(string text)
    {
        _log.AppendText($"[{DateTime.Now:HH:mm:ss}] {text}{Environment.NewLine}");
        _log.SelectionStart = _log.TextLength;
        _log.ScrollToCaret();
    }

    private static bool IsGameDirectory(string? path)
    {
        if (string.IsNullOrWhiteSpace(path)) return false;
        return File.Exists(Path.Combine(path, "AIWar2.exe")) &&
               File.Exists(Path.Combine(path, "GameData", "ReferenceTranslation", "AIWar2Text.xml"));
    }

    private static IEnumerable<string> SteamRoots()
    {
        var roots = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        void Add(string? value)
        {
            if (!string.IsNullOrWhiteSpace(value)) roots.Add(value.Trim().Trim('"'));
        }

        Add(Environment.GetEnvironmentVariable("ProgramFiles(x86)"));
        Add(Environment.GetEnvironmentVariable("ProgramFiles"));
        foreach (var hive in new[] { RegistryHive.LocalMachine, RegistryHive.CurrentUser })
        {
            foreach (var view in new[] { RegistryView.Registry64, RegistryView.Registry32 })
            {
                try
                {
                    using var h = RegistryKey.OpenBaseKey(hive, view);
                    Add(h.OpenSubKey(@"Software\Valve\Steam")?.GetValue("InstallPath")?.ToString());
                    Add(h.OpenSubKey(@"Software\Valve\Steam")?.GetValue("SteamPath")?.ToString());
                }
                catch { }
            }
        }

        var common = new[]
        {
            @"C:\Program Files (x86)\Steam", @"C:\Program Files\Steam",
            @"D:\Steam", @"D:\SteamLibrary", @"D:\GamePlatform\Steam",
            @"E:\Steam", @"E:\SteamLibrary", @"F:\SteamLibrary"
        };
        foreach (var p in common) Add(p);
        foreach (var root in roots.ToArray())
        {
            var vdf = Path.Combine(root, "steamapps", "libraryfolders.vdf");
            if (!File.Exists(vdf)) continue;
            try
            {
                var text = File.ReadAllText(vdf, Encoding.UTF8);
                foreach (Match m in Regex.Matches(text, @"""path""\s+""([^""]+)""", RegexOptions.IgnoreCase))
                    Add(m.Groups[1].Value.Replace("\\\\", "\\"));
            }
            catch { }
        }
        return roots;
    }

    private static List<string> WorkshopRoots()
    {
        var roots = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        foreach (var steam in SteamRoots())
        {
            var workshop = Path.Combine(steam, "steamapps", "workshop", "content", "573410");
            if (Directory.Exists(workshop)) roots.Add(workshop);
        }
        return roots.ToList();
    }

    private void DetectGame()
    {
        foreach (var candidate in Candidates())
        {
            if (IsGameDirectory(candidate))
            {
                _pathBox.Text = candidate;
                WriteLog($"已检测到游戏目录：{candidate}");
                return;
            }
        }
        WriteLog("没有自动检测到游戏目录，请点击“浏览...”选择 AI War 2 文件夹。");
    }

    private IEnumerable<string> Candidates()
    {
        var seen = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
        var yieldReturn = new List<string>();
        void Add(string? p)
        {
            if (!string.IsNullOrWhiteSpace(p) && seen.Add(Path.GetFullPath(p))) yieldReturn.Add(Path.GetFullPath(p));
        }
        Add(Path.GetDirectoryName(Application.ExecutablePath));
        foreach (var steam in SteamRoots()) Add(Path.Combine(steam, "steamapps", "common", "AI War 2"));
        foreach (var steam in SteamRoots())
        {
            var apps = Path.Combine(steam, "steamapps");
            if (!Directory.Exists(apps)) continue;
            foreach (var manifest in Directory.EnumerateFiles(apps, "appmanifest_573410.acf", SearchOption.TopDirectoryOnly))
                Add(Path.Combine(apps, "common", "AI War 2"));
        }
        return yieldReturn;
    }

    private void BrowseGame()
    {
        using var dialog = new FolderBrowserDialog { Description = "选择 AI War 2 游戏目录", UseDescriptionForTitle = true };
        if (IsGameDirectory(_pathBox.Text)) dialog.SelectedPath = _pathBox.Text;
        if (dialog.ShowDialog(this) == DialogResult.OK)
        {
            _pathBox.Text = dialog.SelectedPath;
            WriteLog($"已选择：{dialog.SelectedPath}");
        }
    }

    private static string HashFile(string path)
    {
        using var sha = SHA256.Create();
        using var stream = File.OpenRead(path);
        return Convert.ToHexString(sha.ComputeHash(stream)).ToLowerInvariant();
    }

    private static string GameVersion(string root)
    {
        var path = Path.Combine(root, "GameData", "Configuration", "GameVersion", "KDL_GameVersions.xml");
        var text = File.ReadAllText(path, Encoding.UTF8);
        var matches = Regex.Matches(text, @"major_version=""(\d+)""[^>]*minor_version=""(\d+)""", RegexOptions.IgnoreCase);
        if (matches.Count == 0) return "";
        var last = matches[^1];
        return last.Groups[1].Value + last.Groups[2].Value.PadLeft(3, '0');
    }

    private bool OpenPackage(out PackageManifest manifest, out ZipArchive package)
    {
        manifest = new PackageManifest();
        package = null!;
        var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("AIWar2ChineseTranslation.Payload.zip");
        if (stream is null) { WriteLog("安装包内缺少 Payload.zip。"); return false; }
        package = new ZipArchive(stream, ZipArchiveMode.Read, leaveOpen: false);
        var entry = package.GetEntry("manifest.json");
        if (entry is null) { package.Dispose(); WriteLog("安装包内缺少 manifest.json。"); return false; }
        using var reader = new StreamReader(entry.Open(), Encoding.UTF8);
        manifest = JsonSerializer.Deserialize<PackageManifest>(reader.ReadToEnd(), JsonOptions) ?? new PackageManifest();
        if (manifest.files.Count == 0) { package.Dispose(); WriteLog("安装包清单为空。"); return false; }
        return true;
    }

    private bool CheckGame(string root, PackageManifest manifest)
    {
        if (!IsGameDirectory(root)) { WriteLog("所选目录不是 AI War 2 安装目录。"); return false; }
        var version = GameVersion(root);
        if (!string.Equals(version, manifest.gameVersion, StringComparison.OrdinalIgnoreCase))
        {
            WriteLog($"版本不匹配：检测到 {version}，安装包需要 {manifest.gameVersion}。已停止，避免覆盖错误版本。");
            return false;
        }
        if (Process.GetProcessesByName("AIWar2").Length > 0)
        {
            WriteLog("AI War 2 正在运行，请退出游戏后再安装。");
            return false;
        }
        return true;
    }

    private void Install()
    {
        var root = _pathBox.Text.Trim();
        if (!OpenPackage(out var manifest, out var package)) return;
        using (package)
        {
            if (!CheckGame(root, manifest)) return;
            // BepInEx's AssemblyRedirector enumerates this directory during
            // preloading even when no compatible core DLL is shipped.
            // Creating it keeps the optional UI plugins usable on a clean game.
            Directory.CreateDirectory(Path.Combine(root, "PatchedAssemblies"));
            var installedModIds = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var modId in manifest.modTranslationAllowlist)
            {
                if (Directory.Exists(Path.Combine(root, "XMLMods", modId))) installedModIds.Add(modId);
            }
            var workshopRoots = WorkshopRoots();
            var workshopFolderCount = workshopRoots.Sum(path => Directory.EnumerateDirectories(path).Count());
            WriteLog($"模组智能侦测：命中清单 {installedModIds.Count}/{manifest.modTranslationAllowlist.Count} 个 XMLMods 模组，Steam Workshop 内容目录 {workshopFolderCount} 个。仅同步已安装且命中清单的模组。");
            var backup = Path.Combine(root, "AIW2_ChineseTranslation_Backup", DateTime.Now.ToString("yyyyMMdd_HHmmss"));
            var installed = new List<PackageFile>();
            var skipped = 0;
            var skippedMods = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            foreach (var file in manifest.files)
            {
                if (!string.IsNullOrEmpty(file.modId) && !installedModIds.Contains(file.modId))
                {
                    skipped++;
                    skippedMods.Add(file.modId);
                    continue;
                }
                var target = Path.Combine(root, file.path.Replace('/', Path.DirectorySeparatorChar));
                var current = File.Exists(target) ? HashFile(target) : "";
                if (current == file.patchedSha256) { installed.Add(file); continue; }
                if (!string.IsNullOrEmpty(file.originalSha256) && current != file.originalSha256)
                {
                    skipped++;
                    WriteLog($"跳过已修改文件：{file.path}");
                    continue;
                }
                var entry = package.GetEntry("payload/" + file.path);
                if (entry is null) { skipped++; WriteLog($"安装包缺少文件：{file.path}"); continue; }
                if (File.Exists(target))
                {
                    var backupPath = Path.Combine(backup, file.path.Replace('/', Path.DirectorySeparatorChar));
                    Directory.CreateDirectory(Path.GetDirectoryName(backupPath)!);
                    File.Copy(target, backupPath, overwrite: true);
                }
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                using var input = entry.Open();
                using var output = File.Create(target);
                input.CopyTo(output);
                installed.Add(file);
            }
            Directory.CreateDirectory(backup);
            var record = new InstallRecord { packageVersion = manifest.packageVersion, gameRoot = root, backupDirectory = backup, files = installed };
            File.WriteAllText(Path.Combine(root, "AIW2_ChineseTranslation.install.json"), JsonSerializer.Serialize(record, new JsonSerializerOptions { WriteIndented = true }), Encoding.UTF8);
            WriteLog($"安装完成：写入 {installed.Count} 个文件，跳过 {skipped} 个文件。");
            if (skippedMods.Count > 0) WriteLog($"未安装或未命中清单的模组已跳过：{string.Join(", ", skippedMods.OrderBy(x => x))}");
            WriteLog("请重启游戏。Steam 更新或验证文件后，需要重新运行本安装器。");
            MessageBox.Show(this, $"汉化安装完成。\n写入 {installed.Count} 个文件，跳过 {skipped} 个文件。\n\n请重启 AI War 2。", "安装完成", MessageBoxButtons.OK, MessageBoxIcon.Information);
        }
    }

    private void Uninstall()
    {
        var root = _pathBox.Text.Trim();
        var marker = Path.Combine(root, "AIW2_ChineseTranslation.install.json");
        if (!File.Exists(marker)) { WriteLog("没有找到本安装器的安装记录。"); return; }
        if (Process.GetProcessesByName("AIWar2").Length > 0) { WriteLog("AI War 2 正在运行，请退出游戏后再卸载。"); return; }
        var record = JsonSerializer.Deserialize<InstallRecord>(File.ReadAllText(marker, Encoding.UTF8), JsonOptions);
        if (record is null) { WriteLog("安装记录无法读取。"); return; }
        var restored = 0;
        var changed = 0;
        foreach (var file in record.files)
        {
            var target = Path.Combine(root, file.path.Replace('/', Path.DirectorySeparatorChar));
            if (!File.Exists(target) || HashFile(target) != file.patchedSha256) { changed++; continue; }
            var backup = Path.Combine(record.backupDirectory, file.path.Replace('/', Path.DirectorySeparatorChar));
            if (File.Exists(backup)) { File.Copy(backup, target, overwrite: true); restored++; }
            else { File.Delete(target); restored++; }
        }
        File.Delete(marker);
        WriteLog($"卸载完成：恢复 {restored} 个文件，保留 {changed} 个被用户改动的文件。");
        MessageBox.Show(this, $"卸载完成。\n恢复 {restored} 个文件。\n保留 {changed} 个检测到改动的文件。", "卸载完成", MessageBoxButtons.OK, MessageBoxIcon.Information);
    }
}
