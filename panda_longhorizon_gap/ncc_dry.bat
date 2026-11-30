@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set S2_RC_TAG=rc
set NCC_TAG=nccdry&& set NCC_DRY=1&& set NCC_N=300&& set NCC_STEPS=20&& set NCC_NLIN=2000&& set NCC_MODE=train
python -u run_ncc.py >> results_confirm13\ncc_dry.log 2>&1
set NCC_MODE=eval
python -u run_ncc.py >> results_confirm13\ncc_dry.log 2>&1
