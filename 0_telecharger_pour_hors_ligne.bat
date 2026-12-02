@echo off
rem A lancer sur un PC AVEC Internet (meme version de Windows et de Python).
cd /d "%~dp0"
py -3 -m pip download -r requirements.txt -d wheels || goto err
py -3 -m venv .venv_dl || goto err
call .venv_dl\Scripts\activate.bat
pip install --no-index --find-links wheels -r requirements.txt || goto err
python -c "import wfdb; wfdb.dl_database('mitdb', r'data\mitdb')" || goto err
echo Termine : copiez tout le dossier du projet (sauf .venv_dl) sur le PC hors ligne.
pause
exit /b 0
:err
echo ECHEC.
pause
exit /b 1
