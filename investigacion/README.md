# SmartCampus AI · investigación y evaluación experimental (Parte B)

**Grupo 06 · Aplicaciones Distribuidas I · Unidad III.**

## Estado y alcance

- Dataset sintético: 300 casos etiquetados por diseño, con 300 ilustraciones procedurales originales. **No son fotografías ni observaciones reales.**
- Ajuste de Bayes U3: 210 textos; las 45 muestras de validación y 45 de prueba no fueron usadas en el entrenamiento. Se conserva el Bayes U2 (45 textos) como referencia.
- Experimento preliminar ejecutado: reglas, Bayes U2, Bayes U3, visión local (regresión logística sobre características de píxeles) y fusión local (Bayes U3 + visión local). Todos los resultados de esos métodos corresponden a inferencias ejecutadas, no a respuestas inventadas.
- Evaluación **CLIP de la Parte A**: preparada y pendiente de ejecutar por falta de pesos y dependencias en el entorno original de construcción. CLIP no se sustituyó en la aplicación. No hay métricas inventadas de CLIP ni de Bayes+CLIP.
- Encuesta de campo: se conserva el instrumento sin aplicar y la plantilla vacía.

## Estructura

| Carpeta / archivo | Uso |
|---|---|
| dataset/casos.csv | 300 filas, etiquetas de referencia, particiones, rutas y hashes |
| dataset/imagenes/ | 300 archivos JPEG sintéticos |
| dataset/manifest.json | Semilla, hashes y tamaños |
| dataset/muestra_ilustraciones.png | Muestra de 15 clases (no forma parte de los inputs) |
| escenarios.json | Banco reproducible de escenarios sintéticos |
| generar_dataset.py | Generación del dataset y exportación de 210 textos a app/entrenamiento_u3.csv |
| evaluar_experimento.py | Entrenamiento, evaluación, selección de pesos, trazas y gráficos |
| resultados/ | Resultados preliminares observados, métricas y gráficos |
| resultados_clip/ | Se crea cuando se ejecuta el CLIP real |
| Informe_experimental_B.md | Metodología, resultados y limitaciones |
| diagnostico/ | Instrumento de encuesta y plantilla sin respuestas |
| paridad_php.php / comprobar_paridad.py | Verificación de coincidencia del modelo PHP con la evaluación Python |

## Ver la evidencia sin repetir las pruebas

Abre resultados/metricas_prueba.csv en Excel (delimitador punto y coma) y resultados/graficos/. Consulta Informe_experimental_B.md para las interpretaciones.
No vuelvas a generar el dataset si deseas conservar exactamente los hashes originales.
La regeneración necesita las mismas versiones de Pillow/NumPy y puede cambiar los bytes entre plataformas (la semilla y los escenarios son reproducibles).

## Reproducir automáticamente (Windows, Python 3.11)

1. Doble clic a **reproducir_local.cmd** para repetir las cinco condiciones preliminares. Instala dependencias locales al iniciarse por primera vez.
2. Doble clic a **evaluar_clip.cmd** para ejecutar el modelo preentrenado exactamente igual al servicio de la Parte A, con sus etiquetas y revisión fija. Usa el entorno virtual de ia_visual/, por lo que aprovecha el modelo ya descargado. Si no está descargado, se necesitan internet y espacio suficiente para los pesos y dependencias (ver README principal). No se necesita iniciar Apache, MySQL ni registrar manualmente las 300 incidencias.
3. La consola muestra el progreso de los 90 casos (45 validación + 45 prueba). Solo al ejecutar el modelo se generan las métricas de CLIP. El script escribe la carpeta resultados_clip/ con predicciones reales, tiempos, matrices, scores, comparación, peso de fusión validado y un resumen automático de hipótesis en resumen_ejecucion_real.md.
4. En XAMPP, con PHP disponible en PATH, ejecuta **python comprobar_paridad.py** dentro de investigacion para comprobar las 270 salidas textuales PHP/Python.
   Si PHP no está en PATH, agrega C:\xampp\php temporalmente en PowerShell:
   
       $env:Path = "C:\xampp\php;" + $env:Path
       py -3.11 comprobar_paridad.py

Alternativa manual para CLIP desde investigacion, si el venv de A existe:

    ..\ia_visual\.venv\Scripts\python.exe -m pip install -r requirements.txt
    ..\ia_visual\.venv\Scripts\python.exe evaluar_experimento.py --clip --offline

Si el modelo aún no se encuentra en la caché, omite --offline y descarga el modelo oficial con internet. El script usa el mismo CLIP de Parte A, no un clasificador de reemplazo oculto.

## Aplicación PHP

El ZIP mantiene las funciones de Parte A. Bayes se ajusta con app/entrenamiento_u3.csv (solo 210 textos; método multinomial con suavizado Laplace). Cuando está presente, el modelo se identifica como bayes-2 y se registra su hash junto al del diccionario U2. Si se retira ese archivo, la aplicación puede volver a bayes-1 original. El archivo piloto.csv permanece intacto. El servicio visual sigue siendo CLIP; la regresión logística es únicamente comparador de investigación. El peso 50/50 de la aplicación permanece inicial hasta que se realice validación con CLIP. El peso validado para CLIP quedará en resultados_clip/configuracion.json, clave peso_validado.fusion_clip. Si se desea adoptarlo, configurar ia_peso_texto en app/config.php y registrar ese cambio.

No se necesita otra migración SQL si ya se aplicó la de la Parte A.
La documentación técnica general y el artículo científico final siguen fuera de este avance B. Los datos, predicciones y gráficos no demuestran rendimiento ante incidentes reales: falta evaluación externa con imágenes de campo autorizadas.
