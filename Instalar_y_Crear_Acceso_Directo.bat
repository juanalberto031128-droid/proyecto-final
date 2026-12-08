@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Instalador - Calculadora de Energia
echo ==================================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creando entorno virtual...
    python -m venv .venv
    if errorlevel 1 (
        echo Error: No se encontro Python 3 en el sistema.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Entorno virtual encontrado.
)

echo [2/3] Verificando e instalando dependencias...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Error al instalar dependencias.
    pause
    exit /b 1
)

echo [3/3] Creando acceso directo en el Escritorio...
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0crear_acceso_directo.ps1"
if errorlevel 1 (
    echo Error al crear el acceso directo.
    pause
    exit /b 1
)

echo.
echo Instalacion completada. Ya puedes abrir "Calculadora de Energia" desde el Escritorio.
pause
