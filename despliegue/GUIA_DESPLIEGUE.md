# SmartCampus AI — Guía reproducible de instalación y actualización U3 C

## 1. Qué se necesita y qué se entrega

- PHP 8.1 o posterior, extensiones PDO MySQL, fileinfo, session, openssl y JSON; `allow_url_fopen=On` para comunicación HTTP.
- MySQL 8.0.16+ (CHECK efectivo) o MariaDB 10.6+. Se ejecutó C con PHP 8.4.28 y MariaDB 11.8.9; validar también el motor exacto del docente.
- Apache 2.4 con PHP, HTTPS en publicación, o un servidor equivalente configurado con raíz pública.
- Para CLIP: Python 3.11, dependencias en `ia_visual/requirements.txt`, CPU o GPU y pesos del modelo fijado. Para el comparador auxiliar: entorno de `investigacion/requirements.txt`. Son dos modos distintos.
- Configuración privada y almacenamiento de fotografías escribible, idealmente fuera de la raíz pública. PHP 4 MiB de archivo y post_max_size de al menos 8 MiB.
- La arquitectura PHP por archivos/capas se mantiene por la indicación del proyecto (sin Laravel/MVC); el PDF genérico menciona Laravel/MVC. Confirmar excepción docente en sustentación.

## 2. Servidor del profesor (FileZilla, URL y BD existente)

**No importar el instalador completo sobre la base del profesor.** No usar cuentas de demostración en esa base ni sobrescribir contraseñas/configuración existentes.

1. Solicitar al administrador respaldo SQL (consistente) y de las fotografías. Confirmar servidor, BD, usuario, versión MySQL/MariaDB, raíz pública, disponibilidad de CLI/Python y HTTPS. No publicar credenciales.
2. Ejecutar `sql/verificar_u3.sql` en la BD existente (la consulta a modalidad fallará hasta aplicar la migración si aún es U2). Confirmar las diez tablas y obtener respaldo. Si faltan tablas, detenerse y reparar con administrador.
3. Administrador con privilegios DDL ejecuta `sql/migracion_u3_ia.sql` **dentro de la BD correcta**. Es repetible, mantiene IDs/datos y agrega modalidad/lote/índice si faltan. Los DDL hacen commit implícito: respaldo previo obligatorio. Ejecutar nuevamente `sql/verificar_u3.sql`.
4. Extraer ZIP localmente. Subir el proyecto con FileZilla por SFTP/FTPS, conservando la configuración privada `app/config.php` anterior y las fotos existentes. No subir un ZIP a una carpeta pública sin extraerlo. No sobrescribir `storage` anterior. Verificar que FileZilla transfiera archivos ocultos como `.htaccess`.
5. **Preferido:** configurar DocumentRoot del sitio o subdominio apuntando exclusivamente a `SmartCampus_PHP_MySQL/public`. La URL será `https://SERVIDOR/RUTA/` según el alojamiento (no inventamos dirección). Por ej. si el profesor crea un subdominio con esa raíz, el enlace termina en /.
6. Si hosting compartido solo ofrece carpeta bajo public_html, subir el proyecto completo como subcarpeta **solo con Apache 2.4 y AllowOverride habilitado** (Options, FileInfo, AuthConfig). La entrada raíz remite a public/. Abrir `https://SERVIDOR/RUTA/SmartCampus_PHP_MySQL/public/`. Verificar que las carpetas app, sql, storage, ia_visual, tests, investigacion, documentacion, despliegue y tools devuelvan 403/404 si se piden directamente. Si devuelven 200, suspender publicación y configurar raíz pública/denegaciones.
7. Copiar `app/config.ejemplo.php` a `app/config.php` **solo si no existe**. Completar DB con las credenciales suministradas por el profesor, no con las de demostración. Configurar cookie segura y storage privado. Activar registro público solo si fue autorizado.
8. Dar permisos al usuario de PHP sobre almacenamiento (directorios 0750 o más restrictivos y archivos 0640 o más restrictivos); no usar 777. El usuario de BD de aplicación requiere SELECT/INSERT/UPDATE/DELETE, no CREATE/DROP/ALTER.
9. Si hay CLI del alojamiento, `php tools/verificar_instalacion.php` desde la raíz del proyecto. Si no hay CLI, hacer comprobaciones con la URL y verificación SQL mediante el administrador. Iniciar sesión con una cuenta autorizada; consultar un caso y hacer pruebas en una BD de pruebas, no introducir datos ficticios en producción.
10. Completar configuración de IA según sección 5. No habrá visión si ningún proceso real está disponible. La URL del docente no se ha probado desde este entorno.

## 3. Instalación de desarrollo local en Windows (XAMPP)

