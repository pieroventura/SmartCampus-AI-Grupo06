"""Generación determinista de 300 pares sintéticos (no fotografías ni observaciones de campo)."""
import argparse, csv, hashlib, json, random
from pathlib import Path
from collections import Counter
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
SEED=20261218
LEVELS=['baja','media','alta']
SIZE=288
DATA=HERE/'dataset'
BANK=json.loads((HERE/'escenarios.json').read_text(encoding='utf8'))
CAT={}
with (ROOT/'app/piloto.csv').open(encoding='utf8') as f:
    for row in csv.DictReader(f,delimiter=';'): CAT[row['subcategoria']]=row['categoria']

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def image_scene(sub,level,seed,style):
    rng=random.Random(seed); nr=np.random.default_rng(seed)
    # Different backgrounds and lighting, no class name or data encoded in pixels.
    bg=tuple(rng.randint(a,b) for a,b in [(150,220),(150,220),(145,210)])
    im=Image.new('RGB',(SIZE,SIZE),bg); d=ImageDraw.Draw(im)
    floor=rng.randint(181,215); d.rectangle([0,floor,SIZE,SIZE], fill=tuple(max(0,c-30) for c in bg))
    for z in range(0,SIZE,48):d.line([(z,floor),(int((z-144)*1.6+144),SIZE)],fill=tuple(max(0,c-43) for c in bg),width=1)
    # A separate object layer supports pose and crop variations.
    obj=Image.new('RGBA',(220,220));o=ImageDraw.Draw(obj)
    dark=(50,52,57,255); metal=(rng.randint(105,180),rng.randint(112,185),rng.randint(118,190),255)
    wood=(rng.randint(117,185),rng.randint(70,133),rng.randint(43,99),255)
    white=(230,229,216,255);blue=(56,91,122,255); aqua=(72,148,175,165)
    def r(b,c,outline=dark,w=3):o.rounded_rectangle(b,4,fill=c,outline=outline,width=w)
    def ell(b,c,outline=dark,w=2):o.ellipse([min(b[0],b[2]),min(b[1],b[3]),max(b[0],b[2]),max(b[1],b[3])],fill=c,outline=outline,width=w)
    def poly(p,c):o.polygon(p,fill=c,outline=dark)
    def line(p,c=dark,w=4):o.line(p,fill=c,width=w,joint='curve')
    def crack(cx,cy,n=5,scale=16):
        pts=[(cx,cy)]
        for _ in range(n):pts.append((pts[-1][0]+rng.randint(-scale,scale),pts[-1][1]+rng.randint(3,scale)))
        line(pts,(62,47,39,255),2)
    def stain(cx,cy,rad):
        for _ in range(rad//3+1):
            x=cx+rng.randint(-rad,rad);y=cy+rng.randint(-rad//2,rad//2)
            ell([x-4,y-2,x+5,y+4],(120,100,72,160),None,0)
    def water(cx,cy,rad):
        for k in range(4):
            a=rad-rng.randint(0,max(1,rad//3))
            ell([cx-a,cy-a//3+k*3,cx+a,cy+a//3+k*3],aqua,None,0)
    def damage(cx,cy):
        if level=='baja':stain(cx,cy,10)
        elif level=='media':crack(cx,cy,3,9)
        else:crack(cx,cy,6,16)
    if sub=='Iluminacion':
        r([19,32,200,88],metal);r([27,39,192,78],(245,241,183,255) if level=='baja' else (157,154,129,255))
        for x in [44,83,122,161]:line([(x,38),(x,79)],white,2)
        if level=='alta':r([29,42,190,76],(66,68,65,255))
        if level=='media':r([111,44,186,76],(91,91,79,255))
        damage(65,44)
    elif sub=='Instalaciones electricas':
        r([53,47,163,149],white);ell([70,62,145,136],metal)
        r([88,83,97,112],dark);r([117,83,126,112],dark)
        if level=='alta':
            for x in [77,105,134]:line([(x,137),(x-22,165),(x+14,190)],(120,48,30,255),6)
            line([(100,154),(83,186),(140,190)],(190,71,32,255),3)
        else:damage(62,54)
    elif sub=='Puertas y ventanas':
        r([47,18,177,202],wood);r([56,28,168,131],(93,142,167,255))
        line([(111,28),(111,131)]);line([(56,78),(168,78)]);r([151,151,163,162],metal)
        if level=='alta':
            poly([(57,28),(111,28),(90,66),(125,74),(57,126)],(52,74,82,255))
            crack(129,39,5,13)
        else:damage(64,40 if level=='media' else 161)
    elif sub=='Computadoras':
        r([30,32,189,125],dark);r([40,43,179,114],(55,118,155,255) if level=='baja' else (43,47,48,255))
        r([97,126,122,155],metal);r([72,155,149,164],metal)
        poly([(42,172),(179,172),(195,196),(33,196)],metal)
        for x in range(55,177,14):line([(x,178),(x+3,190)],dark,2)
        if level=='alta':r([54,46,166,109],(25,26,30,255));crack(75,49,4,16)
        else:damage(37,51)
    elif sub=='Proyectores':
        poly([(35,72),(177,72),(196,91),(49,91)],metal)
        r([36,90,195,149],white);ell([124,98,173,141],dark);ell([135,107,163,132],blue)
        for y in range(103,139,8):line([(47,y),(103,y)],metal,3)
        if level=='alta':ell([135,106,163,132],(34,34,34,255));crack(177,99,3,9)
        elif level=='media':line([(130,117),(167,128)],(90,90,95,255),3)
        else:damage(58,99)
    elif sub=='Red e internet':
        for x in [53,159]:line([(x,92),(x+rng.randint(-13,13),28)],dark,7)
        r([35,89,185,145],metal)
        for x in range(52,172,22):ell([x,106,x+8,114],(64,150,76,255) if level=='baja' else (140,62,52,255) if level=='media' else dark,None,0)
        for x in [66,94,124]:r([x,126,x+15,138],dark)
        if level=='alta':line([(136,145),(149,168),(128,186)],dark,5)
        else:damage(44,96)
    elif sub=='Sillas':
        r([68,27,152,103],wood);line([(71,99),(72,156)],metal,7);line([(150,100),(149,156)],metal,7)
        poly([(57,111),(156,111),(173,137),(48,137)],wood)
        for x,y in [(52,138),(166,138),(74,131),(150,132)]:line([(x,y),(x+rng.randint(-10,10)+(26 if level=='alta' and x==52 else 0),198)],metal,6)
        damage(79,55 if level=='baja' else 119)
    elif sub=='Mesas':
        poly([(27,74),(169,69),(196,99),(44,109)],wood)
        for x,y in [(42,105),(188,99),(64,86),(168,87)]:line([(x,y),(x+(29 if level=='alta' and x==42 else rng.randint(-10,8)),190)],metal,10)
        damage(82,78)
    elif sub=='Escritorios':
        r([28,59,191,82],wood);r([36,81,97,188],wood);r([142,81,183,188],wood)
        for y in [86,112,139,165]:
            r([40+(16 if level=='alta' and y==112 else 0),y,93+(16 if level=='alta' and y==112 else 0),y+19],wood);r([63,y+5,73,y+10],metal)
        damage(116,64 if level=='baja' else 88)
    elif sub=='Residuos':
        poly([(64,79),(158,79),(150,185),(71,185)],(75,115,81,255));r([54,67,169,83],metal)
        for k in range({'baja':2,'media':6,'alta':13}[level]):
            x=rng.randint(60,160) if level!='alta' else rng.randint(22,200); y=rng.randint(53,76) if level=='baja' else rng.randint(51,90 if level=='media' else 198)
            poly([(x-10,y+7),(x-8,y-7),(x+3,y-11),(x+12,y+6),(x+5,y+12)],rng.choice([dark,white,wood]))
    elif sub=='Limpieza de ambientes':
        r([20,75,198,199],(175,168,151,255))
        for x in range(20,205,40):line([(x,75),(x,199)],metal,1)
        for y in range(75,205,31):line([(20,y),(198,y)],metal,1)
        if level=='baja':stain(91,111,13)
        elif level=='media':stain(111,139,34);water(151,171,26)
        else:water(100,149,81)
    elif sub=='Accesos':
        r([29,19,194,195],metal)
        r([43,31,180,183],(73,75,70,255))
        for x in [48,68,88,108,128,148,168]:line([(x,35),(x,183)],metal,6)
        line([(45,85),(180,85)],metal,5);r([174,97,188,123],white)
        if level=='alta':
            for k in range(3):r([30+k*43,139-rng.randint(0,18),78+k*43,188],wood)
        elif level=='media':crack(176,102,3,5)
        else:stain(48,42,9)
    elif sub=='Senalizacion':
        r([103,28,115,192],metal)
        r([32,36,186,110],(44,123,77,255))
        line([(49,72),(155,72)],white,13);poly([(155,56),(177,72),(155,88)],white)
        if level=='alta':poly([(35,42),(182,48),(175,130),(22,111)],(78,102,80,255));crack(56,49,5,14)
        elif level=='media':stain(104,76,37)
        else:stain(45,47,9)
    elif sub=='Agua':
        line([(50,82),(50,51),(104,51),(145,79),(145,99)],metal,17)
        r([33,42,65,66],metal);r([98,35,124,57],dark)
        poly([(23,125),(195,125),(169,174),(47,174)],white);ell([96,146,123,160],dark)
        for k in range({'baja':2,'media':5,'alta':10}[level]):ell([141+rng.randint(-8,8),100+k*5,148+rng.randint(-4,4),106+k*5],aqua,None,0)
        if level=='alta':water(108,192,87)
        elif level=='media':water(137,160,27)
        else:stain(58,79,8)
    elif sub=='Servicios higienicos':
        r([54,28,153,100],white);r([47,26,159,41],white)
        ell([54,81,167,153],white);ell([74,93,149,137],(147,171,169,255))
        poly([(77,142),(145,142),(157,191),(66,191)],white)
        if level=='alta':water(112,190,91);stain(103,118,21)
        elif level=='media':stain(109,115,17)
        else:stain(67,51,8)
    else:raise AssertionError(sub)
    # Random framing; no severity/class-specific backgrounds. Some context is visually ambiguous.
    scale=rng.uniform(0.79,1.13);sz=int(220*scale)
    obj=obj.resize((sz,sz),Image.Resampling.BICUBIC).rotate(rng.uniform(-13,13),Image.Resampling.BICUBIC,expand=True)
    if rng.random()<.3:obj=obj.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    x=(SIZE-obj.width)//2+rng.randint(-18,18);y=(SIZE-obj.height)//2+rng.randint(-18,18)
    shadow=Image.new('RGBA',(SIZE,SIZE),(0,0,0,0));sd=ImageDraw.Draw(shadow)
    sd.ellipse([35,190,253,249],fill=(20,15,10,rng.randint(15,35)));shadow=shadow.filter(ImageFilter.GaussianBlur(11))
    im=Image.alpha_composite(im.convert('RGBA'),shadow)
    im.alpha_composite(obj,(x,y));im=im.convert('RGB')
    # Camera-style illumination/noise, not photorealism.
    arr=np.asarray(im,dtype=float); yy,xx=np.mgrid[:SIZE,:SIZE]
    field=(1+rng.uniform(-.22,.22)*(xx/SIZE-.5)+rng.uniform(-.20,.20)*(yy/SIZE-.5))
    arr=arr*field[:,:,None]+nr.normal(0,rng.uniform(1.8,5.5),arr.shape)
    im=Image.fromarray(np.uint8(np.clip(arr,0,255)))
    if rng.random()<.34:im=im.filter(ImageFilter.GaussianBlur(rng.uniform(.15,.8)))
    return ImageEnhance.Color(im).enhance(rng.uniform(.8,1.13))

def generar():
    (DATA/'imagenes').mkdir(parents=True,exist_ok=True)
    rows=[]; rng=random.Random(SEED); idx=0
    locations={'entrenamiento':['aula 101','laboratorio A','corredor norte','patio central','biblioteca','pabellón B','zona de estudio'],
               'validacion':['sala 204','taller 2','pabellón oeste'],
               'prueba':['sala de seminarios','pasaje del segundo nivel','ambiente de prácticas']}
    intro={'entrenamiento':['Durante la jornada se observó lo siguiente.','Se comunica para revisión de mantenimiento.','El personal notó esta situación al utilizar el ambiente.','Se reporta el problema al finalizar la actividad.'],
           'validacion':['Solicito que revisen lo observado.','Esta situación se detectó al entrar al ambiente.'],
           'prueba':['Al realizar las actividades del día se encontró una novedad.','Se deja constancia de lo ocurrido para su atención.']}
    titles={'entrenamiento':['Revisión de {objeto}','Incidencia en {objeto}','Se informa problema en {objeto}'],
            'validacion':['Aviso sobre {objeto}','Inspección solicitada: {objeto}'],
            'prueba':['Problema observado','Solicitud de mantenimiento','Reporte de condición anómala']}
    for j,(sub,info) in enumerate(BANK.items()):
        # Por subcategoría: 14/3/3. Una por prioridad para validación/prueba.
        for split,n in [('entrenamiento',14),('validacion',3),('prueba',3)]:
            levels=[LEVELS[(k+j)%3] for k in range(n)] if split=='entrenamiento' else LEVELS[:]
            rng.shuffle(levels)
            for k,nivel in enumerate(levels):
                idx+=1;seed=rng.randrange(2**31)
                loc=locations[split][(k+j)%len(locations[split])]
                family={'entrenamiento':0,'validacion':1,'prueba':2}[split]
                # Las primeras 14 muestras usan el escenario 0, los otros escenarios se reservan.
                obj=info['objeto'][(k+j)%3] if split=='entrenamiento' else info['objeto'][family]
                titulo=titles[split][(k+j)%len(titles[split])].format(objeto=obj)
                # El escenario de prueba es diferente del de entrenamiento; no hay IDs en texto.
                desc=f"{intro[split][(k+j)%len(intro[split])]} En {loc}: {info[nivel][family]}"
                if split=='entrenamiento':desc+=f" Aviso realizado en el turno {'mañana' if k%2==0 else 'tarde'}; referencia del ambiente {loc}."
                file=f'INC-{idx:03d}.jpg';p=DATA/'imagenes'/file
                image_scene(sub,nivel,seed,family).save(p,'JPEG',quality=90)
                rows.append(dict(id=f'INC-{idx:03d}',particion=split,categoria=CAT[sub],subcategoria=sub,prioridad=nivel,
                                 titulo=titulo,descripcion=desc,ubicacion=loc,imagen=f'imagenes/{file}',sha256=sha(p),
                                 semilla=seed,familia_escenario=f'{sub}-{nivel}-{family}',origen='sintetico_programatico',
                                 tipo_imagen='ilustracion_sintetica_no_fotografia',etiquetado='referencia_por_diseno_no_humana'))
    assert len(rows)==300 and len({r['sha256'] for r in rows})==300
    assert Counter(r['particion'] for r in rows)=={'entrenamiento':210,'validacion':45,'prueba':45}
    family_sets={s:{r['familia_escenario'] for r in rows if r['particion']==s} for s in ['entrenamiento','validacion','prueba']}
    assert all(not family_sets[a]&family_sets[b] for a,b in [('entrenamiento','validacion'),('entrenamiento','prueba'),('validacion','prueba')])
    with (DATA/'casos.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter=';');w.writeheader();w.writerows(rows)
    (DATA/'manifest.json').write_text(json.dumps({'semilla':SEED,'n':300,'particiones':dict(Counter(r['particion'] for r in rows)),
        'origen':'casos ficticios e ilustraciones procedurales; sin personas, fotos reales ni resultados de encuesta',
        'dataset_sha256':sha(DATA/'casos.csv'),'banco_sha256':sha(HERE/'escenarios.json'),'generador_sha256':sha(Path(__file__))},ensure_ascii=False,indent=2),encoding='utf8')
    # Export ONLY train data as the training artifact for the PHP model.
    with (ROOT/'app/entrenamiento_u3.csv').open('w',encoding='utf-8',newline='') as f:
        fields=['id','categoria','subcategoria','prioridad','texto']
        w=csv.DictWriter(f,fields,delimiter=';');w.writeheader()
        for r in rows:
            if r['particion']=='entrenamiento':w.writerow({**{a:r[a] for a in fields[:4]},'texto':r['titulo']+' '+r['descripcion']})
    print('Dataset:',len(rows),'particiones',dict(Counter(r['particion'] for r in rows)))
if __name__=='__main__':generar()
