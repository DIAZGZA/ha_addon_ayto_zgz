<p align="center"><img src="ayto_zgz/logo.png" alt="Ayto Zaragoza (no oficial)" width="720"></p>

<p align="center">
<b>🇪🇸 Español</b> ·
<a href="#-english">🇬🇧 English</a> ·
<a href="#-français">🇫🇷 Français</a> ·
<a href="#-italiano">🇮🇹 Italiano</a> ·
<a href="#-deutsch">🇩🇪 Deutsch</a> ·
<a href="#-português">🇵🇹 Português</a>
</p>

# Ayto Zaragoza · Home Assistant (NO OFICIAL)

> ⚠️ **Add-on NO OFICIAL.** Sin relación con el Ayuntamiento de Zaragoza ni respaldo por su parte. Solo usa sus **datos abiertos** públicos.
> *Fuente: Ayuntamiento de Zaragoza — Datos Abiertos ([zaragoza.es](https://www.zaragoza.es/sede/portal/datos-abiertos/)).*

Panel (ingress) que reúne en pestañas los datos de la ciudad de Zaragoza en Home Assistant.

[![Añadir repositorio a Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository=https://github.com/DIAZGZA/ha_addon_ayto_zgz)

## ✨ Qué incluye

| Pestaña | Datos | En vivo | Tarifas |
|---|---|:--:|:--:|
| 🏊 **Piscinas** | Plazas libres por piscina (aforo) | Solo en temporada | 💶 |
| 🚲 **Bizi** | Bicis y anclajes libres por estación | ✅ | 💶 |
| 🅿️ **Aparcamientos** | Ubicación y horario | — | 💶 |
| 💧 **Calidad del agua** | Apta/no apta por depósito; **toca** para ver los valores de la muestra (E. coli, cloro, pH, trihalometanos… con límite legal) | ✅ | — |
| 🏛️ **Museos** | Catálogo con horario y precio | — | 💶 |
| 🚊 **Tranvía** | Próximos pasos por parada | ✅ | 💶 |
| 🚌 **Autobús (urbano + interurbano)** | Explorador por línea → sentido → parada. Urbano: paradas y **tiempo real** (Ayto). Interurbano: **recorrido oficial de paradas + horario programado** (próximas salidas) del **Consorcio (CTAZ)**, con PDF oficial de respaldo | Urbano ✅ · Interurbano recorrido+horario | 💶 |
| 🚦 **Tráfico** | Incidencias en vía pública (cortes, obras): calle, motivo, tramo y fin | ✅ | — |
| 🌫️ **Calidad del aire** | 8 estaciones con NO₂, O₃, PM10, PM2.5, NO, SO₂, CO… (µg/m³) | ✅ | — |

## 🛠️ Instalación

1. Pulsa el botón de arriba (o **Ajustes → Complementos → Tienda → ⋮ → Repositorios** y pega `https://github.com/DIAZGZA/ha_addon_ayto_zgz`).
2. Instala **Ayto Zaragoza**, arráncalo y abre su panel (icono en la barra lateral).

## ⚙️ Opciones

- `bus_postes`: paradas fijas separadas por comas, con prefijo `rural-…` (interurbano) o `tuzsa-…` (urbano). Opcional.
- `cache_segundos`: caché de las respuestas (15–3600, por defecto 90).

## 📝 Notas

- Las **tarifas** no vienen en la API: cada sección enlaza a la **fuente oficial** (💶).
- El **aforo de piscinas** solo tiene datos en temporada; la **API de tiempos de bus** es intermitente; los **interurbanos** no publican tiempo real (se muestran paradas, líneas y enlace a horarios del Consorcio).

---

## 🇬🇧 English

> ⚠️ **UNOFFICIAL add-on.** Not affiliated with nor endorsed by the Zaragoza City Council. It only uses its public **open data**. *Source: Ayuntamiento de Zaragoza — Open Data.*

Ingress panel bringing Zaragoza city data into Home Assistant: 🏊 Pools (occupancy, in season), 🚲 Bizi bikes (live), 🅿️ Car parks, 💧 Water quality, 🏛️ Museums (hours & price), 🚊 Tram (next arrivals), 🚌 Bus — urban & **interurban** (Consorcio/CTAZ) stop search, 🚦 Traffic incidents, 🌫️ Air quality (NO₂, O₃, PM…). Fares link to the official source (💶). Install via the button above or add the repo URL in the add-on Store.

## 🇫🇷 Français

> ⚠️ **Module NON OFFICIEL.** Sans lien avec la mairie de Saragosse. Utilise uniquement ses **données ouvertes** publiques. *Source : Ayuntamiento de Zaragoza — Données Ouvertes.*

Panneau (ingress) regroupant les données de la ville : 🏊 Piscines (affluence, en saison), 🚲 Bizi (en direct), 🅿️ Parkings, 💧 Qualité de l'eau, 🏛️ Musées (horaires et tarif), 🚊 Tram, 🚌 Bus urbain et **interurbain** (recherche d'arrêts), 🚦 Incidents de circulation, 🌫️ Qualité de l'air. Tarifs : lien vers la source officielle (💶).

## 🇮🇹 Italiano

> ⚠️ **Add-on NON UFFICIALE.** Nessun legame con il Comune di Saragozza. Usa solo i suoi **dati aperti** pubblici. *Fonte: Ayuntamiento de Zaragoza — Dati Aperti.*

Pannello (ingress) con i dati della città: 🏊 Piscine (affollamento, in stagione), 🚲 Bizi (in tempo reale), 🅿️ Parcheggi, 💧 Qualità dell'acqua, 🏛️ Musei (orari e prezzo), 🚊 Tram, 🚌 Bus urbano e **interurbano** (ricerca fermate), 🚦 Incidenti sul traffico, 🌫️ Qualità dell'aria. Tariffe: link alla fonte ufficiale (💶).

## 🇩🇪 Deutsch

> ⚠️ **INOFFIZIELLES Add-on.** Keine Verbindung zur Stadtverwaltung Saragossa. Nutzt nur deren öffentliche **offene Daten**. *Quelle: Ayuntamiento de Zaragoza — Open Data.*

Ingress-Panel mit Stadtdaten: 🏊 Schwimmbäder (Auslastung, in der Saison), 🚲 Bizi-Räder (live), 🅿️ Parkhäuser, 💧 Wasserqualität, 🏛️ Museen (Zeiten & Preis), 🚊 Straßenbahn, 🚌 Stadt- und **Überlandbus** (Haltestellensuche), 🚦 Verkehrsstörungen, 🌫️ Luftqualität. Tarife: Link zur offiziellen Quelle (💶).

## 🇵🇹 Português

> ⚠️ **Add-on NÃO OFICIAL.** Sem relação com a Câmara de Saragoça. Usa apenas os seus **dados abertos** públicos. *Fonte: Ayuntamiento de Zaragoza — Dados Abertos.*

Painel (ingress) com dados da cidade: 🏊 Piscinas (lotação, na época), 🚲 Bizi (em direto), 🅿️ Estacionamentos, 💧 Qualidade da água, 🏛️ Museus (horário e preço), 🚊 Elétrico, 🚌 Autocarro urbano e **interurbano** (pesquisa de paragens), 🚦 Incidentes de trânsito, 🌫️ Qualidade do ar. Tarifas: ligação à fonte oficial (💶).

---

<sub>Mantenido por <b>DIAZGZA</b> · <i>for Home Assistant</i>. Add-on NO OFICIAL. Datos: Ayuntamiento de Zaragoza (datos abiertos).</sub>
