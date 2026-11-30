@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set SUITE_OUT=results_confirm13\lane_ridge
echo [%date% %time%] ridge start >> results_confirm13\lane_ridge.log
python -u lane_ridge.py >> results_confirm13\lane_ridge.log 2>&1
echo [%date% %time%] ridge DONE >> results_confirm13\lane_ridge.log
