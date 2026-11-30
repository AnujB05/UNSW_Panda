@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] ls1 start >> results_confirm13\ls.log
python -u dn_ls1a.py >> results_confirm13\ls.log 2>&1
python -u dn_ls1b.py >> results_confirm13\ls.log 2>&1
echo [%date% %time%] ls1 DONE >> results_confirm13\ls.log
