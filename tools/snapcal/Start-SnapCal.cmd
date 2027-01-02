@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3 -m venv .venv || goto failed
)
".venv\Scripts\python.exe" -c "import numpy, PIL, scipy" >nul 2>&1
if errorlevel 1 (
  echo Installing Python dependencies into the local .venv ...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
)
".venv\Scripts\python.exe" dashboard.py --guide
if errorlevel 1 goto failed
exit /b
:failed
echo SnapCal could not start. Check that Python 3.12 with the Windows py launcher is installed and the folder is writable.
pause
exit /b 1
