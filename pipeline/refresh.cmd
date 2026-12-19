@echo off
cd /d "%~dp0"
py -3 collect.py
if errorlevel 1 goto failed
echo Refresh complete. Reload the Public bids tab.
exit /b
:failed
echo See ..\README.md for setup instructions.
pause
