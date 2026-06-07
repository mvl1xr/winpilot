@echo off
setlocal
cd /d "%~dp0"

if not exist ".env" (
    if exist ".env.example" (
        copy /Y ".env.example" ".env" >nul
        echo Created .env from .env.example.
    ) else (
        (
            echo BOT_TOKEN=put_telegram_bot_token_here
            echo ADMIN_ID=123456789
            echo WINPILOT_PASSWORD=change_me
            echo SESSION_TIMEOUT=1800
            echo WOL_MAC=
            echo WOL_BROADCAST=255.255.255.255
            echo PILOT_LOCK_ON_EXIT=true
            echo SCREEN_VIDEO_SECONDS=30
            echo SCREEN_VIDEO_MAX_SECONDS=300
            echo SCREEN_VIDEO_FPS=20
            echo TELEGRAM_MAX_FILE_MB=50
            echo CAMERA_VIDEO_SECONDS=5
            echo CAMERA_VIDEO_MAX_SECONDS=30
            echo WINDOWS_UNLOCK_PASSWORD=
            echo ENABLE_KEYBOARD_UNLOCK=true
        ) > ".env"
        echo Created minimal .env.
    )
) else (
    echo Existing .env found. Secrets were not changed.
)

if not exist "winpilot.py" (
    echo winpilot.py not found. Run setup.bat from the WinPilot project folder.
    pause
    exit /b 1
)

if not exist "config.py" (
    echo config.py not found. Restore the full WinPilot project files.
    pause
    exit /b 1
)

where python >nul 2>nul
if errorlevel 1 (
    echo Python not found. Install Python 3.10+ and enable Add Python to PATH.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Failed to create virtual environment.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

echo Upgrading pip...
python -m pip install --upgrade pip
if errorlevel 1 (
    echo Failed to upgrade pip.
    pause
    exit /b 1
)

echo Installing requirements...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install requirements.
    pause
    exit /b 1
)

echo Setup complete.
echo Edit .env, then run start.bat.
pause
