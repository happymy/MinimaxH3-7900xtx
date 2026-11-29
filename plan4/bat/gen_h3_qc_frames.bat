@echo off
chcp 65001 >nul
rem 帧质检工具（均匀抽帧 + contact sheet）。交互模式拖入视频。
rem 双击=默认参数；命令行可加参数，例：gen_h3_qc_frames --size 1280x720 --steps 8
cd /d "%~dp0."
set "PY=%~dp0..\plan4\ComfyUI\.venv\Scripts\python.exe"
if not exist "%PY%" set "PY=C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe"
if not exist "%PY%" (echo [ERROR] python.exe not found & pause & exit /b 1)
"%PY%" gen_h3_qc_frames.py %*
pause
