@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set S2_RC_TAG=rc
set NCC_TAG=ncc3&& set NCC_N=30000&& set NCC_STEPS=5000&& set NCC_MODE=train&& set ABL_ARM=NP&& set ABL_SEED=0
python -u run_ncc3.py >> results_confirm13\ncc3_NP0.log 2>&1
