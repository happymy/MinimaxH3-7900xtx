@echo off
rem Free every model before the next Queue. See the deployment doc, section 7.5.
rem Kept ASCII on purpose: a .bat with Chinese needs UTF-8 without BOM + chcp 65001.
python "%~dp0step0_free.py" %*
pause

