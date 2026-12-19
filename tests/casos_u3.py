"""CP-01..CP-16 y seguridad contra PHP + una BD SQL REAL de demostración.
No ejecutar sobre servidor del docente, una base con datos reales o una URL pública.
Solo necesita Python estándar; Pillow es necesario para el caso de PNG >4 MiB.
"""
import argparse, csv, hashlib, html, http.cookiejar, io, json, os, re, shlex, subprocess, sys, time, urllib.parse, urllib.request, urllib.error, uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
PREFIX='CP-C-'+uuid.uuid4().hex[:8]
PW='Campus12345'
PHP=os.environ.get('PHP_PATH','php')
H={'Accept':'application/json'}
RESULT=[]
PROCESSES=[]
OUT=None
URL=''
TIMEOUT=100
TOKEN=os.environ.get('SMARTCAMPUS_VISION_TOKEN','')
def assert_(condition,msg):
    if not condition:raise AssertionError(msg)
def select(sql,*params):
    raw=subprocess.check_output([PHP,str(ROOT/'tests/consulta_pruebas.php')],input=json.dumps({'sql':sql,'params':params}),text=True,encoding='utf8')
    return json.loads(raw)
def scalar(sql,*params):return next(iter(select(sql,*params)[0].values()))
def row(sql,*params):return select(sql,*params)[0]
def counts():
    return {t:scalar(f'SELECT COUNT(*) n FROM {t}') for t in ['incidencias','evidencias','historial_estados','clasificaciones']}
def launch(args,name):
    f=(OUT/(name+'.log')).open('w',encoding='utf8')
    p=subprocess.Popen(args,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,env=os.environ.copy())
    PROCESSES.append((p,f))
    return p
def stop(p):
    if p.poll() is None:
        p.terminate()
        try:p.wait(6)
        except subprocess.TimeoutExpired:p.kill();p.wait()
def wait_http(url,allowed=(200,),timeout=45):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        try:
            with urllib.request.urlopen(url,timeout=2) as r:
                if r.status in allowed:return
        except urllib.error.HTTPError as e:
            if e.code in allowed:return
        except (OSError,TimeoutError):pass
        time.sleep(.15)
    raise AssertionError('Servicio no responde: '+url)
class Client:
    def __init__(self):
        self.cookies=http.cookiejar.CookieJar()
        self.opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))
    def call(self,url,method='GET',data=None,headers=None):
        req=urllib.request.Request(url,data=data,method=method,headers=headers or {})
        try:
            with self.opener.open(req,timeout=TIMEOUT) as r:return r.status,r.read(),r.headers
        except urllib.error.HTTPError as e:return e.code,e.read(),e.headers
    def page(self,p='inicio',**kw):
        return self.call(URL+'?'+urllib.parse.urlencode({'p':p,**kw}))
    def csrf(self):
        st,b,_=self.page('inicio')
        s=b.decode('utf8',errors='replace')
        match=re.search(r'name="csrf" value="([^"]+)"',s)
        if not match:
            st,b,_=self.page('acceso');match=re.search(r'name="csrf" value="([^"]+)"',b.decode('utf8',errors='replace'))
        assert_(match is not None,'No se encontró token CSRF en formulario')
        return match.group(1)
    def post(self,action,expected=200,upload=None,csrf=True,**kw):
        form={'accion':action,**{k:str(v) for k,v in kw.items()}}
        if csrf:form['csrf']=self.csrf()
        if upload:
            name,mime,raw=upload;boundary='SC'+uuid.uuid4().hex
            chunks=[]
            for k,v in form.items():chunks.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode('utf8'))
            chunks.extend([f'--{boundary}\r\nContent-Disposition: form-data; name="foto"; filename="{name}"\r\nContent-Type: {mime}\r\n\r\n'.encode(),raw,b'\r\n',f'--{boundary}--\r\n'.encode()])
            data=b''.join(chunks);headers={**H,'Content-Type':f'multipart/form-data; boundary={boundary}'}
        else:data=urllib.parse.urlencode(form).encode();headers={**H,'Content-Type':'application/x-www-form-urlencoded'}
        st,b,h=self.call(URL,'POST',data,headers)
        try:o=json.loads(b)
        except Exception:raise AssertionError(f'{action}: HTTP {st}; respuesta no es JSON: {b[:180]!r}')
        assert_(st==expected and o.get('ok')==(expected==200),f'{action}: HTTP {st}, esperado {expected}, {o}')
        return o
    def login(self,correo,expected=200,pw=PW):
        return self.post('acceso',expected,correo=correo,contrasena=pw)
    def detail(self,id):return self.page('detalle',id=id)
    def text(self,p,**kw):
        st,b,_=self.page(p,**kw);assert_(st==200,f'GET {p}: HTTP {st}')
        return b.decode('utf8',errors='replace')
