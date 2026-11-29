@echo off
chcp 65001 >nul
rem 20 步多段生成（4B 档，t2v/首帧续接）。默认 480P/5s，交互问提示词。
rem 双击=默认参数；命令行可加参数，例：gen_sulphur --size 1280x720 --steps 8
cd /d "C:\plan4\bat"
"C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe" gen_sulphur.py %*
pause
