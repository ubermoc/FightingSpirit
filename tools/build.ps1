# Build the game module and run the C++ automation tests headless. Loop agents: run it, never edit it.
# Usage: powershell -ExecutionPolicy Bypass -File tools\build.ps1 [-SkipTests] [-ProjectDir dir] [-OutDir dir]
# Prints: "BUILD OK" | "BUILD FAIL", then "UNIT a/b" (a = passed, b = total) and failing test names.
# Exit 0 only when the build succeeded and every FS.* test passed (zero tests found = fail).
param(
  [string]$ProjectDir = "",
  [string]$OutDir = "",
  [switch]$SkipTests,
  [string]$TestFilter = "FS",
  [int]$BuildTimeoutMin = 45,
  [int]$TestTimeoutMin = 15,
  [string]$EngineDir = "C:\Program Files\Epic Games\UE_5.9"
)
$ErrorActionPreference = "Continue"
if ($env:FS_ENGINE_DIR) { $EngineDir = $env:FS_ENGINE_DIR }   # test hook: point at a fake engine
if (-not $ProjectDir) { $ProjectDir = Split-Path -Parent $PSScriptRoot }
$ProjectDir = (Resolve-Path $ProjectDir).Path
$U = Join-Path $ProjectDir "FightingSpirit.uproject"
if (-not $OutDir) { $OutDir = Join-Path $ProjectDir ("loop\runs\build-" + (Get-Date -Format "yyyyMMdd-HHmmss")) }
New-Item -ItemType Directory $OutDir -Force | Out-Null
$BuildBat = Join-Path $EngineDir "Engine\Build\BatchFiles\Build.bat"
$EditorCmd = Join-Path $EngineDir "Engine\Binaries\Win64\UnrealEditor-Cmd.exe"

function Stop-Tree($proc) { if ($proc -and -not $proc.HasExited) { & taskkill /PID $proc.Id /T /F 2>&1 | Out-Null; $proc.WaitForExit(5000) | Out-Null } }

# ---- 1) compile (Build.bat waits for other UBT instances with -WaitMutex)
$blog = Join-Path $OutDir "build.log"
$argStr = '/c ""{0}" FightingSpiritEditor Win64 Development "-project={1}" -WaitMutex -NoHotReloadFromIDE"' -f $BuildBat, $U
$t0 = Get-Date
$proc = Start-Process -FilePath "cmd.exe" -ArgumentList $argStr -RedirectStandardOutput $blog -RedirectStandardError ($blog + ".err") -PassThru -WindowStyle Hidden
$null = $proc.Handle   # PS 5.1: without touching Handle first, ExitCode reads back empty after exit
# WaitForExit takes milliseconds
if (-not $proc.WaitForExit($BuildTimeoutMin * 60 * 1000)) {
  Stop-Tree $proc
  Write-Output "BUILD FAIL (timed out after $BuildTimeoutMin min)   ($blog)"
  Write-Output "UNIT 0/0"
  exit 2
}
$proc.WaitForExit()
$code = $proc.ExitCode
$btext = (Get-Content $blog -Raw -ErrorAction SilentlyContinue) + (Get-Content ($blog + ".err") -Raw -ErrorAction SilentlyContinue)
$secs = [int]((Get-Date) - $t0).TotalSeconds
if ($code -ne 0 -or $btext -match "(?m)^Result: Failed|BUILD FAILED") {
  Write-Output "BUILD FAIL (exit $code, $secs s)   ($blog)"
  $errs = @(($btext -split "`n") | Where-Object { $_ -match "error [A-Z]+\d+|: error|fatal error|ERROR:|Unable to " } | Select-Object -First 15)
  $errs | ForEach-Object { Write-Output ("  " + $_.Trim()) }
  if ($errs.Count -eq 0) { (($btext -split "`n") | Select-Object -Last 8) | ForEach-Object { Write-Output ("  " + $_.Trim()) } }
  Write-Output "UNIT 0/0"
  exit 2
}
Write-Output "BUILD OK ($secs s)   ($blog)"
if ($SkipTests) { Write-Output "UNIT skipped"; exit 0 }

# ---- 2) automation tests, headless. -testexit is mandatory or the editor never quits after the queue empties.
$logFile = Join-Path $ProjectDir "Saved\Logs\FightingSpirit.log"
$tlog = Join-Path $OutDir "unit-stdout.log"
$t1 = Get-Date
$pre = $TestFilter.TrimEnd('.') + "."
$targs = '"{0}" -ExecCmds="Automation RunTests {1}" -testexit="Automation Test Queue Empty" -unattended -nullrhi -nosound -nosplash -nopause -stdout -NoLogTimes' -f $U, $pre
$proc = Start-Process -FilePath $EditorCmd -ArgumentList $targs -RedirectStandardOutput $tlog -RedirectStandardError ($tlog + ".err") -PassThru -WindowStyle Hidden
$timedOut = -not $proc.WaitForExit($TestTimeoutMin * 60 * 1000)
Stop-Tree $proc
$ltext = ""
# Saved/Logs is authoritative (stdout can hold only the preamble); use it only if this run wrote it.
if ((Test-Path $logFile) -and ((Get-Item $logFile).LastWriteTime -ge $t1.AddSeconds(-5))) {
  Copy-Item $logFile (Join-Path $OutDir "unit-FightingSpirit.log") -Force
  $ltext = Get-Content $logFile -Raw
}
if (-not $ltext) { $ltext = Get-Content $tlog -Raw -ErrorAction SilentlyContinue }
$pass = @(); $fail = @()
foreach ($m in [regex]::Matches([string]$ltext, 'Result=\{(Success|Fail)\}\s+Name=\{([^}]*)\}\s+Path=\{([^}]*)\}')) {
  if ($m.Groups[1].Value -eq "Success") { $pass += $m.Groups[3].Value } else { $fail += $m.Groups[3].Value }
}
if ($pass.Count + $fail.Count -eq 0) {
  # older log format without Name/Path
  $pass = @([regex]::Matches([string]$ltext, 'Result=\{Success\}') | ForEach-Object { "?" })
  $fail = @([regex]::Matches([string]$ltext, 'Result=\{Fail\}') | ForEach-Object { "?" })
}
# RunTests matches substrings anywhere in the path (e.g. 'FS' hits Audio...AnalyzeSoundWaves); count only our tree.
$pass = @($pass | Where-Object { $_ -eq "?" -or $_.StartsWith($pre) })
$fail = @($fail | Where-Object { $_ -eq "?" -or $_.StartsWith($pre) })
$total = $pass.Count + $fail.Count
Write-Output ("UNIT {0}/{1}   ({2})" -f $pass.Count, $total, $OutDir)
$fail | Select-Object -First 15 | ForEach-Object { Write-Output "  FAILED $_" }
$crash = @(([string]$ltext -split "`n") | Where-Object { $_ -match "LowLevelFatalError|Assertion failed:|Unhandled Exception" } | Select-Object -First 5)
$crash | ForEach-Object { Write-Output ("  CRASH " + $_.Trim()) }
if ($timedOut) { Write-Output "  UNIT TIMEOUT after $TestTimeoutMin min (process killed)" }
if ($total -eq 0) { Write-Output "  UNIT FAIL: zero tests matched '$TestFilter' (no tests = fail)"; exit 3 }
if ($fail.Count -gt 0 -or $crash.Count -gt 0 -or $timedOut) { exit 3 }
exit 0
