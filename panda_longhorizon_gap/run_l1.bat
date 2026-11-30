@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] l1 start >> results_confirm13\l1.log
python -u dn_l1a.py >> results_confirm13\l1.log 2>&1
python -u dn_l1b.py >> results_confirm13\l1.log 2>&1
python -u dn_l1c.py >> results_confirm13\l1.log 2>&1
echo [%date% %time%] l1 DONE >> results_confirm13\l1.log
