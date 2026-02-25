@echo off
echo Closing LLM Navigator...

REM Kill Electron (main app)
taskkill /IM electron.exe /F 2>nul
if %errorlevel% equ 0 (echo - Electron closed) else (echo - Electron not running)

REM Kill auth server on port 3001
for /f "tokens=5" %%a in ('netstat -ano 2^>nul ^| findstr ":3001" ^| findstr "LISTENING"') do taskkill /PID %%a /F 2>nul
echo - Auth server closed (if it was running)

echo.
echo LLM Navigator closed.
