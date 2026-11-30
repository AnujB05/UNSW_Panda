@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set LS_CAP=4000
set LS_EVEVERY=250
set LS_PAT=8
echo [%date% %time%] ls3 start >> results_confirm13\ls3.log
python -u dn_ls3.py >> results_confirm13\ls3.log 2>&1
echo [%date% %time%] ls3 DONE >> results_confirm13\ls3.log
