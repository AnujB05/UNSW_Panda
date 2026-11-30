@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set DN_DRY=1
echo [%date% %time%] dn2 dry start >> results_confirm13\dn2_dry.log
python -u dn_chaos2.py >> results_confirm13\dn2_dry.log 2>&1
echo [%date% %time%] dn2 dry DONE >> results_confirm13\dn2_dry.log