def report(s,upload=None,**kw):
    params={'titulo':PREFIX+' Incidencia '+uuid.uuid4().hex[:6],
            'descripcion':'El foco de la sala no enciende y se necesita revisión de mantenimiento.',
            'area_afectada':'Techo del aula','ubicacion_id':1,'categoria_id':1,'subcategoria_id':1,'urgencia':'media',**kw}
    r=s.post('crear',upload=upload,**params);return int(re.search(r'id=(\d+)',r['redirect']).group(1)),params
def latest(id):
    lote=scalar('SELECT lote FROM clasificaciones WHERE incidencia_id=? ORDER BY id DESC LIMIT 1',id)
    return select('SELECT * FROM clasificaciones WHERE incidencia_id=? AND lote=? ORDER BY id',id,lote)
def snapshot(client,name,p,**kw):
    status,body,_=client.page(p,**kw)
    assert_(status==200,f'Captura HTTP {p}: {status}')
    # HTML realmente devuelto por PHP; no se distribuyen tokens de sesión o CSRF.
    body=re.sub(rb'(name="csrf" value=")[^"]+(")',rb'\1[REDACTADO]\2',body)
    folder=OUT/'respuestas_html';folder.mkdir(exist_ok=True)
    (folder/(name+'.html')).write_bytes(body)
def record(case,expected,fn):
    start=time.perf_counter()
    try:
        evidence=fn();state='CONFORME'
    except Exception as e:
        evidence=f'{type(e).__name__}: {e}';state='FALLO'
    result={'caso':case,'estado':state,'esperado':expected,'resultado_observado':str(evidence),'duracion_s':round(time.perf_counter()-start,3)}
    RESULT.append(result);print(f"{case} | {state} | {evidence}",flush=True)
    # Preserve evidence if a later case cannot complete.
    save()
    if state=='FALLO':raise RuntimeError(evidence)
