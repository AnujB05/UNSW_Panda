@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SUITE_THREADS=1
set OMP_NUM_THREADS=1
set MKL_NUM_THREADS=1
set SUITE_OUT=results_confirm13\gapcheck
echo [%date% %time%] gapcheck start >> results_confirm13\gapcheck.log
python -u gap_check.py >> results_confirm13\gapcheck.log 2>&1
echo [%date% %time%] gapcheck DONE >> results_confirm13\gapcheck.log
