@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
python -u run_proj12.py > results_confirm12\proj.log 2>&1
