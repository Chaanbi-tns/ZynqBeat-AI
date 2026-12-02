@echo off
cd /d "%~dp0"
py -3 -m venv .venv || goto err
call .venv\Scripts\activate.bat
if exist wheels (
  echo Installation hors ligne depuis le dossier wheels
  pip install --no-index --find-links wheels -r requirements.txt || goto err
) else (
  pip install -r requirements.txt || goto err
)
echo Environnement pret.
pause
exit /b 0
:err
echo ECHEC de l'installation.
pause
exit /b 1
