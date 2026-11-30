@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SUITE_THREADS=1
set OMP_NUM_THREADS=1
set MKL_NUM_THREADS=1
set SUITE_OUT=results_confirm13\cachecheck
echo [%date% %time%] cachecheck start >> results_confirm13\cachecheck.log
python -u cache_check.py >> results_confirm13\cachecheck.log 2>&1
echo [%date% %time%] cachecheck DONE >> results_confirm13\cachecheck.log
