@echo off
rem Ask the loop to stop after the current round (the runner checks loop\STOP between rounds).
rem Use "Stop loop.cmd" now  to also kill the running round immediately (its changes are thrown away next start).
cd /d "%~dp0"
echo stop requested %date% %time%> "loop\STOP"
echo STOP file written: the loop stops after the current round.
if /i "%~1"=="now" (
  for /f "tokens=1" %%p in ('type "loop\RUNNING" 2^>nul') do (
    echo Killing loop runner pid %%p and its child processes...
    taskkill /PID %%p /T /F
  )
  if exist "loop\RUNNING" del "loop\RUNNING"
)
pause
