@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SUITE_THREADS=4
set SUITE_NTRAIN=30000
set SUITE_CAP=8000
echo [%date% %time%] suite start >> results_confirm13\suite_queue.log
set SUITE_STAGE=exp0
python -u suite.py >> results_confirm13\suite_exp0.log 2>&1
echo [%date% %time%] exp0 done >> results_confirm13\suite_queue.log
set SUITE_STAGE=train
set SUITE_ARMS=S:T1,S:T2,S:T3,P,PID,SH
set SUITE_SEEDS=0,1
python -u suite.py >> results_confirm13\suite_NP.log 2>&1
echo [%date% %time%] NP pilot done >> results_confirm13\suite_queue.log
set SUITE_ARMS=PBIG
set SUITE_SEEDS=0
python -u suite.py >> results_confirm13\suite_NP_big.log 2>&1
echo [%date% %time%] NP PBIG done >> results_confirm13\suite_queue.log
set SUITE_STAGE=cp
set SUITE_ARMS=S:T1,S:T2,S:T3,P,PID,SH
set SUITE_SEEDS=0,1
python -u suite.py >> results_confirm13\suite_CP.log 2>&1
echo [%date% %time%] CP pilot done >> results_confirm13\suite_queue.log
echo ALL DONE >> results_confirm13\suite_queue.log
