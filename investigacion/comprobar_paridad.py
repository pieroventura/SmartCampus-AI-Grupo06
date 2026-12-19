"""Compara los resultados Python con el código PHP real. Requiere PHP en PATH."""
import csv,json,shutil,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
if not shutil.which('php'):raise SystemExit('PHP no disponible. Paridad pendiente; no se certifica.')
rows=list(csv.DictReader((HERE/'resultados/predicciones.csv').open(encoding='utf-8-sig'),delimiter=';'))
ref={(r['id'],r['metodo']):{v:r[v+'_pred'] for v in ['categoria','subcategoria','prioridad']} for r in rows if r['metodo'] in ['reglas','bayes_u2','bayes_u3']}
raw=subprocess.check_output(['php',str(HERE/'paridad_php.php')],encoding='utf8')
checks=0
for line in raw.splitlines():
    r=json.loads(line)
    for m in ['reglas','bayes_u2','bayes_u3']:
        p={k:v or 'Sin sugerencia' for k,v in r[m].items()}
        if ref[(r['id'],m)]!=p:raise AssertionError((r['id'],m,ref[(r['id'],m)],p))
        checks+=1
assert checks==270
print('Coincidencia PHP/Python:',checks,'predicciones de validación/prueba.')
