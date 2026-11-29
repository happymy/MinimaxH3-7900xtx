@echo off
chcp 65001 >nul
rem step0 卸 DiT 钩子：--install / --revert / --status（改内核需重启）。
rem 双击=默认参数；命令行可加参数，例：step0_free --size 1280x720 --steps 8
cd /d "%~dp0."
python step0_free.py %*
pause
