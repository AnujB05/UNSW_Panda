@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_ARMS=ORACLE,A1,A2
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
python -u run_single2.py > results_confirm13\single2_A.log 2>&1
