# ensure_env.ps1 — 自动定位可用 Python（跳过 Windows 应用商店空壳占位符）并确保安装 lunar-python
$ErrorActionPreference = "Continue"
$SkillRoot = Split-Path -Parent $PSScriptRoot
$VenvDir = Join-Path $SkillRoot ".venv"
$VenvPy = Join-Path $VenvDir "Scripts\python.exe"

function Test-RealPython($exe) {
    if (-not $exe) { return $false }
    if ($exe -like "*\WindowsApps\*") { return $false }
    if (-not (Test-Path $exe -ErrorAction SilentlyContinue)) { return $false }
    $ver = & $exe -c "import sys; print(int(sys.version_info >= (3, 9)))" 2>$null
    return ($LASTEXITCODE -eq 0 -and "$ver".Trim() -eq "1")
}

function Test-HasLunar($exe) {
    & $exe (Join-Path $PSScriptRoot 'check_env.py') *> $null
    return ($LASTEXITCODE -eq 0)
}

if ((Test-RealPython $VenvPy) -and (Test-HasLunar $VenvPy)) {
    Write-Output $VenvPy
    exit 0
}

$Candidates = @()
if ($env:LUCKAUDIT_PYTHON) { $Candidates += $env:LUCKAUDIT_PYTHON }
foreach ($cmd in @("python", "python3", "py")) {
    $found = Get-Command $cmd -All -ErrorAction SilentlyContinue
    foreach ($f in $found) { $Candidates += $f.Source }
}
$SearchRoots = @(
    "$env:LOCALAPPDATA\Programs\Python",
    "$env:LOCALAPPDATA\WorkBuddy",
    "$env:APPDATA\WorkBuddy",
    "$env:USERPROFILE\.workbuddy",
    "$env:LOCALAPPDATA\uv",
    "$env:APPDATA\uv",
    "$env:USERPROFILE\.local\bin",
    "$env:USERPROFILE\miniconda3",
    "$env:USERPROFILE\anaconda3",
    "C:\Python312", "C:\Python311", "C:\Python310",
    "C:\Program Files\Python312", "C:\Program Files\Python311"
)
foreach ($r in $SearchRoots) {
    if (Test-Path $r -ErrorAction SilentlyContinue) {
        Get-ChildItem -Path $r -Filter "python.exe" -Recurse -Depth 5 -ErrorAction SilentlyContinue |
            ForEach-Object { $Candidates += $_.FullName }
    }
}

$BasePy = $null
foreach ($c in ($Candidates | Select-Object -Unique)) {
    if (Test-RealPython $c) {
        if (Test-HasLunar $c) {
            Write-Output $c
            exit 0
        }
        if (-not $BasePy) { $BasePy = $c }
    }
}

if (-not $BasePy) {
    [Console]::Error.WriteLine("未找到可用的 Python 3 环境，请先安装 Python 3.9+ 后重试。")
    exit 2
}

if (-not (Test-RealPython $VenvPy)) {
    & $BasePy -m venv $VenvDir
    if ($LASTEXITCODE -ne 0) { exit 2 }
}
& $VenvPy -X utf8 -m pip install --disable-pip-version-check -q -r (Join-Path $SkillRoot "requirements.txt")
if ($LASTEXITCODE -ne 0) { exit 2 }
if (-not (Test-HasLunar $VenvPy)) { exit 2 }
Write-Output $VenvPy
