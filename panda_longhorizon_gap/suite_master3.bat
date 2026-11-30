@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set SUITE_THREADS=4
set SUITE_NTRAIN=30000
set SUITE_CAP=8000
set SUITE_SUFFIX=_ck
set SUITE_SEEDS=0,1
set SUITE_ARMS=S:T1,S:T3,P,PID
echo [%date% %time%] v3 start >> results_confirm13\suite_queue.log
set SUITE_STAGE=train
python -u suite.py >> results_confirm13\suite_v3_NP.log 2>&1
echo [%date% %time%] v3 NP done >> results_confirm13\suite_queue.log
set SUITE_STAGE=cp
set SUITE_BASE=F
python -u suite.py >> results_confirm13\suite_v3_CPF.log 2>&1
echo [%date% %time%] v3 CPF done >> results_confirm13\suite_queue.log
set SUITE_STAGE=roll
python -u suite.py >> results_confirm13\suite_v3_roll1.log 2>&1
echo [%date% %time%] v3 roll1 done >> results_confirm13\suite_queue.log
set SUITE_STAGE=cp
set SUITE_BASE=G
python -u suite.py >> results_confirm13\suite_v3_CPG.log 2>&1
echo [%date% %time%] v3 CPG done >> results_confirm13\suite_queue.log
set SUITE_STAGE=roll
python -u suite.py >> results_confirm13\suite_v3_roll2.log 2>&1
echo [%date% %time%] v3 ALL DONE >> results_confirm13\suite_queue.log
