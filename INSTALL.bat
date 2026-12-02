@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
echo Installing AI-ML-HoneyVig Desktop Studio requirements...
python -m pip install --upgrade pip
if errorlevel 1 goto failed
python -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo.
echo Installation completed. Double-click run.bat to start the desktop app.
pause
exit /b 0
:failed
echo.
echo Installation failed. Check your Python installation and internet connection.
pause
exit /b 1
