@echo off
cd /d "%~dp0"
call "%USERPROFILE%\panda_env\Scripts\activate.bat"
set OMP_NUM_THREADS=4
set MKL_NUM_THREADS=4
echo [%date% %time%] ls6b start >> results_confirm13\ls6b.log
python -u dn_ls6b.py >> results_confirm13\ls6b.log 2>&1
echo [%date% %time%] ls6b DONE >> results_confirm13\ls6b.log
