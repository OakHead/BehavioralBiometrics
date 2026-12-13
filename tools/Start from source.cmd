@echo off
setlocal
cd /d "%~dp0.."
if exist "runtime\pythonw.exe" (
  start "" "runtime\pythonw.exe" -E -s -B "desktop\launch.py"
  exit /b 0
)
if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" -E -s -B "desktop\launch.py"
  exit /b 0
)
echo Run Setup from source.cmd first.
pause
exit /b 1
