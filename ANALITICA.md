# Google Analytics 4 (v2.1)

`mkdocs.yml` configura la integración y el consentimiento nativos de Material
para el flujo `G-XTW4HZ64XJ`, sin un contenedor de Google Tag Manager. La
plantilla del proveedor envía una sola visita por página, también con navegación
instantánea; cambiar de año dentro de una malla no suma otra visita. El perfil
`mkdocs.test.yml` no contiene la integración y el navegador solo permite
medir en `https://wiki-icm.github.io`, fuera de `/test/`.

Rechazar impide cargar la etiqueta de Google. Para activarla después, abre
**Preferencias de cookies**, marca **Google Analytics** y pulsa **Aceptar**.
GA4 usa identificadores seudónimos de
cookies tras la aceptación. Wiki-ICM no envía nombres de estudiantes, correos,
IDs de usuario, términos de búsqueda, URLs de Drive, ni consultas o fragmentos
de las URLs de la wiki.

| Evento | Qué mide | Parámetros propios |
| --- | --- | --- |
| `page_view` | Visita a una página | — |
| `curriculum_view` | Visita a una malla | `curriculum_plan` (`2021` o `2025`) |
| `curriculum_year_select` | Clic explícito en el selector de año | `curriculum_plan`, `curriculum_year` (año de carrera) |
| `drive_click` | Clic hacia Google Drive, no lectura o descarga del material | `course_id` y, cuando corresponda, `curriculum_plan`, `curriculum_year` |

Los enlaces de las mallas reutilizan los IDs de `hooks/curriculum.yml`; el
archivo y el catálogo de electivos reutilizan el ID si son la fuente de material
de una malla. Para las demás asignaturas se usa un identificador derivado de su
nombre. Los IDs de las mallas son internos a cada plan: usa también
`curriculum_plan` si el mismo ID representa cursos distintos.

### Antes de desplegar

1. En **Administrar → Flujos de datos → Web** del flujo indicado, desactiva
   **Medición mejorada**. Así GA4 no duplica las vistas mediante el historial ni
   recopila automáticamente búsquedas, URLs de salida u otros detalles. No
   habilites Google Signals ni la recopilación de datos proporcionados por los
   usuarios. Revisa también **Etiqueta de Google → Configurar ajustes de la
   etiqueta → Mostrar todo → Permitir funciones de datos proporcionados por
   los usuarios**: es un ajuste distinto al de la propiedad.
2. En **Administrar → Definiciones personalizadas** crea tres dimensiones
   de alcance **Evento**, con los parámetros exactos `course_id`,
   `curriculum_plan` y `curriculum_year`. No son retroactivas.
3. Compila ambos perfiles sin publicar. En DevTools → **Red**, verifica que en
   localhost y `/test/` no haya solicitudes `gtag/js` ni `g/collect`, incluso
   después de interactuar. Para probar la rama de producción sin enviar datos
   reales, usa un navegador de prueba que sirva el artefacto bajo el origen de
   producción mediante interceptación de solicitudes, e intercepta también
   `gtag/js` y `g/collect`. Tras rechazar no debe cargarse la etiqueta. Tras
   aceptar, verifica en `window.dataLayer` un `page_view` por página,
   `curriculum_view` al abrir una malla, `curriculum_year_select` al pulsar un
   año sin otro `page_view`, y un solo `drive_click` por clic. Repite con
   `navigation.instant` habilitado en una copia temporal de la configuración.

### Verificar y consultar los datos

Una vez autorizado el despliegue, conecta [Tag Assistant](https://tagassistant.google.com/)
al sitio de producción para activar la depuración. Acepta la analítica, cambia
de página, abre una malla, selecciona un año y pulsa una asignatura. En
**Administrar → DebugView** comprueba los eventos y sus parámetros; en
**Informes → Tiempo real** comprueba que lleguen al flujo correcto. Los
informes y dimensiones personalizadas pueden tardar entre 24 y 48 horas.

Para comparar asignaturas, crea una exploración de **Formato libre** con
`course_id` en filas, **Número de eventos** en valores y un filtro
**Nombre de evento = `drive_click`**. Ordena de mayor a menor y, si quieres
separar mallas o años, añade `curriculum_plan` o `curriculum_year`. El
resultado mide clics al material, no estudiantes únicos ni actividad en Drive.

Los informes estándar de GA4 muestran las visitas en **Páginas y pantallas**,
usuarios activos de 1, 7 y 30 días en **Vista general de la interacción**,
usuarios nuevos y recurrentes en **Retención**, y móvil frente a computador
por **Categoría de dispositivo** en **Tecnología**.
