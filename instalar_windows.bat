@echo off
setlocal
cd /d "%~dp0"
echo [1/4] Criando ambiente virtual...
py -3.11 -m venv .venv
if errorlevel 1 (
  echo Nao foi possivel criar o ambiente com Python 3.11. Instale o Python 3.11 e tente novamente.
  pause
  exit /b 1
)
echo [2/4] Criando arquivo .env, se ainda nao existir...
if not exist .env copy .env.example .env >nul
echo [3/4] Atualizando pip...
.venv\Scripts\python.exe -m pip install --upgrade pip
if errorlevel 1 goto fail
echo [4/4] Instalando dependencias principais...
.venv\Scripts\python.exe -m pip install -r requirements.txt
if errorlevel 1 goto fail
echo.
echo Instalacao concluida. Edite .env e execute iniciar_windows.bat.
pause
exit /b 0
:fail
echo Ocorreu um erro durante a instalacao. Confira a mensagem acima.
pause
exit /b 1
