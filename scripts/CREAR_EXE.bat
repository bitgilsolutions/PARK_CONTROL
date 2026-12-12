@echo off
cd /d "%~dp0.."
title Crear ParkControl.exe
set PY=python
where py >nul 2>nul && set PY=py
echo Instalando el creador de .exe (solo la primera vez)...
%PY% -m pip install --quiet pyinstaller
if errorlevel 1 (
    echo No se pudo instalar. Revisa tu internet y que Python este instalado.
    pause
    exit /b
)
echo Creando ParkControl.exe, espera un momento...
%PY% -m PyInstaller --onefile --windowed --name ParkControl --icon assets\parkcontrol.ico parkcontrol.py
if exist dist\ParkControl.exe (
    copy /y dist\ParkControl.exe ParkControl.exe >nul
    rmdir /s /q build dist >nul 2>nul
    del ParkControl.spec >nul 2>nul
    echo.
    echo LISTO! Ya tienes ParkControl.exe en la carpeta del proyecto.
    echo Copialo a cualquier computadora con Windows y abrelo con doble clic.
) else (
    echo Hubo un problema creando el .exe.
)
pause
