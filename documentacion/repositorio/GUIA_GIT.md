# Código versionado — entrega portable

`SmartCampus_U3_ABC.bundle` contiene el historial **local** de dos commits: snapshot del ZIP A+B aportado y actualización C. No es un repositorio remoto ni se atribuye el historial anterior a autores no comprobados. El bundle no incluye a sí mismo (para evitar una referencia circular).

Con Git instalado, descomprimir el ZIP y ejecutar desde una carpeta fuera del sitio publicado:

```bash
git clone /RUTA/SmartCampus_U3_ABC.bundle SmartCampus_AI_Grupo06
cd SmartCampus_AI_Grupo06
git log --oneline
git status
```

Para publicar, primero crear/elegir un repositorio autorizado (preferible privado para código académico y no incluir fotos/datos personales). Tras clonar, el remote origin apunta al bundle local. Cambiarlo a la URL del repo autorizado:

```bash
git remote set-url origin URL_REPOSITORIO_AUTORIZADO
git push -u origin main
```

No se ha ejecutado push. No añadir app/config.php, .env, contraseñas, claves, storage privado, respaldos ni pesos del modelo. Revisar git status antes de cada commit. El seed y las evidencias son de demostración/sintéticos.
