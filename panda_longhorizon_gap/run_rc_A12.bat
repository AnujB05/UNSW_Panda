@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set PF_MODE=PFRES
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set PF_N=6000
set PF_P=1.0
set RC_TAG=rc
set PF_ARMS=A1,A2
python -u run_rc.py >> results_confirm13\rc_A12.log 2>&1
