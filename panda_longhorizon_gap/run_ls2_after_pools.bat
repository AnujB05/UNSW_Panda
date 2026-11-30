@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] ls2 waiting for pools >> results_confirm13\ls2.log
:wait
if exist results_confirm13\ls\pool_C_train.npz if exist results_confirm13\ls\pool_E_train.npz if exist results_confirm13\ls\pool_W_train.npz goto go
timeout /t 120 /nobreak >nul
goto wait
:go
timeout /t 90 /nobreak >nul
echo [%date% %time%] ls2 start >> results_confirm13\ls2.log
python -u dn_ls2.py >> results_confirm13\ls2.log 2>&1
echo [%date% %time%] ls2 DONE >> results_confirm13\ls2.log
