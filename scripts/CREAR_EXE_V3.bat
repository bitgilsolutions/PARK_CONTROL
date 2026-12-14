@echo off
cd /d "%~dp0.."
title Crear ParkControl.exe 3.0
if not exist ".venv\Scripts\python.exe" (
    echo Primero abre ParkControl una vez con scripts\ABRIR_ParkControl.bat para preparar el entorno.
    pause
    exit /b
)
set PY=.venv\Scripts\python.exe
echo Instalando el creador de .exe (solo la primera vez)...
%PY% -m pip install --quiet pyinstaller
if errorlevel 1 (
    echo No se pudo instalar. Revisa tu internet.
    pause
    exit /b
)
echo Creando ParkControl.exe, esto tarda varios minutos (PySide6 es grande)...
%PY% -m PyInstaller --noconfirm --onefile --windowed --name ParkControl --icon assets\parkcontrol.ico --collect-all PySide6 --add-data "parkcontrol_app\ui\qml;parkcontrol_app\ui\qml" --add-data "assets;assets" iniciar_parkcontrol.py
if exist dist\ParkControl.exe (
    copy /y dist\ParkControl.exe ParkControl.exe >nul
    rmdir /s /q build dist >nul 2>nul
    del ParkControl.spec >nul 2>nul
    echo.
    echo LISTO! Ya tienes ParkControl.exe en la carpeta del proyecto, junto a parkcontrol.db.
    echo Si lo copias a otra computadora, copia tambien parkcontrol.db para llevarte tus datos.
) else (
    echo Hubo un problema creando el .exe.
)
pause
