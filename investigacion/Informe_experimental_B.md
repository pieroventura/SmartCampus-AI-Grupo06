# Informe de evaluación experimental preliminar — Parte B
**SmartCampus AI · Grupo 06 · Unidad III · Aplicaciones Distribuidas I**
**Estado:** resultados ejecutados con datos sintéticos; CLIP y la evaluación de campo pendientes.

## 1. Propósito y pregunta de investigación
Evaluar en un conjunto de casos emparejados la clasificación de categoría, subcategoría y prioridad por reglas, un clasificador Naive Bayes y modalidades de imagen y fusión. ¿Cuánto aporta la evidencia visual y el ajuste del modelo textual respecto de la línea base? El protocolo cumple la estructura de comparación y métricas indicada en la sección 5.4 del PDF del curso, pero no sustituye la ejecución pendiente de CLIP ni una validación con incidencias reales.

## 2. Procedencia y diseño de los datos
Se generaron 300 textos ficticios y 300 ilustraciones JPEG mediante un generador determinista (semilla 20261218). Las imágenes no son fotografías, no representan hechos observados ni contienen personas. Las referencias se establecieron mediante el diseño de escenarios, no por evaluadores humanos independientes. No hay resultados de encuestas ni entrevistas. Se conservan las 6 categorías, 15 subcategorías y 3 prioridades del catálogo U2. Hay 20 casos por subcategoría y 100 por prioridad. Las categorías de tres subcategorías tienen 60 casos y las de dos tienen 40, en lugar de forzar 50 por categoría.

| Partición | Casos | Proporción | Uso |
|---|---:|---:|---|
| Entrenamiento | 210 | 70 % | Ajuste de Bayes U3 y visión local auxiliar |
| Validación | 45 | 15 % | Elección del peso de fusión |
| Prueba | 45 | 15 % | Evaluación final; no usado para entrenar o seleccionar peso |

La partición textual se hizo por familia de escenario de cada combinación subcategoría/prioridad. Los casos de entrenamiento, validación y prueba tienen escenarios base distintos. Se verificaron los 300 hashes de JPEG únicos, los IDs únicos y la ausencia de familias textuales compartidas. En cada subcategoría hay 14 muestras de entrenamiento, 3 de validación y 3 de prueba; en validación y prueba, una de cada prioridad. Las clases de prioridad cuentan con 15 casos por conjunto de validación y prueba. Las ilustraciones visuales usan el mismo generador por clase en los tres conjuntos, con semillas, posición, iluminación y perturbaciones diferentes. Esto limita la independencia visual y eleva el riesgo de que un modelo aprenda el estilo de dibujo, en vez de reconocer objetos de campo. No se pueden extrapolar estos resultados a imágenes reales.

## 3. Métodos y procedimiento
- Reglas por palabras clave: mismas reglas y términos de gravedad del PHP original U2; no se optimizaron con prueba.
- Bayes U2: ajuste con los 45 textos originales de piloto.csv; multinomial, Laplace α=1, errores por empate se abstienen.
- Bayes U3: mismo algoritmo con 210 textos nuevos de entrenamiento, no incorpora validación/prueba. Se añade entrenamiento_u3.csv a la aplicación y se activa la versión bayes-2. Los dos modelos se evaluaron con una réplica independiente Python; verificar paridad con PHP real mediante comprobar_paridad.py.
- Visión local auxiliar: características RGB espaciales, histogramas de color y gradiente orientado, escalado y regresión logística multinomial (C=0.1) ajustada con las 210 ilustraciones. Solo consume píxeles; no recibe etiquetas ni nombres de archivo como variables. No es el CLIP de la aplicación.
- Fusión local: pesos de las distribuciones de Bayes U3 y visión auxiliar. Se compararon pesos textuales 0, 0.25, 0.50, 0.75, 1 usando solo validación y la media de F1 macro de categoría y prioridad. El seleccionado fue 0.50; se congeló antes de prueba.
- CLIP y Bayes+CLIP: corresponden a la IA visual y multimodal de Parte A. El mismo código ClipVision y sus etiquetas fijas se invocarán con evaluar_clip.cmd. No se ejecutaron por falta de las dependencias y pesos oficiales. No se atribuyen a CLIP las métricas de la visión auxiliar. El peso local no valida el peso del CLIP.