def save():
    if not RESULT:return
    with (OUT/'CP_resultados.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(RESULT[0]),delimiter=';');w.writeheader();w.writerows(RESULT)
    (OUT/'CP_resultados.json').write_text(json.dumps(RESULT,ensure_ascii=False,indent=2),encoding='utf8')
def start_text():
    p=launch([PHP,'-S','127.0.0.1:8091',str(ROOT/'app/servicio.php')],'servicio_texto_'+uuid.uuid4().hex[:5])
    wait_http('http://127.0.0.1:8091/clasificar',(400,200),15)
    return p
def start_visual(mode):
    p=launch([sys.executable,str(ROOT/'ia_visual/servidor.py'),'--modelo',mode]+(['--offline'] if mode=='clip' and os.environ.get('SC_CLIP_OFFLINE')=='1' else []),'servicio_visual_'+uuid.uuid4().hex[:5])
    wait_http('http://127.0.0.1:8092/salud',(200,),900 if mode=='clip' else 30)
    return p
def prueba_ip():
    for _ in range(5):Client().login('inexistente-'+PREFIX+'@campus.test',401,pw='Incorrecta123')
    Client().login('inexistente-'+PREFIX+'@campus.test',429,pw='Incorrecta123')
    return 'Cinco intentos 401 y sexto 429 incluso con sesiones nuevas; sin revelar si la cuenta existe.'
def run(mode):
    assert_(scalar('SELECT COUNT(*) n FROM roles')==6,'Se requieren roles de demostración')
    meta={'motor':scalar('SELECT VERSION()'),'php':subprocess.check_output([PHP,'-r','echo PHP_VERSION;'],text=True),'base':scalar('SELECT DATABASE()'),'url_prueba':URL,'modo_visual':mode,'inicio':time.strftime('%Y-%m-%d %H:%M:%S %z')}
    (OUT/'entorno.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
    textprocess=start_text()
    est=Client();doc=Client();sup=Client();tec=Client();tec2=Client();admin=Client()
    for c,n in [(est,'estudiante'),(doc,'docente'),(sup,'supervisor'),(tec,'tecnico'),(tec2,'tecnico2'),(admin,'admin')]:c.login(n+'@campus.test')
    user=Client();state={}
    image=(ROOT/'investigacion/dataset/imagenes/INC-019.jpg').read_bytes()
    correo=PREFIX.lower()+'@campus.test'
    def cp01():
        user.post('registro',nombre='Usuario de prueba '+PREFIX,correo=correo,contrasena='Prueba12345')
        user.post('registro',409,nombre='Usuario duplicado',correo=correo,contrasena='Prueba12345')
        r=row('SELECT u.id,r.nombre rol,u.contrasena,u.activo FROM usuarios u JOIN roles r ON r.id=u.rol_id WHERE u.correo=?',correo)
        assert_(r['rol']=='estudiante' and r['contrasena']!='Prueba12345' and len(r['contrasena'])>=50,'Rol, hash y unicidad')
        user.login(correo,pw='Prueba12345');state['user_id']=int(r['id'])
        return f"Usuario {r['id']}; registro 200, duplicado 409; rol estudiante y contraseña hash."
    record('CP-01','Cuenta estudiante única y hash',cp01)
    def cp02():
        id,params=report(user);state.update(id=id,params=params)
        r=row('SELECT id,estado,usuario_id,titulo FROM incidencias WHERE id=?',id)
        hist=select('SELECT estado_nuevo,usuario_id FROM historial_estados WHERE incidencia_id=? ORDER BY id',id)
        assert_(r['estado']=='registrada' and int(r['usuario_id'])==state['user_id'] and hist[0]['estado_nuevo']=='registrada' and len(hist)==1,'Persistencia ID/estado/historial')
        assert_(f'Reporte #{id}'.lower() in user.text('detalle',id=id).lower() or params['titulo'] in user.text('detalle',id=id),'Detalle visible')
        return f"Incidencia #{id}; fila SQL, propietario e historial inicial concordantes."
    record('CP-02','Registrar persistente con historial inicial',cp02)
    def cp03():
        id=state['id'];user.post('editar',id=id,upload=('evidencia.jpg','image/jpeg',image),**state['params'])
        r=row('SELECT id,ruta_archivo,tipo_archivo FROM evidencias WHERE incidencia_id=?',id);state['eid']=int(r['id'])
        st,body,h=user.page('evidencia',id=state['eid'])
        assert_(st==200 and h.get('Content-Type')=='image/jpeg' and hashlib.sha256(body).digest()==hashlib.sha256(image).digest(),'Archivo protegido/hashes')
        assert_(re.fullmatch(r'[0-9a-f]{40}\.jpg',r['ruta_archivo']) is not None,'Nombre aleatorio')
        store=os.environ.get('SMARTCAMPUS_STORAGE')
        if store:assert_((Path(store)/r['ruta_archivo']).read_bytes()==image,'Archivo físico coincide')
        return f"#{id}, evidencia #{state['eid']}; JPEG servido con MIME correcto y SHA-256 {hashlib.sha256(body).hexdigest()}."
    record('CP-03','Adjunto real persistente, accesible solo por dueño',cp03)
    def cp04():
        user.post('salir');st,_,_=user.page('evidencia',id=state['eid']);assert_(st==401,'Sesión cerrada')
        user.login(correo,pw='Prueba12345')
        assert_(state['params']['titulo'] in user.text('detalle',id=state['id']),'Reporte tras nueva sesión')
        assert_(user.page('evidencia',id=state['eid'])[1]==image,'Evidencia tras sesión')
        return f"#{state['id']} y evidencia #{state['eid']} accesibles tras cerrar y reingresar; sin sesión evidencia 401."
    record('CP-04','Persistencia tras sesión nueva',cp04)
    def cp05():
        id=state['id'];sup.post('estado',id=id,estado='en_evaluacion')
        sup.post('estado',422,id=id,estado='asignada',tecnico_id=1,prioridad='media')
        sup.post('estado',id=id,estado='asignada',tecnico_id=4,prioridad='alta')
        r=row('SELECT estado,tecnico_id,prioridad FROM incidencias WHERE id=?',id)
        assert_(r['estado']=='asignada' and int(r['tecnico_id'])==4 and r['prioridad']=='alta','Asignación persistente')
        return f"#{id}; no técnico 422, técnico activo 4 asignado; prioridad alta."
    record('CP-05','Rechazar no técnico y asignar técnico activo',cp05)
    def cp06():
        id=state['id'];tec.post('estado',id=id,estado='en_atencion')
        tec.post('estado',422,id=id,estado='resuelta',solucion='x')
        sol='Se verificó y solucionó la incidencia de demostración.'
        tec.post('estado',id=id,estado='resuelta',solucion=sol)
        sup.post('estado',id=id,estado='cerrada')
        r=row('SELECT estado,solucion FROM incidencias WHERE id=?',id)
        h=select('SELECT estado_nuevo FROM historial_estados WHERE incidencia_id=? ORDER BY id',id)
        assert_(r['estado']=='cerrada' and r['solucion']==sol and [x['estado_nuevo'] for x in h]==['registrada','en_evaluacion','asignada','en_atencion','resuelta','cerrada'],'Seis estados y solución')
        return f"#{id}; seis eventos ordenados, solución persistida y cierre confirmado."
    record('CP-06','Atención/resolución/cierre ordenados',cp06)
    def cp07():
        id=state['id'];tit=state['params']['titulo']
        for client in [user,tec,sup,admin]:
            assert_(tit in client.text('incidencias'),'Incidencia visible en alcance')
        for client in [est,doc,tec2]:
            assert_(tit not in client.text('incidencias'),'Incidencia no visible fuera de alcance')
        assert_('Actividad reciente' in user.text('incidencias'),'Avisos propietario')
        return f"#{id}; dueño/técnico asignado/supervisor/admin visibles, otros reportantes y técnico ajeno no."
    record('CP-07','Alcance por perfil y avisos',cp07)
    def cp08():
        from PIL import Image
        before=counts();p=state['params']
        user.post('crear',422,**{**p,'titulo':''})
        user.post('crear',422,upload=('fake.jpg','image/jpeg',b'No es una imagen'),**p)
        buf=io.BytesIO();Image.frombytes('RGB',(1300,1300),os.urandom(1300*1300*3)).save(buf,format='PNG',compress_level=0)
        raw=buf.getvalue();assert_(len(raw)>4*1024*1024,'Fixture supera límite')
        user.post('crear',422,upload=('grande.png','image/png',raw),**p)
        assert_(counts()==before,'No se crearon filas por datos inválidos')
        return f"Título vacío, falso JPEG y PNG {len(raw)} bytes rechazados 422; conteos SQL sin cambios."
    record('CP-08','Validación de campos/archivos/límite',cp08)
    def cp09():
        id=state['id'];eid=state['eid']
        assert_(doc.page('detalle',id=id)[0]==404 and doc.page('evidencia',id=eid)[0]==404 and tec2.page('detalle',id=id)[0]==404,'IDOR bloqueado')
        before=counts();user.post('crear',403,csrf=False,**state['params']);assert_(counts()==before,'CSRF no cambió BD')
        assert_(user.page('detalle',id='1 OR 1=1')[0]==422,'ID malicioso rechazado')
        return f"#{id}, foto #{eid}; accesos ajenos 404, CSRF ausente 403, ID inválido 422; BD intacta."
    record('CP-09','Control de acceso/CSRF/inyección',cp09)
    def cp10():
        name=PREFIX+' Ambiente';admin.post('catalogo',tabla='ubicaciones',op='guardar',nombre=name,descripcion='Prueba')
        loc=scalar('SELECT id FROM ubicaciones WHERE nombre=?',name)
        admin.post('catalogo',409,tabla='ubicaciones',op='guardar',nombre=name,descripcion='Duplicado')
        user.post('crear',422,**{**state['params'],'ubicacion_id':loc,'categoria_id':1,'subcategoria_id':4})
        user.post('catalogo',403,tabla='ubicaciones',op='guardar',nombre='Sin permiso')
        admin.post('catalogo',409,tabla='ubicaciones',op='eliminar',id=1)
        return f"Ambiente #{loc} guardado; duplicado 409, subcategoría ajena 422, usuario 403, FK referenciada 409."
    record('CP-10','Catálogo y coherencia categoría/subcategoría',cp10)
    def preparar_ia(upload=None):
        id,p=report(user,upload=upload,titulo='Revisión de luminaria del techo '+PREFIX,descripcion='El difusor tiene polvo, pero hay iluminación suficiente. Se comunica para revisión de mantenimiento.')
        sup.post('estado',id=id,estado='en_evaluacion');return id
    def cp11():
        id=preparar_ia();state['ia_id']=id
        user.post('analizar',403,id=id)
        sup.post('analizar',id=id)
        rs=latest(id);assert_(len(rs)==4 and len({r['lote'] for r in rs})==1,'Cuatro modalidades agrupadas')
        d={r['modalidad']:r for r in rs}
        assert_(d['reglas']['salida'] and d['texto']['salida'] and d['imagen']['error'] and d['multimodal']['error'],'Salida texto y no aplica visual')
        cfg=json.loads(d['texto']['configuracion']);assert_(cfg['bayes_version']=='bayes-2' and cfg['transporte']=='http_local' and int(d['texto']['tiempo_ms'])>=0,'Versionado/HTTP/tiempo')
        state['ia_text']=int(d['texto']['id'])
        return f"#{id}; lote {rs[0]['lote']}; reglas y Bayes v2 reales; visual/fusión no aplican sin foto; gestor autorizado."
    record('CP-11','Comparación agrupada, versión y tiempos; solo gestores',cp11)
    def cp12():
        id=state['ia_id'];ej=state['ia_text'];pred=json.loads(row('SELECT salida FROM clasificaciones WHERE id=?',ej)['salida'])
        assert_(pred['subcategoria'] and pred['prioridad'],'Predicción aceptable')
        sup.post('estado',409,id=id,estado='asignada',tecnico_id=4,prioridad='media')
        sup.post('revisar',id=id,ejecucion=ej,decision='aceptada')
        r=row('SELECT c.nombre categoria,s.nombre subcategoria,i.prioridad FROM incidencias i JOIN categorias c ON i.categoria_id=c.id JOIN subcategorias s ON i.subcategoria_id=s.id WHERE i.id=?',id)
        assert_(all(r[k]==pred[k] for k in ['categoria','subcategoria','prioridad']),'Aceptar aplica predicción')
        id2=preparar_ia();sup.post('analizar',id=id2);ej2=next(r['id'] for r in latest(id2) if r['modalidad']=='texto')
        sup.post('revisar',id=id2,ejecucion=ej2,decision='corregida',subcategoria_id=4,prioridad='alta')
        corrected=row('SELECT categoria_id,subcategoria_id,prioridad FROM incidencias WHERE id=?',id2)
        assert_(int(corrected['categoria_id'])==2 and int(corrected['subcategoria_id'])==4 and corrected['prioridad']=='alta','Corrección persistente')
        id3=preparar_ia();sup.post('analizar',id=id3);ej3=next(r['id'] for r in latest(id3) if r['modalidad']=='texto')
        before=row('SELECT categoria_id,subcategoria_id,prioridad FROM incidencias WHERE id=?',id3)
        sup.post('revisar',id=id3,ejecucion=ej3,decision='descartada')
        assert_(row('SELECT categoria_id,subcategoria_id,prioridad FROM incidencias WHERE id=?',id3)==before,'Descarte no modifica incidencia')
        state['revisiones']=[ej,int(ej2),int(ej3)]
        return f"#{id} aceptada, #{id2} corregida, #{id3} descartada; orden inválida antes de revisar 409."
    record('CP-12','Decisiones aceptar/corregir/descartar',cp12)
    def cp13():
        id=state['ia_id'];ej=state['ia_text'];sup.post('revisar',409,id=id,ejecucion=ej,decision='descartada')
        for x in state['revisiones']:
            assert_(scalar("SELECT COUNT(*) n FROM auditorias WHERE tabla='clasificaciones' AND accion='revisar' AND registro_id=?",x)==1,'Revisión única auditada')
            r=row('SELECT decision,supervisor_id,fecha_revision FROM clasificaciones WHERE id=?',x);assert_(r['decision'] and int(r['supervisor_id'])==6 and r['fecha_revision'],'Responsable/fecha')
        assert_('Auditoría' in admin.text('admin'),'Panel auditoría visible')
        return 'Revisión repetida 409; tres auditorías únicas asociadas al supervisor 6.'
    record('CP-13','Irrepetibilidad y auditoría',cp13)
    def cp14():
        for client,uid,mode_ in [(user,state['user_id'],'own'),(est,1,'own'),(doc,2,'own'),(tec,4,'tec'),(tec2,5,'tec'),(sup,6,'all'),(admin,7,'all')]:
            condition='1=1' if mode_=='all' else ('tecnico_id=?' if mode_=='tec' else 'usuario_id=?')
            args=() if mode_=='all' else (uid,)
            n=int(scalar('SELECT COUNT(*) n FROM incidencias WHERE '+condition,*args))
            page=client.text('incidencias')
            found=re.search(r'<strong>(\d+)</strong><small>Incidencias registradas</small>',page)
            assert_(found and int(found.group(1))==n,f'Conteo panel rol {uid}')
        stats=sup.text('estadisticas')
        for t,col in [('categorias','categoria_id'),('ubicaciones','ubicacion_id')]:
            for r in select(f'SELECT c.nombre,COUNT(i.id) total FROM {t} c LEFT JOIN incidencias i ON i.{col}=c.id GROUP BY c.id,c.nombre'):
                pattern=re.escape(html.escape(r['nombre']))+r'\s+<strong>'+str(r['total'])+r'</strong>'
                assert_(re.search(pattern,stats),f'Conteo estadística {t} {r["nombre"]}')
        return 'Siete paneles coinciden con SELECT COUNT; cada categoría y ubicación coincide con SQL independiente.'
    record('CP-14','Paneles/estadísticas concordantes con SQL',cp14)
    def cp15():
        nonlocal textprocess
        stop(textprocess)
        id=preparar_ia();sup.post('analizar',id=id)
        r=next(r for r in latest(id) if r['modalidad']=='texto');assert_(r['salida'] is None and r['error'],'Error real al apagar HTTP textual')
        sup.post('estado',id=id,estado='asignada',tecnico_id=4,prioridad='media')
        assert_(scalar('SELECT estado FROM incidencias WHERE id=?',id)=='asignada','Asignación manual posible')
        id2=preparar_ia();sup.post('analizar',id=id2)
        assert_(next(r for r in latest(id2) if r['modalidad']=='texto')['error'],'Error persistente')
        textprocess=start_text();sup.post('analizar',id=id2)
        good=next(r for r in latest(id2) if r['modalidad']=='texto')
        assert_(good['salida'] is not None and good['error'] is None,'Reintento real')
        return f"#{id} servicio detenido/error y asignación manual; #{id2} error inicial y reintento real exitoso."
    record('CP-15','Caída HTTP, registro error, reintento y continuidad manual',cp15)
    if mode!='ninguno':
        visual=start_visual(mode)
        def cp16():
            id=preparar_ia(upload=('sintetica.jpg','image/jpeg',image));eid=scalar('SELECT id FROM evidencias WHERE incidencia_id=?',id)
            sup.post('analizar',id=id,evidencia_id=eid)
            r={x['modalidad']:x for x in latest(id)}
            assert_(len(r)==4 and all(x['salida'] is not None and x['error'] is None for x in r.values()),'Cuatro resultados reales')
            t,v,f=[json.loads(r[k]['salida']) for k in ['texto','imagen','multimodal']]
            cfg=json.loads(r['imagen']['configuracion']);ent=json.loads(r['imagen']['entrada'])
            expected='smartcampus/vision-auxiliar-logreg' if mode=='auxiliar' else 'openai/clip-vit-base-patch32'
            assert_(cfg['modelo']==expected and ent['sha256']==hashlib.sha256(image).hexdigest(),'Modelo/huella correctos')
            w=json.loads(r['multimodal']['configuracion'])['peso_texto']
            for task in ['sub','nivel']:
                assert_(abs(sum(v['scores'][task].values())-1)<1e-6,'Distribución visual válida')
                for k,score in f['scores'][task].items():
                    assert_(abs(score-(w*t['scores'][task][k]+(1-w)*v['scores'][task][k]))<1e-8,'Fusión numérica real')
            assert_(r['imagen']['modelo'] in sup.text('detalle',id=id),'Modelo visible en interfaz')
            sup.post('revisar',id=id,ejecucion=r['multimodal']['id'],decision='corregida',subcategoria_id=1,prioridad='media')
            (OUT/'CP16_ejecuciones.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
            snapshot(sup,'CP16_comparacion','detalle',id=id)
            return f"#{id}, evidencia #{eid}; modelo {expected}; 4 salidas reales, hash y fusión verificados, revisión persistida. {'No es CLIP.' if mode=='auxiliar' else 'CLIP ejecutado.'}"
        record('CP-16-AUX' if mode=='auxiliar' else 'CP-16','Texto/imagen/fusión con servicio real y trazas',cp16)
        if TOKEN:
            def api_auth():
                raw=json.dumps({'imagen_base64':'invalida'}).encode()
                client=Client()
                st,_,_=client.call('http://127.0.0.1:8092/clasificar-imagen','POST',raw,{'Content-Type':'application/json'})
                assert_(st==403,'Token requerido')
                st,_,_=client.call('http://127.0.0.1:8092/clasificar-imagen','POST',raw,{'Content-Type':'application/json','Authorization':'Bearer '+TOKEN})
                assert_(st==422,'Payload inválido rechazado con token')
                return '403 sin token y 422 con token válido pero entrada inválida.'
            record('SEG-03','Autenticación servicio visual y validación de entrada',api_auth)
        def visual_failure():
            stop(visual)
            id=preparar_ia(upload=('fallo.jpg','image/jpeg',image))
            sup.post('analizar',id=id)
            r={x['modalidad']:x for x in latest(id)}
            assert_(r['texto']['salida'] is not None and r['imagen']['error'] and r['multimodal']['error'],'Texto se conserva y no se inventa visión')
            p=start_visual(mode);sup.post('analizar',id=id)
            r2={x['modalidad']:x for x in latest(id)}
            assert_(all(x['salida'] is not None and x['error'] is None for x in r2.values()),'Reintento visual real')
            return f'#{id}: caída real de visión, texto disponible, imagen/fusión con error; tras reiniciar las 4 salidas reales.'
        record('SEG-04','Caída visual sin sustitución falsa y recuperación',visual_failure)
    if mode!='clip':
        RESULT.append({'caso':'CP-16-CLIP','estado':'PENDIENTE','esperado':'Ejecutar CLIP real y fusión con pesos oficiales','resultado_observado':'No ejecutado: ejecutar suite en modo clip con dependencias/pesos. El modo auxiliar no equivale a CLIP.','duracion_s':0});save()
    def seg01():
        st,_,h=user.page('incidencias');assert_(st==200 and h.get('X-Frame-Options')=='DENY' and h.get('X-Content-Type-Options')=='nosniff' and 'frame-ancestors' in h.get('Content-Security-Policy',''),'Cabeceras')
        assert_(doc.page('admin')[0]==403,'ROL admin protegido')
        attack='<script>alert(1)</script>';id,p=report(user,titulo=PREFIX+' '+attack)
        page=user.text('detalle',id=id);assert_('&lt;script&gt;alert(1)&lt;/script&gt;' in page and attack not in page,'XSS escapado')
        return f"Cabeceras de seguridad; administración 403; texto HTML de #{id} mostrado escapado."
    record('SEG-01','Autorización de rol, XSS y cabeceras',seg01)
    record('SEG-02','Limitación persistente de accesos con sesiones separadas',prueba_ip)
    def direct_files():
        for path in ['app/config.ejemplo.php','sql/esquema_u3.sql','storage/.htaccess','investigacion/dataset/casos.csv','tests/consulta_pruebas.php']:
            status,_,_=Client().call(urllib.parse.urljoin(URL,path))
            assert_(status in (403,404),f'Acceso directo a {path}: {status}')
        return 'Cinco rutas privadas fuera del document root público devuelven 403/404.'
    record('SEG-05','Aislamiento de carpetas privadas con document root public',direct_files)
    snapshot(sup,'panel_supervisor','incidencias')
    snapshot(sup,'estadisticas','estadisticas')
    snapshot(user,'panel_reportante','incidencias')
    meta['fin']=time.strftime('%Y-%m-%d %H:%M:%S %z')
    (OUT/'entorno.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf8')
def main():
    global OUT,URL
    a=argparse.ArgumentParser();a.add_argument('--url',default='http://127.0.0.1:8000/index.php');a.add_argument('--visual',choices=['auxiliar','clip','ninguno'],default='auxiliar');a.add_argument('--salida',type=Path,default=ROOT/'documentacion/C_Pruebas/repeticion');a.add_argument('--acepto-bd-prueba',action='store_true');args=a.parse_args()
    assert_(args.acepto_bd_prueba and os.environ.get('SMARTCAMPUS_PRUEBAS')=='1','Se requieren consentimiento y SMARTCAMPUS_PRUEBAS=1')
    u=urllib.parse.urlparse(args.url);assert_(u.scheme=='http' and u.hostname=='127.0.0.1','Solo servidor HTTP local de prueba')
    URL=args.url;OUT=args.salida.resolve();OUT.mkdir(parents=True,exist_ok=True)
    try:run(args.visual)
    finally:
        for p,f in reversed(PROCESSES):stop(p);f.close()
        save()
if __name__=='__main__':main()
