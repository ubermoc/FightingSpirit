@echo off
rem Start the Fighting Spirit loop under the Hermes harness (owner default, 2026-12-13).
rem Hermes launches and monitors tools\loop.ps1. Per-round agent sessions inside the runner use
rem OpenCode ONLY for free/local models (provider/model ids); Claude/paid runs stay on Claude Code
rem via the direct "Start loop.cmd" / "Start loop - Opus.cmd" scripts, never through OpenCode.
rem Stop with the Desktop "Stop Loop" shortcut (loop\STOP) or "Stop loop.cmd now" for an immediate kill.
cd /d "%~dp0"
title Fighting Spirit LOOP (Hermes harness)
set "HERMES=%LOCALAPPDATA%\hermes\bin\hermes.exe"
if not exist "%HERMES%" set "HERMES=hermes"
"%HERMES%" -z "Start the Fighting Spirit autonomous development loop in this project directory now. First delete loop\STOP if it exists. Then launch the runner in the background with exactly: powershell -NoProfile -ExecutionPolicy Bypass -File tools\loop.ps1 (no -Model argument: the default is the free local Swift model gufo/Swift-Qwen4-35B-A3B-Q4_K_XL, run per-round through OpenCode; never pass a Claude or other paid model, and OpenCode must only ever be used for free/local provider/model ids). Redirect runner output to a temp log file. Then monitor loop\runner.log and report each round verdict (kept/thrown, score, critic) until Loop end. If loop\RUNNING already exists with a live process, do not start a second loop; just monitor the existing one. Stopping is via the STOP file mechanism only; never kill the runner unless the owner explicitly says now." --in "%~dp0" --yolo
echo.
echo Hermes harness session ended. Dashboard: %~dp0loop\dashboard.html
pause
