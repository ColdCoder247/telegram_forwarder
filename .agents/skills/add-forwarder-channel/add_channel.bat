@echo off
setlocal
chcp 65001 >nul

for %%I in ("%~dp0..\..\..") do set "REPO_ROOT=%%~fI"
set "SCRIPT_PATH=%~dp0scripts\add_channel.py"
set "INPUT_PATH=%~dp0input.txt"

echo ==================================================
echo   Add Telegram Forwarder Channel + Push to GitHub
echo ==================================================
echo Repo root : %REPO_ROOT%
echo Input file: %INPUT_PATH%
echo.

where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH.
    echo.
    pause
    exit /b 1
)

if not exist "%INPUT_PATH%" (
    echo [ERROR] input.txt not found at: %INPUT_PATH%
    echo.
    pause
    exit /b 1
)

cd /d "%REPO_ROOT%"
if errorlevel 1 (
    echo [ERROR] Could not open repo folder: %REPO_ROOT%
    echo.
    pause
    exit /b 1
)

python -u "%SCRIPT_PATH%" --input-file "%INPUT_PATH%" --push
set "EXIT_CODE=%ERRORLEVEL%"

echo.
if "%EXIT_CODE%"=="0" (
    echo ==================================================
    echo   [SUCCESS] Folder created, run_all.py updated,
    echo   and pushed to GitHub!
    echo ==================================================
) else (
    echo ==================================================
    echo   [FAILED] Exit code: %EXIT_CODE%
    echo   Check the error message above.
    echo ==================================================
)
echo.
pause
exit /b %EXIT_CODE%
