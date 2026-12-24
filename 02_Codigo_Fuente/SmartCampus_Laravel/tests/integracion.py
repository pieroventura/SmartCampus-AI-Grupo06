"""Integración contra una instalación de demostración; crea registros de prueba."""
import re, sys, uuid, requests
from pathlib import Path
URL=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:8000/index.php'
PW='Campus12345'; H={'Accept':'application/json'}
def check(ok,label):
    if not ok: raise AssertionError(label)
    print('OK | '+label)
def token(s):
    r=s.get(URL,params={'p':'inicio'},timeout=15);r.raise_for_status()
    if 'name="csrf"' not in r.text:r=s.get(URL,params={'p':'acceso'},timeout=15)
    return re.search(r'name="csrf" value="([^"\s]+)"',r.text).group(1)
def post(s,accion,expected=200,files=None,**data):
    r=s.post(URL,data={'accion':accion,'csrf':token(s),**data},files=files,headers=H,timeout=20)
    check(r.status_code==expected and r.json()['ok']==(expected==200),f'{accion} → {expected}: {r.text[:120]}')
    return r.json()
def login(user):
    s=requests.Session();post(s,'acceso',correo=user+'@campus.test',contrasena=PW);return s
def page(s,p,**kwargs):return s.get(URL,params={'p':p,**kwargs},timeout=15)
def report(s,**overrides):
    data=dict(titulo='Prueba de integración '+uuid.uuid4().hex[:8],descripcion='Incidencia ficticia para comprobar el flujo completo.',area_afectada='Techo del aula',ubicacion_id='1',categoria_id='1',subcategoria_id='1',urgencia='media');data.update(overrides)
    return data
anon=requests.Session()
check(anon.post(URL,data={'accion':'crear'},headers=H).status_code in (403,419),'CSRF bloqueado')
post(anon,'registro',nombre='Estudiante temporal',correo=uuid.uuid4().hex+'@campus.test',contrasena=uuid.uuid4().hex)
est=login('estudiante');doc=login('docente');sup=login('supervisor');tec=login('tecnico');tec2=login('tecnico2');admin=login('admin')
for ruta in ['incidencias','nuevo','api_subcategorias?categoria=1']:
    check(est.get(URL.rsplit('/',1)[0]+'/'+ruta).status_code==200,'Ruta Laravel '+ruta)
post(est,'crear',422,**report(est,titulo='x'))
post(est,'crear',422,**report(est,subcategoria_id='4'))
with open(Path(__file__).parent.parent/'public/assets/campus.jpg','rb') as f:result=post(est,'crear',files={'foto':('test.jpg',f,'image/jpeg')},**report(est))
id=re.search(r'id=(\d+)',result['redirect']).group(1)
r=page(est,'detalle',id=id);check(r.status_code==200 and 'Prueba de integración' in r.text,'reporte persistido visible');eid=re.search(r'p=evidencia&id=(\d+)',r.text).group(1)
check(page(est,'evidencia',id=eid).headers.get('Content-Type')=='image/jpeg','evidencia protegida del propietario')
check(page(doc,'detalle',id=id).status_code==404,'otro reportante rechazado')
check(page(doc,'evidencia',id=eid).status_code==404,'evidencia ajena rechazada')
post(est,'editar',id=id,**report(est,titulo='Prueba de integración editada'))
post(est,'estado',409,id=id,estado='en_evaluacion')
post(sup,'estado',id=id,estado='en_evaluacion');post(est,'editar',403,id=id,**report(est))
post(est,'analizar',403,id=id)
post(sup,'analizar',id=id)
r=page(sup,'detalle',id=id)
check('name="ejecucion"' in r.text and 'Bayes' in r.text,'comparación visible')
ej=re.search(r'name="ejecucion" value="([0-9]+)"',r.text).group(1)
post(sup,'estado',409,id=id,estado='asignada',tecnico_id='4',prioridad='alta')
post(sup,'revisar',id=id,ejecucion=ej,decision='corregida',subcategoria_id='1',prioridad='alta')
post(sup,'revisar',409,id=id,ejecucion=ej,decision='descartada')
check('Propuesta corregida' in page(sup,'detalle',id=id).text,'revisión guardada')
post(sup,'estado',id=id,estado='asignada',tecnico_id='4',prioridad='alta')
check(page(tec2,'detalle',id=id).status_code==404,'técnico no asignado rechazado')
post(tec,'estado',id=id,estado='en_atencion');post(tec,'estado',422,id=id,estado='resuelta',solucion='corta');post(tec,'estado',id=id,estado='resuelta',solucion='Se cambió la luminaria de prueba.');post(sup,'estado',id=id,estado='cerrada')
post(est,'salir')
est=login('estudiante')
check('Actividad reciente' in page(est,'incidencias').text,'avisos tras el nuevo ingreso')
r=page(est,'detalle',id=id);check('Cerrada' in r.text and 'Se cambió la luminaria' in r.text,'cierre y solución persistidos');check(r.text.count('<li>')>=6,'seis eventos de historial')
other=post(est,'crear',**report(est));other_id=re.search(r'id=(\d+)',other['redirect']).group(1);post(est,'eliminar',id=other_id);check(page(est,'detalle',id=other_id).status_code==404,'eliminación registrada')
post(est,'catalogo',403,tabla='ubicaciones',op='guardar',nombre='No autorizado')
name='Prueba ubicación '+uuid.uuid4().hex[:8];post(admin,'catalogo',tabla='ubicaciones',op='guardar',nombre=name,descripcion='Temporal');r=page(admin,'admin');check(name in r.text,'catálogo creado')
# La ubicación existente referenciada no se puede eliminar.
post(admin,'catalogo',409,tabla='ubicaciones',op='eliminar',id='1')
check(page(sup,'estadisticas').status_code==200,'estadísticas autorizadas')
print('Integración completada. Incidencia cerrada #'+id+'; eliminar la ubicación temporal desde Gestión si se desea.')
