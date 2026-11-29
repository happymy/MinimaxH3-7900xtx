@echo off
rem HyperFlow Flash + 8B heretic: per-shot prompts plus reference images. See plan3\README.md.
chcp 65001 >nul
cd /d "%~dp0"
python "%~dp0gen_h3_scenes_ref-8b-heretic-int8.py" %*
pause

