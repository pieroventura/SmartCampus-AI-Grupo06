@echo off
cd /d "%~dp0.."
if not exist "investigacion\.venv\Scripts\python.exe" (
  py -3.11 -m venv investigacion\.venv || goto error
)
"investigacion\.venv\Scripts\python.exe" -m pip install -r investigacion\requirements.txt || goto error
echo Modo experimental auxiliar de B. No es CLIP.
"investigacion\.venv\Scripts\python.exe" ia_visual\servidor.py --modelo auxiliar
if errorlevel 1 goto error
exit /b 0
:error
echo No se pudo preparar o iniciar el modelo auxiliar.
pause
exit /b 1
