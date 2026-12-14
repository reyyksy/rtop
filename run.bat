@echo off
setlocal
title rtop - Pemantau Sistem & Pemeliharaan Sederhana

set "SCRIPT_DIR=%~dp0"
set "APP_FILE=%SCRIPT_DIR%rtop.py"

where py >nul 2>&1
if %errorlevel%==0 (
    py -3 "%APP_FILE%" %*
    goto :end
)

where python >nul 2>&1
if %errorlevel%==0 (
    python "%APP_FILE%" %*
    goto :end
)

where python3 >nul 2>&1
if %errorlevel%==0 (
    python3 "%APP_FILE%" %*
    goto :end
)

echo [ERROR] Python 3 tidak ditemukan di Windows Anda.
echo Silakan unduh dan instal Python dari: https://www.python.org/downloads/
echo Pastikan mencentang opsi "Add Python to PATH" saat instalasi.
pause

:end
endlocal
