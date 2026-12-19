# SmartCampus AI — Grupo 06 — Unidad III, partes A y B

Versión del proyecto de Aplicaciones Distribuidas I basada en el RAR de segunda unidad.
Conserva el sitio PHP/MySQL, las vistas, los roles, la gestión de incidencias, los flujos
de atención, el diccionario, el piloto textual y las relaciones de datos originales.

**Partes A y B:** se conserva la integración visual y multimodal de A. B aporta 300 pares sintéticos, ajuste del Bayes U3 con 210 textos, resultados experimentales preliminares ejecutados y scripts de evaluación. Ver investigacion/README.md e investigacion/Informe_experimental_B.md. CLIP (y la fusión con CLIP) requiere ejecución real adicional; el comparador visual local incluido en investigación no sustituye al modelo CLIP de la aplicación. No se cambiaron la arquitectura, base de datos o flujos ajenos a IA. Si ya aplicaste la migración A, no la repitas.

## 1. Tecnologías

- PHP 8.1+ (PDO MySQL, fileinfo, session, allow_url_fopen), Apache, MySQL 8.0.16+.
- Python 3.11 (recomendado), Pillow, PyTorch >= 2.6, torchvision, Transformers 4.49.0.
- Texto: Naive Bayes multinomial v2 ajustado con 210 textos de entrenamiento U3 (conserva Bayes U2 como línea base), 15 subcategorías y tres niveles de prioridad.
- Visión: CLIP ViT-B/32, modelo preentrenado `openai/clip-vit-base-patch32`, clasificación
  zero-shot (etiquetas candidatas de `ia_visual/etiquetas.json` en inglés).
  Modelo: https://huggingface.co/openai/clip-vit-base-patch32
  Revisión fija: 3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268.
  La aplicación no envía incidencias a una API de nube. Solo se descarga el modelo al
  preparar el servicio. El archivo de pesos pesa aproximadamente 605 MB; las
  dependencias y la caché requieren espacio adicional.
- Multimodal: fusión tardía por tarea, 50% scores de Bayes + 50% scores de CLIP.
  El peso inicial es configurable en `ia_peso_texto`. Debe validarse en la parte B.
- Reglas: se conserva el método de U2 como línea base.
- La categoría proviene de la subcategoría; la prioridad visual se estima a partir
  de severidad visible y **no sustituye** la evaluación humana del impacto real.

## 2. Actualizar una instalación de segunda unidad (recomendado)

1. Haz una copia de seguridad de la carpeta actual y de la base MySQL.
2. Extrae el ZIP. Sustituye la carpeta del programa con la nueva (conserva aparte
   la anterior). Copia tu `app/config.php` anterior al nuevo directorio; no
   incluimos la configuración privada del RAR. Mantén la carpeta `storage/` anterior
   y sus fotografías, si existen. No reemplaces archivos de evidencia.
3. Abre la base de datos existente de SmartCampus en phpMyAdmin o MySQL Workbench.
   Ejecuta **una sola vez** `sql/migracion_u3_ia.sql` dentro de esa base.
   Agrega las columnas `modalidad` y `lote` a `clasificaciones`. No crea ni elimina
   bases, usuarios o incidencias. No ejecutes el instalador completo sobre la BD existente.
4. La configuración anterior continúa funcionando; puedes añadir estas opciones
   al array que devuelve config.php si necesitas personalizar el servicio:
   `'ia_visual_timeout' => 45,`, `'ia_peso_texto' => 0.5,`.
   Opcional `'ia_visual_token' => getenv('SMARTCAMPUS_VISION_TOKEN') ?: '',`.
5. Coloca la carpeta en XAMPP/htdocs según tu instalación. Inicia Apache y MySQL.
   Abre `http://localhost/SmartCampus_PHP_MySQL/public/`.

Si utilizas la base remota del profesor, solicita que se ejecute la migración sobre
esa base y conserva sus datos de conexión privados. El proceso Python debe estar en
la misma máquina que ejecuta PHP (localhost de PHP no es el equipo del navegador).
En un alojamiento que no permita Python/procesos permanentes, la parte visual no
funcionará hasta que se habilite ese servicio. No se usa una API externa de pago.

## 3. Instalación desde cero

Si no existe ninguna base SmartCampus, importa **solo** `sql/smartcampus_ai_avance3.sql`.
Contiene el esquema completo más la adaptación de IA. Crea la base
`smartcampus_ai_avance2` para compatibilidad con la configuración original.
No apliques además la migración U3 en esa misma base nueva.

Copia `app/config.ejemplo.php` como `app/config.php` y ajusta los datos de MySQL.
Sin configuración personalizada, el sistema intenta localhost, root y contraseña vacía
(solo para XAMPP local). Las cuentas de demostración no son para uso en producción.

## 4. Iniciar la IA de imágenes en Windows

Requiere Python 3.11 instalado (con el iniciador `py`). Abre la carpeta
`ia_visual` y ejecuta `iniciar_vision.cmd`. La primera ejecución instala las
dependencias y descarga los pesos oficiales; puede tardar varios minutos.
Al ver "Servicio visual listo" puedes utilizar el sistema. Mantén esa ventana abierta.

