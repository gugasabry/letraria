@echo off
cd /d "%~dp0"
echo Instalando o que o Letraria precisa no Python deste jogo...
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
) else (
    py -3.12 -m pip install -r requirements.txt
)
echo.
echo Pronto. Agora abra o jogo com run.bat
pause
