# Controller support

## Bindings (Enhanced Input, built in `AFSCharacter::BuildInput`)
| Action | Keyboard/mouse | Gamepad (Xbox layout) |
|---|---|---|
| Move | WASD | Left stick |
| Look | Mouse | Right stick (~150 deg/s, frame-rate independent) |
| Jump | Space | A |
| Attack | LMB | X (or Right trigger) |
| Dash | Left Shift | B |
| Ki charge (hold) | F | Left trigger |

## Why Steam matters
The game reads gamepads through XInput / Windows.Gaming.Input; it does **not** need Steam to run. But a Steam Controller (and many
non-Xbox pads) only shows up as an XBox-style gamepad when **Steam Input** is active for the game. Otherwise it acts as a
mouse+keyboard ("lizard mode") and the game sees no gamepad. Xbox/PS pads plugged in directly work without Steam
(PlayStation pads may still need Steam Input's "PlayStation Configuration Support").

## Add the game to Steam
Option A (script): fully exit Steam (tray icon > Exit Steam), then
`powershell -NoProfile -ExecutionPolicy Bypass -File scripts\steam\add_non_steam_shortcut.ps1`
It backs up `userdata\<id>\config\shortcuts.vdf`, keeps existing shortcuts, adds `C:\Users\Ubermoc\FightingSpiritBuild\Windows\FightingSpirit.exe`,
and refuses to run while `steam.exe` is running. Re-running is a no-op.

Option B (manual): Steam > Games > Add a Non-Steam Game to My Library > Browse to `FightingSpirit.exe`.

Then in Steam: right-click the game > Properties > Controller (or Manage > Controller Settings) > pick the **Gamepad** template
(Steam Controller: "Gamepad" / "Gamepad with Mouse Trackpad"), enable Steam Input, and **launch the game from Steam**.

## Verify
On start the game shows a yellow controls hint. Press any gamepad button or push a stick: a green
`Gamepad detected: <key> -> <action>` message appears (also in the log, `LogTemp`). If nothing appears the OS/Steam is not presenting
a gamepad to the game: check the Steam template / launch from Steam. Disable the messages with the console command `fs.ControllerDiag 0`.
