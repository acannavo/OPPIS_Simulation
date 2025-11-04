@echo off
REM ============================================================================
REM RUN PYTHON SCRIPTS WITH ANACONDA (No PATH needed!)
REM ============================================================================
REM This batch file runs Python scripts using your Anaconda installation
REM Double-click to run, or use from command line: run_with_anaconda.bat your_script.py
REM ============================================================================

SET "PYTHON=C:\Users\acannavo\AppData\Local\anaconda3\python.exe"

REM Check if Anaconda Python exists
if not exist "%PYTHON%" (
    echo ERROR: Anaconda Python not found at:
    echo %PYTHON%
    echo.
    echo Please check your Anaconda installation.
    pause
    exit /b 1
)

REM If no argument provided, show menu
if "%~1"=="" goto :MENU

REM Run the specified script
echo Running: %~1
echo.
"%PYTHON%" "%~1"
goto :END

:MENU
echo.
echo ========================================================================
echo PROTON SIMULATION LAUNCHER
echo ========================================================================
echo.
echo Python: %PYTHON%
echo.
echo What would you like to run?
echo.
echo [1] Quick Test (verify refactored code)
echo [2] Run Main Simulation
echo [3] Comparison Example
echo [4] Custom script (you'll be prompted)
echo [5] Exit
echo.
set /p choice="Enter your choice (1-5): "

if "%choice%"=="1" goto :QUICK_TEST
if "%choice%"=="2" goto :RUN_SIMULATION
if "%choice%"=="3" goto :COMPARISON
if "%choice%"=="4" goto :CUSTOM
if "%choice%"=="5" goto :END

echo Invalid choice! Please enter 1-5.
pause
goto :MENU

:QUICK_TEST
echo.
echo Running quick_test.py...
echo ========================================================================
"%PYTHON%" quick_test.py
echo.
echo ========================================================================
pause
goto :MENU

:RUN_SIMULATION
echo.
echo Running run_simulation.py...
echo ========================================================================
"%PYTHON%" run_simulation.py
echo.
echo ========================================================================
pause
goto :MENU

:COMPARISON
echo.
echo Running comparison_example.py...
echo ========================================================================
"%PYTHON%" comparison_example.py
echo.
echo ========================================================================
pause
goto :MENU

:CUSTOM
echo.
set /p script="Enter script name (e.g., my_script.py): "
if exist "%script%" (
    echo.
    echo Running %script%...
    echo ========================================================================
    "%PYTHON%" "%script%"
    echo.
    echo ========================================================================
) else (
    echo.
    echo ERROR: File not found: %script%
)
pause
goto :MENU

:END
echo.
echo Done!
pause
