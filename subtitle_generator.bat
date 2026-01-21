@echo off
chcp 65001 >nul
setlocal

REM ===== Check input file =====
if "%~1"=="" (
    echo.
    echo ========================================
    echo   Subtitle Generator
    echo ========================================
    echo.
    echo Usage: subtitle_generator.bat filename [language/action]
    echo.
    echo Video file examples:
    echo   subtitle_generator.bat video.mp4
    echo   subtitle_generator.bat video.mp4 ko
    echo   subtitle_generator.bat video.mp4 both
    echo.
    echo SRT file examples:
    echo   subtitle_generator.bat english.srt translate
    echo   subtitle_generator.bat korean.srt english.srt merge
    echo.
    echo Language/action options:
    echo   ^(default^) - English only ^(for video^)
    echo   ko        - Korean only ^(for video: English audio translated to Korean^)
    echo   both      - Korean + English ^(for video: Korean on top, translated from English^)
    echo   translate - Translate English SRT to Korean ^(for SRT file^)
    echo   merge     - Merge Korean and English SRT files ^(for two SRT files^)
    echo.
    echo ========================================
    echo.
    exit /b
)

set INPUT=%~1
set OPTION=%~2
set INPUT2=%~3

REM Build arguments - let Python script handle file type detection
if "%INPUT2%"=="" (
    REM Two arguments: file and option
    if "%OPTION%"=="" (
        set ARGS="%INPUT%" en
    ) else (
        set ARGS="%INPUT%" %OPTION%
    )
) else (
    REM Three arguments: two files and merge option
    REM INPUT = first file (Korean), OPTION = second file (English), INPUT2 = "merge"
    set ARGS="%INPUT%" "%OPTION%" %INPUT2%
)

REM Try py launcher first (recommended for Windows), then python, then python3
where py >nul 2>&1
if not errorlevel 1 (
    py process_subtitle.py %ARGS%
) else (
    where python >nul 2>&1
    if not errorlevel 1 (
        python process_subtitle.py %ARGS%
    ) else (
        where python3 >nul 2>&1
        if not errorlevel 1 (
            python3 process_subtitle.py %ARGS%
        ) else (
            echo.
            echo ERROR: Python not found. Please install Python or ensure py/python/python3 is in PATH.
            exit /b 1
        )
    )
)
if errorlevel 1 (
    echo.
    echo Process failed with errors.
    exit /b 1
)