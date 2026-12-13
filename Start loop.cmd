@echo off
rem Start the autonomous development loop (runs until "Stop loop", 3 thrown rounds in a row, or MaxRounds).
rem Extra arguments are passed on, e.g.:  "Start loop.cmd" -MaxRounds 5   or   "Start loop.cmd" -DryRun -MaxRounds 1
cd /d "%~dp0"
if exist "loop\STOP" del "loop\STOP"
title Fighting Spirit LOOP
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\loop.ps1" %*
echo.
echo Loop ended. Dashboard: %~dp0loop\dashboard.html
pause
