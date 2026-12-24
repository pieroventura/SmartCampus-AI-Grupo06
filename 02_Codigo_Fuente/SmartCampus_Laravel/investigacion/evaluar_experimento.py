"""Evaluación reproducible: métodos A y comparador visual local.
No usa etiquetas de validación/prueba para entrenar. No inventa métricas de CLIP.
"""
import argparse, csv, hashlib, json, math, os, platform, re, sys, time, statistics
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.stats import binomtest
from sklearn import __version__ as sklearn_version
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent;ROOT=HERE.parent;DATA=HERE/'dataset'
LEVELS=['baja','media','alta']; ABST='Sin sugerencia'
with (ROOT/'app/piloto.csv').open(encoding='utf8') as f:PILOTO=list(csv.DictReader(f,delimiter=';'))
SUB=[r['subcategoria'] for r in PILOTO]; CAT={r['subcategoria']:r['categoria'] for r in PILOTO}
CLASSES={'subcategoria':SUB,'categoria':list(dict.fromkeys(CAT.values())),'prioridad':LEVELS}
TASK={'sub':SUB,'nivel':LEVELS}
LABEL={'reglas':'Reglas','bayes_u2':'Bayes U2 (45)','bayes_u3':'Bayes U3 (210)','vision_local':'Visión local (LogReg)','fusion_local':'Fusión Bayes + LogReg','clip':'CLIP ViT-B/32','fusion_clip':'Fusión Bayes + CLIP'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def tokens(t):return re.findall('[a-záéíóúñü0-9]+',t.lower())
def grabar_csv(p,rows):
    if not rows:return
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
def load():
    with (DATA/'casos.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f,delimiter=';'))
    for r in rows:
        p=DATA/r['imagen']
        if not p.is_file() or sha(p)!=r['sha256']:raise ValueError('Hash incorrecto '+r['id'])
    assert len(rows)==300 and len({r['sha256'] for r in rows})==300
    assert len({r['id'] for r in rows})==300
    assert {r['particion'] for r in rows}=={'entrenamiento','validacion','prueba'}
    return rows
class Bayes:
    """Réplicas de los recuentos y suavizado Laplace de app/clasificador.php, sin priors."""
    def __init__(self,rows):
        self.v=set();self.n={t:{k:Counter() for k in keys} for t,keys in TASK.items()}
        for texto,sub,nivel in rows:
            ts=tokens(texto);self.v.update(ts)
            self.n['sub'][sub].update(ts);self.n['nivel'][nivel].update(ts)
        assert self.v and all(sum(c.values())>0 for a in self.n.values() for c in a.values())
    def raw(self,text):
        ts=[p for p in tokens(text) if p in self.v];out={}
        for t,classes in self.n.items():
            out[t]={c:sum(math.log((n[p]+1)/(sum(n.values())+len(self.v))) for p in ts) for c,n in classes.items()}
        return out
    def infer(self,text):
        raw=self.raw(text)
        scores={t:softmax(x) for t,x in raw.items()}
        return scores,pred(raw,1e-9)

def softmax(scores):
    m=max(scores.values());out={c:math.exp(v-m) for c,v in scores.items()};s=sum(out.values())
    return {c:v/s for c,v in out.items()}
def winner(s,eps=1e-12):
    vals=sorted(s,key=s.get,reverse=True)
    return vals[0] if s[vals[0]]-s[vals[1]]>=eps else None
def pred(scores,eps=1e-12):
    sub=winner(scores['sub'],eps);nivel=winner(scores['nivel'],eps)
    return {'subcategoria':sub,'categoria':CAT.get(sub),'prioridad':nivel}
def reglas(text):
    ts=set(tokens(text));sub=next((s['subcategoria'] for s in PILOTO if ts.intersection(tokens(s['palabras']))),None)
    nivel='alta' if ts.intersection(['riesgo','inunda','paraliza','emergencia']) else 'baja' if ts.intersection(['leve','superficial','rayón']) else 'media'
    return {'subcategoria':sub,'categoria':CAT.get(sub),'prioridad':nivel}
def fusion(a,b,w):return {t:{c:w*a[t][c]+(1-w)*b[t][c] for c in keys} for t,keys in TASK.items()}
def features(path):
    # Uses only pixels, never file names, labels or text. Small RGB spatial layout,
    # grayscale oriented-gradient histograms, and color histograms.
    with Image.open(path) as im:
        img=im.convert('RGB'); rgb=np.asarray(img.resize((20,20)),dtype=float)/255.0
        gray=np.asarray(img.convert('L').resize((64,64)),dtype=float)/255.0
    gy,gx=np.gradient(gray); mag=np.hypot(gx,gy); ang=(np.arctan2(gy,gx)+np.pi)%np.pi
    bins=np.floor(ang/np.pi*9).astype(int).clip(0,8); hog=[]
    for y in range(0,64,8):
        for x in range(0,64,8):
            h=np.bincount(bins[y:y+8,x:x+8].ravel(),weights=mag[y:y+8,x:x+8].ravel(),minlength=9);hog.extend(h/(np.linalg.norm(h)+1e-9))
    hist=np.concatenate([np.histogram(rgb[:,:,c],bins=12,range=(0,1))[0]/400 for c in range(3)])
    return np.concatenate([rgb.ravel(),np.asarray(hog),hist])
def normalize(s):
    out={}
    for t,cls in TASK.items():
        if set(s[t])!=set(cls):raise ValueError('Catálogo incompatible')
        a=np.array([s[t][k] for k in cls],float)
        if not np.isfinite(a).all() or (a<0).any() or abs(a.sum()-1)>.01:raise ValueError('Scores inválidos')
        out[t]=dict(zip(cls,(a/a.sum()).tolist()))
    return out
def evaluate_model_local(train,evalrows):
    t0=time.perf_counter();X=np.array([features(DATA/r['imagen']) for r in train]);models={}
    for t,target in [('sub','subcategoria'),('nivel','prioridad')]:
        model=make_pipeline(StandardScaler(),LogisticRegression(C=0.1,max_iter=600,random_state=20261218))
        model.fit(X,[r[target] for r in train]);models[t]=model
    fitms=(time.perf_counter()-t0)*1000
    out={}
    for r in evalrows:
        start=time.perf_counter_ns();f=features(DATA/r['imagen']).reshape(1,-1)
        s={t:dict(zip(model.classes_,model.predict_proba(f)[0].tolist())) for t,model in models.items()}
        out[r['id']]=(normalize(s),(time.perf_counter_ns()-start)/1e6)
    return out,fitms
def evaluate_clip(evalrows,offline):
    # Imports the actual Part A implementation; no substitutes.
    sys.path.insert(0,str(ROOT/'ia_visual'));from servidor import ClipVision,MODEL,REVISION,LABEL_HASH
    t0=time.perf_counter();model=ClipVision(offline=offline);loadms=(time.perf_counter()-t0)*1000
    out={}
    import base64
    for j,r in enumerate(evalrows):
        start=time.perf_counter_ns();payload=model.analyze(base64.b64encode((DATA/r['imagen']).read_bytes()).decode())
        if payload['image_sha256']!=r['sha256'] or payload['label_sha256']!=LABEL_HASH:raise ValueError('Huella incorrecta')
        out[r['id']]=(normalize(payload['scores']),(time.perf_counter_ns()-start)/1e6)
        print('CLIP',j+1,'/',len(evalrows),r['id'],flush=True)
    return out,{'modelo':MODEL,'revision':REVISION,'label_sha256':LABEL_HASH,'device':model.device,'transformers':model.transformers_version,'carga_ms':loadms}
def measures(y,p,labels):
    n=len(y);details=[]
    for c in labels:
        tp=sum(a==c and b==c for a,b in zip(y,p));fp=sum(a!=c and b==c for a,b in zip(y,p));fn=sum(a==c and b!=c for a,b in zip(y,p))
        precision=tp/(tp+fp) if tp+fp else 0.;rec=tp/(tp+fn) if tp+fn else 0.
        details.append(dict(clase=c,soporte=tp+fn,tp=tp,fp=fp,fn=fn,precision=precision,recall=rec,f1=2*precision*rec/(precision+rec) if precision+rec else 0.))
    return dict(n=n,aciertos=sum(a==b for a,b in zip(y,p)),accuracy=sum(a==b for a,b in zip(y,p))/n,
                precision_macro=statistics.mean(r['precision'] for r in details),recall_macro=statistics.mean(r['recall'] for r in details),
                f1_macro=statistics.mean(r['f1'] for r in details),abstenciones=sum(b is None for b in p),cobertura=sum(b is not None for b in p)/n),details
def target_value(preds,rows,v):
    return measures([r[v] for r in rows],[preds[r['id']][v] for r in rows],CLASSES[v])[0]['f1_macro']
def tune(text_scores,visual,validation,name):
    options=[]
    for w in [0,.25,.5,.75,1]:
        if name.endswith('_clip') or name.endswith('_local'):
            predictions={r['id']:pred(fusion(text_scores[r['id']][0],visual[r['id']][0],w)) for r in validation}
        vals={v:target_value(predictions,validation,v) for v in ['categoria','prioridad','subcategoria']}
        options.append({'metodo':name,'peso_texto':w,'peso_imagen':1-w,'f1_categoria_val':vals['categoria'],'f1_prioridad_val':vals['prioridad'],'f1_subcategoria_val':vals['subcategoria'],'objetivo':(vals['categoria']+vals['prioridad'])/2})
    # Max validation objective; ties prefer 0.5 then lower weight, never inspect test.
    best=max(options,key=lambda r:(r['objetivo'],-abs(r['peso_texto']-.5),-r['peso_texto']))
    for row in options:row['seleccionado']=row==best
    return best['peso_texto'],options
def plot_results(out,res,mat,methods):
    viz=out/'graficos';viz.mkdir(exist_ok=True)
    f,axes=plt.subplots(1,3,figsize=(14,5),layout='constrained')
    for ax,var in zip(axes,['categoria','subcategoria','prioridad']):
        rr=[r for r in res if r['variable']==var];names=[LABEL[r['metodo']] for r in rr]
        bars=ax.barh(names,[r['f1_macro']*100 for r in rr],color=['#9a6c75' if r['metodo']=='reglas' else '#761d45' if r['metodo']=='bayes_u3' else '#417c91' for r in rr])
        ax.set(xlim=(0,110),xlabel='F1 macro (%)',title=var.title());ax.invert_yaxis()
        for bar,r in zip(bars,rr):ax.text(bar.get_width()+1,bar.get_y()+bar.get_height()/2,f"{r['f1_macro']*100:.1f}",va='center',fontsize=8)
    f.suptitle('Comparación sobre 45 casos sintéticos de prueba');f.savefig(viz/'f1_macro.png',dpi=160);plt.close(f)
    for method in methods:
        for var in ['categoria','prioridad','subcategoria']:
            cls=CLASSES[var];x=cls+[ABST]
            a=np.array([[next(r['casos'] for r in mat if r['metodo']==method and r['variable']==var and r['referencia']==c and r['prediccion']==d) for d in x] for c in cls])
            size=13 if var=='subcategoria' else 8
            f,ax=plt.subplots(figsize=(size,size*.78),layout='constrained');im=ax.imshow(a,cmap='Blues')
            ax.set_xticks(range(len(x)),x,rotation=45,ha='right');ax.set_yticks(range(len(cls)),cls)
            ax.set(xlabel='Predicción',ylabel='Referencia sintética',title=f'{LABEL[method]} – {var} (n=45)')
            for i in range(len(cls)):
                for j in range(len(x)):
                    ax.text(j,i,str(a[i,j]),ha='center',va='center',color='white' if a[i,j]>a.max()*.58 else '#243746',fontsize=8)
            f.colorbar(im,ax=ax,shrink=.8,label='Casos');f.savefig(viz/f'matriz_{method}_{var}.png',dpi=140);plt.close(f)
    timing=[r for r in res if r['variable']=='categoria'];f,ax=plt.subplots(figsize=(11,4.8),layout='constrained');bars=ax.barh([LABEL[r['metodo']] for r in timing],[r['mediana_ms'] for r in timing],color='#437c8e')
    ax.set(xlabel='Mediana (ms por caso, inferencia local)',title='Tiempo de procesamiento — entorno de ejecución');ax.invert_yaxis()
    for bar,r in zip(bars,timing):
        ax.text(bar.get_width(),bar.get_y()+bar.get_height()/2,f" {r['mediana_ms']:.3f}",va='center',fontsize=8)
    f.savefig(viz/'tiempos.png',dpi=160);plt.close(f)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--clip',action='store_true',help='Ejecuta exactamente el CLIP de Parte A');ap.add_argument('--offline',action='store_true');args=ap.parse_args()
    out=HERE/('resultados_clip' if args.clip else 'resultados');out.mkdir(exist_ok=True)
    rows=load();train=[r for r in rows if r['particion']=='entrenamiento'];val=[r for r in rows if r['particion']=='validacion'];test=[r for r in rows if r['particion']=='prueba'];ev=val+test
    assert (len(train),len(val),len(test))==(210,45,45)
    u2=Bayes([(r[n],r['subcategoria'],n) for r in PILOTO for n in LEVELS])
    u3=Bayes([(r['titulo']+' '+r['descripcion'],r['subcategoria'],r['prioridad']) for r in train])
    methods=['reglas','bayes_u2','bayes_u3'];preds={m:{} for m in methods};text_score={}
    for r in ev:
        id=r['id'];text=r['titulo']+' '+r['descripcion']
        t=time.perf_counter_ns();p=reglas(text);preds['reglas'][id]=(p,(time.perf_counter_ns()-t)/1e6)
        for key,model in [('bayes_u2',u2),('bayes_u3',u3)]:
            t=time.perf_counter_ns();s,p=model.infer(text);ms=(time.perf_counter_ns()-t)/1e6;preds[key][id]=(p,ms)
            if key=='bayes_u3':text_score[id]=(s,ms)
    # Offline comparison from actual pixels: not CLIP, explicitly research-only.
    local,fitms=evaluate_model_local(train,ev)
    visuals={'vision_local':local};meta_visual={'vision_local':{'modelo':'RGB+HOG+histograma, StandardScaler y regresión logística multinomial','C':.1,'fit_ms':fitms,'n_train':210}}
    if args.clip:
        clip,clipmeta=evaluate_clip(ev,args.offline);visuals['clip']=clip;meta_visual['clip']=clipmeta
    weights={};validation_curves=[];scores=[]
    for method,vis in visuals.items():
        fus='fusion_clip' if method=='clip' else 'fusion_local'
        w,curve=tune(text_score,vis,val,fus);weights[fus]=w;validation_curves+=curve
        methods+=[method,fus];preds[method]={};preds[fus]={}
        for r in ev:
            id=r['id'];s,ms=vis[id];p=pred(s);preds[method][id]=(p,ms)
            t=time.perf_counter_ns();combined=fusion(text_score[id][0],s,w);pf=pred(combined);fms=(time.perf_counter_ns()-t)/1e6
            preds[fus][id]=(pf,text_score[id][1]+ms+fms)
            scores.append(dict(id=id,particion=r['particion'],metodo=method,scores=s))
            scores.append(dict(id=id,particion=r['particion'],metodo=fus,scores=combined,peso_texto=w))
    scores.extend(dict(id=r['id'],particion=r['particion'],metodo='bayes_u3',scores=text_score[r['id']][0]) for r in ev)
    with (out/'scores.jsonl').open('w',encoding='utf8') as f:
        for r in scores:f.write(json.dumps(r,ensure_ascii=False)+'\n')
    pred_rows=[];res=[];detail=[];mat=[];validation=[];paired=[]
    for method in methods:
        for r in ev:
            p,ms=preds[method][r['id']]
            pred_rows.append({'id':r['id'],'particion':r['particion'],'metodo':method,'categoria_ref':r['categoria'],'categoria_pred':p['categoria'] or ABST,
                'subcategoria_ref':r['subcategoria'],'subcategoria_pred':p['subcategoria'] or ABST,'prioridad_ref':r['prioridad'],'prioridad_pred':p['prioridad'] or ABST,
                'tiempo_ms':round(ms,5),'sha256_imagen':r['sha256']})
        for part,arr,dest in [('validacion',val,validation),('prueba',test,res)]:
            for v,labels in CLASSES.items():
                y=[r[v] for r in arr];p=[preds[method][r['id']][0][v] for r in arr];times=[preds[method][r['id']][1] for r in arr]
                summary,details=measures(y,p,labels)
                dest.append({'metodo':method,'variable':v,**summary,'mediana_ms':statistics.median(times),'p95_ms':float(np.percentile(times,95)),
                    'altas_subestimadas':sum(a=='alta' and b in LEVELS[:2] for a,b in zip(y,p)) if v=='prioridad' else '',
                    'altas_sin_sugerencia':sum(a=='alta' and b is None for a,b in zip(y,p)) if v=='prioridad' else '',
                    'n_altas':sum(a=='alta' for a in y) if v=='prioridad' else ''})
                if part=='prueba':
                    detail.extend({'metodo':method,'variable':v,**d} for d in details)
                    counts=Counter((a,b or ABST) for a,b in zip(y,p))
                    mat.extend(dict(metodo=method,variable=v,referencia=a,prediccion=b,casos=counts[a,b]) for a in labels for b in labels+[ABST])
    for a,b in [('reglas','bayes_u3'),('bayes_u2','bayes_u3'),('bayes_u3','fusion_local')]+([('bayes_u3','fusion_clip')] if args.clip else []):
        for v in CLASSES:
            aok=[preds[a][r['id']][0][v]==r[v] for r in test];bok=[preds[b][r['id']][0][v]==r[v] for r in test]
            n01=sum(not x and y for x,y in zip(aok,bok));n10=sum(x and not y for x,y in zip(aok,bok))
            pval=binomtest(n01,n01+n10,p=.5).pvalue if n01+n10 else 1.
            paired.append(dict(base=a,alternativa=b,variable=v,n=45,base_solo_acierta=n10,alternativa_solo_acierta=n01,p_mcnemar_exacto_exploratorio=pval))
    for nm,rr in [('predicciones',pred_rows),('metricas_prueba',res),('metricas_validacion',validation),('metricas_por_clase',detail),('matrices_confusion',mat),('seleccion_peso_validacion',validation_curves),('comparaciones_pareadas',paired)]:
        grabar_csv(out/(nm+'.csv'),rr)
    # Record exact configuration and platform; vision timings include pixel extraction/decoding.
    meta={'n':300,'n_train':210,'n_val':45,'n_test':45,'semilla':20261218,'origen':'sintetico_programatico_no_campo',
        'sha_dataset':sha(DATA/'casos.csv'),'sha_piloto':sha(ROOT/'app/piloto.csv'),'sha_entrenamiento_u3':sha(ROOT/'app/entrenamiento_u3.csv'),
        'sha_evaluador':sha(Path(__file__)),'python':sys.version,'plataforma':platform.platform(),'sklearn':sklearn_version,'numpy':np.__version__,
        'puertos':'inferencia local directa sin red ni MySQL','peso_validado':weights,'modelos_visuales':meta_visual,'clip_estado':'ejecutado' if args.clip else 'no ejecutado (requiere dependencias y pesos; sin resultados)',
        'bayes':'réplica Python de recuentos y suavizado de PHP; paridad específica pendiente si PHP no instalado',
        'f1':'macro por clases objetivo; una abstención se contabiliza como error',
        'tiempos':'inferencia por caso; fusión suma ambas modalidades y operación. No mide red, MySQL ni carga inicial. Valores no universales'}
    (out/'configuracion.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    plot_results(out,res,mat,methods)
    print('RESULTADOS',out)
    for method in methods:
        print(method,[(r['variable'],round(r['accuracy']*100,1),round(r['f1_macro'],3)) for r in res if r['metodo']==method])
    print('Pesos por validación:',weights)
if __name__=='__main__':main()
