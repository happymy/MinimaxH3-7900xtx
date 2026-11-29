@echo off
rem Evenly sample N frames and a contact sheet, to judge a render. Model-free.
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0gen_h3_qc_frames.py" %*
pause

