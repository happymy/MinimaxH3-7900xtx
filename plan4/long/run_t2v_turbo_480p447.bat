@echo off
chcp 65001 >nul
rem 长片档 t2v / 480P 447f / Turbo 8 步（带 Turbo LoRA）。
rem 双击=默认参数；命令行可追加参数，例：run_t2v_turbo_480p447 --out out.mp4 --seed 123
cd /d "%~dp0."
python run_long.py 480p447 --task t2v --steps 8 %*
pause
