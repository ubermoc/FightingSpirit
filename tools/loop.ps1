# Autonomous development loop for Fighting Spirit (ported from The Awakening's runner; see docs/PLAN.md section 1).
# Loop agents: NEVER edit this file.
# Usage:  powershell -ExecutionPolicy Bypass -File tools\loop.ps1 [-MaxRounds 200] [-MaxHours 0] [-RoundTimeoutMin 60] [-DryRun]
#         [-Model claude-opus-5-5 -Effort high]   (default model: local Swift via OpenCode; Claude only when passed)
# HARNESS RULE (owner): Hermes is the default launching/monitoring harness (see "Start loop - Hermes.cmd").
# OpenCode is used ONLY for free/local models (provider/model ids containing '/'); paid/Claude models run via
# Claude Code, never OpenCode, and are capped at ONE round (see OWNER RULE near Loop start below).
#         [-Jobs area,build,...] [-Visuals] [-ShowConfig]   (-ShowConfig prints model + job rotation and exits)
# Stop:   create loop\STOP in the main checkout (checked between rounds), or run "Stop loop.cmd".
#
# Layout
#   $P  main checkout (the owner's). Runner-owned files live in $P\loop (state.json, runner.log, RUNNING, STOP,
#       baseline.txt, visual_best.txt, scores.csv, dashboard.html, runs\). The owner's tree is NEVER reset.
#   $W  git worktree ..\FightingSpirit-loop on branch 'loop'. The agent works, builds and tests there.
# Round
#   sync loop<-main, copy owner-notes -> build.ps1 gate (red = thrown) -> agent session -> build.ps1 -> test.ps1 -All
#   -> verdicts (scenarios / known_red / claim check / visual ratchet; area rounds: critic) -> keep (commit on 'loop',
#   fast-forward main when the owner's tree is clean) or throw (reset + clean the WORKTREE only).
# Job rotation
#   default build, area, build, area, bugs, review. VISUAL mode (loop/goals.json "mode": "visuals", or -Visuals) while the
#   Training Yard is not converged: area, build, area, bugs, area, review. -Jobs overrides both.
#   Area rounds: tests -> tools\crops.py (object crop sheets in runs\<round>\crops) -> critic (sees the crop sheets).
param(
  [int]$MaxRounds = 200,
  [double]$MaxHours = 0,            # 0 = no time limit
  [int]$RoundTimeoutMin = 60,
  [string]$Model = "gufo/Swift-Qwen4-35B-A3B-Q4_K_XL",   # local Swift via OpenCode (default). A Claude model
                                    # (e.g. -Model claude-opus-5-5) runs Claude Code and switches to $FallbackModel on a usage limit
  [string]$Effort = "",             # Claude Code effort (low|medium|high|xhigh|max); empty = default
  [string]$FallbackModel = "gufo/Swift-Qwen4-35B-A3B-Q4_K_XL",
  [string]$WorktreeDir = "",
  [string[]]$Jobs = @(),            # explicit job rotation (overrides default / visual rotation)
  [switch]$Visuals,                 # force the visual (area-heavy) rotation while the yard is not converged
  [switch]$ShowConfig,              # print model, targets and job rotation, then exit (touches nothing)
  [switch]$DryRun                   # everything except invoking the agent (simulated no-op agent)
)
$ErrorActionPreference = "Continue"
$P = Split-Path -Parent $PSScriptRoot
Set-Location $P
$W = if ($WorktreeDir) { $WorktreeDir } else { Join-Path (Split-Path -Parent $P) "FightingSpirit-loop" }
$Tools = $PSScriptRoot           # the runner always uses the MAIN checkout's tools
$Claude = "C:\Users\Ubermoc\.local\bin\claude.exe"
$OpenCode = "C:\Users\Ubermoc\AppData\Local\Programs\opencode-cli\opencode.exe"
$DefaultJobs = @("build", "area", "build", "area", "bugs", "review")
$VisualJobs = @("area", "build", "area", "bugs", "area", "review")
$L = Join-Path $P "loop"
$StateFile = Join-Path $L "state.json"
$RunnerLog = Join-Path $L "runner.log"
$Baseline = Join-Path $L "baseline.txt"
$VisualBest = Join-Path $L "visual_best.txt"
$ScoresCsv = Join-Path $L "scores.csv"
$Lock = Join-Path $L "RUNNING"
$StopFile = Join-Path $L "STOP"
$Ref = Join-Path $P "loop\reference\training_yard.jpg"
New-Item -ItemType Directory (Join-Path $L "runs") -Force | Out-Null
$Utf8 = New-Object System.Text.UTF8Encoding $false

# Write-Host, not Write-Output: inside a function, Write-Output would become part of the function's return value.
function Log($m) { $line = "[{0}] {1}" -f (Get-Date -Format "yyyy-MM-dd HH:mm:ss"), $m; Write-Host $line; [System.IO.File]::AppendAllText($RunnerLog, $line + "`r`n", (New-Object System.Text.UTF8Encoding $false)) }
function Write-Text($path, $text) { [System.IO.File]::WriteAllText($path, $text, $Utf8) }
function Add-Text($path, $text) { [System.IO.File]::AppendAllText($path, $text, $Utf8) }
# git in the worktree / main; returns output lines, $LASTEXITCODE is git's
# (never name these GM/GW: GM is PowerShell's alias for Get-Member). Output is plain strings.
function GitWork { $o = & git -C $W @args 2>&1; $script:gitCode = $LASTEXITCODE; return @($o | ForEach-Object { "$_" }) }
function GitMain { $o = & git -C $P @args 2>&1; $script:gitCode = $LASTEXITCODE; return @($o | ForEach-Object { "$_" }) }

