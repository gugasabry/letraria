@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Preparando o Python do Letraria. Isso so acontece na primeira vez.
    py -3.12 -m venv .venv
    if errorlevel 1 (
        echo.
        echo Nao encontrei o Python 3.12. Instale em https://www.python.org/downloads/
        echo e marque a opcao "Add python.exe to PATH". Depois rode este arquivo de novo.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo Nao consegui baixar as bibliotecas. Confira a internet e rode de novo.
        pause
        exit /b 1
    )
)
".venv\Scripts\python.exe" main.py
