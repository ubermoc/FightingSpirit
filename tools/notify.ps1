# Round report: writes loop\latest_report.md and shows a Windows toast (with the picture pack). Never fails the loop.
param([string]$Root, [int]$Round, [string]$Job, [string]$Verdict, [string]$Score, [string]$Critic, [string]$Best)
try {
  $pic = Join-Path $Root "loop\latest_round.png"
  $title = "Fighting Spirit - round $Round ($Job) $Verdict"
  $line = "Picture score $Score (best $Best)"
  if ($Critic -and $Critic -ne "none") { $line += ", critic $Critic/10" }
  $notes = ""
  $prog = Join-Path $Root "loop\progress.md"
  if (Test-Path $prog) { $notes = ((Get-Content $prog -Tail 12 -Encoding UTF8) -join "`n") }
  $md = "# $title`n`n$line`n`n![round pictures]($pic)`n`n## Latest progress notes`n$notes`n"
  [System.IO.File]::WriteAllText((Join-Path $Root "loop\latest_report.md"), $md, (New-Object System.Text.UTF8Encoding($false)))
  [void][Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
  [void][Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
  $img = if (Test-Path $pic) { "<image placement='hero' src='file:///" + ($pic -replace '\\','/') + "'/>" } else { "" }
  $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
  $xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text>$title</text><text>$line</text>$img</binding></visual></toast>")
  $toast = New-Object Windows.UI.Notifications.ToastNotification $xml
  [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("Fighting Spirit loop").Show($toast)
  try { Start-Process -WindowStyle Hidden -FilePath python -ArgumentList @((Join-Path $PSScriptRoot 'round_summary.py'), '--root', $Root, '--round', $Round) } catch { }
} catch { }
