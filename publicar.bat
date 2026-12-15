@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Rode o run.bat uma vez antes, para preparar o Python.
    pause
    exit /b 1
)
rem A senha do GitHub nao entra neste arquivo. publicar.bat --entrar abre o navegador.
".venv\Scripts\python.exe" tools\publicar.py %*
if errorlevel 1 (
    echo.
    pause
    exit /b 1
)
