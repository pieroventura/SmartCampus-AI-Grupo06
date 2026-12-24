@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv || goto error
)
if not exist ".venv\vision_instalada.ok" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
  echo OK > ".venv\vision_instalada.ok"
)
".venv\Scripts\python.exe" servidor.py
if errorlevel 1 goto error
pause
exit /b 0
:error
echo No se pudo preparar o iniciar la IA. Revisa Python 3.11, internet y los mensajes anteriores.
pause
exit /b 1
