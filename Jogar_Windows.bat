@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3.12 -m venv .venv
  if errorlevel 1 py -3.11 -m venv .venv
  if errorlevel 1 goto error
)
.venv\Scripts\python.exe -c "import ursina, pygame" >nul 2>nul
if errorlevel 1 .venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto error
.venv\Scripts\python.exe main.py
if errorlevel 1 goto error
exit /b 0
:error
echo Erro ao iniciar. Python 3.12 64 bits recomendado. Veja a mensagem acima.
pause
