@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set S2_TAG=s2
set S2_SIG0=0.25,0.5,1.0
set S2_SYS=A1,A2
python -u run_s2.py >> results_confirm13\s2_A12.log 2>&1
