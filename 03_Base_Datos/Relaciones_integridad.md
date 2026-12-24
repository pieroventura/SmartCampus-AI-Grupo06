# Base de datos final — Unidad III, parte C

ERD editable: `ERD_SmartCampus_U3.dot`. Visualización: SVG (escalable) y PNG. Diccionario completo: CSV UTF-8 con separador coma; abrir en Excel importándolo como UTF-8. Estos archivos derivan de `sql/esquema_u3.sql`; regenerar mediante `python tools/generar_diccionario.py` y Graphviz. Las letras PK y FK indican claves primarias y foráneas; ? identifica campos que admiten NULL. El DDL es la fuente definitiva de tipos, índices y CHECK.

## Integridad referencial y cardinalidad

| Padre | Hijo | FK | Relación |
|---|---|---|---|
| roles | usuarios | rol_id | 1 : 0..N |
| categorias | subcategorias | categoria_id | 1 : 0..N |
| usuarios | incidencias | usuario_id | 1 : 0..N |
| ubicaciones | incidencias | ubicacion_id | 1 : 0..N |
| categorias | incidencias | categoria_id | 1 : 0..N |
| subcategorias | incidencias | categoria_id + subcategoria_id | 0..1 : 0..N |
| usuarios | incidencias | tecnico_id | 0..1 : 0..N |
| incidencias | evidencias | incidencia_id | 1 : 0..N |
| incidencias | clasificaciones | incidencia_id | 1 : 0..N |
| usuarios | clasificaciones | supervisor_id | 0..1 : 0..N |
| incidencias | historial_estados | incidencia_id | 1 : 0..N |
| usuarios | historial_estados | usuario_id | 1 : 0..N |
| usuarios | auditorias | usuario_id | 1 : 0..N |

## Reglas de datos

- InnoDB y utf8mb4; identificadores BIGINT UNSIGNED autoincrementales. Las FKs no aplican borrado en cascada.
- Una subcategoría pertenece a su categoría. La FK compuesta evita introducir una subcategoría incompatible, incluso si se evita el formulario.
- El correo es único; contraseña almacenada como hash. El rol del técnico se verifica en PHP antes de asignarlo.
- `historial_estados` registra alta y cambios; CHECK evita repetir el mismo estado en un evento. La secuencia completa y el permiso del actor se garantizan en PHP y transacciones.
- `clasificaciones` almacena una fila por método; un lote nuevo agrupa reglas, texto, imagen y multimodal. Lotes históricos U2 conservan NULL; modalidad histórica se completa en migración.
- CHECK impide almacenar simultáneamente una salida y un error o una revisión incompleta. El código bloquea revisiones duplicadas y conserva la auditoría.
- `auditorias.registro_id` es referencia lógica polimórfica, no FK.
- Los JSON no almacenan binarios de fotografías ni tokens secretos. Las fotografías se guardan en almacenamiento privado, referenciadas por un nombre aleatorio y, en trazas de IA, SHA-256.
- Índice `idx_clasificaciones_lote(incidencia_id,lote,id)`; índices sobre estado, fecha y técnico. El índice de lote no pertenece a historial_estados.
- Los cambios de estado y evidencia se realizan mediante transacciones PHP/SQL y limpieza compensatoria del archivo si falla la operación. El respaldo debe incluir imágenes y BD.
