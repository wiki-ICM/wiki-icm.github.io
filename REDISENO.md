# Mantenimiento del rediseño

MkDocs Material sigue generando el sitio. Las plantillas de `overrides/` definen
el encabezado, la ruta de navegación y el pie. `docs/extra.css` define ambos temas
y los componentes. Inter se sirve localmente desde `docs/assets/fonts/`, junto
con su licencia OFL; no requiere peticiones a Google Fonts al navegar.

## Cómo actualizar el material curricular

- `hooks/curriculum.yml` registra las asignaturas de cada plan por semestre
  (`semesters`), con identificadores internos al plan. Las prácticas estivales
  se agrupan por año en `summer` y las opciones de orientación documentadas
  se separan en `orientations`. `references` recoge destinos de la tabla de
  convalidaciones que no tienen casilla propia en el PDF de la malla 2021.
- Las URL de Drive se mantienen una sola vez en `docs/`. Para vincular material,
  usa una referencia `archivo.md#Nombre exacto`, p. ej.
  `a121.md#Cálculo I`. Con `equivalent` se referencia el ID de la asignatura 2021
  que la tabla vincula directamente. El material propio, si existe, tiene
  prioridad. Las asignaturas sin recurso siguen apareciendo en su semestre.
- `reuse` permite compartir material de 2021 por decisión editorial sin
  declarar una convalidación; `link_equivalent: false` conserva una equivalencia
  sin reutilizar su enlace. `view` controla qué años y bloques se muestran.
- Las rutas `a2/` a `a6/` conservan el material histórico. La búsqueda indexa
  las páginas de las mallas en lugar de duplicar esas vistas de archivo.
- Las rutas de electivos siguen bajo `electivos/`. Las categorías sin registros
  muestran un aviso. `aportes.md` se conserva, sin accesos en la interfaz.

Consulta [la revisión curricular](REVISION-CURRICULAR.md) para ver las fuentes,
los criterios y las equivalencias que reutilizan material.

## Cómo ampliar Material complementario

El catálogo se edita en `hooks/complementary.yml`. MkDocs genera el directorio en
`/ot/` y una página en `/ot/<identificador>/` por cada carrera con material.
No es necesario crear páginas Markdown ni editar estilos o JavaScript.

- **Asignatura:** añade un elemento a la lista del área correspondiente con
  `name` y `drive`. Por ejemplo, esta es la entrada existente de Geometría:

  ```yaml
  Geometría:
    - name: Geometría Diferencial
      drive: https://drive.google.com/drive/folders/18W9pyTceZlfPXgtQafo_bP7yR-biq1wZ?usp=sharing
  ```

  Conserva el nombre y la URL verificados del curso que vayas a añadir; no
  dupliques esta entrada. Los contadores se actualizan en la compilación.
- **Área:** añade una clave debajo de `areas` (por ejemplo, `Probabilidad: []`).
  No aparece hasta que tenga una asignatura con enlace.
- **Carrera:** añade una clave de primer nivel con un identificador nuevo
  (letras minúsculas, números y guiones), nombre, descripción y áreas:

  ```yaml
  ingenieria-civil-informatica:
    name: Ingeniería Civil Informática
    description: Material de Ingeniería Civil Informática.
    areas:
      Programación: []
  ```

  Esta plantilla no muestra ninguna tarjeta ni página mientras no tenga material.

Para previsualizar, usa `mkdocs serve`. Para compilar localmente sin reemplazar
el `site/` del repositorio, usa `mkdocs build --strict --site-dir` con una
ruta temporal. El plugin de tarjetas sociales usa `.cache/plugin/social` por
defecto; para preservar esa caché también, usa una copia de trabajo temporal o
configura `cache_dir` en una configuración local.
