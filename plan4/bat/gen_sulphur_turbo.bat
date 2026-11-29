@echo off
chcp 65001 >nul
rem 8 步 Turbo LoRA 生成（官方推荐加速）。默认 480P/5s。
rem 双击=默认参数；命令行可加参数，例：gen_sulphur_turbo --size 1280x720 --steps 8
cd /d "C:\plan4\bat"
"C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe" gen_sulphur_turbo.py %*
pause
