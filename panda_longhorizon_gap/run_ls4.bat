@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set LS_CAP=4000
set LS_EVEVERY=250
set LS_PAT=8
if not exist results_confirm13\ls4 mkdir results_confirm13\ls4
echo [%date% %time%] ls4 start >> results_confirm13\ls4.log
python -u dn_ls4a.py >> results_confirm13\ls4.log 2>&1
python -u dn_ls4b.py >> results_confirm13\ls4.log 2>&1
echo [%date% %time%] ls4 DONE >> results_confirm13\ls4.log
