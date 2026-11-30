@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_THREADS=2
set CURVE_NS=5
set SINGLE_SEED=0
set PF_N=6000
set PF_CACHE_ONLY=1
set PF_ARMS=A3
set PF_MODE=PFREG
python -u run_pf.py >> results_confirm13\pf_cache_A3.log 2>&1
