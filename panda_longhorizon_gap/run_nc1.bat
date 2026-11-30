@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] nc1 start >> results_confirm13\nc1.log
python -u dn_nc.py >> results_confirm13\nc1.log 2>&1
echo [%date% %time%] nc1 DONE >> results_confirm13\nc1.log
