@echo off
cd /d "%~dp0"

echo Starting LLM Navigator...
echo.

REM Install dependencies if needed
if not exist "node_modules" (
    echo Installing main app dependencies...
    call npm install
    if errorlevel 1 (
        echo Failed to install. Check that Node.js is installed.
        pause
        exit /b 1
    )
    echo.
)

if not exist "auth-app\node_modules" (
    echo Installing auth-app dependencies...
    cd auth-app
    call npm install
    if errorlevel 1 (
        echo Failed to install auth-app.
        cd ..
        pause
        exit /b 1
    )
    cd ..
    echo.
)

REM Create auth-app .env.local from example if missing (required for Clerk)
if not exist "auth-app\.env.local" (
    echo Creating auth-app\.env.local from example...
    copy "auth-app\.env.local.example" "auth-app\.env.local" >nul
    echo.
    echo *** Add your Clerk keys to auth-app\.env.local ***
    echo     Get keys: https://dashboard.clerk.com/last-active?path=api-keys
    echo     Replace YOUR_PUBLISHABLE_KEY and YOUR_SECRET_KEY, then run start.bat again.
    echo.
)

REM Start auth-app in minimized window (use /d to set working dir, avoids quote issues)
echo [1/2] Starting auth server on port 3001...
start "LLM Navigator Auth" /min /d "%~dp0auth-app" cmd /c "npm run dev"
timeout /t 5 /nobreak >nul

REM Start Electron (main window)
echo [2/2] Opening LLM Navigator...
call npm start

REM If Electron exits, pause so user can see any errors
if errorlevel 1 pause
