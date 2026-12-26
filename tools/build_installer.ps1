param(
    [Parameter(Mandatory = $false)]
    [string]$GameRoot = (Split-Path -Parent $PSScriptRoot)
)

$ErrorActionPreference = 'Stop'
$repo = Split-Path -Parent $PSScriptRoot
$game = (Resolve-Path $GameRoot).Path
$commit = (& git -C $repo rev-parse HEAD).Trim()

Write-Host "Building XML translation payload from $game" -ForegroundColor Cyan
& python (Join-Path $repo 'tools\make_translation_package.py') `
    --game-root $game --source-commit $commit
if ($LASTEXITCODE -ne 0) { throw "make_translation_package.py failed" }

$out = Join-Path $repo 'dist\installer'
New-Item -ItemType Directory -Force -Path $out | Out-Null
Write-Host "Publishing self-contained installer" -ForegroundColor Cyan
& dotnet publish (Join-Path $repo 'installer\Installer.csproj') `
    -c Release -r win-x64 --self-contained true `
    -p:PublishSingleFile=true `
    -p:IncludeNativeLibrariesForSelfExtract=true `
    -p:EnableCompressionInSingleFile=true `
    -o $out
if ($LASTEXITCODE -ne 0) { throw "dotnet publish failed" }

$exe = Join-Path $out 'AIWar2_ChineseTranslation_Installer.exe'
& $exe --self-test $game
if ($LASTEXITCODE -ne 0) { throw "installer self-test failed" }
Write-Host "Installer ready: $exe" -ForegroundColor Green
