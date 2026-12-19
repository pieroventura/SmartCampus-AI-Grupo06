"""Genera el diccionario CSV y ERD DOT desde el DDL versionado (sin conectarse a BD)."""
from pathlib import Path
import csv,re,html
root=Path(__file__).resolve().parents[1]
sql=(root/'sql/esquema_u3.sql').read_text()
out=root/'documentacion/BD'
desc={
'roles':{'id':'Identificador del perfil','nombre':'Nombre único del perfil'},
'usuarios':{'id':'Identificador de usuario','rol_id':'Perfil de autorización','nombre':'Nombre mostrado','correo':'Correo único de acceso','contrasena':'Hash de contraseña (no texto plano)','activo':'Habilitación para acceder','fecha_creacion':'Alta de cuenta','fecha_actualizacion':'Última modificación'},
'ubicaciones':{'id':'Identificador de ambiente','nombre':'Nombre único de ambiente','descripcion':'Detalle de ubicación'},
'categorias':{'id':'Identificador de categoría','nombre':'Nombre único'},
'subcategorias':{'id':'Identificador de subcategoría','categoria_id':'Categoría padre','nombre':'Nombre único dentro de categoría'},
'incidencias':{'id':'Número del reporte','usuario_id':'Reportante propietario','ubicacion_id':'Ambiente afectado','categoria_id':'Categoría de la incidencia','subcategoria_id':'Subcategoría compatible con categoría','tecnico_id':'Técnico asignado, opcional','titulo':'Resumen de incidencia','descripcion':'Descripción detallada','area_afectada':'Área concreta afectada','urgencia':'Urgencia indicada por reportante','prioridad':'Prioridad validada por gestor','estado':'Estado del flujo','solucion':'Descripción de solución técnica','fecha_reporte':'Fecha de registro','fecha_actualizacion':'Último cambio'},
'evidencias':{'id':'Identificador de fotografía','incidencia_id':'Reporte al que pertenece','ruta_archivo':'Nombre aleatorio de archivo privado','tipo_archivo':'MIME validado','fecha_creacion':'Fecha de carga'},
'clasificaciones':{'id':'Identificador de ejecución','incidencia_id':'Reporte analizado','metodo':'Familia: reglas o IA','modalidad':'Reglas, texto, imagen o combinación','lote':'Identificador de comparación de cuatro métodos; histórico puede ser nulo','modelo':'Nombre/versionado de método','entrada':'JSON: texto o referencia y hash de foto','salida':'JSON de propuesta y scores; nulo ante error','configuracion':'JSON con configuración, versión, huellas y otros parámetros no secretos','tiempo_ms':'Duración medida en milisegundos','error':'Motivo del fallo, excluyente con salida','fecha':'Fecha de ejecución','supervisor_id':'Gestor que revisa','decision':'Aceptada, corregida o descartada','fecha_revision':'Fecha de decisión humana'},
'historial_estados':{'id':'Identificador de evento','incidencia_id':'Reporte del evento','usuario_id':'Responsable del cambio','estado_anterior':'Estado previo; nulo en creación','estado_nuevo':'Estado resultante','comentario':'Observación del cambio','fecha':'Fecha de evento'},
'auditorias':{'id':'Identificador de auditoría','usuario_id':'Actor del cambio','accion':'Acción realizada','tabla':'Entidad lógica afectada','registro_id':'ID de la entidad afectada; referencia lógica, no FK','detalle':'JSON de cambios permitidos, sin secretos','fecha':'Fecha de auditoría'}}
tables={};edges=[];rows=[]
for tb,body in re.findall(r'CREATE TABLE (\w+)\s*\((.*?)\) ENGINE=InnoDB;',sql,re.S):
    fields=[]
    for line in body.splitlines():
        line=line.strip()
        m=re.match(r'^(\w+)\s+((?:BIGINT UNSIGNED|INT UNSIGNED|VARCHAR\(\d+\)|CHAR\(\d+\)|ENUM\([^)]*\)|BOOLEAN|TIMESTAMP|DATETIME|TEXT|JSON))\s*(.*)',line)
        if m:
            name,typ,rest=m.groups()
            if name=='estado' and tb=='incidencias':rest="NOT NULL DEFAULT 'registrada'"
            fields.append([name,typ,rest.rstrip(',')])
    fk={}
    for cols,parent,pcols in re.findall(r'FOREIGN KEY \(([^)]+)\) REFERENCES (\w+)\(([^)]+)\)',body):
        cc=cols.split(', ');pc=pcols.split(', ')
        for c,p in zip(cc,pc):fk.setdefault(c,[]).append(parent+'.'+p)
        optional=any('NOT NULL' not in next(f[2] for f in fields if f[0]==c) and 'PRIMARY KEY' not in next(f[2] for f in fields if f[0]==c) for c in cc)
        edges.append((parent,tb,cols,optional))
    tables[tb]=fields
    for name,typ,rest in fields:
        keys=[]
        if 'PRIMARY KEY' in rest:keys.append('PK')
        if name in fk:keys.append('FK → '+', '.join(fk[name]))
        if 'UNIQUE' in rest:keys.append('UNIQUE')
        if tb=='subcategorias' and name in ('categoria_id','nombre'):keys.append('UNIQUE compuesto (categoria_id,nombre)')
        if tb=='subcategorias' and name in ('categoria_id','id'):keys.append('UNIQUE compuesto (categoria_id,id)')
        if tb=='clasificaciones' and name in ('incidencia_id','lote','id'):keys.append('idx_clasificaciones_lote')
        if tb in ('clasificaciones','historial_estados') and name in ('incidencia_id','fecha'):keys.append('Índice compuesto (incidencia_id,fecha)')
        if tb=='incidencias' and name in ('estado','tecnico_id','fecha_reporte'):keys.append('Índice de consulta (véase SQL)')
        if tb=='auditorias' and name in ('tabla','registro_id','fecha'):keys.append('Índice de auditoría (véase SQL)')
        d=re.search(r'DEFAULT\s+([^ ]+)',rest)
        rows.append([tb,name,typ,'NO' if ('NOT NULL' in rest or 'PRIMARY KEY' in rest) else 'SÍ',d.group(1) if d else ('AUTO_INCREMENT' if 'AUTO_INCREMENT' in rest else '—'),'; '.join(keys) or '—',desc[tb][name]])
