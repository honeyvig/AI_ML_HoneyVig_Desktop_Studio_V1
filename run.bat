@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
python app.py
if errorlevel 1 (
  echo.
  echo The application stopped with an error. See the message above.
  echo Install dependencies by running INSTALL.bat.
  pause
)
endlocal
