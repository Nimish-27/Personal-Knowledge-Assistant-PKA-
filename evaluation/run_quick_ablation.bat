@echo off
REM Quick Ablation Study Runner for Windows
REM Simplified script to run ablation study with common options

echo 🔬 Personal Knowledge Assistant - Ablation Study
echo ================================================
echo.

REM Check if test dataset exists
if not exist "evaluation\test_dataset.json" (
    echo ❌ Error: evaluation\test_dataset.json not found
    echo    Please ensure test dataset exists
    exit /b 1
)

REM Parse arguments
set QUICK_MODE=0
set SUBSET=
set SHOW_HELP=0

:parse_args
if "%~1"=="" goto end_parse_args
if /i "%~1"=="--quick" set QUICK_MODE=1& shift & goto parse_args
if /i "%~1"=="-q" set QUICK_MODE=1& shift & goto parse_args
if /i "%~1"=="--subset" set SUBSET=--subset %~2& shift & shift & goto parse_args
if /i "%~1"=="--help" set SHOW_HELP=1& shift & goto parse_args
if /i "%~1"=="-h" set SHOW_HELP=1& shift & goto parse_args
echo Unknown option: %~1
echo Use --help for usage information
exit /b 1

:end_parse_args

if %SHOW_HELP%==1 (
    echo Usage: run_quick_ablation.bat [OPTIONS]
    echo.
    echo Options:
    echo   --quick, -q         Quick mode (5 test cases^)
    echo   --subset N          Use N test cases
    echo   --help, -h          Show this help
    echo.
    echo Examples:
    echo   run_quick_ablation.bat --quick
    echo   run_quick_ablation.bat --subset 10
    exit /b 0
)

REM Build command
set CMD=python evaluation\run_ablation_study.py

if %QUICK_MODE%==1 (
    set CMD=%CMD% --quick
    echo 🚀 Running in QUICK mode (5 test cases^)
) else if defined SUBSET (
    set CMD=%CMD% %SUBSET%
    echo 🚀 Running with custom subset
) else (
    echo 🚀 Running FULL ablation study (all test cases^)
)

echo.
echo This will test ~20 configurations and may take some time...
echo.
set /p CONTINUE="Continue? (y/n) "

if /i not "%CONTINUE%"=="y" (
    echo.
    echo Aborted.
    exit /b 0
)

echo.
echo Starting ablation study...
echo.

REM Run the study
%CMD%

if %ERRORLEVEL%==0 (
    echo.
    echo ✅ Ablation study completed successfully!
    echo.
    echo Next steps:
    echo   1. Find your results: evaluation\ablation_study_*.json
    echo   2. Analyze results: python evaluation\analyze_ablation.py ^<results_file^>
    echo   3. Export to CSV: python evaluation\analyze_ablation.py ^<results_file^> --csv
    echo.
) else (
    echo.
    echo ❌ Ablation study failed with exit code: %ERRORLEVEL%
    echo.
)
