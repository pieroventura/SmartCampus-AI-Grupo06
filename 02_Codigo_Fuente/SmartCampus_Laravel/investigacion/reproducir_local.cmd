@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.11 -m venv .venv || goto error
)
if not exist ".venv\investigacion_instalada.ok" (
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
  echo OK > ".venv\investigacion_instalada.ok"
)
set OPENBLAS_NUM_THREADS=1
set OMP_NUM_THREADS=1
".venv\Scripts\python.exe" evaluar_experimento.py || goto error
echo Evaluacion local completada. Ver resultados.
pause
exit /b 0
:error
echo No se pudo ejecutar. Revisa Python 3.11, internet y los mensajes anteriores.
pause
exit /b 1
