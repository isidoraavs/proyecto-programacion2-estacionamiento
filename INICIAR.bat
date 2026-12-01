@echo off
setlocal
cd /d "%~dp0"
echo EstacionaClaro - preparando la aplicacion...
if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv
    if errorlevel 1 goto error
)
".venv\Scripts\python.exe" -c "import tkinter"
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
start "" ".venv\Scripts\pythonw.exe" main.py --demo
exit /b 0
:error
echo.
echo No se pudo preparar la aplicacion. Revisa el mensaje anterior.
echo Necesitas Python 3.10 o superior con Tkinter y acceso a las dependencias.
pause
exit /b 1
