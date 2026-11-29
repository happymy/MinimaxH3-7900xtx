@echo off
chcp 65001 >nul
cd /d "%~dp0."
python gen_video_ask.py %*
pause
