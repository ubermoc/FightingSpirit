# Run self-play scenarios in the rendered game (builds nothing; run tools\build.ps1 first). Loop agents: never edit.
# Usage:
#   powershell -ExecutionPolicy Bypass -File tools\test.ps1                    # smoke
#   powershell -ExecutionPolicy Bypass -File tools\test.ps1 -Scenario area_refcam,proportions
#   powershell -ExecutionPolicy Bypass -File tools\test.ps1 -All               # every Content\Data\Scenarios\*.json
# Output: <OutRoot>\<stamp>\<scenario>\ (result.json, log.jsonl, *.png; compare.png + score.json for area_refcam).
# Prints "<name>: AT RESULT PASS|FAIL|CRASH|TIMEOUT   (dir)" per scenario, "VISUAL SCORE n" for area_refcam,
# and "HARNESS OK" when the game ran and wrote results. Exit code = number of scenarios that did not pass.
param(
  [string]$Scenario = "smoke",
  [switch]$All,
  [string]$OutRoot = "",
  [string]$ProjectDir = "",
  [int]$TimeoutS = 0,
  [string]$EngineDir = "C:\Program Files\Epic Games\UE_5.9"
)
$ErrorActionPreference = "Continue"
if ($env:FS_ENGINE_DIR) { $EngineDir = $env:FS_ENGINE_DIR }   # test hook: point at a fake engine
if (-not $ProjectDir) { $ProjectDir = Split-Path -Parent $PSScriptRoot }
$ProjectDir = (Resolve-Path $ProjectDir).Path
$Tools = $PSScriptRoot
$U = Join-Path $ProjectDir "FightingSpirit.uproject"
$Editor = Join-Path $EngineDir "Engine\Binaries\Win64\UnrealEditor.exe"
$ScenDir = Join-Path $ProjectDir "Content\Data\Scenarios"
$Ref = Join-Path $ProjectDir "loop\reference\training_yard.jpg"
if (-not $OutRoot) { $OutRoot = Join-Path $ProjectDir "loop\runs" }
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$out = Join-Path $OutRoot $stamp
New-Item -ItemType Directory $out -Force | Out-Null
Write-Output "RUN DIR $out"

$declared = @()
if (Test-Path $ScenDir) { $declared = @(Get-ChildItem $ScenDir -Filter *.json | Sort-Object Name | ForEach-Object { $_.BaseName }) }
if ($All) { $list = $declared } else { $list = @($Scenario -split "," | ForEach-Object { $_.Trim() } | Where-Object { $_ }) }
if ($list.Count -eq 0) { Write-Output "NO SCENARIOS in $ScenDir"; Write-Output "HARNESS OK (nothing to run)"; exit 0 }

function Say-All($why) { foreach ($s in $list) { Write-Output ("{0}: AT RESULT CRASH   ({1})" -f $s, $why) } }
$missing = @($list | Where-Object { $declared -notcontains $_ })
if ($missing.Count -gt 0) { Write-Output ("unknown scenario(s): " + ($missing -join ", ")) }
if (-not (Test-Path $Editor)) { Write-Output "HARNESS FAIL: $Editor not found"; Say-All "no editor"; exit $list.Count }
$dll = Join-Path $ProjectDir "Binaries\Win64\UnrealEditor-FightingSpirit.dll"
if (-not (Test-Path $dll)) { Write-Output "HARNESS FAIL: game module not built ($dll missing; run tools\build.ps1)"; Say-All "not built"; exit $list.Count }

# Time limit: sum of the scenarios' own "timeout" (default 60 s) + 120 s for engine start-up and shader warm-up.
$limit = 120
foreach ($s in $list) {
  $t = 60
  try { $j = Get-Content (Join-Path $ScenDir "$s.json") -Raw | ConvertFrom-Json; if ($j.timeout) { $t = [int]$j.timeout } } catch {}
  $limit += $t
}
if ($TimeoutS -gt 0) { $limit = $TimeoutS }
if ($env:FS_TIMEOUT_S) { $limit = [int]$env:FS_TIMEOUT_S }

# One game process runs every listed scenario (one engine start-up). Fixed timestep: -benchmark -fps=60.
$so = Join-Path $out "stdout.txt"; $se = Join-Path $out "stderr.txt"
$argline = '"{0}" -game -windowed -ResX=1280 -ResY=720 -ForceRes -benchmark -fps=60 -nosound -unattended -nosplash -stdout -FSScenario={1} "-FSOut={2}"' -f $U, ($list -join ","), $out
$logFile = Join-Path $ProjectDir "Saved\Logs\FightingSpirit.log"
$t0 = Get-Date
$proc = Start-Process -FilePath $Editor -ArgumentList $argline -RedirectStandardOutput $so -RedirectStandardError $se -PassThru
$timedOut = -not $proc.WaitForExit($limit * 1000)   # milliseconds
# always kill the tree (a crash reporter or a hung window must never outlive the test)
& taskkill /PID $proc.Id /T /F 2>&1 | Out-Null
$proc.WaitForExit(10000) | Out-Null
$console = (Get-Content $so -Raw -ErrorAction SilentlyContinue) + "`n" + (Get-Content $se -Raw -ErrorAction SilentlyContinue)
if ((Test-Path $logFile) -and ((Get-Item $logFile).LastWriteTime -ge $t0.AddSeconds(-5))) {
  Copy-Item $logFile (Join-Path $out "game.log") -Force
  $console += "`n" + (Get-Content $logFile -Raw -ErrorAction SilentlyContinue)
}
if ($timedOut) { $console += "`nTEST TIMEOUT after $limit s (process tree killed by test.ps1)" }
Set-Content (Join-Path $out "console.txt") $console -Encoding UTF8
$secs = [int]((Get-Date) - $t0).TotalSeconds

