# Matriz de cumplimiento de C — SmartCampus AI U3 Grupo 06

Fuente: PDF Trabajo Producto Aplicaciones Distribuidas I, apartado V (Semana 16), 5.1 y 5.3. La entrega A+B+C abarca código y evaluación técnica, no el informe final de D.

| Requisito aplicado a C | Evidencia y resultado |
|---|---|
| Aplicación funcional y persistencia extremo a extremo | CP01–CP07 y CP14 conformes. Capturas reales de panel, detalle y cierre. |
| Conexión BD, CRUD, relaciones y datos de prueba | Instalador y esquema/seed separados importados en MariaDB; CP10 y SQL independiente. |
| Actualización y migración | SQL defectuoso corregido; migración ejecutada dos veces con 3 incidencias, 3 historiales y 2 trazas históricas fixture conservadas. |
| ERD, claves, relaciones, diccionario | 10 tablas, 67 campos, 13 relaciones FK, ERD PNG/SVG/DOT y CSV. |
| Autenticación, roles, validaciones y tratamiento de errores | CP01, CP04, CP07–10, CP15, SEG01–05; pruebas unitarias. |
| API HTTP y gestión de secretos | Documentación API_y_seguridad.md, políticas del destino HTTPS y token; prueba local real, HTTPS remoto pendiente. |
| Función de IA real y trazas verificables | CP11–15 y CP16-AUX conformes; 4 modalidades reales del lote, tiempo, revisión humana. CLIP pendiente. |
| Reproducibilidad experimental | Archivos B conservados byte a byte; 270 predicciones de paridad reales. No se inventan evaluaciones humanas o métricas de CLIP. |
| Pruebas y evidencias demostrables | 15 CP originales + CP16-AUX + 5 SEG conformes; 1 caso pendiente (CP16-CLIP). Logs, HTML y capturas. |
| Configuración e instrucciones reproducibles | Guía para FileZilla/URL del profesor y XAMPP, preflight, servicios, respaldo y prueba CLI. Despliegue real docente no efectuado. |
| Repositorio versionado | Git local portable con snapshot A+B y commit C, sin credenciales reales; publicar remoto autorizado. |

## Cambios respecto a A+B

1. SQL: índice lote en tabla correcta; scripts limpios, migración idempotente; verificación de instalación.
2. Navegación: ruta inválida devuelve 404; fotografías protegidas y validadas; controles de sesión, límite de intentos, CSP/headers y registro configurable.
3. IA: modo auxiliar explícito identificado en la interfaz y las trazas; identidad y huellas obligatorias; control de destino remoto HTTPS y autorización del gestor, sin fallback ficticio.
4. Casos de prueba reales, preflight CLI y documentación técnica de despliegue, ERD/diccionario y repositorio portable.

## Pendientes externos / de D

- Ejecutar CLIP con dependencias y pesos reales (CP16-CLIP) y completar evaluación B para CLIP/fusión CLIP, además de encuesta humana si se requiere. No usar auxiliar como resultado de CLIP.
- Verificar MySQL exacto del profesor, Apache/HTTPS y servicios de IA en hosting y URL real. Subir únicamente con autorización y conservar la BD y fotos.
- Publicar repositorio Git/GitHub autorizado; no subir datos privados. Preparar informe técnico final, manual de usuario completo, artículo, presentación y evidencia de Turnitin auténtica en D.
- El PDF general menciona MVC/Laravel; se conservó PHP por archivos/capas según indicación previa del proyecto. Confirmar excepción docente.
