@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
if not exist results_confirm13 mkdir results_confirm13
set SINGLE_SEED=0
set SINGLE_THREADS=2
set CURVE_NS=5
set S2_TAG=s2dry
set S2_K=6
set S2_NSER=2
set S2_SYS=A1
set S2_RC_TAG=dry
set S2_ARMS=iaaft_ctx,ar,hold,panda,R,R_proj,W2,W2s,RC,RCmean,h4R_iaaft,h4R_W2
python -u run_s2.py >> results_confirm13\s2_dry.log 2>&1
