@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set WIDE_VAR=W1
set SINGLE_THREADS=2
set CURVE_NS=5
set WIDE_ARMS=A3
set SINGLE_SEED=1
python -u run_wide.py >> results_confirm13\wide_W1_A3s1.log 2>&1
