@echo off
cd /d "%~dp0"
start "" cmd /c "timeout /t 3 >nul & start http://localhost:8000"
"%LOCALAPPDATA%\Microsoft\WindowsApps\python3.12.exe" server.py
pause
