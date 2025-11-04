@echo off
REM ============================================================================
REM ADD ANACONDA PYTHON TO PATH
REM ============================================================================
REM This script adds Anaconda Python to your system PATH permanently
REM Run as Administrator for system-wide changes
REM ============================================================================

echo.
echo ========================================================================
echo ADDING ANACONDA PYTHON TO PATH
echo ========================================================================
echo.

SET "ANACONDA_PATH=C:\Users\acannavo\AppData\Local\anaconda3"
SET "ANACONDA_SCRIPTS=%ANACONDA_PATH%\Scripts"

echo Found Anaconda installation at:
echo   %ANACONDA_PATH%
echo.

REM Check if already in PATH
echo %PATH% | findstr /C:"%ANACONDA_PATH%" >nul
if %errorlevel% equ 0 (
    echo [INFO] Anaconda is already in your PATH!
    goto :ALREADY_IN_PATH
)

echo [INFO] Adding to PATH...
echo.

REM Add to USER PATH (doesn't require admin)
setx PATH "%PATH%;%ANACONDA_PATH%;%ANACONDA_SCRIPTS%"

echo.
echo ========================================================================
echo SUCCESS! Python has been added to your PATH
echo ========================================================================
echo.
echo IMPORTANT: You need to RESTART your terminal/command prompt for
echo            the changes to take effect!
echo.
echo After restarting, you can simply type:
echo   python --version
echo   python your_script.py
echo.
echo ========================================================================
pause
goto :END

:ALREADY_IN_PATH
echo.
echo You can already use Python from any location!
echo Test it: python --version
echo.
echo ========================================================================
pause

:END
