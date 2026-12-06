@echo off
setlocal
cd /d "%~dp0"

if exist "%~dp0.venv\Scripts\python.exe" (
    set "DATASIFTER_PYTHON=%~dp0.venv\Scripts\python.exe"
    goto :run
)

where python >nul 2>nul
if not errorlevel 1 (
    set "DATASIFTER_PYTHON=python"
    goto :run
)

where py >nul 2>nul
if not errorlevel 1 (
    set "DATASIFTER_PYTHON=py"
    set "DATASIFTER_PYTHON_ARGS=-3"
    goto :run
)

echo Python 3.10 or newer was not found. Install Python and project dependencies first.
exit /b 1

:run
"%DATASIFTER_PYTHON%" %DATASIFTER_PYTHON_ARGS% -m datasifter %*
exit /b %errorlevel%
