@echo off
setlocal
cd /d "%~dp0"

rem --- Locate a Python 3.12 executable ---
set PYTHON=
if exist .venv\Scripts\python.exe (
    set PYTHON=.venv\Scripts\python.exe
    goto :deps
)

rem Try py launcher first, then fall back to python on PATH
py -3.12 --version >nul 2>&1 && set PYTHON=py -3.12
if not defined PYTHON (
    python --version 2>&1 | findstr /C:"Python 3.12" >nul && set PYTHON=python
)
if not defined PYTHON (
    C:\AICTE\python.exe --version >nul 2>&1 && set PYTHON=C:\AICTE\python.exe
)
if not defined PYTHON goto fail_python

rem --- Create virtual environment ---
%PYTHON% -m venv .venv || goto fail
set PYTHON=.venv\Scripts\python.exe

:deps
rem --- Install Python dependencies ---
.venv\Scripts\python.exe -m pip install -r requirements.txt --quiet || goto fail

rem --- Install and build frontend ---
if exist dist\index.html goto launch
call npm ci --prefer-offline || goto fail
call npm run build || goto fail

:launch
rem --- Launch application ---
.venv\Scripts\python.exe launch.py
if errorlevel 1 goto fail
exit /b 0

:fail_python
echo No Python 3.12 found. Install from https://www.python.org/downloads/
pause
exit /b 1

:fail
echo.
echo Check that Python 3.12, Node.js 22 and npm are installed.
pause
exit /b 1
