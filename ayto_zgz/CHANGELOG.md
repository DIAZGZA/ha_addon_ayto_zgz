# Changelog

## 0.8.1

- **🔎 Buscador de parada con interurbano**: al buscar un **número de línea del Consorcio** (p. ej. `603`) ahora salen **todas sus paradas, ida y vuelta** (recorrido oficial del CTAZ); antes solo aparecían las urbanas de un sentido. También se pueden buscar paradas del Consorcio por **nombre o código** (p. ej. `70`, `Utebo`).
- Las paradas interurbanas indican que no tienen tiempo real público y remiten al horario del explorador por línea.

## 0.8.0

- **⏱️ Hora estimada de paso por parada** en las líneas interurbanas: al elegir un sentido, toca una salida de cabecera y el panel calcula la **hora aproximada en cada parada**, repartida por la **distancia** entre paradas (coordenadas oficiales) y anclada a la **duración real del trayecto** (origen→destino del sistema del Consorcio). Se indica "~HH:MM · en N min" por parada.
- Las próximas salidas son ahora seleccionables (se marca la de referencia).
- Es una **estimación** (reparto por distancia sobre el horario programado), no tiempo real.

## 0.7.0

- **🚍 Interurbano desde el sistema del Consorcio (CTAZ)**: el explorador de líneas interurbanas ahora usa la API del Consorcio, con el **recorrido oficial completo de paradas en orden** (nombre y código) y el **horario programado real** (próximas salidas de cabecera por sentido). Arregla las paradas que faltaban en la 603 (ahora 22/24) y añade el resto de líneas metropolitanas con datos (410, 501, 510, 602, 603, 610).
- Las líneas interurbanas sin recorrido cargado en el Consorcio muestran su **PDF oficial** como respaldo.
- Nota: el horario es **programado**, no tiempo real (el Consorcio no publica tiempo real abierto); para el detalle por tipo de día, el PDF oficial.

## 0.6.0

- **🕒 Todas las líneas interurbanas con su horario oficial**: al elegir cualquier interurbana (101, 102/103, 201, 501, 601, 602/612, 603/613, 604) el panel muestra su tarjeta de horario con enlace al **PDF oficial del Consorcio (CTAZ)**.
- Verificado que **no existe GTFS ni API pública del metropolitano** (el NAP del Ministerio solo publica el urbano, el tranvía y los regionales largos de Aragón; las líneas 60x solo están en PDF). Por eso el horario de las interurbanas se apoya en el PDF oficial.
- La **603/613** mantiene, además del PDF, las **próximas salidas calculadas** por sentido y tipo de día. El resto de líneas puede añadir ese cálculo bajo petición.

## 0.5.0

- **🕒 Horarios programados de interurbanos** en el explorador de línea: como el Consorcio (CTAZ) **no publica API de tiempo real** (solo su app y PDFs), al elegir una línea interurbana se muestran las **próximas salidas programadas** por sentido (desde cabecera), con el tipo de día (laborables/sábados/domingos y festivos), la frecuencia y enlace al **PDF oficial**. Primera línea cargada: **603/613 (Zaragoza–Casetas–Sobradiel)**.
- Las paradas interurbanas ya no intentan tiempo real (no existe público); indican que se usen los horarios.
- Nota: es horario **programado**, no tiempo real; los festivos siguen el horario de domingo.

## 0.4.0

- **🚌 Explorador de transporte por línea** en la pestaña Autobús: elige **tipo** (🏙️ urbano / 🚍 interurbano del Consorcio), selecciona la **línea** en un desplegable (59 urbanas + 21 recorridos interurbanos), elige el **sentido** (ida/vuelta, por su destino) y recorre las **paradas en orden**; toca una parada para ver sus **tiempos**. Se mantiene el buscador de parada y las paradas configuradas.
- Fuente: `linea-autobus` (líneas y paradas, con el poste real de cada parada) + `poste-autobus` (tiempos).

## 0.3.0

- **🚦 Tráfico**: nueva pestaña con las incidencias en vía pública (cortes y obras que afectan a la circulación): calle, motivo, tramo, tipo y fecha de fin.
- **🌫️ Calidad del aire**: nueva pestaña con las 8 estaciones de medición y sus últimos valores diarios (NO₂, O₃, PM10, PM2.5, NO, SO₂, CO…) en µg/m³, además de zona y nivel de tráfico de cada estación.
- **💧 Calidad del agua**: ahora cada depósito es pulsable y muestra **los valores de la muestra** (boletín): microbiológicos (E. coli, enterococo), químicos (trihalometanos, nitratos…) e indicadores (cloro, pH, conductividad…), con su valor, unidad y límite legal.
- **Nuevo logo e icono**: Basílica del Pilar con el **río Ebro** en su base y un **león de bronce** (adaptado de una escultura, duotono dorado con su detalle). Arte propio; se mantiene el aviso **NO OFICIAL** y la atribución de texto (sin escudo ni logotipo oficial).

## 0.2.0

- **Autobús urbano e interurbano** (Consorcio/CTAZ) en la pestaña Transporte: buscador de paradas por nombre, calle o línea (p. ej. «603» o «Navarra»), con las líneas que sirven cada parada y los tiempos cuando el feed municipal los ofrece. Las paradas interurbanas usan id `rural-…`.
- Opción `bus_postes` (varias paradas fijas, p. ej. `rural-220, tuzsa-1246`) en vez de `bus_poste`.
- **Atribución de texto** obligatoria en el pie del panel: «Fuente: Ayuntamiento de Zaragoza — Datos Abiertos» (no se usa el escudo ni el logotipo oficial, conforme a las condiciones de reutilización).
- Logo con **león** estilizado junto a la Basílica del Pilar (arte propio).

## 0.1.0

- Primera versión. Add-on **NO OFICIAL** con panel (ingress) de datos abiertos del Ayuntamiento de Zaragoza.
- Pestañas: 🏊 Piscinas (aforo, en temporada), 🚲 Bizi (bicis/anclajes en vivo), 🅿️ Aparcamientos, 💧 Calidad del agua, 🏛️ Museos (horario y precio), 🚊 Tranvía (próximos pasos), 🚌 Bus (tiempos por poste).
- Enlaces a tarifas oficiales en las secciones que las tienen (💶).
- Backend que consulta las APIs en el servidor (sin CORS) con caché configurable.
- Icono y logo con la silueta de la Basílica del Pilar y aviso **NO OFICIAL**.
