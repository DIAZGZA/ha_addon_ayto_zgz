# Ayto Zaragoza (NO OFICIAL)

<p align="center"><img src="logo.png" alt="Ayto Zaragoza (no oficial)" width="520"></p>

> ⚠️ **Add-on NO OFICIAL.** No tiene ninguna relación con el Ayuntamiento de Zaragoza ni está respaldado por él. Únicamente consume sus **datos abiertos** públicos (portal de datos abiertos de `zaragoza.es`).

Panel para Home Assistant (ingress) que reúne en pestañas los datos de la ciudad:

| Pestaña | Qué muestra | En vivo | Tarifas |
|---|---|---|---|
| 🏊 **Piscinas** | Plazas libres por piscina municipal (aforo) | Solo en **temporada** (verano) | 💶 |
| 🚲 **Bizi** | Bicis y anclajes libres por estación (≈2 min) | ✅ | 💶 |
| 🅿️ **Aparcamientos** | Ubicación y horario de aparcamientos públicos | Ubicación (sin ocupación) | 💶 |
| 💧 **Calidad del agua** | Apta/no apta por depósito y red; **toca un depósito** para ver los valores de la muestra (E. coli, cloro, pH, trihalometanos…) con su límite legal *(agua de consumo, no de piscinas)* | ✅ | — |
| 🏛️ **Museos** | Catálogo con horario y precio por ficha | — | 💶 |
| 🚊 **Tranvía** | Próximos tranvías por parada (min) | ✅ | 💶 |
| 🚌 **Autobús (urbano + interurbano)** | **Explorador por línea**: tipo → línea → sentido → paradas → tiempos. **Urbano**: tiempo real por parada. **Interurbano (CTAZ)**: no hay API de tiempo real pública → se muestran **horarios programados** (próximas salidas por sentido + PDF oficial). Además, buscador de paradas | Urbano ✅ · Interurbano = horario programado | 💶 |
| 🚦 **Tráfico** | Incidencias en vía pública (cortes y obras): calle, motivo, tramo y fecha de fin | ✅ | — |
| 🌫️ **Calidad del aire** | 8 estaciones con sus últimos valores diarios (NO₂, O₃, PM10, PM2.5, NO, SO₂, CO…) en µg/m³ | ✅ (media diaria, con ligero retardo) | — |

## Configuración

| Opción | Descripción |
|---|---|
| `bus_postes` | Paradas fijas separadas por comas, con prefijo: `rural-220` (interurbano) o `tuzsa-1246` (urbano). Opcional (también se buscan en el panel). |
| `cache_segundos` | Segundos de caché de las respuestas (15–3600). Por defecto 90. |

## Notas sobre los datos

- Las **tarifas** no vienen en la API: cada sección con importes enlaza a la **página oficial** (botón 💶).
- El **aforo de piscinas** solo tiene datos cuando están abiertas (temporada de verano).
- La **API de tiempos de bus** del Ayuntamiento es intermitente (a veces responde «Parámetros incorrectos»).
- La **calidad del agua** se refiere al agua de consumo (depósitos y red municipal), **no** al agua de las piscinas.
- La **calidad del aire** se publica como media diaria con un ligero retardo, por lo que se muestra el último día disponible (no es el valor de la hora actual). El índice oficial se consulta en la web del Ayuntamiento.
- Los **autobuses interurbanos** (Consorcio/CTAZ) **no tienen tiempo real público** (solo la app oficial CTAZ-tiempos). Se muestran **horarios programados** transcritos de los PDF oficiales del Consorcio; pueden cambiar cuando el Consorcio actualiza sus horarios. Los festivos siguen el horario de domingo.

## Atribución

Conforme a las condiciones de reutilización del Ayuntamiento, la fuente se cita con **texto** (no con el escudo ni el logotipo oficial): **«Fuente: Ayuntamiento de Zaragoza — Datos Abiertos»**, visible en el pie del panel.

## Privacidad

El add-on solo hace peticiones de lectura a los endpoints públicos de `zaragoza.es`. No envía datos personales a terceros.
