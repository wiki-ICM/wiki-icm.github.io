# Wiki-ICM

Repositorio estudiantil de Ingeniería Civil Matemática de la Universidad de
Concepción. El sitio usa MkDocs Material y GitHub Pages; el material académico
se enlaza desde Google Drive.

- **Versión estable:** [wiki-icm.github.io](https://wiki-icm.github.io/), con el
  código fuente en `main`.
- **Versión de pruebas:** [wiki-icm.github.io/test/](https://wiki-icm.github.io/test/),
  con el código fuente en `ux/malla-prototipo` y el perfil `mkdocs.test.yml`.

## Versiones

Las etiquetas identifican el código fuente exacto de cada versión estable.

| Versión | Código fuente | Artefacto de GitHub Pages | Descripción |
| --- | --- | --- | --- |
| `v2.2.1` | Etiqueta `v2.2.1` | `gh-pages` | Retira Electivos Libres y reubica Geometría Diferencial en Análisis Numérico y EDP. |
| `v2.2.0` | Etiqueta `v2.2.0` | `gh-pages` | Mejora la navegación móvil, incorpora Informática y optimiza la búsqueda y la carga inicial. Mantiene GA4 con consentimiento. |
| `v2.1.0` | Etiqueta `v2.1.0` | `gh-pages` | Analítica GA4 con consentimiento y medición de mallas y asignaturas. |
| `v2.0.0` | `8fe7c98` | `2caf314` | Rediseño visual y reorganización de la navegación curricular. |
| `v1.0.0` | `46c17ef` | `21db5ff` | Última versión estable antes del rediseño. |

## Respaldo y recuperación

`backup/estable-20261203` conserva las fuentes de `v1.0.0`.
`backup/pages-20261203` conserva el sitio estático de esa misma versión.
Para revisar las fuentes antiguas sin cambiar las ramas activas:

```bash
git worktree add --detach ../wiki-icm-v1 v1.0.0
```

Si es necesario restaurar producción, revisa el respaldo y publica su contenido
como un **nuevo commit encima de `gh-pages`**. Si también se revierte el código
fuente, incorpora los cambios en un commit nuevo de `main`. No muevas las
etiquetas, no reescribas el historial y no cambies el repositorio de pruebas.

## Desarrollo local

Con las dependencias de `requirements.txt` instaladas:

```bash
mkdocs serve --dev-addr localhost:8000
```

Consulta [Mantenimiento del rediseño](REDISENO.md) y el
[procedimiento de despliegue de pruebas](DESPLIEGUE-PRUEBAS.md).

## Analítica

MkDocs Material integra el flujo GA4 `G-XTW4HZ64XJ` sin un contenedor de
Google Tag Manager. Solo mide en producción tras aceptar las cookies de
analítica, y no envía términos de búsqueda ni URLs de Drive. Consulta
[configuración, validación e informes de GA4](ANALITICA.md).
