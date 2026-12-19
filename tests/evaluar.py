"""Réplica independiente del algoritmo. Con PHP en PATH también comprueba la paridad."""
from pathlib import Path
import csv,math,re,json,shutil,subprocess,time,statistics
from collections import Counter,defaultdict
base=Path(__file__).resolve().parents[1]
filas=list(csv.reader((base/'app/piloto.csv').read_text(encoding='utf8').splitlines(),delimiter=';'))[1:]
niv=['baja','media','alta']
def tokens(t):return re.findall('[a-záéíóúñü0-9]+',t.lower())
cuentas=[defaultdict(Counter),defaultdict(Counter)]
v=set();padre={};train=set()
for cat,sub,claves,*otros in filas:
    padre[sub]=cat
    for nivel,frase in zip(niv,otros[:3]):
        train.add(frase);t=tokens(frase);v.update(t)
        for a,c in zip(cuentas,[sub,nivel]):a[c].update(t)
assert len(train)==45 and len(filas)==15 and not train.intersection(r[6] for r in filas)
def bayes(a,t):
    orden=sorted(((sum(math.log((n[p]+1)/(sum(n.values())+len(v))) for p in t if p in v),c) for c,n in a.items()),reverse=True)
    return orden[0][1] if orden[0][0]-orden[1][0]>=1e-9 else None
def inferir(m,frase):
    t=tokens(frase)
    if m=='ia':s,p=[bayes(a,t) for a in cuentas]
    else:
        s=next((r[1] for r in filas if set(tokens(r[2])).intersection(t)),None)
        p='alta' if set(t)&set('riesgo inunda paraliza emergencia'.split()) else 'baja' if set(t)&set('leve superficial rayón'.split()) else 'media'
    return dict(categoria=padre.get(s),subcategoria=s,prioridad=p)
salida=base.parent/'Documentacion';salida.mkdir(exist_ok=True)
datos=[];esperado=[]
for r in filas:
    for m in ['reglas','ia']:
        inicio=time.perf_counter_ns();s=inferir(m,r[6]);ms=(time.perf_counter_ns()-inicio)/1e6
        esperado.append([m,r[6],s])
        datos.append([m,r[6],r[0],s['categoria'],r[1],s['subcategoria'],r[7],s['prioridad'],round(ms,4)])
if shutil.which('php'):
    lineas=subprocess.check_output(['php',str(base/'tests/piloto.php')],encoding='utf8').splitlines()
    if list(map(json.loads,lineas))!=esperado:raise ValueError('Discrepancia con PHP')
    print('PHP coincide en las 30 predicciones')
else:print('Solo réplica Python. Comparación con PHP pendiente.')
def guardar(nombre,tabla):
    with (salida/(nombre+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:csv.writer(f,delimiter=';').writerows(tabla)
guardar('Predicciones',[['Método','Texto','Categoría real','Sugerida','Subcategoría real','Sugerida','Prioridad real','Sugerida','ms Python']]+datos)
mat=[['Método','Variable','Referencia','Predicción','Casos']]
metricas=[['Método','Variable','Clase','Precisión','Sensibilidad','F1']]
for m in ['reglas','ia']:
    filas_m=[r for r in datos if r[0]==m]
    for k,variable in [(2,'categoría'),(4,'subcategoría'),(6,'prioridad')]:
        pares=Counter((r[k],r[k+1] or 'Sin sugerencia') for r in filas_m)
        clases=sorted(set(r[k] for r in filas_m));f1=[]
        for x in clases:
            for y in clases+['Sin sugerencia']:mat.append([m,variable,x,y,pares[x,y]])
            tp=pares[x,x];pr=tp/max(1,sum(n for (a,b),n in pares.items() if b==x));rec=tp/sum(n for (a,b),n in pares.items() if a==x)
            f1.append(2*pr*rec/(pr+rec) if pr+rec else 0)
            metricas.append([m,variable,x,pr,rec,f1[-1]])
        print(m,variable,'aciertos',sum(pares[x,x] for x in clases),'/15','F1 macro',round(statistics.mean(f1),3),'abstenciones',sum(not r[k+1] for r in filas_m))
    print('Altas subestimadas',sum(r[6]=='alta' and r[7] in niv[:2] for r in filas_m),'de',sum(r[6]=='alta' for r in filas_m))
    print('Mediana y P95, ms de inferencia Python',statistics.median(r[-1] for r in filas_m),max(r[-1] for r in filas_m))
guardar('Confusion',mat);guardar('Metricas',metricas)