# Safety: destructive git commands run only in a real worktree of this repo, on branch 'loop', never in the main checkout.
function Test-WorktreeSafe {
  if (-not (Test-Path (Join-Path $W ".git"))) { return $false }
  if ((Resolve-Path $W).Path.TrimEnd('\') -eq (Resolve-Path $P).Path.TrimEnd('\')) { return $false }
  $b = (GitWork rev-parse --abbrev-ref HEAD | Select-Object -First 1)
  return ($script:gitCode -eq 0 -and "$b".Trim() -eq "loop")
}

# ---------------------------------------------------------------- worktree
function Ensure-Worktree {
  if (Test-Path (Join-Path $W ".git")) { return (Test-WorktreeSafe) }
  GitMain show-ref --verify --quiet refs/heads/loop | Out-Null
  if ($script:gitCode -ne 0) { GitMain branch loop main | Out-Null; Log "created branch 'loop' from main" }
  $o = GitMain worktree add $W loop
  if ($script:gitCode -ne 0) { Log ("could not create the worktree at ${W}: " + ($o -join " ")); return $false }
  Log "created worktree $W (branch loop)"
  return (Test-WorktreeSafe)
}

# Bring the owner's new main commits into 'loop' before the round (fast-forward, else a merge; never a reset of main).
function Sync-FromMain {
  GitWork merge-base --is-ancestor main HEAD | Out-Null
  if ($script:gitCode -eq 0) { return }
  GitWork merge-base --is-ancestor HEAD main | Out-Null
  if ($script:gitCode -eq 0) { GitWork merge --ff-only -q main | Out-Null; Log "loop branch fast-forwarded to main"; return }
  $o = GitWork merge --no-edit -q main
  if ($script:gitCode -ne 0) {
    $conflicts = @(GitWork diff --name-only --diff-filter=U)
    GitWork merge --abort | Out-Null
    $codeConflicts = @($conflicts | Where-Object { $_ -and ($_ -notlike 'loop/*') })
    if ($codeConflicts.Count -eq 0) {
      # Only the loop's own notes conflict (progress.md etc.): the loop is their active writer, keep its side.
      GitWork merge --no-edit -q -X ours main | Out-Null
      if ($script:gitCode -eq 0) { Log ("merged main into loop (notes conflict resolved loop-side: " + ($conflicts -join ", ") + ")"); return }
      GitWork merge --abort | Out-Null
    }
    # Never run rounds on a stale tree: stop and ask the owner.
    $msg = "could not merge main into loop (conflict in: " + ($conflicts -join ", ") + "). Loop stopped; resolve the merge in ..\FightingSpirit-loop or delete the loop branch."
    Log $msg
    Add-Content -Path (Join-Path $P "loop\needs-owner.md") -Value ("`n- [" + (Get-Date -Format "yyyy-MM-dd HH:mm") + "] " + $msg)
    throw "SYNC_CONFLICT"
  }
  else { Log "merged main into loop" }
}

function Reset-Worktree($head) {
  if (-not (Test-WorktreeSafe)) { Log "REFUSING to reset: $W is not the loop worktree on branch 'loop'"; return }
  GitWork reset -q --hard $head | Out-Null
  GitWork clean -qfd | Out-Null          # no -x: Binaries/Intermediate/Saved stay (ignored), so no full recompile
}

# Kept rounds update the owner's main only by fast-forward, only when the owner's tree is clean.
function Update-Main {
  $branch = ((GitMain rev-parse --abbrev-ref HEAD) | Select-Object -First 1)
  if ("$branch".Trim() -ne "main") { Log "main not updated: owner checkout is on branch '$branch'"; return }
  $dirty = @(GitMain status --porcelain --untracked-files=no | Where-Object { $_ -and ($_ -notmatch "loop/owner-notes\.md$") })
  if ($dirty.Count -gt 0) { Log ("main not updated: owner tree dirty (" + $dirty.Count + " changed files)"); return }
  GitMain merge-base --is-ancestor main loop | Out-Null
  if ($script:gitCode -ne 0) { Log "main not updated: main has commits the loop branch lacks"; return }
  $o = GitMain merge --ff-only -q loop
  if ($script:gitCode -ne 0) { Log ("main not updated: fast-forward failed: " + (($o | Select-Object -First 2) -join " ")); return }
  Log "main fast-forwarded to loop"
}

# ---------------------------------------------------------------- processes
function Get-UEProcs { @(Get-CimInstance Win32_Process -Filter "Name like 'UnrealEditor%' or Name like 'CrashReportClient%'" -ErrorAction SilentlyContinue) }
function Stop-RoundOrphans($before) {
  foreach ($p in (Get-UEProcs)) {
    if ($before -contains $p.ProcessId) { continue }
    if ("$($p.CommandLine)" -like "*FightingSpirit-loop*" -or "$($p.CommandLine)" -like "*$W*") {
      & taskkill /PID $p.ProcessId /T /F 2>&1 | Out-Null
      Log "killed orphan $($p.Name) pid $($p.ProcessId) started by this round"
    }
  }
}

# ---------------------------------------------------------------- build / tests
function Run-Build($outDir) {
  $out = & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Tools "build.ps1") -ProjectDir $W -OutDir $outDir 2>&1 | Out-String
  $ok = ($out -match "(?m)^BUILD OK") -and ($LASTEXITCODE -eq 0)
  $unit = if ($out -match "(?m)^UNIT (\S+)") { $Matches[1] } else { "?" }
  return @{ ok = $ok; text = $out; unit = $unit }
}

function Parse-Tests($out) {
  $pass = @(); $all = @()
  foreach ($l in ($out -split "`n")) {
    if ($l -match '^([a-z0-9_]+): AT RESULT (\S+)') { $all += $Matches[1]; if ($Matches[2] -eq "PASS") { $pass += $Matches[1] } }
  }
  $score = $null
  if ($out -match "(?m)^VISUAL SCORE ([0-9.]+)") { $score = [double]$Matches[1] }
  $runDir = if ($out -match "(?m)^RUN DIR (.+)$") { $Matches[1].Trim() } else { "" }
  return @{ text = $out; harness_ok = ($out -match "(?m)^HARNESS OK"); pass = $pass; all = $all; score = $score; run_dir = $runDir }
}

function Run-Tests($outRoot, $scenario = "") {
  $ps = Join-Path $Tools "test.ps1"
  if ($scenario) { $out = & powershell -NoProfile -ExecutionPolicy Bypass -File $ps -Scenario $scenario -ProjectDir $W -OutRoot $outRoot 2>&1 | Out-String }
  else { $out = & powershell -NoProfile -ExecutionPolicy Bypass -File $ps -All -ProjectDir $W -OutRoot $outRoot 2>&1 | Out-String }
  return (Parse-Tests $out)
}

# Rerun each newly failing declared scenario ONCE (random failures). More than 5 failures = real breakage, no rerun.
function Retry-Failed($t, $declared, $outRoot) {
  $again = @($declared | Where-Object { $_ -ne "" -and $t.pass -notcontains $_ })
  if ($again.Count -eq 0 -or $again.Count -gt 5) { return $t }
  foreach ($s in $again) {
    $r = Run-Tests $outRoot $s
    $ok = $r.pass -contains $s
    if ($ok) {
      $t.pass = @($t.pass) + $s
      $script:flakyThisRound += $s
      if ($s -eq "area_refcam" -and $null -ne $r.score) { $t.score = $r.score }
    }
    $t.text = $t.text + "`nretry " + $r.text.Trim()
    Log ("rerun of {0}: {1}" -f $s, $(if ($ok) { "PASS (random failure)" } else { "failed again" }))
  }
  return $t
}

function Get-DeclaredScenarios {
  $d = Join-Path $W "Content\Data\Scenarios"
  if (-not (Test-Path $d)) { return @() }
  return @(Get-ChildItem $d -Filter *.json | Sort-Object Name | ForEach-Object { $_.BaseName })
}

# The Awakening's gate, ported. A round is THROWN when the harness did not run, smoke did not pass, a scenario that
# passed before now fails or vanished, ANY declared scenario does not pass, or a declared scenario never ran.
# Exception: loop/known_red.txt (burn-down list; may only shrink; a name that starts passing is removed).
function Get-RoundVerdict($t, $declared, $base, $knownRedFile) {
  $knownRed = @()
  if (Test-Path $knownRedFile) { $knownRed = @(Get-Content $knownRedFile | Where-Object { $_.Trim() -ne "" } | ForEach-Object { $_.Trim() }) }
  $cleared = @($knownRed | Where-Object { $t.pass -contains $_ })
  if ($cleared.Count -gt 0) { Write-Text $knownRedFile ((@($knownRed | Where-Object { $cleared -notcontains $_ }) -join "`n")) }
  if ($declared.Count -gt 0 -and -not $t.harness_ok) { return @{ reason = "test harness did not run (no results)"; cleared = $cleared } }
  if ($declared -contains "smoke" -and $t.pass -notcontains "smoke") { return @{ reason = "smoke test failed"; cleared = $cleared } }
  $vanished = @($knownRed | Where-Object { $declared -notcontains $_ -and $base -notcontains $_ })
  if ($vanished.Count -gt 0) { return @{ reason = ("known-red scenarios removed instead of fixed: " + ($vanished -join ", ")); cleared = $cleared } }
  $lost = @($base | Where-Object { $t.pass -notcontains $_ -and $knownRed -notcontains $_ })
  if ($lost.Count -gt 0) { return @{ reason = ("scenarios that passed before now fail or were removed: " + ($lost -join ", ")); cleared = $cleared } }
  $red = @($declared | Where-Object { $t.pass -notcontains $_ -and $knownRed -notcontains $_ })
  if ($red.Count -gt 0) { return @{ reason = ("declared scenarios that do not pass: " + ($red -join ", ")); cleared = $cleared } }
  $didNotRun = @($declared | Where-Object { $t.all -notcontains $_ -and $knownRed -notcontains $_ })
  if ($didNotRun.Count -gt 0) { return @{ reason = ("scenarios declared but never ran: " + ($didNotRun -join ", ")); cleared = $cleared } }
  return @{ reason = ""; cleared = $cleared }
}

# Claim check: build/area/bugs rounds must change something under Source/ or Content/Data/.
function Get-ClaimVerdict($job, $head) {
  if ($job -ne "build" -and $job -ne "area" -and $job -ne "bugs") { return @{ reason = ""; n = 0 } }
  $paths = @()
  $paths += @(GitWork diff --name-only "$head..HEAD" -- Source Content/Data)
  $paths += @(GitWork status --porcelain -- Source Content/Data | ForEach-Object { if ("$_".Length -gt 3) { "$_".Substring(3).Trim() } })
  $paths = @($paths | Where-Object { $_ -and "$_".Trim() -ne "" } | ForEach-Object { "$_".Trim() } | Sort-Object -Unique)
  if ($paths.Count -eq 0) { return @{ reason = "a $job round that changed no file under Source/ or Content/Data/ (claim check)"; n = 0 } }
  return @{ reason = ""; n = $paths.Count }
}

function Read-Best { if (Test-Path $VisualBest) { try { return [double]((Get-Content $VisualBest -Raw).Trim()) } catch {} }; return $null }

function Get-Goals($root = $W) {
  $g = Join-Path $root "loop\goals.json"
  try { return (Get-Content $g -Raw -Encoding UTF8 | ConvertFrom-Json) } catch { return $null }
}

# Job rotation for this round: -Jobs, else visual (area-heavy) while goals.json "mode" is "visuals" (or -Visuals) and the
# Training Yard is not converged / agent-verified / owner-approved, else the default rotation.
function Get-JobRotation($goals, $converged) {
  if ($Jobs -and @($Jobs).Count -gt 0) { return @(@($Jobs) | ForEach-Object { "$_" -split "," } | Where-Object { $_.Trim() } | ForEach-Object { $_.Trim() }) }
  $ty = if ($goals -and $goals.areas) { $goals.areas.training_yard } else { $null }
  $done = $converged -or ($ty -and ("$($ty.status)" -eq "agent-verified" -or "$($ty.status)" -eq "owner-approved"))
  $visual = $Visuals -or ($goals -and "$($goals.mode)" -eq "visuals")
  if ($visual -and -not $done) { return $VisualJobs }
  return $DefaultJobs
}

function Get-Targets($goals) {
  $ty = if ($goals -and $goals.areas) { $goals.areas.training_yard } else { $null }
  $sT = if ($ty -and $ty.score_target) { [double]$ty.score_target } else { 60.0 }
  $cT = if ($ty -and $ty.critic_target) { [double]$ty.critic_target } else { 8.0 }
  return @{ score = $sT; critic = $cT }
}

# ---------------------------------------------------------------- agent
$LimitRegex = "(?i)usage limit|rate.?limit(ed)? (reached|exceeded)|quota (exceeded|reached)|limit reached|out of (tokens|credits)|insufficient (quota|credits)|HTTP 429|status(code)?[ :=]+429|too many requests|exceeded your|credit balance|hit your limit"

function Invoke-Agent($round, $job, $msg, $agentLog, $roundDir) {
  if ($DryRun) {
    Write-Text $agentLog "DRY RUN: agent not invoked (simulated no-op agent). Message would have been:`n$msg`n"
    Log "Round ${round}: DRY RUN - agent skipped (no-op)"
    return
  }
  $promptSrc = Join-Path $W "loop\PROMPT.md"
  if (-not (Test-Path $promptSrc)) { $promptSrc = Join-Path $P "loop\PROMPT.md" }
  $promptFile = Join-Path $roundDir "prompt.txt"
  Write-Text $promptFile ((Get-Content $promptSrc -Raw -Encoding UTF8) + "`n`n---`n" + $msg + "`n")
  $roundStart = Get-Date
  $progressFile = Join-Path $W "loop\progress.md"
  $progressBefore = (Get-FileHash $progressFile -ErrorAction SilentlyContinue).Hash
  for ($try = 1; $try -le 3; $try++) {
    $log = if ($try -eq 1) { $agentLog } else { "$agentLog.try$try" }
    if ($script:Model -like "*/*") {
      # fallback: OpenCode on the local model
      $argStr = 'run --model {0} --auto --archived --title "fs loop round {1} {2}" --file "{3}" "Follow the attached instructions exactly, then stop."' -f $script:Model, $round, $job, $promptFile
      $exe = $OpenCode
    } else {
      $argStr = '/c type "{0}" | "{1}" -p --model {2}{3} --dangerously-skip-permissions --output-format stream-json --verbose' -f $promptFile, $Claude, $script:Model, $(if ($Effort) { " --effort $Effort" } else { "" })
      $exe = "cmd.exe"
    }
    $proc = Start-Process -FilePath $exe -ArgumentList $argStr -WorkingDirectory $W -RedirectStandardOutput $log -RedirectStandardError ($log + ".err") -PassThru -WindowStyle Hidden
    $leftMin = [Math]::Max(1, $RoundTimeoutMin - ((Get-Date) - $roundStart).TotalMinutes)
    if (-not $proc.WaitForExit([int]($leftMin * 60 * 1000))) {
      Log "Round ${round}: agent timed out after $RoundTimeoutMin min, killing"
      & taskkill /PID $proc.Id /T /F 2>&1 | Out-Null
      break
    }
    $errTail = ((Get-Content ($log + ".err") -Tail 6 -ErrorAction SilentlyContinue) -join "`n") -replace '\x1b\[[0-9;]*m', ''
    $connFail = $errTail -match '(ECONNRESET|ECONNREFUSED|model is unavailable|stream ended without finish_reason|socket connection was closed|overloaded)'
    $noRecord = (Get-FileHash $progressFile -ErrorAction SilentlyContinue).Hash -eq $progressBefore
    $leftMin = $RoundTimeoutMin - ((Get-Date) - $roundStart).TotalMinutes
    if ((Test-Limited $log) -or -not ($connFail -or $noRecord) -or $try -eq 3 -or $leftMin -lt 5) { break }
    Log ("Round ${round}: agent {0} (try $try); continuing the same round" -f $(if ($connFail) { "lost the connection" } else { "stopped before finishing (no progress.md entry)" }))
    Write-Text $promptFile ((Get-Content $promptSrc -Raw -Encoding UTF8) + "`n`n---`n" + $msg + "`nAn earlier attempt at this same round ended before the job was finished, so the files may already hold part of the work: check git status and git diff first, then finish the same job.`n")
  }
}

function Test-Limited($log) {
  $alog = (Get-Content $log -Raw -ErrorAction SilentlyContinue) + (Get-Content ($log + ".err") -Raw -ErrorAction SilentlyContinue)
  if (-not $alog) { return $false }
  # only the agent's own messages (drop test output / file paths / code), then look for genuine limit wording
  $msgs = (($alog -split "`n") | Where-Object { $_ -notmatch "AT RESULT|\.cpp:\d|\.h:\d|\.ps1:\d|\.py:\d|loop\\runs|LogAutomation|Result=\{" }) -join "`n"
  return ($msgs -match $LimitRegex)
}

# ---------------------------------------------------------------- start
if ($ShowConfig) {
  # read-only: no lock, no state/log writes. Rotation uses main's goals.json (like the rounds do).
  $sgRoot = $P
  $sg = Get-Goals $sgRoot
  $sConv = $false; $sJob = 0
  if (Test-Path $StateFile) { try { $ss = Get-Content $StateFile -Raw | ConvertFrom-Json; $sConv = [bool]$ss.converged; $sJob = [int]$ss.job } catch {} }
  $rot = @(Get-JobRotation $sg $sConv)
  $tg = Get-Targets $sg
  Write-Output ("MODEL " + $Model + $(if ($Effort) { " effort $Effort" } else { "" }) + " (fallback " + $FallbackModel + ")")
  Write-Output ("BACKEND " + $(if ($Model -like "*/*") { "OpenCode (local); critic local too" } else { "Claude Code; critic Claude" }))
  Write-Output ("GOALS " + (Join-Path $sgRoot "loop\goals.json") + " mode=" + "$($sg.mode)" + " converged=" + $sConv)
  Write-Output ("TARGETS score>=" + $tg.score + " critic>=" + $tg.critic + " on 3 kept area rounds (convergence reads the worktree's goals.json after the main->loop sync)")
  Write-Output ("ROTATION " + ($rot -join ","))
  Write-Output ("NEXT 6 JOBS " + ((0..5 | ForEach-Object { $rot[($sJob + $_) % $rot.Count] }) -join ","))
  exit 0
}
if (Test-Path $Lock) {
  $old = (Get-Content $Lock -Raw).Trim() -split "\s+"
  if ($old[0] -and (Get-Process -Id ([int]$old[0]) -ErrorAction SilentlyContinue)) {
    Write-Output "A loop is already running (pid $($old[0]), model $($old[1])). Stop it first with 'Stop loop'."
    exit 3
  }
}
Set-Content $Lock "$PID $Model"
$state = @{ round = 0; job = 0; fails_in_row = 0; model = $Model; converged = $false; area_streak = 0; flaky = @{} }
if (Test-Path $StateFile) {
  try {
    $s = Get-Content $StateFile -Raw | ConvertFrom-Json
    foreach ($k in @("round", "job", "fails_in_row", "converged", "area_streak")) { if ($null -ne $s.$k) { $state[$k] = $s.$k } }
    # The model is NOT restored from state.json: local Swift is the default, Claude runs only when -Model is passed.
    if ($s.flaky) { foreach ($pp in $s.flaky.PSObject.Properties) { $state.flaky[$pp.Name] = [int]$pp.Value } }
  } catch { Log "state.json unreadable; starting from defaults" }
}
$state.model = $Model
if (-not (Test-Path $ScoresCsv)) { Write-Text $ScoresCsv "time,round,job,verdict,score,best,critic`n" }
$deadline = if ($MaxHours -gt 0) { (Get-Date).AddHours($MaxHours) } else { $null }
# OWNER RULE: Claude/Opus is only ever run when the owner asks, and then for exactly ONE round. Local Swift is the default.
if ($Model -notlike "*/*" -and $MaxRounds -gt 1) { $MaxRounds = 1; Log "Claude model requested: capped at ONE round (owner rule); the next run is local Swift" }
Log ("Harness: Hermes-supervised; builder model {0} via {1}; OpenCode restricted to free/local (provider/model) models" -f $Model, $(if ($Model -like "*/*") { "OpenCode" } else { "Claude Code" }))
Log ("Loop start: rounds<=" + $MaxRounds + ", until " + $(if ($deadline) { "$deadline" } else { "stopped by the owner" }) + ", model " + $Model + ", worktree " + $W + $(if ($DryRun) { " [DRY RUN]" } else { "" }))
$wtOk = @(Ensure-Worktree) | Select-Object -Last 1
if ($wtOk -ne $true) { Remove-Item $Lock -ErrorAction SilentlyContinue; Log "Loop end (no worktree)"; exit 1 }
try { $Host.UI.RawUI.WindowTitle = "Fighting Spirit LOOP - $Model" + $(if ($DryRun) { " (dry run)" } else { "" }) } catch {}

for ($n = 0; $n -lt $MaxRounds; $n++) {
  if (Test-Path $StopFile) { Log "STOP file found"; break }
  if ($deadline -and ((Get-Date) -gt $deadline)) { Log "Time limit reached"; break }
  $state.round++
  $round = $state.round
  $Rotation = @(Get-JobRotation (Get-Goals $P) $state.converged)   # owner's goals.json: a mode switch applies at once
  $job = $Rotation[$state.job % $Rotation.Count]
  if ($job -eq "area" -and $state.converged) { $job = "build"; Log "area goal is agent-verified (converged): area job rotated to build" }
  $roundDir = Join-Path $L ("runs\round-{0:D3}-{1}" -f $round, $job)
  New-Item -ItemType Directory $roundDir -Force | Out-Null
  $agentLog = Join-Path $roundDir "agent.log"
  $script:flakyThisRound = @()
  $ueBefore = @(Get-UEProcs | ForEach-Object { $_.ProcessId })

  # leftovers from a crashed runner are thrown away, then pick up owner commits and owner notes
  if (-not (Test-WorktreeSafe)) { Log "worktree $W missing or not on branch 'loop'; stopping"; $state.round--; break }
  $leftover = @(GitWork status --porcelain | Where-Object { $_ })
  if ($script:gitCode -eq 0 -and $leftover.Count -gt 0) { Log ("worktree had " + $leftover.Count + " leftover changes; discarding them"); Reset-Worktree "HEAD" }
  Sync-FromMain
  $notesSrc = Join-Path $P "loop\owner-notes.md"
  if (Test-Path $notesSrc) { New-Item -ItemType Directory (Join-Path $W "loop") -Force | Out-Null; Copy-Item $notesSrc (Join-Path $W "loop\owner-notes.md") -Force }
  $head = ((GitWork rev-parse HEAD) | Select-Object -First 1).Trim()
  $base = @(); if (Test-Path $Baseline) { $base = @(Get-Content $Baseline | Where-Object { $_.Trim() -ne "" }) }
  Log ("Round {0} start, job={1}, head={2}" -f $round, $job, $head.Substring(0, 8))

  $reason = ""; $t = $null; $critic = $null; $score = $null
  # ---- 1) gate: the starting tree must build and pass the unit tests
  $gate = Run-Build (Join-Path $roundDir "gate")
  if (-not $gate.ok) {
    $reason = "start tree does not build (gate before the agent): " + ((($gate.text -split "`n") | Where-Object { $_ -match "BUILD|UNIT" } | Select-Object -First 3) -join " / ").Trim()
    $t = @{ text = $gate.text }
  } else {
    Log "Round ${round}: gate green (UNIT $($gate.unit))"
    # ---- 2) agent session
    $best = Read-Best
    $msg = "Round $round. Your job this round: $job. Follow loop/PROMPT.md (above) exactly, then stop."
    if ($job -eq "area") {
      $lastScore = Join-Path $L "last_score.json"
      if (Test-Path $lastScore) { $msg += "`nLatest runner score.json (visual score, worst regions): " + ((Get-Content $lastScore -Raw) -replace "\s+", " ") }
      if ($null -ne $best) { $msg += "`nBest kept visual score so far: $best (an area round may not lower it by more than 1.0)." }
      $lastCritic = Join-Path $L "last_critic.json"
      if (Test-Path $lastCritic) {
        try {
          $lc = Get-Content $lastCritic -Raw | ConvertFrom-Json
          if ($lc.ok) {
            $msg += "`nIndependent critic's top fixes from the last area round: " + (@($lc.top_fixes) -join " | ")
            if ($lc.detail) { $msg += "`nCritic's per-crop detail (0-10): " + ((@($lc.detail.PSObject.Properties) | ForEach-Object { "{0} {1}: {2}" -f $_.Name, $_.Value.score, $_.Value.note }) -join " | ") }
          }
        } catch {}
      }
      $lastCrops = Join-Path $L "last_crops.json"
      if (Test-Path $lastCrops) {
        try {
          $lcr = Get-Content $lastCrops -Raw | ConvertFrom-Json
          $worst3 = @(@($lcr.crops) | Sort-Object { [double]$_.similarity } | Select-Object -First 3)
          if ($worst3.Count -gt 0) { $msg += "`nWorst object crops in the last area round (lowest similarity; open these reference|render sheets, fix one of them): " + (($worst3 | ForEach-Object { "{0} {1} ({2}) -> {3}" -f $_.name, $_.similarity, $_.hint, $_.sheet }) -join " | ") }
        } catch {}
      }
    }
    Invoke-Agent $round $job $msg $agentLog $roundDir
    Stop-RoundOrphans $ueBefore

    # ---- model fallback on genuine usage-limit wording
    if (-not $DryRun -and $Model -notlike "*/*" -and $FallbackModel -and (Test-Limited $agentLog)) {
      Log ("Claude unavailable (limit message in agent log); switching the loop to fallback model {0} via OpenCode" -f $FallbackModel)
      Add-Text (Join-Path $W "loop\progress.md") ("`n## Runner: switched from {0} to {1} after round {2} (Claude usage limit)`n" -f $Model, $FallbackModel, $round)
      $Model = $FallbackModel; $state.model = $Model
      Set-Content $Lock "$PID $Model"
    }

    # ---- 3) build + unit tests on the agent's tree
    $b = Run-Build (Join-Path $roundDir "build")
    if (-not $b.ok) {
      $reason = "build or unit tests red after the agent: " + ((($b.text -split "`n") | Where-Object { $_ -match "BUILD|UNIT|FAILED|error" } | Select-Object -First 4) -join " / ").Trim()
      $t = @{ text = $b.text }
    } else {
      # ---- 4) scenarios
      $testRoot = Join-Path $roundDir "tests"
      $t = Run-Tests $testRoot
      $declared = @(Get-DeclaredScenarios)
      if ($t.harness_ok) { $t = Retry-Failed $t $declared $testRoot }
      foreach ($f in $script:flakyThisRound) {
        $state.flaky[$f] = 1 + [int]$state.flaky[$f]
        if ($state.flaky[$f] -eq 2) {
          Add-Text (Join-Path $W "loop\needs-owner.md") ("`n- [runner, round {0}] Scenario '{1}' failed at random in 2 rounds (passed on rerun). Quarantine candidate: decide whether to fix its timing or move it to known_red.`n" -f $round, $f)
          Log "scenario $f flaky twice: quarantine note written to needs-owner.md"
        }
      }
      $verdict = Get-RoundVerdict -t $t -declared $declared -base $base -knownRedFile (Join-Path $W "loop\known_red.txt")
      $reason = $verdict.reason
      if ($verdict.cleared.Count -gt 0) { Log ("known-red cleared, removing from the list: " + ($verdict.cleared -join ", ")) }
      if (-not $reason) { $reason = (Get-ClaimVerdict -job $job -head $head).reason }
      # ---- 5) visual ratchet
      $score = $t.score
      if (-not $reason -and $null -ne $score -and $null -ne $best) {
        $tol = if ($job -eq "area") { 1.0 } else { 3.0 }
        if ($score -lt ($best - $tol)) { $reason = ("visual score dropped from best {0} to {1} (allowed {2} for a {3} round)" -f $best, $score, $tol, $job) }
      }
      if ($null -ne $score) { Log ("Round ${round}: visual score {0} (best {1})" -f $score, $(if ($null -ne $best) { $best } else { "none" })) }
      elseif ($declared -contains "area_refcam") { Log "Round ${round}: no visual score (area_refcam produced no render)" }
      # ---- 6) independent critic (area rounds)
      if ($job -eq "area" -and $t.run_dir) {
        $shot = Join-Path $t.run_dir "area_refcam\refcam.png"
        if (-not (Test-Path $shot)) { $shot = @(Get-ChildItem (Join-Path $t.run_dir "area_refcam") -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.Name -ne "compare.png" } | Select-Object -First 1 -ExpandProperty FullName) }
        if ($shot -and (Test-Path $shot)) {
          # object crop sheets (reference | render per region) for the critic and the next area round
          $cropDir = Join-Path $roundDir "crops"
          $crout = & python (Join-Path $Tools "crops.py") $Ref $shot --out $cropDir 2>&1 | Out-String
          Log ("Round ${round}: " + (($crout -split "`n" | Select-Object -First 1)).Trim())
          $cropsJson = Join-Path $cropDir "crops.json"
          if (Test-Path $cropsJson) { Copy-Item $cropsJson (Join-Path $L "last_crops.json") -Force }
          $cargs = @((Join-Path $Tools "critic.py"), $Ref, $shot, "--out", $roundDir)
          if (Test-Path $cropsJson) { $cargs += @("--crops", $cropDir) }
          if ($DryRun) { $cargs += "--dry-run" }
          if ($Model -like "*/*") { $cargs += @("--model", $Model) }   # local builder => local critic too
          $cout = & python @cargs 2>&1 | Out-String
          Log ("Round ${round}: " + (($cout -split "`n" | Select-Object -First 1)).Trim())
          $cj = Join-Path $roundDir "critic.json"
          if (Test-Path $cj) { try { $critic = Get-Content $cj -Raw | ConvertFrom-Json; Copy-Item $cj (Join-Path $L "last_critic.json") -Force } catch {} }
        }
      }
    }
  }
  Stop-RoundOrphans $ueBefore

  $criticOverall = if ($critic -and $critic.ok) { $critic.overall } else { "" }
  if ($reason) {
    Log "Round $round THROWN AWAY: $reason"
    Reset-Worktree $head
    $tail = if ($t -and $t.text) { (($t.text -split "`n" | Select-Object -Last 12) -join "`n") } else { "" }
    Add-Text (Join-Path $W "loop\progress.md") ("`n## Round {0} ({1}) - THROWN AWAY by the runner`n- Reason: {2}`n- Agent log: {3}`n- Output tail:`n``````n{4}`n``````n" -f $round, $job, $reason, $agentLog, $tail)
    & python (Join-Path $Tools "rotate_progress.py") (Join-Path $W "loop\progress.md") (Join-Path $W "loop\archive") 2>&1 | Out-Null
    GitWork add -A | Out-Null
    GitWork commit -qm ("round {0} ({1}) thrown away: {2}" -f $round, $job, $reason) | Out-Null
    $state.fails_in_row++
    if ($job -eq "area") { $state.area_streak = 0 }
    $verdictWord = "thrown"
  } else {
    $changed = @(GitWork status --porcelain).Count
    & python (Join-Path $Tools "rotate_progress.py") (Join-Path $W "loop\progress.md") (Join-Path $W "loop\archive") 2>&1 | Out-Null
    if ($t.pass) { Write-Text $Baseline ((@($t.pass | Sort-Object -Unique)) -join "`n") }
    if ($null -ne $score) {
      $bestNow = Read-Best
      if ($null -eq $bestNow -or $score -gt $bestNow) { Write-Text $VisualBest ("$score"); Log "new best visual score $score" }
      if ($t.run_dir -and (Test-Path (Join-Path $t.run_dir "area_refcam\score.json"))) { Copy-Item (Join-Path $t.run_dir "area_refcam\score.json") (Join-Path $L "last_score.json") -Force }
    }
    # convergence: critic >= target and metric >= target on 3 kept area rounds -> agent-verified
    if ($job -eq "area") {
      $goals = Get-Goals
      $tg = Get-Targets $goals
      $sTarget = $tg.score; $cTarget = $tg.critic
      if ($null -ne $score -and $criticOverall -ne "" -and $score -ge $sTarget -and [double]$criticOverall -ge $cTarget) { $state.area_streak++ } else { $state.area_streak = 0 }
      if ($state.area_streak -ge 3 -and -not $state.converged) {
        $state.converged = $true
        if ($goals) {
          $goals.areas.training_yard.status = "agent-verified"
          Write-Text (Join-Path $W "loop\goals.json") ($goals | ConvertTo-Json -Depth 8)
        }
        Add-Text (Join-Path $W "loop\needs-owner.md") ("`n- [runner, round {0}] Training Yard is agent-verified (visual score >= {1} and critic >= {2} on 3 kept area rounds; last {3} / {4}). Please look at loop/dashboard.html and sign off or write what is still wrong in owner-notes.md.`n" -f $round, $sTarget, $cTarget, $score, $criticOverall)
        Log "convergence: training yard agent-verified; area jobs now rotate to build"
      }
    }
    GitWork add -A | Out-Null
    GitWork commit -qm ("round {0} ({1}): {2} files changed, {3}/{4} scenarios pass{5}" -f $round, $job, $changed, @($t.pass).Count, @($t.all).Count, $(if ($null -ne $score) { ", visual $score" } else { "" })) | Out-Null
    Log ("Round {0} kept: {1} changes, {2}/{3} scenarios pass" -f $round, $changed, @($t.pass).Count, @($t.all).Count)
    $state.fails_in_row = 0
    $verdictWord = "kept"
    Update-Main
  }
  Add-Text $ScoresCsv ("{0},{1},{2},{3},{4},{5},{6}`n" -f (Get-Date -Format "yyyy-MM-dd HH:mm"), $round, $job, $verdictWord, $(if ($null -ne $score) { $score } else { "" }), (Read-Best), $criticOverall)
  $state.job++
  Write-Text $StateFile ($state | ConvertTo-Json -Depth 5)
  & python (Join-Path $Tools "dashboard.py") --root $P 2>&1 | Out-Null
  # picture pack: reference + 3 renders of this round, saved to loop\latest_round.png and loop\pictures\round-NNN.png
  try { $pp = & python (Join-Path $Tools "round_pictures.py") --root $P --run $roundDir --round $round --verdict $verdictWord 2>&1 | Out-String; Log ("Round ${round}: pictures -> " + $pp.Trim()) } catch { Log "round pictures failed: $_" }
  try { & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $Tools "notify.ps1") -Root $P -Round $round -Job $job -Verdict $verdictWord -Score "$score" -Critic $(if ("$criticOverall") { "$criticOverall" } else { "none" }) -Best "$(Read-Best)" | Out-Null } catch {}
  if ($state.fails_in_row -ge 3) { Log "3 rounds in a row thrown away; stopping so a human can look"; break }
}
Remove-Item $Lock -ErrorAction SilentlyContinue
Log "Loop end"
