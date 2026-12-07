# GoatCounter en Wiki-ICM 2.3

La wiki sirve el [script oficial](https://gc.zgo.at/count.js) sin modificaciones
desde `docs/assets/javascripts/count.js` (licencia ISC indicada en el archivo).
SHA-256: `792b7abd26c1fb6ae62906833e09a301251e2641816e69e4f95aba518f3fe3f0`.
Para actualizarlo, sigue las [instrucciones oficiales](https://www.goatcounter.com/help/countjs-host),
comprueba el nuevo hash y repite las pruebas. La copia local no se actualiza sola.

- Solo se activa en `https://wiki-icm.github.io`, fuera de `/test/`. El perfil
  experimental excluye también el archivo.
- No usa cookies. Si el navegador indica Global Privacy Control o Do Not Track,
  no se carga el script. También se puede desactivar en ese navegador desde
  [la opción de GoatCounter](https://wiki-icm.github.io/#toggle-goatcounter);
  esta opción guarda la preferencia en almacenamiento local, no en una cookie.
- El destino sigue siendo `https://wiki-icm.goatcounter.com/count`. El script
  conserva el tratamiento de datos del proveedor (incluida la referencia y la
  consulta de la URL). Alojarlo localmente no aloja ni intermedia las estadísticas.
  Si un bloqueador impide el envío al destino, esa visita puede no contarse.

En DevTools → **Red**, filtra por `count`: `count.js` debe venir de
`wiki-icm.github.io`; `/count?...` es el envío separado a
`wiki-icm.goatcounter.com`. Si el primero está bloqueado, el segundo no se
inicia. Si el segundo está bloqueado, el script puede haber cargado sin que
se registre la visita. No se añade ningún proxy ni reintento propio.

## Validación previa al despliegue

Playwright, en Brave (motor Chromium 156), Firefox 159 y Chrome for Testing
149: una solicitud por carga completa, también al navegar a una malla o
recargar; cambiar solo el fragmento no cuenta otra vista. Sin cookies ni
errores de consola en el flujo normal. GPC y DNT impiden cargar el script;
la exclusión voluntaria de GoatCounter impide el envío. El perfil experimental
y una URL 404 bajo `/test/` no hicieron ninguna solicitud de analítica.

Se bloquearon por separado el script y el envío mediante reglas de red
controladas; no se probaron todas las extensiones ni listas de filtros.
El bloqueo deliberado puede aparecer en consola como `ERR_BLOCKED_BY_CLIENT`.
En el perfil de Brave sin ajustes no se pidió el script; con la señal de
privacidad desactivada para la prueba controlada se comprobó el flujo normal.

El script pesa 9.213 bytes (3.317 con gzip local), los mismos bytes que antes;
se sigue cargando de forma asíncrona. En siete cargas por variante con red
interceptada, la mediana del evento `load` CDN simulado → local fue 134 → 140 ms
en Brave, 186 → 185 ms en Firefox y 113 → 107 ms en Chrome. No se observó
una penalización consistente, y esta comparación no reproduce la latencia
de Internet ni permite garantizar los mismos tiempos en todos los equipos.
