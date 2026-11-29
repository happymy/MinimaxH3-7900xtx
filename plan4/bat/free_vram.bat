@echo off
chcp 65001 >nul
rem 调 /free 卸载模型、释放显存。
rem 双击=默认参数；命令行可加参数，例：free_vram --size 1280x720 --steps 8
cd /d "%~dp0."
python free_vram.py %*
pause
