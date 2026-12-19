"""Capturas de UI real contra la BD descartable de la suite, opcional Playwright."""
import argparse, os, json, re
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--salida',type=Path,required=True);p.add_argument('--chromium');args=p.parse_args()
if os.environ.get('SMARTCAMPUS_PRUEBAS')!='1' or not os.environ.get('SMARTCAMPUS_DB_NAME','').startswith('smartcampus_prueba_'):
    raise SystemExit('Solo BD de demostración descartable.')
out=args.salida;root=out/'capturas_ui';root.mkdir(exist_ok=True)
rows=json.loads((out/'CP16_ejecuciones.json').read_text())
id=rows['imagen']['incidencia_id']
base='http://127.0.0.1:8000/index.php'
with sync_playwright() as w:
    kwargs={'args':['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote']}
    if args.chromium:kwargs['executable_path']=args.chromium
    b=w.chromium.launch(**kwargs)
    c=b.new_context(viewport={'width':1440,'height':1000},device_scale_factor=1)
    page=c.new_page()
    def capture(name,route):
        r=page.goto(base+route,wait_until='networkidle');assert r.status==200,route
        page.screenshot(path=str(root/(name+'.png')),full_page=True)
        print(name,'HTTP',r.status)
    capture('01_acceso','?p=acceso')
    page.locator('input[name="correo"]').fill('supervisor@campus.test')
    page.locator('input[name="contrasena"]').fill('Campus12345')
    page.locator('button.btn.wide').click()
    page.wait_for_url('**p=incidencias',timeout=10000)
    capture('02_supervisor','?p=incidencias')
    capture('03_comparacion_IA_auxiliar',f'?p=detalle&id={id}')
    capture('04_estadisticas','?p=estadisticas')
    capture('05_incidencia_cerrada','?p=detalle&id=4')
    b.close()
