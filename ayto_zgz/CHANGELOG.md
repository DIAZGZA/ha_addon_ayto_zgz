# Changelog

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
