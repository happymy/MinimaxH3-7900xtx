@echo off
chcp 65001 >nul
rem 长片档 ref2v / 480P 447f / 标准 20 步（无 Turbo LoRA）。
rem 需 --image（参考图）；例：run_ref2v_20step_480p447 --image ref.png --out out.mp4
cd /d "%~dp0."
python run_long.py 480p447 --task ref2v --steps 20 %*
pause
