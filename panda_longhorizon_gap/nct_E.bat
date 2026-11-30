@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=1
set CURVE_NS=5
set S2_RC_TAG=rc
set NCT_TAG=nct2&& set NCT_ARMS=E&& set NCT_MODE=train
python -u run_nct.py >> results_confirm13\nct2_E.log 2>&1