Alternativa manual desde PowerShell, dentro de `ia_visual`:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe servidor.py
```

Para iniciar sin internet después de la descarga:

```powershell
.\.venv\Scripts\python.exe servidor.py --offline
```

El servicio escucha exclusivamente en `127.0.0.1:8092`. Puedes comprobarlo
abriendo http://127.0.0.1:8092/salud. Para una instalación de demostración
multiusuario se recomienda configurar el mismo token privado en el entorno
de Python y PHP mediante `SMARTCAMPUS_VISION_TOKEN`. No publiques ese puerto.
Solo procesa fotos JPEG/PNG de hasta 4 MiB y 24 megapíxeles. No almacena fotos ni
descripciones en el servidor de visión; PHP registra las referencias y los scores.

## 5. Demostración del módulo

1. Ingresa como estudiante: estudiante@campus.test / Campus12345 (cuenta ficticia).
2. Crea una incidencia con título, descripción, categoría y una foto clara del
   elemento afectado. Usa imágenes autorizadas sin datos personales.
3. Como supervisor (supervisor@campus.test / Campus12345), abre la incidencia y
   cambia su estado a En evaluación.
4. En "Clasificación inteligente de la incidencia", elige la evidencia y pulsa
   "Comparar reglas e IA". El sistema presenta cuatro resultados: reglas,
   texto, imagen, texto + imagen, y sus tiempos.
5. El supervisor elige la propuesta textual, visual o multimodal que desea
   aceptar/corregir/descartar. Solo una decisión por lote. El reporte continúa con
   la atención manual y su historial original.
6. Sin fotografía o sin el servicio de visión, se registra el motivo del fallo/no
   ejecución y las condiciones textuales siguen disponibles. No se inventan resultados.
   Puedes volver a comparar antes de registrar una decisión.

El servicio visual compara los píxeles con descripciones candidatas, no recibe
el título ni la descripción de la incidencia. La fusión combina distribuciones
normalizadas; los porcentajes se interpretan como scores relativos, no como
confianza calibrada ni exactitud. El modelo CLIP se incluye como prototipo de
investigación de curso, no para gestionar incidencias reales sin evaluación de
dominio. La ficha oficial advierte limitaciones y uso no recomendado en producción.

## 6. Trazabilidad de las ejecuciones (solo implementación)

Cada comparación genera un identificador de lote común y cuatro registros en
`clasificaciones`, conservando los anteriores de la segunda unidad.
Las filas guardan modalidad, versión/modelo, fecha, entrada, salida, configuración,
tiempo y error cuando corresponda. Para imagen se registra ID, tipo y SHA-256
de la evidencia, no el archivo binario. También se registra el hash de las
etiquetas, revisión del modelo, pesos de fusión y decisión humana en la auditoría.

Consulta de lectura desde MySQL:

```sql
SELECT lote, modalidad, modelo, tiempo_ms, fecha, salida, error, decision
FROM clasificaciones WHERE incidencia_id = 4 ORDER BY id;
```

Sustituye 4 por el ID real de tu nuevo reporte. No se insertan resultados inventados.

## 7. Verificación técnica (no sustituye Parte B)

Desde la carpeta del proyecto:

```powershell
php tests/unitarias.php
php tests/multimodal.php
python tests/ia_visual_tecnica.py
```

Para verificar una inferencia real tras instalar el modelo, desde ia_visual:

```powershell
.\.venv\Scripts\python.exe servidor.py --offline --imagen "C:\ruta\foto.jpg"
```

La salida incluye scores por clase, hash de la imagen y revisión del modelo.
En el entorno de construcción se verificó el procesamiento de fotografías y
la correspondencia de etiquetas mediante pruebas Python, pero no existía PHP,
MySQL ni PyTorch/Transformers instalados ni acceso al repositorio de los pesos.
Queda por ejecutar la prueba real de CLIP y la integración PHP/MySQL en
una instalación de demostración con los requisitos anteriores.
Los resultados experimentales preliminares de B se encuentran en investigacion/resultados/. Identifican a la visión auxiliar y no se atribuyen a CLIP; la paridad PHP y la ejecución de CLIP en B quedan pendientes.

## 8. Archivos de la parte A

- app/multimodal.php: normalización, validación de la respuesta visual, fusión.
- app/evaluacion.php: agrupamiento, persistencia y revisión de las modalidades.
- app/acciones.php, public/index.php: integración con el flujo existente.
- ia_visual/: servicio local CLIP, catálogo de etiquetas, dependencias y arranque.
- sql/migracion_u3_ia.sql: actualización de la BD existente.
- sql/smartcampus_ai_avance3.sql: instalador completo para una base nueva.
- tests/multimodal.php, tests/ia_visual_tecnica.py: pruebas técnicas nuevas.

El README y las pruebas de este módulo no reemplazan los documentos, experimentos
ni sustentación de la tercera unidad. Se conserva `sql/smartcampus_ai_avance2.sql`
como referencia, no debe usarse como instalador de esta versión nueva.
