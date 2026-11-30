@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set S2_RC_TAG=rc
set NCC_TAG=ncc2&& set NCC_MODE=train
python -u run_ncc2.py >> results_confirm13\ncc2_train.log 2>&1
