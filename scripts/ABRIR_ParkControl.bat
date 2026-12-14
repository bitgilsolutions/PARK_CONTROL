@echo off
cd /d "%~dp0.."
title ParkControl
if exist "ParkControl.exe" (
    start "" "ParkControl.exe"
    exit /b
)
if exist ".venv\Scripts\pythonw.exe" (
    start "" ".venv\Scripts\pythonw.exe" iniciar_parkcontrol.py
    exit /b
)
echo.
echo  Primera vez: voy a preparar ParkControl ^(necesita internet, tarda unos minutos^).
echo.
set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" where python >nul 2>nul && set PY=python
if "%PY%"=="" goto sinpython
%PY% -m venv .venv
if errorlevel 1 goto fallo
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if errorlevel 1 goto fallo
start "" ".venv\Scripts\pythonw.exe" iniciar_parkcontrol.py
exit /b

:sinpython
echo  No se encontro Python en esta computadora.
echo.
where winget >nul 2>nul
if %errorlevel%==0 (
    echo  Voy a instalar Python automaticamente ^(necesita internet^)...
    winget install -e --id Python.Python.3.14 --accept-package-agreements --accept-source-agreements
    echo.
    echo  Listo. Cierra esta ventana y vuelve a dar doble clic en ABRIR_ParkControl.bat
) else (
    echo  Instala Python gratis desde https://www.python.org/downloads/
    echo  IMPORTANTE: marca la casilla "Add python.exe to PATH" al instalar.
)
pause
exit /b

:fallo
echo.
echo  No se pudo preparar ParkControl. Revisa tu internet y vuelve a intentarlo.
pause
