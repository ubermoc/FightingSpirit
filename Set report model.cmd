@echo off
rem Choose which free OpenCode model writes the per-round reports (takes effect from the next round).
cd /d "%~dp0"
python tools\set_report_model.py %*
pause
