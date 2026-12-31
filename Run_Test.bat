
@echo off
setlocal

REM Switch to the project root directory.
cd /d "%~dp0"

REM Configure Python module search path.
set "PYTHONPATH=%CD%\Pipeline\Core"

REM Configure test discovery.
set "UNIT_TEST_DIR=Tests\Unit"
set "INTEGRATION_TEST_DIR=Tests\Integration"
set "TEST_PATTERN=test_*.py"
set "TEST_RESULT=0"

echo.
echo ==========================================
echo AI Character Pipeline - Test Runner
echo ==========================================
echo.
echo Project: %CD%
echo Unit tests: %UNIT_TEST_DIR%
echo Integration tests: %INTEGRATION_TEST_DIR%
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

REM Run the complete unit test suite.
echo ==========================================
echo Running Unit Tests
echo ==========================================
echo.

%PYTHON_CMD% -m unittest discover -s "%UNIT_TEST_DIR%" -p "%TEST_PATTERN%" -v
set "UNIT_RESULT=%ERRORLEVEL%"

REM Run the end-to-end integration test suite.
echo.
echo ==========================================
echo Running Integration Tests
echo ==========================================
echo.

%PYTHON_CMD% -m unittest discover -s "%INTEGRATION_TEST_DIR%" -p "%TEST_PATTERN%" -v
set "INTEGRATION_RESULT=%ERRORLEVEL%"

REM Mark the complete run as failed if either test group fails.
if not "%UNIT_RESULT%"=="0" set "TEST_RESULT=1"
if not "%INTEGRATION_RESULT%"=="0" set "TEST_RESULT=1"

REM Display the final combined test result.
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
echo Unit Test Exit Code: %UNIT_RESULT%
echo Integration Test Exit Code: %INTEGRATION_RESULT%
echo.

REM Keep the console open and preserve the exit code.
pause
exit /b %TEST_RESULT%
