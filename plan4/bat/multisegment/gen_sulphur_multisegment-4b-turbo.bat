@echo off
chcp 65001 >nul
rem gen_sulphur_multisegment-4b-turbo，Sulphur-3 模型。
rem 双击=默认参数；命令行可加参数，例：gen_sulphur_multisegment-4b-turbo --size 1280x720 --steps 8
cd /d "%~dp0."
python gen_sulphur_multisegment-4b-turbo.py %*
pause
