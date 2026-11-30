@echo off
cd /d "%~dp0"
if exist colab_bundle.zip del colab_bundle.zip
tar -a -c -f colab_bundle.zip --exclude ck --exclude "rows_*" suite.py v4lib.py corrpanda.py corrlib.py realdata c9data\pool c9data\pool_dev c9data\pool_nc results_confirm13\suite
echo done > colab_bundle_done.txt
