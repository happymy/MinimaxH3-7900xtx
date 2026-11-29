@echo off
chcp 65001 >nul
rem 4B 参考图生视频（CLIPLoaderGGUF + ClipProjApply）。需 --ref 指定参考图。
rem 双击=默认参数；命令行可加参数，例：gen_sulphur_ref2va-4b --size 1280x720 --steps 8
cd /d "%~dp0."
python gen_sulphur_ref2va-4b.py %*
pause
