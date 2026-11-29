@echo off
cd /d C:\plan4\bat
python multisegment\gen_sulphur_multisegment-4b.py --prompt-file prompt.txt --segments 4 --size 864x480 --duration 5 --steps 20
pause

