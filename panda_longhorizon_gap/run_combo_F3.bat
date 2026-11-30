@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_THREADS=2
set CURVE_NS=5
set SINGLE_SEED=0
set COMBO_ARMS=A2,A3
set COMBO_MODE=F3
python -u run_combo.py >> results_confirm13\combo_F3.log 2>&1
