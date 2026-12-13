@echo off
rem Autonomous dev loop on the LOCAL model: GUFO (port 8081) serving Swift-Qwen4-35B-A3B Q4_K_XL, via OpenCode.
rem Same as "Start loop.cmd" (local Swift is the default). The critic follows the builder model, so it runs locally too.
rem Stop with "Stop loop.cmd" (creates loop\STOP, checked between rounds) or close this window.
cd /d "%~dp0"
if exist "loop\STOP" del "loop\STOP"
title Fighting Spirit LOOP (local model)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0tools\loop.ps1" -Model "gufo/Swift-Qwen4-35B-A3B-Q4_K_XL" %*
echo.
echo Loop ended. Dashboard: %~dp0loop\dashboard.html
pause
