@echo off
cd /d C:\plan4\bat
python gen_sulphur.py --prompt-file prompt.txt --segments 4 --size 864x480 --duration 5 --steps 20
pause

