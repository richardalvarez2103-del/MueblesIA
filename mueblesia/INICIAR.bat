@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title MueblesIA

set "PYCMD="
py -3 --version >nul 2>nul && set "PYCMD=py -3"
if not defined PYCMD python --version >nul 2>nul && set "PYCMD=python"
if not defined PYCMD goto nopython

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import fastapi, uvicorn" >nul 2>nul
  if errorlevel 1 (
    echo El entorno anterior no sirve en este PC. Lo recreo...
    rmdir /s /q ".venv"
  )
)
if not exist ".venv\Scripts\python.exe" (
  echo Preparando por primera vez. Necesita internet y puede tardar unos minutos...
  %PYCMD% -m venv .venv
  if errorlevel 1 goto fallo
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 goto fallo
)

echo Revisando el programa...
".venv\Scripts\python.exe" -c "import app.main"
if errorlevel 1 goto errorprograma

echo.
echo ===== MueblesIA encendido =====
echo En este PC:  http://localhost:8000
echo Desde el celular (misma WiFi): http://IP-DE-TU-PC:8000   (escribe ipconfig para ver tu IPv4)
echo Para apagar: cierra esta ventana.
echo.
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8000"
".venv\Scripts\python.exe" -m uvicorn app.main:app --host 0.0.0.0 --port 8000
echo.
echo El servidor se detuvo. Si arriba hay un error, copialo y enviamelo.
pause
exit /b 0

:nopython
echo.
echo No encontre Python. Instala Python 3.11 o superior desde python.org
echo y marca la casilla "Add python.exe to PATH" durante la instalacion.
pause
exit /b 1

:fallo
echo.
echo Fallo la preparacion. Revisa tu internet y vuelve a ejecutar.
pause
exit /b 1

:errorprograma
echo.
echo El programa no pudo cargar (ver el error de arriba). Copialo y enviamelo.
pause
exit /b 1