## 4. Indicadores y cálculo
Accuracy = aciertos/n; Precision = VP/(VP+FP); Recall = VP/(VP+FN); F1 = 2·Precision·Recall/(Precision+Recall). Los agregados macro promedian las clases objetivo sin ponderar por frecuencia. Las abstenciones cuentan como errores y se muestran separadas en la matriz. Se registraron cobertura, número de prioridades altas subestimadas, tiempos por caso, mediana y P95. La fusión suma el tiempo de inferencia de texto e imagen más el tiempo de combinar scores; no incluye carga inicial, red, navegador ni MySQL. Las mediciones temporales corresponden al equipo de ejecución y no garantizan latencia en XAMPP.

## 5. Resultados observados
Todas las filas corresponden a 45 casos de prueba nuevos e idénticos para cada método. Los porcentajes se redondean a una cifra y los F1 a tres. Las métricas completas por clase, predicciones y matrices están en resultados/ (CSV).

| Método | Variable | Aciertos | Accuracy | Precision macro | Recall macro | F1 macro |
|---|---|---:|---:|---:|---:|---:|
| Reglas | subcategoria | 13/45 | 28.9% | 0.567 | 0.289 | 0.358 |
| Reglas | categoria | 13/45 | 28.9% | 0.767 | 0.315 | 0.429 |
| Reglas | prioridad | 22/45 | 48.9% | 0.798 | 0.489 | 0.440 |
| Naive Bayes U2 (45) | subcategoria | 9/45 | 20.0% | 0.231 | 0.200 | 0.167 |
| Naive Bayes U2 (45) | categoria | 12/45 | 26.7% | 0.256 | 0.296 | 0.219 |
| Naive Bayes U2 (45) | prioridad | 18/45 | 40.0% | 0.325 | 0.400 | 0.312 |
| Naive Bayes U3 (210) | subcategoria | 12/45 | 26.7% | 0.339 | 0.267 | 0.274 |
| Naive Bayes U3 (210) | categoria | 16/45 | 35.6% | 0.344 | 0.343 | 0.337 |
| Naive Bayes U3 (210) | prioridad | 31/45 | 68.9% | 0.681 | 0.689 | 0.662 |
| Visión local auxiliar | subcategoria | 41/45 | 91.1% | 0.940 | 0.911 | 0.911 |
| Visión local auxiliar | categoria | 42/45 | 93.3% | 0.940 | 0.935 | 0.933 |
| Visión local auxiliar | prioridad | 16/45 | 35.6% | 0.369 | 0.356 | 0.353 |
| Fusión Bayes + visión local | subcategoria | 38/45 | 84.4% | 0.901 | 0.844 | 0.843 |
| Fusión Bayes + visión local | categoria | 39/45 | 86.7% | 0.896 | 0.870 | 0.869 |
| Fusión Bayes + visión local | prioridad | 29/45 | 64.4% | 0.644 | 0.644 | 0.635 |

### 5.1 Tiempo, cobertura y prioridad alta

| Método | Mediana ms | P95 ms | Abstenciones de categoría | Altas subestimadas |
|---|---:|---:|---:|---:|
| Reglas | 0.024 | 0.070 | 30/45 | 12/15 |
| Naive Bayes U2 (45) | 0.075 | 0.168 | 0/45 | 10/15 |
| Naive Bayes U3 (210) | 0.240 | 0.372 | 0/45 | 1/15 |
| Visión local auxiliar | 3.233 | 4.046 | 0/45 | 10/15 |
| Fusión Bayes + visión local | 3.473 | 4.283 | 0/45 | 4/15 |

**CLIP y fusión Bayes+CLIP:** sin mediciones. No se reportan porcentajes, tiempos ni matrices hasta ejecutar el script con los pesos reales.

