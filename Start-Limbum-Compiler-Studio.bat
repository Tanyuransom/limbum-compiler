@echo off
title CS4110 Limbum (Wimbum, ISO: lmp) Mini-Compiler Studio
cd /d "%~dp0"
echo ============================================================================
echo   CS4110 Final Examination - Limbum National-Language Mini-Compiler Studio
echo   URL: http://127.0.0.1:8080
echo ============================================================================

set "PY_EXE=%~dp0.venv\Scripts\python.exe"
if not exist "%PY_EXE%" set "PY_EXE=python"

set "APP_URL=http://127.0.0.1:8080"
set "EDGE_EXE=C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
if not exist "%EDGE_EXE%" set "EDGE_EXE=C:\Program Files\Microsoft\Edge\Application\msedge.exe"

if exist "%EDGE_EXE%" (
    start "" cmd /c "timeout /t 1 /nobreak >nul && "%EDGE_EXE%" --app=%APP_URL%"
    "%PY_EXE%" -m limbum_compiler --serve --port 8080
) else (
    "%PY_EXE%" -m limbum_compiler --serve --port 8080 --open-browser
)
pause
