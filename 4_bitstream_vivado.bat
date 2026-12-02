@echo off
rem A lancer depuis une invite ou settings64.bat de Vivado a ete execute.
cd /d "%~dp0"
call vivado -mode batch -source vivado/build_bd.tcl
if errorlevel 1 (echo ECHEC) else (call .venv\Scripts\activate.bat && python python\make_deploy.py)
pause
