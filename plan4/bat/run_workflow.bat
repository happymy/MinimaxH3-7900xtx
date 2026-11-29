@echo off
chcp 65001 >nul
rem 通用提交器：run_workflow.py <工作流名> [参数]。工作流名见 API_workflows/。
rem 双击=默认参数；命令行可加参数，例：run_workflow --size 1280x720 --steps 8
cd /d "C:\plan4\bat"
"C:\plan4\plan4\ComfyUI\.venv\Scripts\python.exe" run_workflow.py %*
pause
