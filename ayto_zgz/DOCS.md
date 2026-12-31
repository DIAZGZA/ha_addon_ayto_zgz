# Ayto Zaragoza (NO OFICIAL)

<p align="center"><img src="logo.png" alt="Ayto Zaragoza (no oficial)" width="520"></p>

> ⚠️ **Add-on NO OFICIAL.** No tiene ninguna relación con el Ayuntamiento de Zaragoza ni está respaldado por él. Únicamente consume sus **datos abiertos** públicos (portal de datos abiertos de `zaragoza.es`).

Panel para Home Assistant (ingress) que reúne en pestañas los datos de la ciudad:

| Pestaña | Qué muestra | En vivo | Tarifas |
|---|---|---|---|
| 🏊 **Piscinas** | Plazas libres por piscina municipal (aforo) | Solo en **temporada** (verano) | 💶 |
| 🚲 **Bizi** | Bicis y anclajes libres por estación (≈2 min) | ✅ | 💶 |
| 🅿️ **Aparcamientos** | Ubicación y horario de aparcamientos públicos | Ubicación (sin ocupación) | 💶 |
| 💧 **Calidad del agua** | Apta/no apta por depósito y red *(agua de consumo, no de piscinas)* | ✅ | — |
| 🏛️ **Museos** | Catálogo con horario y precio por ficha | — | 💶 |
| 🚊 **Tranvía** | Próximos tranvías por parada (min) | ✅ | 💶 |
| 🚌 **Autobús (urbano + interurbano)** | Buscador de paradas (nombre/calle/línea), líneas que sirven cada parada y tiempos cuando los hay. Interurbanos del Consorcio/CTAZ (postes `rural-…`) | ⚠️ tiempo real intermitente | 💶 |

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

## Atribución

Conforme a las condiciones de reutilización del Ayuntamiento, la fuente se cita con **texto** (no con el escudo ni el logotipo oficial): **«Fuente: Ayuntamiento de Zaragoza — Datos Abiertos»**, visible en el pie del panel.

## Privacidad

El add-on solo hace peticiones de lectura a los endpoints públicos de `zaragoza.es`. No envía datos personales a terceros.
