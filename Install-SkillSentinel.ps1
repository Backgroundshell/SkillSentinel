# SkillSentinel 0.5.2 TEST - run from a reviewed source checkout.
# Installs third-party software only after explicit user confirmation.
[CmdletBinding()]
param(
    [ValidateSet('Install','Check','Repair')][string]$Mode = 'Install'
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
if (-not $env:LOCALAPPDATA) { throw 'LOCALAPPDATA is not available.' }
$root = Join-Path $env:LOCALAPPDATA 'AIWorkflow\SkillSpector'
$setup = Join-Path $root 'setup-v0.5.2'
$app = Join-Path $setup 'app'
$scannerEnv = Join-Path $setup 'skillspector-2.14.0'
$evaluatorEnv = Join-Path $setup 'skillevaluator-1.5.0'
$scannerPy = Join-Path $scannerEnv 'Scripts\python.exe'
$evaluatorPy = Join-Path $evaluatorEnv 'Scripts\python.exe'
$scannerW = Join-Path $scannerEnv 'Scripts\pythonw.exe'
$scannerExe = Join-Path $scannerEnv 'Scripts\skillspector.exe'
$evaluatorExe = Join-Path $evaluatorEnv 'Scripts\skillevaluator.exe'
$source = Join-Path $PSScriptRoot 'src\launcher.py'

function Invoke-Checked {
    param([string]$Exe, [string[]]$Arguments)
    & $Exe @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed (exit $LASTEXITCODE): $Exe" }
}
function Find-Python {
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python313\python.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe')
    )
    $launcher = Get-Command py.exe -CommandType Application -ErrorAction SilentlyContinue
    if ($launcher) {
        foreach ($selector in @('-3.13','-3.12')) {
            # Windows PowerShell 5.1 can turn native stderr into a terminating
            # error with ErrorActionPreference=Stop. A missing runtime is expected.
            try {
                $candidate = & $launcher.Source $selector -I -c 'import sys; print(sys.executable)' 2>$null
                if ($LASTEXITCODE -eq 0 -and $candidate) { $candidates += [string]($candidate | Select-Object -Last 1) }
            } catch {
                continue
            }
        }
    }
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) {
            try {
                & $candidate -I -c 'import sys, tkinter; sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and sys.prefix == sys.base_prefix else 1)' 2>$null
                if ($LASTEXITCODE -eq 0) { return $candidate }
            } catch {
                continue
            }
        }
    }
    return $null
}
function Confirm-Step([string]$Message) {
    if ((Read-Host "$Message [y/N]") -notmatch '^(y|yes)$') { throw 'Cancelled by user.' }
}
function Install-Wheel {
    param([string]$Python, [string]$Url, [string]$Digest, [string]$Filename)
    $cache = Join-Path $setup 'verified-wheels'
    New-Item -ItemType Directory -Force -Path $cache | Out-Null
    $wheel = Join-Path $cache $Filename
    $partial = "$wheel.partial"
    if (-not (Test-Path -LiteralPath $wheel) -or (Get-FileHash -LiteralPath $wheel -Algorithm SHA256).Hash -ne $Digest) {
        Invoke-WebRequest -UseBasicParsing -Uri $Url -OutFile $partial
        if ((Get-FileHash -LiteralPath $partial -Algorithm SHA256).Hash -ne $Digest) { throw "Wheel hash mismatch: $Filename. Nothing from this file was installed." }
        Move-Item -LiteralPath $partial -Destination $wheel -Force
    }
    $arguments = @('-I','-m','pip','--isolated','--disable-pip-version-check','--no-input','install','--only-binary=:all:','--index-url','https://pypi.org/simple')
    if ($Mode -eq 'Repair') { $arguments += '--force-reinstall' }
    $arguments += $wheel
    Invoke-Checked -Exe $Python -Arguments $arguments
}
function Check-Setup {
    foreach ($file in @($scannerPy,$evaluatorPy,$scannerW,$scannerExe,$evaluatorExe,(Join-Path $app 'launcher.py'))) {
        if (-not (Test-Path -LiteralPath $file -PathType Leaf)) { throw "Missing setup component: $file" }
    }
    Invoke-Checked -Exe $scannerPy -Arguments @('-I','-c','import sys, tkinter, importlib.metadata as m; sys.exit(0 if sys.prefix != sys.base_prefix and m.version(sys.argv[1]) == sys.argv[2] else 1)','skillspector','2.14.0')
    Invoke-Checked -Exe $evaluatorPy -Arguments @('-I','-c','import sys, importlib.metadata as m; sys.exit(0 if sys.prefix != sys.base_prefix and m.version(sys.argv[1]) == sys.argv[2] else 1)','skillevaluator','1.5.0')
    Invoke-Checked -Exe $scannerPy -Arguments @('-I','-m','pip','--isolated','--disable-pip-version-check','check')
    Invoke-Checked -Exe $evaluatorPy -Arguments @('-I','-m','pip','--isolated','--disable-pip-version-check','check')
    Invoke-Checked -Exe $scannerExe -Arguments @('--version')
    Invoke-Checked -Exe $evaluatorExe -Arguments @('--version')
    Write-Host 'Local dependency checks passed. Actual scanning and the Windows GUI require acceptance tests.' -ForegroundColor Green
}
if ($Mode -eq 'Check') { Check-Setup; return }
if (-not (Test-Path -LiteralPath $source -PathType Leaf)) { throw 'Extract the complete SkillSentinel v0.5.2 source archive first.' }
Confirm-Step 'Install/repair NVIDIA SkillSpector 2.14.0 and the lightweight SkillEvaluator 1.5.0 into separate per-user environments? Downloads and third-party dependency installs require internet. A desktop shortcut will be created.'
$python = Find-Python
if (-not $python) {
    Confirm-Step 'Python 3.12/3.13 with Tkinter is missing. Install Python 3.13 from the Windows Package Manager for the current user?'
    $winget = Get-Command winget.exe -CommandType Application -ErrorAction SilentlyContinue
    if (-not $winget) { throw 'Install Python 3.13 with Tcl/Tk from https://www.python.org/downloads/windows/ and run setup again.' }
    Invoke-Checked -Exe $winget.Source -Arguments @('install','--id','Python.Python.3.13','--exact','--source','winget','--scope','user')
    $python = Find-Python
    if (-not $python) { throw 'Python not detected yet. Reopen PowerShell and retry setup, or install Python 3.13 with Tcl/Tk manually.' }
}
New-Item -ItemType Directory -Force -Path $setup,$app | Out-Null
foreach ($item in @(@{root=$scannerEnv;py=$scannerPy},@{root=$evaluatorEnv;py=$evaluatorPy})) {
    if (-not (Test-Path -LiteralPath $item.py -PathType Leaf)) {
        Invoke-Checked -Exe $python -Arguments @('-I','-m','venv',$item.root)
    }
    Invoke-Checked -Exe $item.py -Arguments @('-I','-c','import sys; sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and sys.prefix != sys.base_prefix else 1)')
}
Install-Wheel -Python $scannerPy -Url 'https://github.com/NVIDIA/SkillSpector/releases/download/v2.14.0/skillspector-2.14.0-py3-none-any.whl' -Digest 'c3e5b68d1094562676cfaf2b12c15935cac06f7b9e9916498cec6b61419109af' -Filename 'skillspector-2.14.0-py3-none-any.whl'
Install-Wheel -Python $evaluatorPy -Url 'https://github.com/NVIDIA/SkillEvaluator/releases/download/v1.5.0/skillevaluator-1.5.0-py3-none-any.whl' -Digest '9acde4d2cd2012f4964edfdc0b56a0e4781a49a9b8aca5994ab6dbe073171d3b' -Filename 'skillevaluator-1.5.0-py3-none-any.whl'
Copy-Item -LiteralPath $source -Destination (Join-Path $app 'launcher.py') -Force
Check-Setup
# WScript.Shell can corrupt non-ASCII redirected Desktop paths. Create the
# shortcut under our local setup folder, then copy it with Unicode-aware .NET.
$desktop = [Environment]::GetFolderPath('DesktopDirectory')
$shortcutName = 'SkillSentinel v0.5.2 TEST.lnk'
$localShortcut = Join-Path $setup $shortcutName
$launcherPath = Join-Path $app 'launcher.py'
try {
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($localShortcut)
    $shortcut.TargetPath = $scannerW
    $shortcut.Arguments = '-I "' + $launcherPath + '"'
    $shortcut.WorkingDirectory = $app
    $shortcut.Description = 'SkillSentinel v0.5.2 TEST - local review'
    $shortcut.Save()
    if (-not (Test-Path -LiteralPath $localShortcut -PathType Leaf)) { throw 'Local shortcut was not created.' }
    if ($desktop -and (Test-Path -LiteralPath $desktop -PathType Container)) {
        [System.IO.File]::Copy($localShortcut, (Join-Path $desktop $shortcutName), $true)
        Write-Host 'Created the SkillSentinel v0.5.2 TEST desktop shortcut.' -ForegroundColor Green
    } else {
        Write-Warning "Desktop unavailable; local shortcut: $localShortcut"
    }
} catch {
    Write-Warning "Shortcut creation failed: $($_.Exception.Message)"
    Write-Host "The installation is complete. Launch using: & '$scannerW' -I '$launcherPath'"
}
Write-Host 'Setup dependency checks passed. No skill was installed or activated.' -ForegroundColor Green
