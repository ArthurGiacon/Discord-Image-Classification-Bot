@echo off
setlocal
cd /d "%~dp0"

echo ======================================================
echo Publicar Discord Image Classification Bot no GitHub
echo Repositorio: ArthurGiacon/Discord-Image-Classification-Bot
echo ======================================================
echo.

where git >nul 2>&1
if errorlevel 1 (
  echo Git nao foi encontrado. Instale o Git for Windows: https://git-scm.com/download/win
  pause
  exit /b 1
)

if not exist .git git init
if errorlevel 1 goto fail

git add -A
if errorlevel 1 goto fail

git diff --cached --quiet
if errorlevel 1 (
  git -c user.name="ArthurGiacon" -c user.email="arthurgiacon@users.noreply.github.com" commit -m "Publish Discord animal and object image classifier"
  if errorlevel 1 goto fail
) else (
  echo Nenhuma alteracao nova para registrar.
)

git branch -M main
if errorlevel 1 goto fail

git remote get-url origin >nul 2>&1
if errorlevel 1 (
  git remote add origin https://github.com/ArthurGiacon/Discord-Image-Classification-Bot.git
  if errorlevel 1 goto fail
) else (
  git remote set-url origin https://github.com/ArthurGiacon/Discord-Image-Classification-Bot.git
  if errorlevel 1 goto fail
)

echo.
echo Enviando arquivos ao GitHub. Uma janela de autenticacao pode aparecer.
git push -u origin main
if errorlevel 1 goto fail

echo.
echo Publicacao concluida!
echo https://github.com/ArthurGiacon/Discord-Image-Classification-Bot
pause
exit /b 0

:fail
echo.
echo Nao foi possivel publicar. Confira sua conexao, autenticacao do GitHub e permissoes do repositorio.
pause
exit /b 1
