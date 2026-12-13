@echo off
setlocal
cd /d "%~dp0.."
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r "desktop\requirements.txt"
if errorlevel 1 goto failed
echo Setup complete. Open Start from source.cmd in the tools folder.
pause
exit /b 0

:failed
echo Use 64-bit Python 3.12 with Tkinter and the Python launcher installed.
pause
exit /b 1
