"""Crea un resumen de CLIP exclusivamente a partir de una ejecución completa real."""
import csv,json
from pathlib import Path
P=Path(__file__).resolve().parent/'resultados_clip'
meta=json.loads((P/'configuracion.json').read_text(encoding='utf8'))
if meta.get('clip_estado')!='ejecutado':raise SystemExit('No existe evaluación completa de CLIP.')
with (P/'metricas_prueba.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f,delimiter=';'))
sub=[r for r in rows if r['metodo'] in ('reglas','bayes_u3','clip','fusion_clip')]
if len(sub)!=12 or any(int(r['n'])!=45 for r in sub):raise SystemExit('Resultados incompletos.')
w=meta['peso_validado']['fusion_clip']
out=['# Resultados ejecutados: CLIP de SmartCampus U3','Datos sintéticos: 45 casos de prueba; no son resultados de campo.','',
     f'Peso textual seleccionado usando únicamente validación: {w:.2f}; peso imagen: {1-w:.2f}.','',
     '| Método | Variable | Aciertos | Accuracy | Precision macro | Recall macro | F1 macro | Mediana ms |',
     '|---|---|---:|---:|---:|---:|---:|---:|']
for r in sub:
    out.append(f"| {r['metodo']} | {r['variable']} | {r['aciertos']}/45 | {float(r['accuracy'])*100:.1f}% | {float(r['precision_macro']):.3f} | {float(r['recall_macro']):.3f} | {float(r['f1_macro']):.3f} | {float(r['mediana_ms']):.3f} |")
f1={(r['metodo'],r['variable']):float(r['f1_macro']) for r in rows}
h1=all(f1['bayes_u3',v]>f1['reglas',v] for v in ['categoria','prioridad'])
h2=all(f1['fusion_clip',v]>f1['bayes_u3',v] for v in ['categoria','prioridad'])
out+=['','## Contraste descriptivo',f'H1 (Bayes U3 supera reglas en categoría y prioridad): {"cumple la condición conjunta" if h1 else "no cumple la condición conjunta"}.',
      f'H2 (fusión con CLIP supera Bayes U3 en categoría y prioridad): {"cumple la condición conjunta" if h2 else "no cumple la condición conjunta"}.',
      'Interpretar dentro del dataset sintético, sin afirmar generalización al campus. Consulte matrices, métricas por clase y discordancias pareadas para la discusión.']
(P/'resumen_ejecucion_real.md').write_text('\n'.join(out)+'\n',encoding='utf8')
print('Creado:',P/'resumen_ejecucion_real.md')
