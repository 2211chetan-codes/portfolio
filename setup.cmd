@echo off
setlocal
set "ENVPATH=%LOCALAPPDATA%\ChetanPortfolio\env"
if not exist "%ENVPATH%\Scripts\python.exe" python -m venv "%ENVPATH%"
if not exist "%ENVPATH%\Scripts\python.exe" exit /b 1
"%ENVPATH%\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
exit /b %errorlevel%
