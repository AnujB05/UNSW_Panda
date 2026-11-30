@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_THREADS=4
set CURVE_NS=5
python -u run_panda_ref.py >> results_confirm13\panda_ref.log 2>&1
