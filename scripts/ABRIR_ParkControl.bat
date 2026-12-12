@echo off
cd /d "%~dp0.."
title ParkControl
if exist "ParkControl.exe" (
    start "" "ParkControl.exe"
    exit /b
)
where pyw >nul 2>nul
if %errorlevel%==0 (
    start "" pyw parkcontrol.py
    exit /b
)
where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw parkcontrol.py
    exit /b
)
echo.
echo  No se encontro Python en esta computadora.
echo.
where winget >nul 2>nul
if %errorlevel%==0 (
    echo  Voy a instalar Python automaticamente ^(necesita internet^)...
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    echo.
    echo  Listo. Cierra esta ventana y vuelve a dar doble clic en ABRIR_ParkControl.bat
) else (
    echo  Instala Python gratis desde https://www.python.org/downloads/
    echo  IMPORTANTE: marca la casilla "Add python.exe to PATH" al instalar.
)
pause
