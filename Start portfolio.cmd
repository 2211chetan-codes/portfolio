@echo off
setlocal
cd /d "%~dp0"
call setup.cmd
if errorlevel 1 goto failed
"%LOCALAPPDATA%\ChetanPortfolio\env\Scripts\python.exe" serve.py --open
if not errorlevel 1 exit /b
:failed
pause