$failed = 0; $ran = 0
foreach ($s in $list) {
  $dir = Join-Path $out $s
  $rj = Join-Path $dir "result.json"
  $status = ""; $notes = @()
  if (Test-Path $rj) {
    $ran++
    try {
      $r = Get-Content $rj -Raw | ConvertFrom-Json
      $status = if ($r.pass -eq $true) { "PASS" } else { "FAIL" }
      foreach ($c in @($r.checks)) {
        if ($null -eq $c) { continue }
        $ok = $c.pass; if ($null -eq $ok) { $ok = $c.ok }
        if ($ok -eq $false) { $notes += ("check failed: " + ($c | ConvertTo-Json -Compress -Depth 4)) }
      }
      foreach ($e in @($r.errors)) { if ($e) { $notes += ("error: " + ($e | ConvertTo-Json -Compress -Depth 4)) } }
      if ($r.measures) { $notes += ("measures: " + ($r.measures | ConvertTo-Json -Compress -Depth 4)) }
    } catch { $status = "FAIL"; $notes += "result.json unreadable: $_" }
  } else {
    # fall back to the console contract line "FS RESULT <name> PASS|FAIL"
    $m = [regex]::Matches($console, "FS RESULT $s (PASS|FAIL)")
    if ($m.Count -gt 0) { $status = $m[$m.Count - 1].Groups[1].Value; $notes += "no result.json (status from console)"; $ran++ }
    elseif ($timedOut) { $status = "TIMEOUT" } else { $status = "CRASH" }
  }
  # every screenshot must show something (a black frame = renderer/camera broken)
  $pngs = @()
  if (Test-Path $dir) { $pngs = @(Get-ChildItem $dir -Filter *.png | Where-Object { $_.Name -ne "compare.png" } | ForEach-Object { $_.FullName }) }
  if ($pngs.Count -gt 0) {
    $st = & python (Join-Path $Tools "score.py") --stats @pngs 2>&1 | Out-String
    $black = @(($st -split "`n") | Where-Object { $_ -match "black=1" })
    if ($black.Count -gt 0) { if ($status -eq "PASS") { $status = "FAIL" }; $black | ForEach-Object { $notes += ("BLACK screenshot: " + $_.Trim()) } }
  }
  Write-Output ("{0}: AT RESULT {1}   ({2})" -f $s, $status, $dir)
  $notes | Select-Object -First 12 | ForEach-Object { Write-Output "  $_" }
  if ($s -eq "area_refcam" -and $pngs.Count -gt 0 -and (Test-Path $Ref)) {
    $shot = @($pngs | Where-Object { (Split-Path $_ -Leaf) -eq "refcam.png" })
    if ($shot.Count -eq 0) { $shot = $pngs }
    $sc = & python (Join-Path $Tools "score.py") $Ref $shot[0] --out $dir 2>&1 | Out-String
    $vl = @(($sc -split "`n") | Where-Object { $_ -match "^VISUAL SCORE" })
    if ($vl.Count -gt 0) {
      $sj = Get-Content (Join-Path $dir "score.json") -Raw | ConvertFrom-Json
      Write-Output ("VISUAL SCORE {0}" -f $sj.score)
      ($sc -split "`n") | Where-Object { $_ -match "^\s+worst" } | ForEach-Object { Write-Output ("  " + $_.Trim()) }
      Write-Output ("  compare: " + (Join-Path $dir "compare.png"))
    } else { Write-Output ("  score.py failed: " + $sc.Trim()) }
  }
  if ($status -ne "PASS") { $failed++ }
}
$bad = @(($console -split "`n") | Where-Object { $_ -match "LowLevelFatalError|Assertion failed:|Unhandled Exception|Fatal error!" } | Select-Object -First 5)
$bad | ForEach-Object { Write-Output ("  ENGINE " + $_.Trim()) }
if ($ran -gt 0) { Write-Output "HARNESS OK ($ran/$($list.Count) scenarios wrote results, $secs s)" }
else { Write-Output "HARNESS FAIL: the game wrote no results (crash, timeout or scenario runner missing; see $out\console.txt)" }
exit $failed
