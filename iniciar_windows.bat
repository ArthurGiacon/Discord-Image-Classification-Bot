@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Ambiente virtual nao encontrado. Execute instalar_windows.bat primeiro.
  pause
  exit /b 1
)
if not exist .env (
  echo Arquivo .env nao encontrado. Copie .env.example para .env e configure o token.
  pause
  exit /b 1
)
.venv\Scripts\python.exe bot.py
pause
