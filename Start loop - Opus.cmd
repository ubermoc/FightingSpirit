@echo off
rem Owner's ONE-round run on Claude Opus (loop.ps1 caps any Claude model at 1 round). Use only when the owner asks.
rem This uses the owner's Claude Pro plan usage. The critic follows the builder model, so it uses Claude too.
rem On a usage limit the runner switches to the local Swift model for the rest of the run.
rem The next plain "Start loop.cmd" goes back to local Swift (the model is not carried over in loop\state.json).
rem Stop with "Stop loop.cmd" (creates loop\STOP, checked between rounds) or close this window.
cd /d "%~dp0"
if exist "loop\STOP" del "loop\STOP"
title Fighting Spirit LOOP (Claude Opus)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\loop.ps1" -Model claude-opus-5-5 -Effort high %*
echo.
echo Loop ended. Dashboard: %~dp0loop\dashboard.html
pause
