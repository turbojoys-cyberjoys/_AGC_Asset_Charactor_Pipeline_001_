```bat
@echo off
setlocal

REM Switch to the project root directory.
cd /d "%~dp0"

REM Configure Python module search path.
set "PYTHONPATH=%CD%\Pipeline\Core"

REM Configure test discovery.
set "TEST_DIR=Tests\Unit"
set "TEST_PATTERN=test_*.py"

echo.
echo ==========================================
echo AI Character Pipeline - Test Runner
echo ==========================================
echo.
echo Project: %CD%
echo Test folder: %TEST_DIR%
echo Test pattern: %TEST_PATTERN%
echo.

REM Try the standard Python command first.
python --version >nul 2>&1

if not errorlevel 1 (
    set "PYTHON_CMD=python"
) else (
    REM Fall back to the Python launcher.
    py -3 --version >nul 2>&1

    if not errorlevel 1 (
        set "PYTHON_CMD=py -3"
    ) else (
        echo ERROR: Python 3 could not be found.
        echo Please ensure Python 3 is installed and accessible.
        set "TEST_RESULT=1"
        goto FINISH
    )
)

REM Display the selected Python interpreter.
echo Using Python:
%PYTHON_CMD% --version
echo.

REM Discover and execute all tests in the configured folder.
echo ==========================================
echo Running Tests
echo ==========================================
echo.

%PYTHON_CMD% -m unittest discover -s "%TEST_DIR%" -p "%TEST_PATTERN%" -v

REM Preserve the actual test execution result.
set "TEST_RESULT=%ERRORLEVEL%"

REM Display the final test result.
:FINISH
echo.
echo ==========================================
echo TEST RESULT
echo ==========================================

if "%TEST_RESULT%"=="0" (
    echo SUCCESS
) else (
    echo FAILED - Exit Code: %TEST_RESULT%
)

echo ==========================================
echo.

REM Keep the console open and preserve the exit code.
pause
exit /b %TEST_RESULT%
```