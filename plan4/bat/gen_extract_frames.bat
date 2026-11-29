@echo off
chcp 65001 >nul
rem 抽帧工具（首/中/末帧 → PNG）。交互模式拖入视频。
rem 双击=默认参数；命令行可加参数，例：gen_extract_frames --size 1280x720 --steps 8
cd /d "C:\plan4\bat"
"C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe" gen_extract_frames.py %*
pause
