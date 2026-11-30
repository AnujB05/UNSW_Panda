@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] dn chaos start >> results_confirm13\dn_chaos.log
python -u dn_chaos.py >> results_confirm13\dn_chaos.log 2>&1
echo [%date% %time%] dn chaos DONE >> results_confirm13\dn_chaos.log
