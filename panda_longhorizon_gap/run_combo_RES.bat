@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_THREADS=2
set CURVE_NS=5
set SINGLE_SEED=0
set COMBO_ARMS=A2,A3
set COMBO_MODE=RES
python -u run_combo.py >> results_confirm13\combo_RES.log 2>&1
