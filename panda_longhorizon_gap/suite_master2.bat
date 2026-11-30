@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
:wait
findstr /C:"ALL DONE" results_confirm13\suite_queue.log >nul 2>&1
if errorlevel 1 (
  timeout /t 120 /nobreak >nul
  goto wait
)
set SUITE_THREADS=4
set SUITE_NTRAIN=30000
set SUITE_CAP=8000
set SUITE_SUFFIX=_v2
echo [%date% %time%] rerun NP (fixed weather split) start >> results_confirm13\suite_queue.log
set SUITE_STAGE=exp0
python -u suite.py >> results_confirm13\suite_exp0_v2.log 2>&1
set SUITE_STAGE=train
set SUITE_ARMS=S:T1,S:T2,S:T3,P,PID,SH,PBIG
set SUITE_SEEDS=0,1
python -u suite.py >> results_confirm13\suite_NP_v2.log 2>&1
echo [%date% %time%] NP v2 done >> results_confirm13\suite_queue.log