## 6. Interpretación
El reentrenamiento de Bayes mejoró la exactitud de categoría (12/45 a 16/45) y prioridad (18/45 a 31/45) frente a Bayes U2. El F1 macro de prioridad mejoró de 0.312 a 0.662 y la subestimación de prioridades altas bajó de 10/15 a 1/15. Sin embargo, Bayes U3 tiene F1 macro de categoría 0.337, menor a las reglas (0.429); las reglas se abstuvieron en 30/45 categorías, por lo que su cobertura es limitada y su Precision macro no basta para juzgar utilidad. Esto evidencia dificultad al generalizar vocabulario y escenarios distintos.
La visión auxiliar acertó 42/45 categorías y 41/45 subcategorías en el conjunto de ilustraciones sintéticas, pero solo 16/45 prioridades. El diseño compartido de los dibujos probablemente favorece el reconocimiento de la clase de objeto. La prioridad requiere contexto, por ejemplo la existencia de otra alternativa o el impacto de una falla durante una evaluación.
La fusión auxiliar obtuvo 39/45 categorías y 29/45 prioridades. Frente a Bayes U3 mejora la categoría (F1 0.337 a 0.869) pero empeora la prioridad (0.662 a 0.635) y subestima cuatro prioridades altas, frente a una de Bayes U3. Frente a visión auxiliar, la fusión mejora la prioridad pero reduce la categoría. No existe superioridad universal y se mantiene la revisión humana.

## 7. Hipótesis (coherentes con el informe U2)
H1: el modelo textual supera a reglas en F1 macro tanto de categoría como de prioridad. En prueba la condición conjunta no se cumple: Bayes U3 supera a reglas en prioridad, no en categoría. No se sostiene H1 con esta muestra.
H2: el modelo multimodal supera al textual en ambos indicadores. La hipótesis formal de Bayes+CLIP no puede contrastarse todavía porque CLIP no se ejecutó. En la comparación auxiliar de Bayes+visión local tampoco se cumple la superioridad conjunta: mejora categoría, pero disminuye prioridad.
Se incluye contraste de McNemar exacto exploratorio para aciertos pareados, con las discordancias y p-valor en comparaciones_pareadas.csv. Los p-valores no prueban efectos en población real: las observaciones son sintéticas, comparten un proceso de generación, n=45 y se evalúan varias comparaciones sin corrección de multiplicidad. Se interpretan descriptivamente.

## 8. Amenazas a la validez y ética
- Las ilustraciones son simples y no fotorrealistas, con plantillas visuales reutilizadas. El desempeño de la visión local puede ser optimista. Se requiere validación externa con fotografías autorizadas y casos reales, escenarios visuales distintos, condiciones de luz y oclusiones.
- Los textos son sintéticos y fueron creados en un banco de escenarios; la separación de familias reduce, pero no elimina, el sesgo lingüístico. Las etiquetas se asignaron por diseño y no provienen de jueces independientes.
- La encuesta original está pendiente; no hay datos de campo ni respuestas fingidas. El objetivo de diagnóstico requiere participantes voluntarios y autorizados.
- CLIP no se ejecutó y no se ha comprobado el funcionamiento PHP/MySQL completo en este entorno. Parte A conserva la revisión humana y registra la configuración, huella y tiempos, pero la paridad PHP/Python aún requiere PHP instalado.

## 9. Conclusión y siguiente paso
Se cuenta con un protocolo reproducible, un dataset sintético etiquetado y una comparación preliminar ejecutada de cinco condiciones. El reentrenamiento textual aportó mejoras en prioridad y exactitud de categoría frente a U2; la imagen auxiliar resulta útil para reconocer objetos en las ilustraciones, pero no basta para estimar urgencia. La evaluación final del sistema debe ejecutar CLIP y Bayes+CLIP sobre las mismas particiones, aplicar la encuesta si corresponde y contrastar con imágenes de campo cuando sea posible. Doble clic a evaluar_clip.cmd automatiza 90 inferencias visuales, selección del peso en validación y todas las métricas en prueba. No se debe sustituir el resultado pendiente con las cifras del comparador auxiliar.

## 10. Reproducibilidad
Configuración, versiones y hashes: resultados/configuracion.json. Dataset: dataset/casos.csv, dataset/manifest.json, escenarios.json y generar_dataset.py. Predicciones y scores por caso, métricas, gráficos y matrices: resultados/. Archivo de entrenamiento del PHP: ../app/entrenamiento_u3.csv. Instrumento de diagnóstico sin aplicar: diagnostico/. Requisitos del curso: Trabajo_Producto_Aplicaciones_Distribuidas_I.pdf, secciones I, 5.2 y 5.4. Base del proyecto: ZIP de la Parte A y el informe SmartCampus AI Unidad II (protocolo de investigación).
