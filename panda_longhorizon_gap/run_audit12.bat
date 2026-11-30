@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
python -u run_audit12.py > results_confirm12\audit.log 2>&1
