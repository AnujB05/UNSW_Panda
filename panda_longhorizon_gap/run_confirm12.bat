@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm12 mkdir results_confirm12
python -u run_confirm12.py > results_confirm12\run.log 2>&1
