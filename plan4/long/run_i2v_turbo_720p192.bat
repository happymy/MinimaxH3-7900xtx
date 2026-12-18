@echo off
chcp 65001 >nul
rem 长片档 i2v / 720P 192f / Turbo 8 步（带 Turbo LoRA）。
rem 需 --image（首帧）；例：run_i2v_turbo_720p192 --image first.png --out out.mp4
cd /d "%~dp0."
python run_long.py 720p192 --task i2v --steps 8 %*
pause
