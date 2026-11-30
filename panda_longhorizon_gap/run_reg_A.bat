@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set REG_ARMS=A1,A2
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
python -u run_reg.py >> results_confirm13\reg_A.log 2>&1
