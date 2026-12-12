@echo off
setlocal
cd /d "%~dp0"
call setup.cmd
if errorlevel 1 goto done
echo Choose a private password for chetan. Your typing will be hidden.
"%LOCALAPPDATA%\ChetanPortfolio\env\Scripts\python.exe" serve.py --owner
:done
pause