1. Extraer `SmartCampus_PHP_MySQL` en `C:\xampp\htdocs\` (o directorio elegido). Iniciar Apache/MySQL.
2. Para base **nueva exclusivamente de demostración**, importar `sql/smartcampus_ai_avance3.sql` en MySQL. El script usa el nombre `smartcampus_ai_avance2` por compatibilidad. No ejecutar sobre una BD anterior.
3. Alternativa para una BD vacía con nombre autorizado: seleccionar esa BD, importar `sql/esquema_u3.sql`, y después **una sola vez** `sql/datos_demostracion.sql` (pruebas) o `sql/datos_catalogo.sql` (sin cuentas demo; ajustar ambientes de ejemplo). No importar ambos seeds.
4. Guardar config local. En Windows con PowerShell usar:

    ```powershell
    Copy-Item app/config.ejemplo.php app/config.php
    # Editar config.php privadamente o definir las variables en el entorno:
    $env:SMARTCAMPUS_DB_HOST = "127.0.0.1"
    $env:SMARTCAMPUS_DB_PORT = "3306"
    $env:SMARTCAMPUS_DB_NAME = "smartcampus_ai_avance2"
    $env:SMARTCAMPUS_DB_USER = "root"
    # No utilizar root sin contraseña fuera del entorno local.
    C:\xampp\php\php.exe tools/verificar_instalacion.php
    ```

    Para Apache XAMPP, las variables de una consola no se heredan automáticamente: usar config.php privado o configurar el entorno del proceso Apache y reiniciarlo.
5. Acceder a `http://localhost/SmartCampus_PHP_MySQL/public/`. Alternativa para desarrollo con CLI desde raíz: `php -d upload_max_filesize=4M -d post_max_size=8M -S 127.0.0.1:8000 -t public`, URL `http://127.0.0.1:8000/`. No usar servidor integrado PHP para publicación.
6. Cuentas demo únicamente para seed de demostración: estudiante@campus.test, docente@campus.test, administrativo@campus.test, tecnico@campus.test, tecnico2@campus.test, supervisor@campus.test, admin@campus.test; todas contraseña pública de demostración `Campus12345`. No mezclar con BD de producción.

Si se usó catálogo sin demo, crear administrador inicial en CLI exclusivamente: definir temporalmente `SMARTCAMPUS_ADMIN_PASSWORD` con contraseña fuerte; ejecutar `php tools/crear_admin.php --correo=CORREO --nombre="Nombre autorizado" --confirmar` y retirar variable de contraseña. El script no imprime contraseña. Después crear usuarios desde el módulo de administración.

## 4. Variables y decisiones de configuración

| Variable | Valor por defecto | Propósito |
|---|---|---|
| SMARTCAMPUS_DB_HOST | localhost | servidor SQL |
| SMARTCAMPUS_DB_PORT | 3306 | puerto |
| SMARTCAMPUS_DB_NAME | smartcampus_ai_avance2 | base seleccionada |
| SMARTCAMPUS_DB_USER | root | reemplazar al publicar |
| SMARTCAMPUS_DB_PASSWORD | vacío | secreto privado |
| SMARTCAMPUS_STORAGE | storage/ del proyecto | configurar ruta fuera de docroot |
| SMARTCAMPUS_REGISTRO_ABIERTO | 1 | 0 desactiva auto-registro |
| SMARTCAMPUS_COOKIE_SEGURA | 0 | 1 en HTTPS |
| SMARTCAMPUS_IA_HTTP | 0 | 1: Bayes por servicio loopback 8091; 0 PHP local real |
| SMARTCAMPUS_VISION_MODELO | clip | auxiliar solo demostración experimental |
| SMARTCAMPUS_VISION_URL | http://127.0.0.1:8092/clasificar-imagen | endpoint administrado |
| SMARTCAMPUS_VISION_TOKEN | vacío | secreto común PHP/Python, >=32 caracteres URL-safe si se usa; obligatorio remoto |
| SMARTCAMPUS_VISION_REMOTA | 0 | 1 solo para HTTPS autorizado |

config.php local sobreescribe los defaults; también permite definir `ia_peso_texto` (0–1; valor 0.5 preservado), `ia_visual_timeout` (5–90 s), `sesion_inactividad_seg` (1800 s) y `sesion_maxima_seg` (43200 s). No confiar seguridad a variables provenientes del navegador.

## 5. Servicios IA reales

**Texto:** el modo predeterminado ejecuta Bayes v2 en PHP; no requiere API externa. Para comunicación distribuida textual iniciar en CLI desde raíz:

```bash
php -S 127.0.0.1:8091 app/servicio.php
```

Configurar `SMARTCAMPUS_IA_HTTP=1` en PHP web. Servicio solo loopback, no hacerlo públicamente accesible. Si se detiene, la comparación registra el error y permite el flujo manual (sin falsificar IA).

**CLIP (modo oficial de A):** en consola desde raíz, Python 3.11:

