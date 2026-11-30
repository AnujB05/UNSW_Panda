@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set NC_DRY=1
set NC_K=3
set NC_TAGS=A1
set NC_TAG=ncdry
set NC_SETS=ETTh1,SYN
set S2_RC_TAG=rc
python -u run_nc.py >> results_confirm13\nc_dry.log 2>&1
