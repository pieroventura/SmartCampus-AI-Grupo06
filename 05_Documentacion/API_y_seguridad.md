# Integración cliente–servidor, API y seguridad técnica

## 1. Arquitectura existente y adaptada

```
Navegador HTTPS
   | formularios, JSON por fetch, cookie HttpOnly + CSRF
   v
Laravel 12 -> CampusController -> app/acciones.php / app/evaluacion.php -> PDO (consultas preparadas)
   |                       |                                 |
   | vistas Blade            |                                 v
   |                       |                               MySQL
   |                       |                                 10 tablas InnoDB, trazas
   |                       +-- reglas y Bayes v2 local
   |                       +-- PHP HTTP 127.0.0.1:8091/clasificar (opcional)
   |                       +-- Python HTTP 127.0.0.1:8092/clasificar-imagen
   |                           o HTTPS autorizado, token y consentimiento
   +-- evidencia privada (PHP verifica rol e incidencia antes de servir)
```

Se conserva PHP sin framework y sin trasladar a Laravel por el criterio previo del proyecto. Separación por responsabilidades: entrada HTTP, validaciones/transacciones, datos PDO, vistas, modelos de IA. No se afirma que se use Laravel/MVC.

## 2. Interfaces HTTP públicas de aplicación

| Ruta | Método | Entrada | Autorización |
|---|---|---|---|
| /index.php?p=inicio, acceso, registro | GET | p | inicio/acceso públicos; registro configurable |
| /index.php?p=incidencias | GET | buscar, estado, categoria, pag | todos, alcance por rol |
| /index.php?p=nuevo, editar | GET | id para editar | reportante; edición solo propia y registrada |
| /index.php?p=detalle | GET | id | propietario, técnico asignado o gestor |
| /index.php?p=evidencia | GET/HEAD | id de evidencia | alcance de la incidencia, archivo privado |
| /index.php?p=api_subcategorias | GET | categoria | sesión válida; respuesta JSON |
| /index.php?p=estadisticas | GET | — | supervisor/administrador |
| /index.php?p=admin | GET | — | administrador |
| /index.php | POST | accion, csrf, campos de formulario | según acción y rol |

POST accede mediante formulario URL-encoded o multipart; enviar Accept: application/json para respuesta JSON. No es API REST generalizada, sino controlador HTTP del sitio y servicios JSON. El token CSRF se obtiene al cargar formulario en la sesión activa; no se hardcodea. Acciones comunes: acceso, registro, salir, crear, editar, eliminar, estado, catalogo, usuario, analizar, revisar. Validar parámetros antes de cambios. 'analizar' utiliza id e evidencia_id opcional y consentimiento_imagen=1 si se habilita servicio remoto; no permite URL libre. 'revisar' recibe id, ejecucion, decision y campos correctivos según decisión.

Ejemplo de éxito (formato ilustrativo, no una ejecución experimental):

```json
{"ok":true,"mensaje":"Mensaje de confirmación","redirect":"index.php?p=detalle&id=4"}
```

Ejemplo de error:

```json
{"ok":false,"mensaje":"Incidencia no encontrada."}
```

HTTP: 200 éxito JSON, 303 redirección formulario, 400 acción/método de servicio no válido, 401 inicio requerido/acceso no válido, 403 rol/CSRF, 404 recurso ajeno o inexistente, 409 duplicado/transición inválida, 422 datos inválidos, 429 rate limit, 500 error inesperado y 503 conexión/servicio no disponible. El acceso HTML a vistas privadas sin sesión puede redirigir al inicio de sesión; no confundir con JSON.

## 3. Servicio de texto

POST `http://127.0.0.1:8091/clasificar`, Content-Type: application/json, máximo 17000 bytes de texto. Solo accesible desde loopback. Request: `{"texto":"El foco del aula no enciende"}`. Response: JSON con `version`, `huella` y `prediccion` (categoría, subcategoría, prioridad; posible abstención). Versión y huella comprobadas en PHP. Scores normalizados se calculan con mismo Bayes y texto en PHP; no se inventan probabilidades de servicio. Códigos: 200, 400, 404, 422; caída de red produce traza con error.

