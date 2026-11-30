@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] ls6 start >> results_confirm13\ls6.log
python -u dn_ls6.py >> results_confirm13\ls6.log 2>&1
echo [%date% %time%] ls6 DONE >> results_confirm13\ls6.log
