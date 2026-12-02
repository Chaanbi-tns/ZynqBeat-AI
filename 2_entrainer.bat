@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat || goto err
if exist data\mitdb\100.dat (
  python python\prepare_data.py --mitdb data\mitdb || goto err
) else (
  python python\prepare_data.py --download || goto err
)
python python\train.py || goto err
python python\quantize.py || goto err
python python\make_deploy.py || goto err
echo Termine.
pause
exit /b 0
:err
echo ECHEC : lisez le message ci-dessus.
pause
exit /b 1
