# SmartCampus AI · Universidad Nacional del Santa · Grupo 06
## Instalación local en Windows
Usa PHP 8.2 o superior con PDO MySQL, mbstring, OpenSSL, fileinfo, XML, ctype y tokenizer. Activa MySQL en XAMPP. En php.ini establece upload_max_filesize=5M y post_max_size=10M para admitir fotos de hasta 4 MB. El ZIP incluye vendor y composer.lock. Para una copia de Git, ejecuta composer install con Composer 2.

1. Descomprime el proyecto fuera de htdocs, por ejemplo en C:\Campus. Entra en la carpeta que contiene artisan.
2. Si ya tienes la base U3, conserva su nombre y contenido. Para ver fotos anteriores, apunta SMARTCAMPUS_STORAGE en .env al directorio privado anterior, por ejemplo "C:/CampusAnterior/storage". Si solo tienes U2, respalda la base y las fotos y revisa sql/migracion_u3_ia.sql en una copia antes de actualizar. Es el script original.
3. Para una instalación nueva, importa sql/smartcampus_ai_avance3.sql en phpMyAdmin una sola vez si no existe smartcampus_ai_avance2. Alternativa para una base vacía de otro nombre: selecciona esa base, importa esquema_u3.sql y después datos_demostracion.sql. Nunca importes ambos procedimientos sobre la misma base. No se requiere artisan migrate.
4. Abre iniciar.cmd o ejecuta en PowerShell, solo en el primer inicio:
   
       Copy-Item .env.example .env
       php artisan key:generate
       notepad .env

   Ajusta DB_HOST, DB_PORT, DB_DATABASE, DB_USERNAME y DB_PASSWORD. Después ejecuta php artisan serve y abre http://127.0.0.1:8000. Conserva APP_KEY para futuros inicios. Si PHP no está en PATH, agrega C:\xampp\php a la variable PATH.
5. Para la comparación visual abre otra terminal en la misma carpeta con Python 3.11 o 3.12. La primera instalación requiere internet.

       py -m venv .venv
       .\.venv\Scripts\python.exe -m pip install -r investigacion/requirements.txt
       .\.venv\Scripts\python.exe ia_visual/servidor.py --modelo auxiliar

   Espera el mensaje de servicio listo en 8092. Bayes y las reglas funcionan en PHP. La imagen y la fusión requieren el servicio Python. El modo auxiliar usa regresión logística y las ilustraciones sintéticas del estudio. No se incluyen pesos de CLIP.

## Demostración
Solo para la base de demostración, usa Campus12345 con estudiante@campus.test, supervisor@campus.test, tecnico@campus.test o admin@campus.test. No uses esas cuentas en un servidor público. Registra una incidencia con una imagen de investigacion/dataset/imagenes. Como supervisor pásala a evaluación, compara los métodos y revisa el resultado. Asigna un técnico y confirma la prioridad. El técnico inicia la atención y guarda la solución. El supervisor cierra el caso. El autor consulta el historial.

## Arquitectura y pruebas
Laravel 12 inicia en public/index.php. routes/web.php dirige las solicitudes a CampusController. Los diez modelos están en app/Models. Eloquent interviene en la sesión, los catálogos y las incidencias. Las operaciones transaccionales y de informes conservan consultas preparadas PDO sobre la conexión de Laravel. app/acciones.php reúne las reglas del negocio. resources/views contiene las plantillas Blade y app/vistas.php conserva ayudantes de presentación. Se mantienen enlaces index.php?p=... para compatibilidad. La sesión y la caché se guardan en archivos. Las variables de la IA están en config/campus.php.

Ejecuta php artisan route:list y php tests/unitarias.php. Con la web y el servicio visual en ejecución, en una base descartable con datos demo, instala requests con pip y ejecuta python tests/integracion.py. Esta prueba crea registros y modifica datos de demostración. Si repites inmediatamente, respeta el límite de acceso y espera un minuto. Para repetir las métricas desde las predicciones guardadas ejecuta python ../../04_Evidencias/verificar_metricas_D.py investigacion desde esta carpeta. Para repetir el entrenamiento consulta investigacion/README.md.

## Servidor
Publica solo public/ como raíz web. Mantén .env y storage privados, concede escritura a storage y bootstrap/cache y usa APP_ENV=production, APP_DEBUG=false, APP_URL con HTTPS y SESSION_SECURE_COOKIE=true. Mantén el servicio visual local o privado. No compartas claves ni adjuntes tu .env. Configura las credenciales reales fuera del repositorio.
