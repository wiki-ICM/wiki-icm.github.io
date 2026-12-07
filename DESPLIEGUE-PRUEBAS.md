# Publicación manual de Wiki-ICM en `/test/`

| Entorno | URL | Origen |
| --- | --- | --- |
| Producción | <https://wiki-icm.github.io/> | Se mantiene sin cambios en el repositorio original, con `main` como rama estable. |
| Pruebas | <https://wiki-icm.github.io/test/> | GitHub Pages de `wiki-ICM/test`, rama `gh-pages`, carpeta raíz. |
| Desarrollo | <http://localhost:8000/> | `mkdocs serve --dev-addr localhost:8000` en el repositorio original. |

El perfil `mkdocs.test.yml` hereda el sitio habitual y configura `site_url`
para `/test/`. Solo ese perfil muestra el aviso informativo y añade
`noindex` a cada página HTML. `noindex` es una indicación para buscadores,
no un control de acceso: la versión experimental será pública.

El repositorio `test` recibe únicamente el resultado de MkDocs, no otro
repositorio de fuentes ni copias del material en Drive. El proceso no utiliza
GitHub Actions, secretos de CI ni `mkdocs gh-deploy`.

## Preparar y revisar sin publicar

Con el entorno de `requirements.txt` activo (Python 3.12 o posterior):

```bash
python scripts/publicar-pruebas.py
```

Compila el estado local, incluidos los cambios sin commit, y deja el artefacto
en una carpeta temporal `.../test/`. El sitio y la caché del repositorio
original no se escriben. Para probar que los enlaces funcionan bajo `/test/`,
sirve **el directorio padre** del artefacto:

```bash
python -m http.server 8000 --bind localhost --directory /ruta/temporal/wiki-icm-pruebas-XXXX
```

Abre <http://localhost:8000/test/>. Este servidor es alternativo a
`mkdocs serve`; detén el otro proceso si el puerto 8000 ya está en uso.

## Primera publicación, solo después de autorización

1. Revisa y crea los commits de la versión a publicar en `ux/malla-prototipo`.
   Incluye el perfil, el script, `docs/`, los archivos fuente de `hooks/` y
   `overrides/` que correspondan. No añadas accidentalmente `site/`,
   `.cache/` ni `__pycache__/`. No hace falta hacer push de la rama fuente
   para publicar el artefacto.
2. Usa una cuenta de `gh` autorizada por la organización `wiki-ICM` y una
   identidad de Git configurada (`user.name` y `user.email`). Si `wiki-ICM/test`
   no existe, créalo **público y vacío**, sin README, licencia ni plantilla:

   ```bash
   gh repo create wiki-ICM/test --public --description "Archivos compilados de Wiki-ICM experimental"
   ```

   Si la consulta autenticada devuelve un repositorio ya existente, comprueba
   su propósito antes de usarlo. Git utiliza `gh auth git-credential` durante
   el envío; no se almacenan tokens en el código.
3. Desde `ux/malla-prototipo`, ejecuta:

   ```bash
   python scripts/publicar-pruebas.py --publicar
   ```

   `--publicar` compila exclusivamente el commit `HEAD`, incluso si hay otros
   cambios en el directorio de trabajo. Envía un commit de archivos generados
   solo a `wiki-ICM/test:gh-pages`.
4. En **`wiki-ICM/test` → Settings → Pages**, configura **Deploy from a
   branch** → **`gh-pages`** → **`/ (root)`**, si aún no está habilitado.
   No configures un dominio personalizado. Espera a que termine el build
   de Pages y revisa <https://wiki-icm.github.io/test/> y
   <https://wiki-icm.github.io/>. No abras ni edites Settings → Pages del
   repositorio original.

## Actualizaciones y protecciones

Tras uno o varios commits en `ux/malla-prototipo`, repite únicamente
`python scripts/publicar-pruebas.py --publicar`. No hace falta cambiar Pages.

- La publicación acepta solo `ux/malla-prototipo`, `auditoria/test` o `release/wiki-2.2` y exige
  que `origin` corresponda al repositorio original.
- El remoto y el destino son fijos: `https://github.com/wiki-ICM/test.git` y
  `refs/heads/gh-pages`. El envío se hace desde un repositorio Git temporal
  aislado de la configuración del origen, sin redirecciones ni `--force`.
- En la primera ejecución el destino debe estar vacío. En ejecuciones
  posteriores, la rama de destino debe contener el marcador creado por este
  script. `gh-pages` en `test` queda dedicada a los artefactos: los archivos
  que desaparezcan del build no se conservan en esa rama.
- El script valida las URL canónicas, el sitemap, el aviso y `noindex` antes
  de enviar. Rechaza artefactos con `CNAME` o configuración de workflows.
