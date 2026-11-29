@echo off
chcp 65001 >nul
rem 8B stock 带参考图分镜。需 --prompt-file + --ref-dir/--ref-image。
rem 双击=默认参数；命令行可加参数，例：gen_h3_scenes_ref-8b --size 1280x720 --steps 8
cd /d "C:\plan4\bat"
"C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe" gen_h3_scenes_ref-8b.py %*
pause
