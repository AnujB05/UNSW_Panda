@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=2
set OMP_NUM_THREADS=2
set MKL_NUM_THREADS=2
set LS_TYPES=W
echo [%date% %time%] ls1w start >> results_confirm13\ls1w.log
python -u dn_ls1b.py >> results_confirm13\ls1w.log 2>&1
echo [%date% %time%] ls1w DONE >> results_confirm13\ls1w.log
