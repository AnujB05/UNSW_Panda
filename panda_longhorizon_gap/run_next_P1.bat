@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set WIDE_VAR=W1
set SINGLE_THREADS=2
set CURVE_NS=5
set WIDE_ARMS=A2
set SINGLE_SEED=0
python -u run_wide.py >> results_confirm13\wide_W1_A2s0.log 2>&1
set WIDE_ARMS=A1
set SINGLE_SEED=1
python -u run_wide.py >> results_confirm13\wide_W1_A1s1.log 2>&1
