# SPDX-License-Identifier: MIT
# AI-generated code - see AI_GENERATED.md.
#
# Reproducible local Windows build. Run from a checkout with the runtime and
# build requirements installed:
#   .\scripts\build_windows.ps1 -Python .\.venv\Scripts\python.exe
#
# -DependencyPath is only for development layouts that vendor wheels outside
# site-packages (for example -DependencyPath tools\pydeps).

#requires -Version 5.1
[CmdletBinding()]
param(
    [string]$Python = "python",
    [string]$DependencyPath = "",
    [switch]$SkipArchive
)

$ErrorActionPreference = "Stop"
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $Root
$env:PYTHONUTF8 = "1"

function Invoke-PythonChecked {
    param([string[]]$Arguments)
    # PyInstaller logs to stderr.  Keep "Stop" for cmdlets, but not for native
    # stderr records; the exit code below is the source of truth.
    $previous = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    & $Python @Arguments
    $code = $LASTEXITCODE
    $ErrorActionPreference = $previous
    if ($code -ne 0) { throw "Command failed with exit code $code" }
}

$ExtraPaths = @()
if ($DependencyPath) {
    $Dep = (Resolve-Path $DependencyPath).Path
    $ExtraPaths = @("--paths", $Dep)
    $env:PYTHONPATH = "$Root;$Dep"
} else {
    $env:PYTHONPATH = $Root
}

$DistRoot = Join-Path $Root "dist"
$AppDist = Join-Path $DistRoot "BlueTagDesk"
$BuildRoot = Join-Path $Root "build"
$Icon = (Resolve-Path (Join-Path $Root "assets\bluetag.ico")).Path

# PyInstaller replaces its output folder, but a previous portable copy may
# contain read-only docs/screenshots.  Clear those attributes and the old
# output first so a rebuild from a downloaded/extracted release also works.
if (Test-Path -LiteralPath $AppDist) {
    Get-ChildItem -LiteralPath $AppDist -Recurse -Force | ForEach-Object {
        if (-not $_.PSIsContainer -and $_.IsReadOnly) { $_.IsReadOnly = $false }
    }
    Remove-Item -LiteralPath $AppDist -Recurse -Force
}

Write-Host "[1/4] Building BlueTagDesk.exe (PySide6 GUI) ..."
$GuiArgs = @(
    "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--console",
    "--name", "BlueTagDesk", "--icon", $Icon,
    "--distpath", $DistRoot, "--workpath", (Join-Path $BuildRoot "gui"),
    "--specpath", (Join-Path $BuildRoot "specs"),
    "--paths", $Root
) + $ExtraPaths + @("packaging/gui_entry.py")
Invoke-PythonChecked $GuiArgs

if (-not (Test-Path (Join-Path $AppDist "BlueTagDesk.exe"))) {
    throw "GUI build did not produce BlueTagDesk.exe"
}

Write-Host "[2/4] Building BlueTagWorker.exe (headless BLE worker) ..."
$WorkerArgs = @(
    "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--console",
    "--name", "BlueTagWorker", "--icon", $Icon,
    "--distpath", $AppDist, "--workpath", (Join-Path $BuildRoot "worker"),
    "--specpath", (Join-Path $BuildRoot "specs"),
    "--paths", $Root, "--collect-all", "bleak", "--collect-all", "winrt"
) + $ExtraPaths + @("packaging/worker_entry.py")
Invoke-PythonChecked $WorkerArgs

$WorkerExe = Join-Path $AppDist "BlueTagWorker\BlueTagWorker.exe"
if (-not (Test-Path $WorkerExe)) { throw "Worker build did not produce BlueTagWorker.exe" }

Write-Host "[3/4] Adding portable documentation and assets ..."
Copy-Item -LiteralPath (Join-Path $Root "LICENSE") -Destination $AppDist -Force
Copy-Item -LiteralPath (Join-Path $Root "AI_GENERATED.md") -Destination $AppDist -Force
Copy-Item -LiteralPath (Join-Path $Root "CHANGELOG.md") -Destination $AppDist -Force
Copy-Item -LiteralPath (Join-Path $Root "THIRD_PARTY_NOTICES.md") -Destination $AppDist -Force
$DistDocs = Join-Path $AppDist "docs"
$DistAssets = Join-Path $AppDist "assets"
New-Item -ItemType Directory -Path $DistDocs, $DistAssets -Force | Out-Null
Copy-Item -Path (Join-Path $Root "docs\*") -Destination $DistDocs -Recurse -Force
Copy-Item -Path (Join-Path $Root "assets\*") -Destination $DistAssets -Recurse -Force

if (-not $SkipArchive) {
    Write-Host "[4/4] Creating UTF-8 named portable archive ..."
    Invoke-PythonChecked @((Join-Path $Root "scripts\package_release.py"))
} else {
    Write-Host "[4/4] Archive skipped (-SkipArchive)."
}

Write-Host ""
Write-Host "Build complete:"
Write-Host "  GUI:    $AppDist\BlueTagDesk.exe"
Write-Host "  Worker: $WorkerExe"
Write-Host "  Tests:  python -m unittest discover -s tests -v"
