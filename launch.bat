@echo off
cd /d "%~dp0"
python app.py
if errorlevel 1 (
  echo.
  echo RO Audio Studio could not start. Check that Python 3 is installed.
  pause
)
