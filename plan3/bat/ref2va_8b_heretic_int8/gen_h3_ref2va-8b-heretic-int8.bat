@echo off
rem HyperFlow Flash + 8B heretic: reference images to video, then last-frame continuation. See plan3\README.md.
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0gen_h3_ref2va-8b-heretic-int8.py" %*
pause

