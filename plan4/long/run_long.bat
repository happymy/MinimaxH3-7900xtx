@echo off
chcp 65001 >nul
rem plan4 长片档提交器：run_long.py <480p447|720p192> [--task t2v^|i2v^|flf2v^|ref2v] [--steps 8^|20] [--image ...] [--last-image ...] [...]
cd /d "%~dp0"
python run_long.py %*
pause
