@echo off
chcp 65001 >nul
rem 长片档 i2v / 480P 447f / Turbo 8 步（带 Turbo LoRA）。
rem 需 --image（首帧）；例：run_i2v_turbo_480p447 --image first.png --out out.mp4
cd /d "%~dp0."
python run_long.py 480p447 --task i2v --steps 8 %*
pause
