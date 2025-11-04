@echo off
echo.
echo ========================================================================
echo TESTING PYTHON PATH
echo ========================================================================
echo.

REM Test if python is accessible
python --version >nul 2>&1
if %errorlevel% equ 0 (
    echo [SUCCESS] Python is in your PATH and working!
    echo.
    python --version
    echo.
    echo Python location:
    where python
    echo.
    echo You can now run Python from any directory:
    echo   python --version
    echo   python your_script.py
    echo.
) else (
    echo [NOT YET] Python is not accessible yet.
    echo.
    echo This means you opened this terminal BEFORE adding Python to PATH.
    echo.
    echo SOLUTION:
    echo   1. Close this window
    echo   2. Open a NEW Command Prompt
    echo   3. Run this test again
    echo.
    echo Alternatively, use the full path:
    echo   C:\Users\acannavo\AppData\Local\anaconda3\python.exe --version
    echo.
    echo Or use the batch file (no PATH needed):
    echo   run_with_anaconda.bat
    echo.
)

echo ========================================================================
pause
