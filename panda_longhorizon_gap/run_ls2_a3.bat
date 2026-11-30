@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set LS_CAP=4000
set LS_EVEVERY=250
set LS_PAT=8
echo [%date% %time%] ls2 A3 start (cap 4000) >> results_confirm13\ls2.log
python -u dn_ls2.py >> results_confirm13\ls2.log 2>&1
echo [%date% %time%] ls2 DONE >> results_confirm13\ls2.log
