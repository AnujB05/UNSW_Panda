@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] diag start >> results_confirm13\dn_diag.log
python -u dn_diag.py >> results_confirm13\dn_diag.log 2>&1
echo [%date% %time%] diag DONE >> results_confirm13\dn_diag.log
