@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set CURVE_SIZE=L
set CURVE_NSER=24
set CURVE_NS=5
python -u run_curve13.py > results_confirm13\curve_L.log 2>&1
