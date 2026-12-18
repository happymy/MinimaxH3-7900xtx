@echo off
chcp 65001 >nul
rem 长片档 t2v / 720P 192f / 标准 20 步（无 Turbo LoRA）。
rem 双击=默认参数；命令行可追加参数，例：run_t2v_20step_720p192 --out out.mp4 --seed 123
cd /d "%~dp0."
python run_long.py 720p192 --task t2v --steps 20 %*
pause
