@echo off
rem A lancer depuis une invite ou settings64.bat de Vitis a ete execute.
cd /d "%~dp0"
call vitis-run --mode hls --tcl hls/run_hls.tcl
pause
