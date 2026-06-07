@echo off
setlocal
cd /d "%~dp0"

net session >nul 2>nul
if not "%errorlevel%"=="0" (
    echo Requesting administrator permissions...
    powershell -NoProfile -ExecutionPolicy Bypass -Command "Start-Process -FilePath 'cmd.exe' -ArgumentList '/c ""%~f0""' -WorkingDirectory '%~dp0' -Verb RunAs"
    exit /b
)

if not exist ".env" (
    if exist ".env.example" (
        copy ".env.example" ".env" >nul
        echo Created .env from .env.example.
    )
    echo Edit .env and run start.bat again.
    pause
    exit /b 1
)

if not exist "winpilot.py" (
    echo winpilot.py not found. Run start.bat from the WinPilot project folder.
    pause
    exit /b 1
)

if not exist "config.py" (
    echo config.py not found. Restore the full WinPilot project files.
    pause
    exit /b 1
)

if exist ".venv\Scripts\python.exe" (
    echo Starting WinPilot from .venv as administrator...
    ".venv\Scripts\python.exe" "%~dp0winpilot.py"
) else (
    echo .venv not found. Starting with system Python.
    echo Run setup.bat first to install dependencies.
    python "%~dp0winpilot.py"
)

pause
