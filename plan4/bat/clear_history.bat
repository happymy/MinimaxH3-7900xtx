@echo off
chcp 65001 >nul
rem 清空 ComfyUI /history（--size 只查看条数不清空）。
rem 双击=默认参数；命令行可加参数，例：clear_history --size 1280x720 --steps 8
cd /d "%~dp0."
"%~dp0..\plan4\ComfyUI\.venv\Scripts\python.exe" clear_history.py %*
pause
