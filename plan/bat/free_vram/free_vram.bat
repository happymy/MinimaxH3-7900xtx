@echo off
chcp 65001 >nul
rem Always-on VRAM cleanup: double-click = POST /free every 60s (Ctrl+C to stop)
rem For one-shot: free_vram.bat --interval 0
cd /d "%~dp0."
python free_vram.py --interval 60 %*
pause
