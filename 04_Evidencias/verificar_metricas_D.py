#!/usr/bin/env python3
"""Verifica artefactos experimentales de B sin instalar librerías ni inferir de nuevo."""
import argparse, csv, json, hashlib, math
from pathlib import Path
from collections import Counter, defaultdict
p=argparse.ArgumentParser()
p.add_argument('investigacion',type=Path,help='Ruta a la carpeta investigacion original')
args=p.parse_args(); root=args.investigacion
def read_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f,delimiter=';'))
def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()
cases=read_csv(root/'dataset/casos.csv'); preds=read_csv(root/'resultados/predicciones.csv')
metrics=read_csv(root/'resultados/metricas_prueba.csv')
ids={r['id']:r for r in cases}
assert len(cases)==len(ids)==300
families=defaultdict(set)
for r in cases:
    assert digest(root/'dataset'/r['imagen'])==r['sha256'],r['id']
    families[r['familia_escenario']].add(r['particion'])
assert all(len(x)==1 for x in families.values())
assert Counter(r['particion'] for r in cases)=={'entrenamiento':210,'validacion':45,'prueba':45}
assert len(preds)==len({(r['id'],r['metodo']) for r in preds})==450
for r in preds:
    c=ids[r['id']]
    assert c['particion']==r['particion'] and c['sha256']==r['sha256_imagen']
    assert all(c[v]==r[v+'_ref'] for v in ('categoria','subcategoria','prioridad'))
result=[]
for m in metrics:
    v=m['variable']
    rows=[r for r in preds if r['particion']=='prueba' and r['metodo']==m['metodo']]
    assert len(rows)==int(m['n'])==45
    ref=[r[v+'_ref'] for r in rows]; pred=[r[v+'_pred'] for r in rows]
    labels=sorted(set(ref))
    prec=[]; rec=[]; f1=[]
    for label in labels:
        tp=sum(a==b==label for a,b in zip(ref,pred)); fp=sum(a!=label and b==label for a,b in zip(ref,pred)); fn=sum(a==label and b!=label for a,b in zip(ref,pred))
        pp=tp/(tp+fp) if tp+fp else 0; rr=tp/(tp+fn) if tp+fn else 0
        prec.append(pp); rec.append(rr); f1.append(2*pp*rr/(pp+rr) if pp+rr else 0)
    aciertos=sum(a==b for a,b in zip(ref,pred))
    values={'aciertos':aciertos,'accuracy':aciertos/len(rows),'precision_macro':sum(prec)/len(labels),'recall_macro':sum(rec)/len(labels),'f1_macro':sum(f1)/len(labels)}
    for key,val in values.items():
        assert math.isclose(val,float(m[key]),abs_tol=1e-10), (m['metodo'],v,key,val,m[key])
    result.append({'metodo':m['metodo'],'variable':v,'n':len(rows),**values})
assert len(result)==15
print(json.dumps({'alcance':'Recalculo de predicciones guardadas, sin inferencia nueva','n':len(cases),'particiones':Counter(r['particion'] for r in cases),'hashes_jpeg_verificados':len(cases),'familias_disjuntas':True,'predicciones_registradas':len(preds),'filas_metricas_conformes':len(result),'verificaciones':result},ensure_ascii=False,indent=2))
