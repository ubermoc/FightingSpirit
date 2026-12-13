# Adds the packaged game to Steam as a non-Steam game so Steam Input (Steam Controller etc.) gets a gamepad template.
# Steam MUST be closed (it rewrites shortcuts.vdf on exit). A timestamped backup is made first; existing shortcuts are kept.
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\steam\add_non_steam_shortcut.ps1 [-UserId 5623127] [-Exe path] [-Name "Fighting Spirit"]
# Test hook: -VdfPath <file> edits that file instead (skips the Steam lookup and the steam.exe check).
param(
  [string]$Exe = "C:\Users\Ubermoc\FightingSpiritBuild\Windows\FightingSpirit.exe",
  [string]$Name = "Fighting Spirit",
  [string]$SteamDir = "C:\Program Files (x86)\Steam",
  [string]$UserId = "",
  [string]$VdfPath = ""
)
$ErrorActionPreference = "Stop"

if (-not $VdfPath) {
  if (Get-Process -Name steam -ErrorAction SilentlyContinue) { throw "Steam is running. Exit Steam completely (tray icon > Exit Steam), then re-run." }
  $ud = Join-Path $SteamDir "userdata"
  if (-not $UserId) {
    $ids = @(Get-ChildItem $ud -Directory | Where-Object { $_.Name -match '^\d+$' -and $_.Name -ne '0' })
    if ($ids.Count -ne 1) { throw "Found $($ids.Count) Steam user folders under $ud; pass -UserId." }
    $UserId = $ids[0].Name
  }
  $cfg = Join-Path $ud "$UserId\config"
  if (-not (Test-Path $cfg)) { throw "No such folder: $cfg" }
  $VdfPath = Join-Path $cfg "shortcuts.vdf"
}
if (-not (Test-Path $Exe)) { Write-Warning "Exe not found yet: $Exe (shortcut is still added)" }

$enc = [System.Text.Encoding]::UTF8
$lat = [System.Text.Encoding]::GetEncoding(28591)
# Empty/new file = just the root container.
if (Test-Path $VdfPath) { $bytes = [System.IO.File]::ReadAllBytes($VdfPath) }
else { $bytes = [byte[]](@(0) + $enc.GetBytes("shortcuts") + @(0, 8, 8)) }
if ($bytes.Length -lt 3 -or $bytes[$bytes.Length - 1] -ne 8 -or $bytes[$bytes.Length - 2] -ne 8) { throw "$VdfPath does not end with the expected 0x08 0x08; refusing to touch it." }

$text = $lat.GetString($bytes)
$quoted = '"' + $Exe + '"'
if ($text.Contains($quoted) -or $text.Contains($Exe)) { Write-Output "Already present in $VdfPath; nothing to do."; exit 0 }

$next = 0
foreach ($m in [regex]::Matches($text, "\x00(\d+)\x00\x02appid\x00")) { $n = [int]$m.Groups[1].Value + 1; if ($n -gt $next) { $next = $n } }

# Steam's non-Steam appid = crc32(exe + name) | 0x80000000
function Get-Crc32([byte[]]$d) {
  [long]$poly = 3988292384; [long]$mask = 4294967295   # 0xEDB88320, 0xFFFFFFFF (as long: PS hex literals are signed)
  $tbl = New-Object 'long[]' 256
  for ($i = 0; $i -lt 256; $i++) { [long]$c = $i; for ($k = 0; $k -lt 8; $k++) { if ($c -band 1) { $c = $poly -bxor ($c -shr 1) } else { $c = $c -shr 1 } }; $tbl[$i] = $c }
  [long]$crc = $mask
  foreach ($b in $d) { $crc = $tbl[($crc -bxor $b) -band 255] -bxor ($crc -shr 8) }
  return ($crc -bxor $mask)
}
[uint32]$appid = [uint32]((Get-Crc32 ($enc.GetBytes($quoted + $Name))) -bor 2147483648)

$ms = New-Object System.IO.MemoryStream
function W([byte[]]$b) { $ms.Write($b, 0, $b.Length) }
function Str([string]$k, [string]$v) { W @(1); W $enc.GetBytes($k); W @(0); W $enc.GetBytes($v); W @(0) }
function Int([string]$k, [uint32]$v) { W @(2); W $enc.GetBytes($k); W @(0); W ([BitConverter]::GetBytes($v)) }
W @(0); W $enc.GetBytes([string]$next); W @(0)
Int "appid" $appid
Str "AppName" $Name
Str "Exe" $quoted
Str "StartDir" ('"' + (Split-Path $Exe -Parent) + '\"')
Str "icon" ""
Str "ShortcutPath" ""
Str "LaunchOptions" ""
Int "IsHidden" 0
Int "AllowDesktopConfig" 1
Int "AllowOverlay" 1
Int "OpenVR" 0
Int "Devkit" 0
Str "DevkitGameID" ""
Int "DevkitOverrideAppID" 0
Int "LastPlayTime" 0
Str "FlatpakAppID" ""
W @(0); W $enc.GetBytes("tags"); W @(0); W @(8)
W @(8)   # end of this shortcut entry
$entry = $ms.ToArray()

if (Test-Path $VdfPath) {
  $bak = "$VdfPath.bak-" + (Get-Date -Format "yyyyMMdd-HHmmss")
  Copy-Item $VdfPath $bak
  Write-Output "Backup: $bak"
}
# Insert the new entry before the two closing 0x08 bytes (shortcuts map, file).
$n = $bytes.Length - 2
$out = New-Object byte[] ($n + $entry.Length + 2)
[Array]::Copy($bytes, 0, $out, 0, $n)
[Array]::Copy($entry, 0, $out, $n, $entry.Length)
$out[$out.Length - 2] = 8; $out[$out.Length - 1] = 8
[System.IO.File]::WriteAllBytes($VdfPath, $out)
Write-Output ("Added '{0}' (index {1}, appid {2}) to {3}. Start Steam, then set the controller template (see docs\CONTROLLER.md)." -f $Name, $next, $appid, $VdfPath)
