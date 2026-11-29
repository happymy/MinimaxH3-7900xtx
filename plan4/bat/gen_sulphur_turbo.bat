@echo off
chcp 65001 >nul
rem 8 步 Turbo LoRA 生成（官方推荐加速）。默认 480P/5s。
rem 双击=默认参数；命令行可加参数，例：gen_sulphur_turbo --size 1280x720 --steps 8
cd /d "%~dp0."
set "PY=%~dp0..\plan4\ComfyUI\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe"
if not exist "%PY%" (echo [ERROR] python.exe not found & pause & exit /b 1)
"%PY%" gen_sulphur_turbo.py %*
pause
