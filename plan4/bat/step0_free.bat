@echo off
chcp 65001 >nul
rem step0 unload-DiT flag switch: double-click = --on (next task, no restart)
rem --off = disable | --status = check | --install = install hook once + restart | --revert = remove hook
cd /d "%~dp0."
if "%~1"=="" (
  python step0_free.py --on
) else (
  python step0_free.py %*
)
pause