## 4. Servicio de imagen

GET `/salud`: modelo, versión y disponibilidad cuando servidor iniciado. POST `/clasificar-imagen`, JSON `{"imagen_base64":"BASE64_DE_JPG_O_PNG"}`. Límite binario 4 MiB, validación de formato/tamaño/píxeles. Authorization: Bearer TOKEN si servidor tiene token configurado. Los ejemplos de URL y token son marcadores, no credenciales.

Response 200: `version`, `model`, `revision`, `image_sha256`, `label_sha256`, `device`, versión de librerías, `scores` con mapas sub (15 clases) y nivel (3). PHP exige clases exactas, scores finitos y normalizados, revisión del modelo, SHA de imagen y etiquetas. 403 token no válido; 404 ruta no válida; 413 solicitud demasiado grande; 422 entrada inválida; 503 error de inferencia. Ver evidencia real en CP16_ejecuciones.json. Los servicios predeterminados escuchan solo en loopback y no requieren credencial externa de IA. Para remoto se exige HTTPS, validación de certificado y hostname, token >=32, destino configurado, sin redirecciones, autorización explícita del supervisor. No se efectúa envío remoto por defecto. No se almacena token en trazas.

## 5. Matriz de controles y alcance de las pruebas

| Riesgo | Control aplicado | Evidencia |
|---|---|---|
| Inyección SQL | PDO preparados, emulación desactivada, tablas/roles permitidos, parámetros validados | CP09, CP10, unitarias |
| XSS | htmlspecialchars, CSP sin scripts externos, DOM seguro | SEG01 |
| CSRF | middleware CSRF de Laravel con campo csrf compatible | CP09, unitarias |
| IDOR | propietario/técnico asignado/gestor; alcance en SQL y evidencia | CP07, CP09 |
| Fuerza bruta | límite 5 intentos/min por cuenta+IP y 30/min por IP; archivo bloqueado persistente | SEG02 |
| Credenciales | password_hash/password_verify, mensaje genérico, config excluida de Git | CP01, SEG02 |
| Secuestro de sesión | regeneración en login, HttpOnly, SameSite Lax, Secure en HTTPS, caducidad, logout | CP04; verificar flag HTTPS en servidor |
| Carga de archivos | MIME real, tamaño, dimensiones, nombre aleatorio, no ruta del usuario, no symlinks | CP03, CP08, CP09 |
| Exposición de privados | raíz public, denegación Apache, no índices de directorios | SEG05 por docroot; comprobar Apache en hosting |
| Alteración del resultado IA | validación de modelo/revisión/huella/clases; trazas y revisión humana | CP11–16-AUX |
| Caídas de servicio | errores registrados, reintento y flujo manual, no respuesta fabricada | CP15, SEG04 |
| Envío a tercero | endpoint fijo admin; HTTPS válido, token, opt-in y consentimiento | SEG03 + pruebas de política (remoto no probado) |

## 6. Limitaciones conocidas / revisiones antes de producción

- Pruebas locales en MariaDB compatible, no motor Oracle MySQL ni servidor docente. Apache/HTTPS real, reverse proxy, configuración del hosting y acceso público requieren validación.
- Rate limit por IP usa el REMOTE_ADDR del servidor, sin confiar en X-Forwarded-For; en proxy configurar IP de origen de manera confiable. En múltiples instancias se requiere almacenamiento compartido o control en gateway. Revisar expiración/limpieza de archivos de control antes de una publicación prolongada.
- La traza incluye textos (pueden contener datos personales). Limitar acceso y retención; no subir fotos reales, JSON con datos particulares o backups a repositorios. Considerar encriptación de respaldos, revisión de EXIF/anonimización y política de consentimiento.
- No se realizó pentest exhaustivo ni pruebas masivas/concurrencia de producción. La inferencia síncrona tiene timeout; para alta carga considerar cola de trabajos y servicio más robusto.
- CLIP original no ejecutado aquí por falta de dependencias/pesos. LogReg auxiliar sintético permite comprobar integración real, no demuestra desempeño de CLIP ni generalización.
- El dataset B es sintético; no declarar encuesta real ni resultados humanos no obtenidos.
