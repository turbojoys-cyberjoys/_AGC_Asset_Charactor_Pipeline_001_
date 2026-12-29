
@echo off
setlocal

REM Move to the directory containing this BAT file.
cd /d "%~dp0"

REM Define the inventory output file in the system temporary directory.
set "OUTPUT_FILE=%TEMP%\AICharacterPipeline_Project_Structure.txt"

echo.
echo ============================================================
echo AI CHARACTER PIPELINE - PROJECT STRUCTURE
echo ============================================================
echo.
echo Project root: %CD%
echo.

REM Generate a complete folder and file listing.
tree /F /A > "%OUTPUT_FILE%"

REM Display the generated inventory.
type "%OUTPUT_FILE%"

echo.
echo ============================================================
echo Inventory saved to:
echo %OUTPUT_FILE%
echo ============================================================
echo.

pause
