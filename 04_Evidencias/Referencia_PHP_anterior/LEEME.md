# Evidencias ejecutadas — Unidad III, parte C

El 19/12/2026 se ejecutaron pruebas en una BD de demostración descartable, con PHP 8.4.28, servidor HTTP integrado para desarrollo, PDO y MariaDB 11.8.9 (InnoDB). No se accedió a la BD del docente. Los casos utilizan solicitudes HTTP reales, cookies de sesión, CSRF, fotos del dataset sintético y verificaciones SQL independientes.

## Archivos

- `ejecucion_real/CP_resultados.csv` y JSON: caso, estado, resultado esperado, observado y duración.
- `entorno.json`: versiones y fechas.
- `ejecucion.log`: salida de la suite.
- `CP16_ejecuciones.json`: cuatro trazas de BD obtenidas con visión auxiliar real; contiene datos sintéticos.
- `migracion.log`: instalación U2 en BD aislada, dos filas fixture explícitamente sintéticas, migración dos veces, conteos y modalidad/índice.
- `instalacion_completa.log`: importación SQL completa en una BD de demostración nueva.
- `verificacion_sql.log`: estructura, índice, estado de incidencias y trazas de IA por modalidad.
- `preflight.log`: CLI de verificación.
- `unitarias_php.log`, `multimodal_php.log`, `visual_tecnica.log`, `paridad_php_python.log`, `seguridad_visual.log`, `lint_php.log`: comprobaciones ejecutadas.
- `php_http.log` y logs de los servicios: códigos HTTP y arranque real.
- `respuestas_html/`: muestras del HTML servido por PHP, con CSRF redactado; no equivalen a capturas de pantalla y no son páginas autónomas (assets y evidencias requieren servidor activo).

Las contraseñas en la suite son solo las del seed público de demostración. Los logs no contienen contraseñas de servidor, tokens del servicio ni cookies. Las duraciones de CP miden la ejecución total del caso, no el rendimiento aislado de modelos. No se mezclan con las métricas científicas de B.

- `capturas_ui/`: cinco PNG reales de Chromium contra el servidor PHP (login, panel supervisor, comparación auxiliar, estadísticas, incidencia cerrada). `capturas_ui.log` confirma HTTP 200.
- `integridad_B.json`: huella ZIP original y comprobación byte a byte de los 345 archivos de investigación de B.

## CP-16: dos condiciones que no deben confundirse

CP-16-AUX usa un servicio Python real entrenado con 210 imágenes sintéticas y procesa una imagen JPEG real del dataset sintético. La suite comprueba la huella de los píxeles recibidos, la identidad del modelo, cuatro filas en el mismo lote, distribuciones y fórmula de fusión, revisión y persistencia. CP-16-CLIP queda pendiente; el modelo CLIP sigue como opción predeterminada. El modo auxiliar no es prueba de CLIP ni permiso para reemplazar su evaluación científica. Véase guía de despliegue sección 6.

## Repetición

Seguir `despliegue/GUIA_DESPLIEGUE.md`. Crear BD de pruebas nueva con el prefijo smartcampus_prueba_, importar schema y demo, definir entorno y ejecutar `tests/casos_u3.py --acepto-bd-prueba`. El runner no opera en URL pública. No ejecutar en la BD del profesor.

La suite CP-01 a CP-15 corresponde al plan de U2, adaptado a las tres modalidades de IA de U3. Hay casos adicionales de seguridad (SEG) y CP-16. La investigación B y sus métricas se mantienen separadas.
