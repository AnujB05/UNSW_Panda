@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SUITE_THREADS=4
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
set SUITE_CAP=8000
set SUITE_OUT=results_confirm13\lane_chaos
echo [%date% %time%] chaos lane start >> results_confirm13\lane_chaos.log
python -u lane_chaos.py >> results_confirm13\lane_chaos.log 2>&1
echo [%date% %time%] chaos lane DONE >> results_confirm13\lane_chaos.log
