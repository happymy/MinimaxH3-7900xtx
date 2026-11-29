@echo off
chcp 65001 >nul
rem step0 unload-DiT hook: double-click = --install (then RESTART ComfyUI)
rem status only: step0_free.bat --status
rem remove hook : step0_free.bat --revert
cd /d "%~dp0."
if "%~1"=="" (
  python step0_free.py --install
) else (
  python step0_free.py %*
)
pause
