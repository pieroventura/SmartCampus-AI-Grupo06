# SmartCampus AI — Grupo 06 — Unidad III, partes A, B y C

Proyecto de Aplicaciones Distribuidas I. Aplicación PHP + MySQL/MariaDB de registro, seguimiento, asignación, atención y cierre de incidencias de campus. Conserva el diseño y arquitectura del ZIP A+B (sin Laravel por la indicación previa del proyecto).

## Entrega y navegación

- **A – IA:** Bayes multinomial real (texto), reglas como línea base y CLIP zero-shot para visión; fusión tardía de scores y revisión humana. CLIP es el modo visual predeterminado y depende de pesos/dependencias reales.
- **B – investigación:** 300 pares sintéticos, 210/45/45 para entrenamiento/validación/prueba; Bayes v2 entrenado con 210 textos, comparador de visión auxiliar real LogReg + HOG y fusión experimental, resultados y scripts originales en `investigacion/`. No atribuir los resultados de visión auxiliar a CLIP.
- **C – aplicación, pruebas, seguridad y despliegue:** SQL corregido, migración no destructiva repetible, controles adicionales de seguridad, guía de instalación, ERD y diccionario, API documentada, pruebas HTTP–SQL reales y repositorio local transportable. El modo visual auxiliar está explícitamente disponible para verificar integración con B, sin reemplazo automático de CLIP.
- **D no incluido:** informe técnico final, manual ilustrado de usuario completo, artículo/manuscrito, presentación y sustentación formal corresponden al siguiente trabajo.

## Comenzar

1. Lee [GUIA_DESPLIEGUE.md](despliegue/GUIA_DESPLIEGUE.md), que cubre FileZilla + URL del docente, XAMPP local, instalación de prueba, Python, variables, respaldo y recuperación.
2. Si la BD ya existe (U2/U3), **primero respaldo** y solicitar al administrador la migración `sql/migracion_u3_ia.sql`. No ejecutar instalación completa sobre una BD existente. Conservar `app/config.php` privado y fotos de storage.
3. Para una BD nueva de demostración, importar `sql/smartcampus_ai_avance3.sql` en MySQL/MariaDB. Para una BD vacía con nombre ya asignado, usar `sql/esquema_u3.sql` y un único seed: `datos_demostracion.sql` o `datos_catalogo.sql`.
4. Configurar PHP, PDO MySQL, fileinfo, OpenSSL, session, JSON. Configuración de ejemplo en `app/config.ejemplo.php`; archivo privado `app/config.php` excluido de Git. Para probar CLI `php tools/verificar_instalacion.php`.
5. Abrir URL de servidor con DocumentRoot apuntando a `public/`. Para prueba local rápida: `php -d upload_max_filesize=4M -d post_max_size=8M -S 127.0.0.1:8000 -t public`; navegar a http://127.0.0.1:8000/. No utilizar el servidor integrado PHP en producción. La guía explica alternativa para hosting compartido seguro.
6. Para visión CLIP, instalar `ia_visual/requirements.txt`, preparar pesos con `python ia_visual/servidor.py --modelo clip --descargar` e iniciar con `--modelo clip --offline`. Si se requiere el modo auxiliar etiquetado, instalar requisitos B e iniciar con `--modelo auxiliar`, configurar también PHP en modo auxiliar. La visión no se ejecutará sin el servicio; la comparación registra errores, sin fingir resultados.

### Cuentas de demostración

Solo en BD local/demo creada a partir del seed. Contraseña demo común: `Campus12345`.

| Perfil | Correo |
|---|---|
| Estudiante | estudiante@campus.test |
| Docente | docente@campus.test |
| Administrativo | administrativo@campus.test |
| Técnico | tecnico@campus.test |
| Segundo técnico | tecnico2@campus.test |
| Supervisor | supervisor@campus.test |
| Administrador | admin@campus.test |

**No utilizar estas cuentas en producción.** No se incluyen credenciales del docente, configuración privada, pesos CLIP, tokens ni fotografías particulares.

## Tecnologías y modelos

- PHP 8.1+, PDO MySQL con consultas preparadas, Apache 2.4, MySQL 8.0.16+ o MariaDB 10.6+.
- Python 3.11 recomendado; servicio CLIP mediante PyTorch/Transformers, Hugging Face `openai/clip-vit-base-patch32` revisión fija `3d74acf9a28c67741b2f4f2ea7635f0aaf6f0268`, etiquetas en inglés, inferencia local. Preparación del modelo requiere internet o caché; las fotos no se envían al proveedor de pesos.
- Texto: Bayes multinomial v2 con 15 subcategorías y 3 prioridades. Opcionalmente servicio real HTTP local 8091. Reglas v1 comparativas.
- Fusión ponderada (peso inicial texto=0.5; imagen=0.5): distribución por tarea; propuesta revisable por gestor. No garantía de validez en datos reales, ni equivalencia entre modelos.
- Visión auxiliar explícita: LogReg + HOG/píxeles, 210 imágenes sintéticas, documentación B. No sustituye el modelo CLIP ni su evaluación.
- No se necesita clave API de OpenAI, Gemini ni IA comercial. Token de servicio visual administrado opcional local, obligatorio remoto.

## Documentación técnica de C

| Archivo/carpeta | Contenido |
|---|---|
| `documentacion/C_Pruebas/LEEME.md` | procedimiento, entorno, evidencia real y alcance |
| `documentacion/C_Pruebas/ejecucion_real/` | CP, SQL, HTML, salidas de test, trazas de modelos y logs |
| `documentacion/BD/` | ERD DOT, SVG, PNG; diccionario CSV, relaciones e integridad |
| `documentacion/API_y_seguridad.md` | arquitectura, rutas, HTTP JSON, permisos, privacidad y seguridad |
| `despliegue/` | instalación, actualización, variables, servicios y ejemplos HTTPS |
| `tools/` | preflight CLI, alta admin inicial y generador de ERD/diccionario |
| `tests/` | pruebas unitarias, integración, seguridad, suite CP, capturas reales opcionales |
| `sql/` | SQL limpio, seeds separados, migración, verificación |
| `investigacion/` | investigación B y reproducibilidad de métricas |
| `documentacion/repositorio/` | bundle Git y guía de publicación |

## Resultados y límites de C

La suite se ejecutó en PHP 8.4.28 y MariaDB 11.8.9, con HTTP real, storage privado y base de prueba independiente. CP-01 a CP-15 conformes, CP-16-AUX conforme, cinco SEG conformes. CP-16-CLIP pendiente. Además: 26 unitarias PHP, 8 técnicas de fusión, 8 validaciones Python visuales, 10 pruebas política de destino y 270 predicciones PHP/Python coincidentes. No se probó Oracle MySQL exacto, HTTPS externo vivo o URL del profesor; completar demostración autorizada y despliegue. No se inventaron datos reales, encuestas ni métricas CLIP. La guía incluye los pasos pendientes y no presenta una auditoría de seguridad exhaustiva.

## Versionado

El repositorio Git portable conserva el snapshot del ZIP A+B como baseline y el avance C. No se afirma que se haya publicado a un remoto. Restaurar y publicar de forma autorizada siguiendo la guía del repositorio. No subir los secretos o configuraciones locales, datos de alumnos ni almacenamiento privado.
