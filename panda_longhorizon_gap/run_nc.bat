@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set NC_TAG=nc
set S2_RC_TAG=rc
python -u run_nc.py >> results_confirm13\nc.log 2>&1