```bash
python -m venv ia_visual/.venv
# Linux: source ia_visual/.venv/bin/activate
# Windows: ia_visual\.venv\Scripts\activate
python -m pip install -r ia_visual/requirements.txt
python ia_visual/servidor.py --modelo clip --descargar
python ia_visual/servidor.py --modelo clip --offline
```

En Windows también está `ia_visual/iniciar_vision.cmd`. Primera descarga requiere internet y espacio de pesos/dependencias. Se fija la revisión del modelo; no se envían fotos a Hugging Face. `GET http://127.0.0.1:8092/salud` debe indicar CLIP; confirmar prueba CP-16 real. Si faltan dependencias o pesos, **no hay sustitución automática**.

**Auxiliar de B (no CLIP):** modelo real LogReg de píxeles/HOG entrenado sobre las 210 ilustraciones sintéticas de B. Solo para reproducir la prueba CP-16-AUX y explorar el flujo, no evidencia de precisión CLIP ni validez en fotos reales.

```bash
python -m venv investigacion/.venv
# Activar entorno como arriba
python -m pip install -r investigacion/requirements.txt
python ia_visual/servidor.py --modelo auxiliar
```

Ajustar `SMARTCAMPUS_VISION_MODELO=auxiliar` en proceso PHP **y** seleccionar --modelo auxiliar en Python. El servicio usa las imágenes/datos B y comprueba huellas; mantener archivos intactos. Para volver al modo oficial cambiar ambos a clip.

**Si el servidor del docente no soporta Python:** alojar el servicio Python en un servidor de confianza autorizado, con HTTPS y token compartido, o usar solo texto/manual hasta contar con el servicio. No usar localhost del estudiante desde PHP del profesor; loopback es el servidor PHP. No exponer Python ni el servidor de desarrollo a internet. Asegurar HTTPS válido por proxy inverso; ejemplos `vision-nginx.conf.example` y `smartcampus-vision.service.example`. Configurar PHP con URL HTTPS exacta terminada en /clasificar-imagen, token, opt-in remoto y confirmación de gestor por cada foto. Solo fotos autorizadas; repositorio sin tokens. No se probó transporte HTTPS remoto en vivo.

## 6. Reproducción de pruebas C (BD de pruebas descartable)

Nunca ejecutar sobre la BD docente. Crear explícitamente `smartcampus_prueba_c` vacía, seleccionar esa base e importar esquema + datos_demostracion. Crear directorios de storage y sesiones separados de datos reales. Configurar variables DB, storage, `SMARTCAMPUS_PRUEBAS=1`, `SMARTCAMPUS_IA_HTTP=1`, visión auxiliar (o clip si pesos disponibles), token aleatorio >=32 y `PHP_PATH` si PHP no está en PATH. El verificador de SQL de pruebas exige nombre de BD `smartcampus_prueba_*` y solo SELECT. La suite crea casos reales, no los borra; recrear una BD de prueba vacía por ejecución.

En una consola iniciar:

```bash
php -d upload_max_filesize=4M -d post_max_size=8M -S 127.0.0.1:8000 -t public
```

En otra, mismo entorno de variables, dependencias Python y acceso a DB:

```bash
php tools/verificar_instalacion.php
php tests/unitarias.php
php tests/multimodal.php
php tests/seguridad_visual.php
python tests/ia_visual_tecnica.py
python investigacion/comprobar_paridad.py
python tests/casos_u3.py --acepto-bd-prueba --visual auxiliar --salida documentacion/C_Pruebas/repeticion
# Con dependencias y pesos CLIP instalados, configurar SMARTCAMPUS_VISION_MODELO=clip y ejecutar:
# python tests/casos_u3.py --acepto-bd-prueba --visual clip --salida documentacion/C_Pruebas/repeticion_clip
```

La suite arranca/detiene los servicios de prueba en 8091 y 8092, que deben estar libres. No publicar los puertos. Para repetir experimentar B, usar sus guías originales. No ajustar parámetros sobre el conjunto test. Resultados reales archivados en `documentacion/C_Pruebas/ejecucion_real/`.

## 7. Respaldo y reversión

Con autorización del administrador y en consola segura, ejemplo:

```bash
mysqldump --single-transaction -h HOST -u USUARIO -p BASE > respaldo_smartcampus.sql
# Copiar almacenamiento privado y carpeta/config previa de forma segura.
# Restaurar primero en base AISLADA, vacía y autorizada:
mysql -h HOST -u USUARIO -p BASE_RESTAURACION < respaldo_smartcampus.sql
```

No guardar backup, fotos reales o secretos en docroot ni Git. Verificar conteos y lectura de evidencias antes de publicar/restaurar. Ante un defecto, retirar nueva versión, restaurar carpeta anterior y revisar compatibilidad; no eliminar columnas migradas ni restaurar sobre producción sin decisión del administrador y ventana de mantenimiento.
