@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] dn4 start >> results_confirm13\dn4.log
python -u dn_chaos4.py >> results_confirm13\dn4.log 2>&1
echo [%date% %time%] dn4 DONE >> results_confirm13\dn4.log
