@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=3
set OMP_NUM_THREADS=3
set MKL_NUM_THREADS=3
set SUITE_CAP=8000
set SUITE_OUT=results_confirm13\lane_ro4
set LANE_RO_N=4000
set LANE_SUF=4
set LANE_RO_SEEDS=0
set LANE_ARMS=S:E
set LANE_NP_ARMS=
set LANE_SHAPES=
echo [%date% %time%] ro4 start >> results_confirm13\lane_ro4.log
python -u lane_ro4.py >> results_confirm13\lane_ro4.log 2>&1
echo [%date% %time%] ro4 DONE >> results_confirm13\lane_ro4.log
