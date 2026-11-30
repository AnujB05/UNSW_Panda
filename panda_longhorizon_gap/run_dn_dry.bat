@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set DN_DRY=1
echo [%date% %time%] dn dry start >> results_confirm13\dn_dry.log
python -u dn_chaos.py >> results_confirm13\dn_dry.log 2>&1
echo [%date% %time%] dn dry DONE >> results_confirm13\dn_dry.log
