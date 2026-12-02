@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
python -c "import requests, bs4, PIL, pyttsx3, imageio_ffmpeg" >nul 2>&1
if errorlevel 1 (
  echo Installing required packages...
  python -m pip install -r requirements.txt
  if errorlevel 1 goto failed
)
python app.py
if errorlevel 1 goto failed
exit /b 0
:failed
echo.
echo A problem occurred. Run INSTALL.bat and review the error above.
pause
exit /b 1
