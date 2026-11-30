@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] c1p2 start >> results_confirm13\c1p2.log
python -u dn_chaos7.py >> results_confirm13\c1p2.log 2>&1
echo [%date% %time%] c1p2 DONE >> results_confirm13\c1p2.log