assert len(tables)==10 and len(rows)==sum(len(v) for v in desc.values())
with (out/'Diccionario_datos_U3.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['Tabla','Campo','Tipo DDL','Admite NULL','Valor por defecto','Claves e índices destacados','Descripción']);w.writerows(rows)
dot=['digraph SmartCampus {','graph [rankdir=LR, bgcolor="white", pad=0.25, nodesep=0.5, ranksep=1.1, fontname="DejaVu Sans", label="SmartCampus AI · modelo relacional U3", labelloc=t, fontsize=20];','node [shape=plain,fontname="DejaVu Sans"];','edge [fontname="DejaVu Sans",fontsize=9,color="#566676",arrowsize=0.7];']
for tb,fields in tables.items():
    rr=['<TR><TD BGCOLOR="#78263d" COLSPAN="2"><FONT COLOR="white"><B>'+tb+'</B></FONT></TD></TR>']
    for name,typ,rest in fields:
        d=next(r for r in rows if r[0]==tb and r[1]==name);flag=('PK ' if 'PRIMARY KEY' in rest else '')+('FK ' if 'FK →' in d[5] else '')
        rr.append(f'<TR><TD ALIGN="LEFT">{html.escape(flag+name)}</TD><TD ALIGN="LEFT">{html.escape(typ.split("(")[0])}{" ?" if d[3]=="SÍ" else ""}</TD></TR>')
    dot.append(tb+' [label=<<TABLE BORDER="1" CELLBORDER="0" CELLSPACING="0" CELLPADDING="4" COLOR="#c4cbd2">'+''.join(rr)+'</TABLE>>];')
for p,t,cols,optional in edges:
    dot.append(f'{p} -> {t} [dir=both,arrowtail=tee,arrowhead=crow,taillabel="{"0..1" if optional else "1"}",headlabel="0..N",label="{cols}"];')
dot.append('}')
(out/'ERD_SmartCampus_U3.dot').write_text('\n'.join(dot)+'\n')
print(f'{len(tables)} tablas; {len(rows)} campos; {len(edges)} relaciones FK.')
