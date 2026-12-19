@echo off
cd /d "%~dp0"
if not exist "..\ia_visual\.venv\Scripts\python.exe" (
  py -3.11 -m venv "..\ia_visual\.venv" || goto error
)
if not exist "..\ia_visual\.venv\vision_instalada.ok" (
  "..\ia_visual\.venv\Scripts\python.exe" -m pip install -r "..\ia_visual\requirements.txt" || goto error
  echo OK > "..\ia_visual\.venv\vision_instalada.ok"
)
if not exist "..\ia_visual\.venv\investigacion_instalada.ok" (
  "..\ia_visual\.venv\Scripts\python.exe" -m pip install -r requirements.txt || goto error
  echo OK > "..\ia_visual\.venv\investigacion_instalada.ok"
)
set OPENBLAS_NUM_THREADS=1
set OMP_NUM_THREADS=1
"..\ia_visual\.venv\Scripts\python.exe" evaluar_experimento.py --clip || goto error
"..\ia_visual\.venv\Scripts\python.exe" resumir_clip.py || goto error
echo Evaluacion de CLIP completada. Ver resultados_clip.
pause
exit /b 0
:error
echo Evaluacion de CLIP no completada. No se generaron resultados ficticios.
echo Revisa Python 3.11, memoria, descarga del modelo y los mensajes anteriores.
pause
exit /b 1
