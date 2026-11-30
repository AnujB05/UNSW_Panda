@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] ls7a start >> results_confirm13\ls7a.log
python -u dn_ls7a.py >> results_confirm13\ls7a.log 2>&1
echo [%date% %time%] ls7a DONE >> results_confirm13\ls7a.log
