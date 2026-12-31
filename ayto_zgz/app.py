#!/usr/bin/env python3
"""Ayto Zaragoza (NO OFICIAL) — panel de datos abiertos del Ayuntamiento para Home Assistant."""
import datetime
import html
import json
import math
import os
import re
import time
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("WEB_PORT", "8099"))
CACHE_TTL = int(os.environ.get("CACHE_SEGUNDOS", "90"))
_raw_postes = (os.environ.get("BUS_POSTES", "") or os.environ.get("BUS_POSTE", "") or "")
BUS_POSTES = [p.strip() for p in _raw_postes.replace(";", ",").split(",") if p.strip()]
BASE = "https://www.zaragoza.es/sede/servicio"
BASE_RT = "https://www.zaragoza.es/api/recurso/urbanismo-infraestructuras/transporte-urbano"
# API del Consorcio de Transportes del Área de Zaragoza (metropolitano/interurbano).
# Da líneas, recorridos (horario programado) y paradas en orden de las líneas 60x/4xx/5xx.
CTAZ = "https://api.consorciozaragoza.es/api/v1"
UA = "HomeAssistant-AytoZGZ/0.1 (+no-oficial)"

# Atribución obligatoria (condiciones de reutilización): texto, no el escudo oficial.
ATRIB_TXT = "Fuente: Ayuntamiento de Zaragoza — Datos Abiertos"
ATRIB_URL = "https://www.zaragoza.es/sede/portal/datos-abiertos/"

HERE = os.path.dirname(os.path.abspath(__file__))

# ---- enlaces oficiales de tarifas (no se inventan importes; se enlaza la fuente) ----
TARIFAS = {
    "piscinas": "https://www.zaragoza.es/sede/portal/deporte/piscinas/",
    "bizi": "https://www.zaragoza.es/sede/servicio/bizi/",
    "parkings": "https://www.zaragoza.es/ciudad/viapublica/movilidad/aparcamientos/",
    "museos": "https://www.zaragoza.es/ciudad/museos/",
    "transporte": "https://www.consorciozaragoza.es/content/tarifas",
}

_cache = {}


def _get(url):
    """GET JSON de una URL completa (servidor, evita CORS) con caché TTL."""
    now = time.time()
    hit = _cache.get(url)
    if hit and now - hit[0] < CACHE_TTL:
        return hit[1]
    req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as err:  # noqa: BLE001
        data = {"_error": str(err)}
    _cache[url] = (now, data)
    return data


def fetch(path, params=None):
    """GET JSON de zaragoza.es (/sede/servicio)."""
    url = BASE + path + ".json"
    if params:
        url += "?" + urllib.parse.urlencode(params)
    return _get(url)


def _result(d):
    return d.get("result", []) if isinstance(d, dict) else []


# ---------------- secciones ----------------
def sec_piscinas():
    d = fetch("/equipamiento/aforo", {"rows": 200})
    piscinas = []
    for e in _result(d):
        libres = maxi = None
        for h in (e.get("horario") or []):
            if h.get("remainingCapacity") is not None:
                libres = h.get("remainingCapacity")
                maxi = h.get("maximumCapacity")
                break
        piscinas.append({"nombre": e.get("title"), "libres": libres, "max": maxi})
    return {"piscinas": piscinas, "temporada": bool(piscinas), "tarifas": TARIFAS["piscinas"]}


def sec_bizi():
    d = fetch("/urbanismo-infraestructuras/estacion-bicicleta", {"rows": 300})
    est = []
    for e in _result(d):
        est.append({
            "nombre": e.get("title"),
            "bicis": e.get("bicisDisponibles"),
            "anclajes": e.get("anclajesDisponibles"),
            "operativa": e.get("estado") == "IN_SERVICE",
        })
    est.sort(key=lambda x: (x["nombre"] or ""))
    return {"estaciones": est, "tarifas": TARIFAS["bizi"]}


def sec_parkings():
    d = fetch("/urbanismo-infraestructuras/equipamiento/aparcamiento-publico", {"rows": 100})
    ap = []
    for e in _result(d):
        ap.append({"nombre": e.get("title"), "dir": e.get("description"), "horario": e.get("horario")})
    return {"aparcamientos": ap, "tarifas": TARIFAS["parkings"]}


def sec_agua():
    d = fetch("/calidad-agua", {"rows": 100})
    dep = []
    for e in _result(d):
        lr = e.get("lastResult") or {}
        dep.append({"nombre": e.get("title"), "estado": lr.get("result"),
                    "fecha": (lr.get("creationDate") or "")[:10], "id": lr.get("id")})
    dep.sort(key=lambda x: (x["nombre"] or ""))
    return {"depositos": dep}


def sec_agua_boletin(bid):
    """Valores de la muestra (boletín) de un depósito: E. coli, cloro, pH…"""
    bid = (bid or "").strip()
    if not bid:
        return {"error": "sin id"}
    d = _get(BASE + "/calidad-agua/boletin/" + urllib.parse.quote(bid) + ".json")
    grupos = {}
    for pv in (d.get("parameterValues") or []):
        p = pv.get("parameter") or {}
        g = p.get("group") or "Otros parámetros"
        grupos.setdefault(g, []).append({
            "nombre": html.unescape(p.get("title") or ""), "valor": pv.get("value"),
            "unidad": html.unescape(p.get("measurementUnit") or ""),
            "limite": html.unescape(p.get("parametricValue") or ""),
            "orden": p.get("order") or "",
        })
    for g in grupos:
        grupos[g].sort(key=lambda x: x["orden"])
    plant = d.get("plant") or {}
    return {
        "nombre": plant.get("title") or d.get("title"),
        "estado": d.get("result"), "fecha": (d.get("creationDate") or "")[:10],
        "grupos": [{"grupo": g, "params": v} for g, v in grupos.items()],
    }


def sec_trafico():
    """Incidencias en vía pública que afectan al tráfico (cortes, obras)."""
    d = fetch("/via-publica/incidencia", {"rows": 80})
    inc = []
    for e in _result(d):
        inc.append({
            "titulo": e.get("title"), "calle": e.get("calle"), "motivo": e.get("motivo"),
            "tramo": e.get("tramo"), "sentido": e.get("sentido"),
            "tipo": (e.get("tipo") or {}).get("title") if isinstance(e.get("tipo"), dict) else e.get("tipo"),
            "inicio": (e.get("inicio") or "")[:10], "fin": (e.get("fin") or "")[:10],
        })
    return {"incidencias": inc, "total": d.get("totalCount"),
            "info": "https://www.zaragoza.es/ciudad/viapublica/"}


AIRE_CONTAM = ["NO2", "O3", "PM10", "PM2.5", "NO", "SO2", "CO", "Benceno"]
AIRE_NOMBRE = {"NO2": "NO₂", "O3": "O₃", "PM10": "PM10", "PM2.5": "PM2.5",
               "NO": "NO", "SO2": "SO₂", "CO": "CO", "Benceno": "Benceno"}


def _ult_val(arr):
    try:
        a = json.loads(arr) if isinstance(arr, str) else (arr or [])
    except Exception:  # noqa: BLE001
        a = []
    a = [v for v in a if v not in (None, "")]
    return a[-1] if a else None


def sec_aire():
    """Calidad del aire: estaciones + últimos valores diarios (µg/m³)."""
    d = fetch("/calidad-aire/listado", {"rows": 20})
    hoy = datetime.date.today()
    # la calidad del aire se publica con retardo: la ventana termina unos días atrás
    ini = (hoy - datetime.timedelta(days=12)).strftime("%d/%m/%Y")
    fin = (hoy - datetime.timedelta(days=2)).strftime("%d/%m/%Y")
    out = []
    for e in _result(d):
        sid = str(e.get("id"))
        vals = {}
        m = fetch("/calidad-aire/estacion/diaria", {"estacion": sid, "fechaInicio": ini, "fechaFin": fin})
        if isinstance(m, dict):
            for c in AIRE_CONTAM:
                v = _ult_val(m.get(c))
                if v is not None:
                    vals[AIRE_NOMBRE[c]] = v
        out.append({"id": sid, "nombre": e.get("title"), "zona": e.get("zona"),
                    "trafico": e.get("trafico"), "dir": e.get("direccion"), "valores": vals})
    return {"estaciones": out,
            "info": "https://www.zaragoza.es/ciudad/medioambiente/atmosfera/calidadaire/",
            "nota": "Media diaria más reciente en µg/m³. El índice oficial se consulta en la web del Ayuntamiento."}


def sec_museos():
    d = fetch("/monumento", {"rows": 300, "fl": "id,title,address"})
    ms = [{"id": e.get("id"), "nombre": e.get("title"), "dir": e.get("address")} for e in _result(d)]
    ms.sort(key=lambda x: (x["nombre"] or ""))
    return {"museos": ms, "tarifas": TARIFAS["museos"]}


def sec_museo(mid):
    d = fetch("/monumento/%s" % mid)
    return {
        "nombre": d.get("title"),
        "precio": d.get("price"),
        "horario": d.get("horario"),
        "visita": d.get("visita"),
        "descripcion": d.get("description"),
        "web": d.get("uri"),
    }


def sec_tranvia():
    d = fetch("/urbanismo-infraestructuras/transporte-urbano/parada-tranvia", {"rows": 60})
    par = []
    for e in _result(d):
        dest = [{"linea": x.get("linea"), "destino": x.get("destino"), "min": x.get("minutos")}
                for x in (e.get("destinos") or [])]
        par.append({"nombre": e.get("title"), "destinos": dest})
    par.sort(key=lambda x: (x["nombre"] or ""))
    return {"paradas": par, "tarifas": TARIFAS["transporte"]}


def _lineas_de(title):
    """Extrae las líneas listadas en el título del poste ('… Líneas: 603, 604')."""
    m = re.search(r"[Ll][ií]neas?:\s*(.+)$", title or "")
    return [x.strip() for x in m.group(1).split(",") if x.strip()] if m else []


def _poste_list():
    d = fetch("/urbanismo-infraestructuras/transporte-urbano/poste-autobus", {"rows": 2000, "fl": "id,title"})
    return _result(d)


def _ctaz_stops_all():
    return _ctaz("/stops/").get("stops") or []


def sec_postes(q):
    """Busca paradas por nombre/calle/línea. Incluye las paradas del Consorcio (CTAZ)."""
    q = (q or "").strip()
    ql = q.lower()
    out = []
    # Si es un número de línea del Consorcio, devolver TODO su recorrido (ida y vuelta).
    if re.fullmatch(r"[A-Za-z]?\d{1,4}[A-Za-z]?", q):
        linea = next((x for x in _ctaz_lineas_raw()
                      if (x.get("id_linea") or "").lower() == ql), None)
        if linea:
            det = sec_ctaz_linea(linea.get("id"))
            for s in det.get("sentidos", []):
                for p in s.get("paradas", []):
                    out.append({"id": "ctaz-stop:" + str(p.get("num")),
                                "nombre": "%s · → %s" % (p.get("nombre"), s.get("destino")),
                                "lineas": [linea.get("id_linea")], "interurbano": True})
            if out:
                return {"postes": out,
                        "nota": "Paradas del recorrido oficial del Consorcio (ida y vuelta). "
                                "Las interurbanas no tienen tiempo real público."}
    # Búsqueda por nombre/calle en los postes municipales (urbano, con tiempo real).
    for e in _poste_list():
        t = e.get("title") or ""
        if q and ql not in t.lower():
            continue
        pid = str(e.get("id") or "")
        out.append({"id": pid, "nombre": t, "lineas": _lineas_de(t),
                    "interurbano": pid.startswith("rural")})
        if len(out) >= 45:
            break
    # Y en las paradas del Consorcio (por nombre o por código exacto).
    for s in _ctaz_stops_all():
        code = str(s.get("stop_id") or "")
        name = s.get("stop_name") or ""
        if q and ql not in name.lower() and q != code:
            continue
        out.append({"id": "ctaz-stop:" + code, "nombre": name + " · Consorcio",
                    "lineas": [], "interurbano": True})
        if len(out) >= 80:
            break
    return {"postes": out,
            "nota": "Urbanas (id tuzsa-…): tiempo real. Interurbanas del Consorcio (CTAZ): "
                    "sin tiempo real público; mira el recorrido y el horario en el explorador por línea."}


def sec_tiempos(poste):
    """Tiempos de una parada por su id. Para interurbanos el feed suele ir vacío."""
    poste = (poste or "").strip()
    if not poste:
        return {"error": "sin poste"}
    if poste.startswith("ctaz-stop:"):
        return {"poste": poste.split(":", 1)[1], "nombre": None, "lineas": [], "buses": [],
                "interurbano": True, "horarios": TARIFAS["transporte"],
                "nota": "Parada del Consorcio (interurbano): sin tiempo real público. "
                        "Consulta el horario en el explorador por línea."}
    ids = [poste] if "-" in poste else ["rural-" + poste, "tuzsa-" + poste]
    title = None
    destinos = []
    chosen = poste
    for pid in ids:
        d = _get(BASE_RT + "/poste/" + urllib.parse.quote(pid) + ".json")
        if isinstance(d, dict) and not d.get("error") and not d.get("_error"):
            title = d.get("title") or title
            chosen = pid
            if d.get("destinos"):
                destinos = d["destinos"]
                break
    buses = [{"linea": x.get("linea"), "destino": x.get("destino"),
              "tiempo": x.get("minutos", x.get("primero"))} for x in destinos]
    return {
        "poste": chosen, "nombre": title, "lineas": _lineas_de(title),
        "buses": buses, "interurbano": str(chosen).startswith("rural"),
        "horarios": TARIFAS["transporte"],
    }


def sec_bus():
    """Paradas preconfiguradas (opción bus_postes)."""
    return {"preconfig": [sec_tiempos(p) for p in BUS_POSTES], "horarios": TARIFAS["transporte"]}


def _linea_ids():
    d = fetch("/urbanismo-infraestructuras/transporte-urbano/linea-autobus", {"rows": 200})
    ids = []
    for u in _result(d):
        lid = str(u).rstrip("/").split("/")[-1]
        if lid:
            ids.append(lid)
    return ids


def _linea_key(x):
    m = re.match(r"(\d+)", x)
    return (0, int(m.group(1)), x) if m else (1, 0, x)


def _ctaz(path):
    return _get(CTAZ + path)


def _ctaz_lineas_raw():
    return [x for x in (_ctaz("/lines/").get("lines") or []) if isinstance(x, dict)]


def _ctaz_label(x):
    lin = x.get("id_linea", "")
    nm = re.sub(r"^\s*%s\s*-\s*" % re.escape(lin), "", x.get("name", "")).strip()
    return "%s · %s" % (lin, nm or x.get("name", ""))


def sec_ctaz_lineas():
    """Líneas metropolitanas/interurbanas del Consorcio (sin los búhos N)."""
    out = []
    for x in _ctaz_lineas_raw():
        lin = x.get("id_linea", "")
        if not lin or lin.startswith("N"):
            continue
        out.append({"id": "ctaz:" + x.get("id", ""), "linea": lin, "label": _ctaz_label(x)})
    out.sort(key=lambda r: _linea_key(r["linea"]))
    return out


def sec_lineas():
    """Listado de líneas de autobús: urbanas (Ayto) e interurbanas (Consorcio/CTAZ)."""
    urb = [lid for lid in _linea_ids() if not re.fullmatch(r"\d+R\d+", lid)]
    urb.sort(key=_linea_key)
    return {
        "urbano": [{"id": x, "label": "Línea " + x.replace("_", " ")} for x in urb],
        "interurbano": [{"id": r["id"], "label": r["label"]} for r in sec_ctaz_lineas()],
        "horarios": TARIFAS["transporte"],
    }


def _ctaz_proximas(dep_times, n=6):
    now = datetime.datetime.now()
    now_min = now.hour * 60 + now.minute
    mins = sorted({int(t[:2]) * 60 + int(t[3:5]) for t in dep_times if len(t) >= 5})
    prox = []
    for m in mins:
        d = m - now_min
        if d < 0:
            d += 1440
        prox.append((d, m))
    prox.sort()
    return [{"hora": "%02d:%02d" % (m // 60, m % 60), "en": d} for d, m in prox[:n]]


def _haversine_km(a, b):
    r = 6371.0
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 2 * r * math.asin(math.sqrt(h))


_OD = {}  # caché de ids de origen/destino del CTAZ


def _ctaz_origin_id(name):
    if "orig" not in _OD:
        _OD["orig"] = {(o.get("origin") or "").strip().lower(): o.get("id")
                       for o in (_ctaz("/origins/").get("origins") or [])}
    return _OD["orig"].get((name or "").strip().lower())


def _ctaz_dest_id(oid, name):
    key = "dest_%s" % oid
    if key not in _OD:
        _OD[key] = {(d.get("destination") or "").strip().lower(): d.get("id")
                    for d in (_ctaz("/destinations/%s/" % oid).get("destinations") or [])}
    return _OD[key].get((name or "").strip().lower())


def _hms_min(s):
    return int(s[:2]) * 60 + int(s[3:5]) + (int(s[6:8]) / 60.0 if len(s) >= 8 else 0)


def _ctaz_duracion_min(cid, isr, desde, hasta):
    """Duración real de un trayecto (min) vía arrival_ori_des (origen→destino), o None."""
    oid = _ctaz_origin_id(desde)
    did = _ctaz_dest_id(oid, hasta) if oid else None
    if not oid or not did:
        return None
    for a in (_ctaz("/arrival_ori_des/%s/%s/" % (oid, did)).get("arrival_ori_des") or []):
        if str(a.get("id")) == str(cid) and str(a.get("direction")) == str(isr):
            try:
                om, dm = _hms_min(a.get("origen", "")), _hms_min(a.get("destino", ""))
                return (dm + 1440 if dm < om else dm) - om
            except Exception:  # noqa: BLE001
                return None
    return None


def _ctaz_offsets(best, cid, isr, desde, hasta):
    """Minutos estimados de paso en cada parada, por distancia y duración real del trayecto."""
    coords = []
    for s in best:
        try:
            coords.append((float(s.get("latitud")), float(s.get("longitud"))))
        except Exception:  # noqa: BLE001
            coords.append(None)
    cum = [0.0] * len(coords)
    for i in range(1, len(coords)):
        cum[i] = cum[i - 1] + (_haversine_km(coords[i - 1], coords[i])
                               if coords[i] and coords[i - 1] else 0.0)
    total = cum[-1] if cum else 0.0
    dur = _ctaz_duracion_min(cid, isr, desde, hasta)
    if not dur or dur <= 0:
        dur = total / 20.0 * 60.0 if total else 0.0  # ~20 km/h de reserva
    offs = [int(round(cum[i] / total * dur)) if total else 0 for i in range(len(coords))]
    return offs, int(round(dur))


def sec_ctaz_linea(cid):
    """Detalle de una línea del Consorcio: sentidos con paradas en orden + horario programado."""
    info = next((x for x in _ctaz_lineas_raw() if x.get("id") == cid), None)
    if not info:
        return {"error": "línea del Consorcio no encontrada"}
    lin = info.get("id_linea", "")
    routes = _ctaz("/routes/%s/" % cid).get("routes") or []
    sentidos = []
    for isr, desde, hasta in (("0", info.get("from"), info.get("to")),
                              ("1", info.get("to"), info.get("from"))):
        deps = [a for a in routes if a.get("isreturn") == isr]
        # elegir, entre las variantes de ruta de este sentido, la de más paradas
        best = []
        for rt in sorted({a.get("route") for a in deps}):
            s = _ctaz("/stops_route/%s/%s/%s/" % (cid, rt, isr)).get("stops_route") or []
            if len(s) > len(best):
                best = s
        if not deps and not best:
            continue
        offs, dur = _ctaz_offsets(best, cid, isr, desde, hasta)
        paradas = [{"nombre": s.get("name"), "num": s.get("code"), "poste": s.get("code"),
                    "lat": s.get("latitud"), "lon": s.get("longitud"),
                    "off": offs[i] if i < len(offs) else 0} for i, s in enumerate(best)]
        dep_times = [a.get("depttime", "") for a in deps]
        sentidos.append({
            "destino": hasta or (paradas[-1]["nombre"] if paradas else ""),
            "titulo": "%s → %s" % (desde or "", hasta or ""),
            "paradas": paradas, "proximas": _ctaz_proximas(dep_times), "duracion": dur,
            "primera": (min(dep_times)[:5] if dep_times else ""),
            "ultima": (max(dep_times)[:5] if dep_times else ""),
            "salidas": len(deps),
        })
    h = HORARIOS.get(lin) or {}
    return {
        "id": "ctaz:" + cid, "id_linea": lin, "ctaz": True,
        "title": _ctaz_label(info), "from": info.get("from"), "to": info.get("to"),
        "pdf": h.get("pdf"), "operador": "Consorcio de Transportes del Área de Zaragoza (CTAZ)",
        "nota": ("Paradas y horario del sistema del Consorcio (CTAZ). El horario es "
                 "PROGRAMADO, no es tiempo real. Para el detalle por día (laborables/sábados/"
                 "festivos) consulta el PDF oficial."),
        "sentidos": sentidos, "horarios": TARIFAS["transporte"],
    }


def sec_linea(lid):
    """Detalle de una línea: sentidos (ida/vuelta) con sus paradas en orden."""
    lid = (lid or "").strip()
    if lid.startswith("ctaz:"):
        cid = lid.split(":", 1)[1]
        if re.fullmatch(r"[0-9]+", cid):
            return sec_ctaz_linea(cid)
        return {"error": "línea no válida"}
    if not lid or not re.fullmatch(r"[A-Za-z0-9_]+", lid):
        return {"error": "línea no válida"}
    d = fetch("/urbanismo-infraestructuras/transporte-urbano/linea-autobus/%s" % lid)
    sentidos, cur = [], []
    for it in _result(d):
        about = it.get("about") if isinstance(it, dict) else None
        if not about:  # item sin parada = separador entre sentidos (o la geometría)
            if cur:
                sentidos.append(cur)
                cur = []
            continue
        pid = str(about).rstrip("/").split("/")[-1]
        nombre = re.sub(r"^Parada\s+", "", it.get("title") or "")
        cur.append({"nombre": nombre, "poste": pid,
                    "num": (it.get("description") or "").replace("Poste", "").strip()})
    if cur:
        sentidos.append(cur)
    out = [{"destino": (s[-1]["nombre"] if s else ""), "paradas": s} for s in sentidos]
    return {"id": lid, "title": d.get("title"), "sentidos": out, "horarios": TARIFAS["transporte"]}


# ---- horarios programados de interurbanos (PDF del Consorcio, transcritos a JSON) ----
try:
    with open(os.path.join(HERE, "horarios_interurbano.json"), encoding="utf-8") as _hf:
        HORARIOS = json.load(_hf)
except Exception:  # noqa: BLE001
    HORARIOS = {}


def _hm(s):
    h, m = str(s).split(":")
    return int(h) * 60 + int(m)


def _gen_salidas(seg):
    """Expande un tramo (primera→última cada N min) + los pases 613 en una lista ordenada."""
    p, u = _hm(seg["primera"]), _hm(seg["ultima"])
    if u < p:
        u += 1440
    best = {}
    t = p
    while t <= u:
        best[t % 1440] = "603"
        t += seg["cada"]
    for b in seg.get("b613", []):
        best[_hm(b)] = "613"
    return sorted(best.items())


def sec_horario(linea):
    """Próximas salidas programadas de una línea interurbana (no es tiempo real)."""
    base = re.sub(r"R\d+$", "", (linea or "").strip())
    h = HORARIOS.get(base)
    if not h:
        return {"disponible": False}
    nota_def = ("Horario oficial en el PDF del Consorcio (programado, no es tiempo real). "
                "Las próximas salidas calculadas están disponibles por ahora en la línea 603.")
    if not h.get("servicio"):
        return {"disponible": True, "nombre": h["nombre"], "operador": h.get("operador"),
                "pdf": h.get("pdf"), "nota": h.get("nota", nota_def), "dia": "", "sentidos": []}
    now = datetime.datetime.now()
    dia = "LV" if now.weekday() < 5 else ("SAB" if now.weekday() == 5 else "DOMF")
    dia_txt = {"LV": "Lunes a viernes", "SAB": "Sábados", "DOMF": "Domingos y festivos"}[dia]
    now_min = now.hour * 60 + now.minute
    sal = []
    for key in ("ida", "vuelta"):
        seg = h["servicio"][dia][key]
        prox = []
        for m, ln in _gen_salidas(seg):
            d = m - now_min
            if d < 0:
                d += 1440
            prox.append((d, m, ln))
        prox.sort()
        info = h["sentidos"][key]
        sal.append({
            "titulo": info["titulo"], "cabecera": info["cabecera"],
            "cada": seg["cada"], "primera": seg["primera"], "ultima": seg["ultima"],
            "proximas": [{"hora": "%02d:%02d" % (m // 60, m % 60), "linea": ln, "en": d}
                         for d, m, ln in prox[:5]],
        })
    return {"disponible": True, "nombre": h["nombre"], "operador": h.get("operador"),
            "pdf": h.get("pdf"), "nota": h.get("nota", nota_def), "dia": dia_txt, "sentidos": sal}


ROUTES = {
    "piscinas": sec_piscinas, "bizi": sec_bizi, "parkings": sec_parkings,
    "agua": sec_agua, "museos": sec_museos, "tranvia": sec_tranvia, "bus": sec_bus,
    "trafico": sec_trafico, "aire": sec_aire, "lineas": sec_lineas,
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        elif isinstance(body, str):
            body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _file(self, name, ctype):
        p = os.path.join(HERE, name)
        if not os.path.exists(p):
            self._send(404, b"not found", "text/plain")
            return
        with open(p, "rb") as f:
            self._send(200, f.read(), ctype)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        # normaliza prefijo ingress
        tail = path.rstrip("/").split("/")
        last = tail[-1] if tail else ""
        if path in ("/", "") or last in ("", "index.html"):
            self._send(200, PANEL, "text/html; charset=utf-8")
        elif last == "logo.png":
            self._file("logo.png", "image/png")
        elif last == "icon.png":
            self._file("icon.png", "image/png")
        elif "/api/" in path:
            seg = path.split("/api/", 1)[1].strip("/")
            if seg == "museo":
                self._send(200, sec_museo(qs.get("id", [""])[0]))
            elif seg == "agua_boletin":
                self._send(200, sec_agua_boletin(qs.get("id", [""])[0]))
            elif seg == "postes":
                self._send(200, sec_postes(qs.get("q", [""])[0]))
            elif seg == "linea":
                self._send(200, sec_linea(qs.get("id", [""])[0]))
            elif seg == "horario":
                self._send(200, sec_horario(qs.get("linea", [""])[0]))
            elif seg == "tiempos":
                self._send(200, sec_tiempos(qs.get("poste", [""])[0]))
            elif seg in ROUTES:
                self._send(200, ROUTES[seg]())
            else:
                self._send(404, {"error": "sección desconocida"})
        else:
            self._send(200, PANEL, "text/html; charset=utf-8")


PANEL = r"""<!DOCTYPE html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ayto Zaragoza (no oficial)</title>
<style>
:root{--bg:#0f1830;--card:#17223f;--line:#263252;--txt:#e8edf7;--sub:#93a0bd;--acc:#4aa3ff;--gold:#f2a900;--red:#c8102e;--ok:#36c76a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.45 system-ui,Segoe UI,Roboto,sans-serif}
.banner{width:100%;max-width:1100px;display:block;margin:14px auto 4px}
.wrap{max-width:1100px;margin:0 auto;padding:10px 14px 40px}
.warn{background:#3a1116;border:1px solid var(--red);color:#ffd7dc;padding:8px 12px;border-radius:10px;margin:8px 0 14px;font-size:13px}
.tabs{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0 16px}
.tab{background:var(--card);border:1px solid var(--line);color:var(--sub);padding:8px 14px;border-radius:999px;cursor:pointer;font-weight:600}
.tab.on{background:var(--acc);color:#04111f;border-color:var(--acc)}
.panel{display:none}.panel.on{display:block}
.head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:10px;flex-wrap:wrap}
.h2{font-size:20px;font-weight:700;margin:0}
.src{color:var(--sub);font-size:12px}
.fee{background:var(--gold);color:#2a1d00;padding:4px 10px;border-radius:999px;font-weight:700;font-size:12px;text-decoration:none}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:10px}
.c{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px}
.c .t{font-weight:700;margin-bottom:6px}
.big{font-size:26px;font-weight:800}
.mut{color:var(--sub);font-size:13px}
.pill{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;font-weight:700}
.pok{background:#11351f;color:var(--ok)}.pbad{background:#3a1116;color:#ff8a98}
.row{display:flex;justify-content:space-between;gap:8px;border-top:1px solid var(--line);padding:6px 0}
.row:first-child{border-top:0}
input.search{width:100%;background:#0c1427;border:1px solid var(--line);color:var(--txt);padding:9px 12px;border-radius:10px;margin-bottom:10px}
.loading{color:var(--sub);padding:20px 0}
a{color:var(--acc)}
.min{font-weight:800;color:var(--gold)}
.attrib{color:var(--sub);font-size:12px;text-align:center;margin-top:26px;border-top:1px solid var(--line);padding-top:14px}
.det .row{border-top:1px solid var(--line)}
</style></head>
<body>
<img class="banner" src="logo.png" alt="Ayto Zaragoza (no oficial)">
<div class="wrap">
<div class="warn">⚠️ Add-on <b>NO OFICIAL</b>. Sin relación con el Ayuntamiento de Zaragoza. Usa sus <b>datos abiertos</b> públicos. Los importes de tarifas se consultan en la fuente oficial (botón 💶).</div>
<div class="tabs" id="tabs"></div>
<div id="panels"></div>
<div class="attrib">Fuente: <b>Ayuntamiento de Zaragoza — Datos Abiertos</b> (<a href="https://www.zaragoza.es/sede/portal/datos-abiertos/" target="_blank" rel="noopener">zaragoza.es</a>). Add-on <b>NO OFICIAL</b>, sin relación con el Ayuntamiento · DIAZGZA · for Home Assistant</div>
</div>
<script>
const API=(s)=>fetch('api/'+s).then(r=>r.json());
const TABS=[
 {id:'piscinas',t:'🏊 Piscinas'},
 {id:'bizi',t:'🚲 Bizi'},
 {id:'parkings',t:'🅿️ Aparcamientos'},
 {id:'agua',t:'💧 Calidad del agua'},
 {id:'museos',t:'🏛️ Museos'},
 {id:'tranvia',t:'🚊 Tranvía'},
 {id:'bus',t:'🚌 Autobús (urb/interurb)'},
 {id:'trafico',t:'🚦 Tráfico'},
 {id:'aire',t:'🌫️ Calidad del aire'},
];
const tabsEl=document.getElementById('tabs'), panelsEl=document.getElementById('panels');
const loaded={};
TABS.forEach((x,i)=>{
 const b=document.createElement('div');b.className='tab'+(i===0?' on':'');b.textContent=x.t;b.onclick=()=>show(x.id,b);tabsEl.appendChild(b);
 const p=document.createElement('div');p.className='panel'+(i===0?' on':'');p.id='p-'+x.id;p.innerHTML='<div class="loading">Cargando…</div>';panelsEl.appendChild(p);
});
function show(id,b){
 document.querySelectorAll('.tab').forEach(t=>t.classList.remove('on'));b.classList.add('on');
 document.querySelectorAll('.panel').forEach(t=>t.classList.remove('on'));document.getElementById('p-'+id).classList.add('on');
 if(!loaded[id]){loaded[id]=1;render(id);}
}
function head(title,src,fee){
 let f=fee?` <a class="fee" href="${fee}" target="_blank" rel="noopener">💶 Tarifas oficiales</a>`:'';
 return `<div class="head"><h3 class="h2">${title}</h3><div>${f}</div></div><div class="src">${src}</div>`;
}
function esc(s){return (s==null?'':(''+s)).replace(/[<>&]/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;'}[c]));}
function filt(id){const q=(document.getElementById('q-'+id)||{}).value||'';document.querySelectorAll('#p-'+id+' .c').forEach(c=>{c.style.display=c.dataset.n.toLowerCase().includes(q.toLowerCase())?'':'none';});}
function search(id){return `<input class="search" id="q-${id}" placeholder="Buscar…" oninput="filt('${id}')">`;}

async function render(id){
 const el=document.getElementById('p-'+id);
 try{
  const d=await API(id);
  if(id==='piscinas'){
   let h=head('Aforo de piscinas municipales','Fuente: datos abiertos · /equipamiento/aforo',d.tarifas);
   if(!d.temporada){h+='<div class="c">🌙 <b>Fuera de temporada.</b> El aforo en vivo solo está disponible cuando las piscinas están abiertas (verano).</div>';}
   else{h+=search(id)+'<div class="grid">'+d.piscinas.map(p=>`<div class="c" data-n="${esc(p.nombre)}"><div class="t">${esc(p.nombre)}</div><div class="big">${p.libres??'—'}<span class="mut"> plazas libres</span></div><div class="mut">Aforo máx: ${p.max??'—'}</div></div>`).join('')+'</div>';}
   el.innerHTML=h;
  }else if(id==='bizi'){
   let h=head('Estaciones Bizi (bici pública)','Fuente: datos abiertos · estación-bicicleta (≈2 min)',d.tarifas)+search(id);
   h+='<div class="grid">'+d.estaciones.map(e=>`<div class="c" data-n="${esc(e.nombre)}"><div class="t">${esc(e.nombre)}</div><div class="big">${e.bicis??'—'}<span class="mut"> 🚲</span> · ${e.anclajes??'—'}<span class="mut"> 🅿️</span></div><div class="mut">${e.operativa?'<span class="pill pok">Operativa</span>':'<span class="pill pbad">No operativa</span>'}</div></div>`).join('')+'</div>';
   el.innerHTML=h;
  }else if(id==='parkings'){
   let h=head('Aparcamientos públicos','Fuente: datos abiertos · aparcamiento-publico (ubicación y horario; sin ocupación en vivo)',d.tarifas)+search(id);
   h+='<div class="grid">'+d.aparcamientos.map(a=>`<div class="c" data-n="${esc(a.nombre)} ${esc(a.dir)}"><div class="t">${esc(a.nombre)}</div><div class="mut">${esc(a.dir||'')}</div><div class="mut">🕒 ${esc(a.horario||'—')}</div></div>`).join('')+'</div>';
   el.innerHTML=h;
  }else if(id==='agua'){
   let h=head('Calidad del agua de consumo','Fuente: datos abiertos · calidad-agua (red y depósitos; NO es agua de piscinas). Toca un depósito para ver los valores de la muestra.',null)+search(id);
   h+='<div class="grid">'+d.depositos.map(x=>{const ok=(x.estado||'').toUpperCase().includes('APTA');const clk=x.id?` style="cursor:pointer" onclick="aguaMuestra('${esc(x.id)}',this)"`:'';const ver=x.id?'<div class="mut" style="color:var(--acc)">Ver valores de la muestra ▾</div>':'';return `<div class="c" data-n="${esc(x.nombre)}"${clk}><div class="t">${esc(x.nombre)}</div><div>${ok?'<span class="pill pok">'+esc(x.estado)+'</span>':'<span class="pill pbad">'+esc(x.estado||'—')+'</span>'}</div><div class="mut">Muestra: ${esc(x.fecha||'—')}</div>${ver}</div>`;}).join('')+'</div>';
   el.innerHTML=h;
  }else if(id==='trafico'){
   let h=head('Tráfico — incidencias en vía pública','Fuente: datos abiertos · via-publica/incidencia (cortes y obras que afectan a la circulación)','https://www.zaragoza.es/ciudad/viapublica/');
   if(!d.incidencias||!d.incidencias.length){h+='<div class="c">✅ Sin incidencias activas ahora mismo.</div>';}
   else{h+=search(id)+'<div class="src" style="margin:4px 0 8px">'+(d.total||d.incidencias.length)+' incidencias</div><div class="grid">'+d.incidencias.map(x=>`<div class="c" data-n="${esc(x.titulo)} ${esc(x.calle)} ${esc(x.motivo)}"><div class="t">🚧 ${esc(x.titulo||x.calle)}</div><div class="mut">${esc(x.calle||'')}</div>${x.tramo?'<div class="mut">Tramo: '+esc(x.tramo)+'</div>':''}${x.motivo?'<div style="margin-top:4px">'+esc(x.motivo)+'</div>':''}<div class="mut" style="margin-top:6px">${esc(x.tipo||'')}${x.fin?' · hasta '+esc(x.fin):''}</div></div>`).join('')+'</div>';}
   el.innerHTML=h;
  }else if(id==='aire'){
   let h=head('Calidad del aire','Fuente: datos abiertos · calidad-aire (estaciones de medición; media diaria más reciente)',d.info);
   h+='<div class="c" style="margin-bottom:10px">🌫️ Valores en <b>µg/m³</b> (media diaria más reciente). '+esc(d.nota||'')+'</div>'+search(id);
   h+='<div class="grid">'+d.estaciones.map(s=>{const vk=Object.keys(s.valores||{});const vals=vk.length?vk.map(k=>`<div class="row"><span>${esc(k)}</span><span class="min">${esc(s.valores[k])}</span></div>`).join(''):'<div class="mut">Sin datos recientes</div>';return `<div class="c" data-n="${esc(s.nombre)} ${esc(s.zona)}"><div class="t">${esc(s.nombre)}</div><div class="mut">${esc(s.zona||'')}${s.trafico?' · tráfico '+esc(s.trafico):''}</div><div class="mut" style="margin-bottom:4px">${esc(s.dir||'')}</div>${vals}</div>`;}).join('')+'</div>';
   el.innerHTML=h;
  }else if(id==='museos'){
   let h=head('Museos y monumentos','Fuente: datos abiertos · monumento (toca una ficha para horario y precio)',d.tarifas)+search(id);
   h+='<div class="grid">'+d.museos.map(m=>`<div class="c" data-n="${esc(m.nombre)}" style="cursor:pointer" onclick="museo('${m.id}',this)"><div class="t">${esc(m.nombre)}</div><div class="mut">${esc(m.dir||'')}</div><div class="mut" style="color:var(--acc)">Ver horario y precio ▾</div></div>`).join('')+'</div>';
   el.innerHTML=h;
  }else if(id==='tranvia'){
   let h=head('Tranvía — próximos pasos','Fuente: datos abiertos · parada-tranvia (≈2 min)',d.tarifas)+search(id);
   h+='<div class="grid">'+d.paradas.map(p=>{const ds=p.destinos.length?p.destinos.map(x=>`<div class="row"><span>${esc(x.linea)} · ${esc(x.destino)}</span><span class="min">${x.min===0?'Ahora':esc(x.min)+' min'}</span></div>`).join(''):'<div class="mut">Sin datos</div>';return `<div class="c" data-n="${esc(p.nombre)}"><div class="t">${esc(p.nombre)}</div>${ds}</div>`;}).join('')+'</div>';
   el.innerHTML=h;
  }else if(id==='bus'){
   const L=await API('lineas');
   let h=head('Autobús urbano e interurbano','Urbano: datos abiertos del Ayuntamiento (líneas, paradas y tiempos reales). Interurbano: sistema del Consorcio (CTAZ) con recorrido oficial y horario programado. Elige tipo y línea, luego el sentido.',L.horarios);
   h+=`<div class="c" style="margin-bottom:12px"><div class="t">🚌 Explorar por línea</div>
    <div style="display:flex;gap:6px;margin:8px 0;flex-wrap:wrap">
     <button class="tab on" id="bt-urbano" onclick="setTipo('urbano')">🏙️ Urbano</button>
     <button class="tab" id="bt-interurbano" onclick="setTipo('interurbano')">🚍 Interurbano (Consorcio)</button>
    </div>
    <select class="search" id="lin-sel" onchange="loadLinea(this.value)"><option value="">Elige una línea…</option></select>
    <div id="lin-det" style="margin-top:10px"></div></div>`;
   h+='<div class="t" style="margin:6px 0">🔎 O busca una parada por nombre, calle o línea</div>';
   h+='<input class="search" id="q-bus" placeholder="Ej.: 603, Navarra, Echegaray…" onkeydown="if(event.key===\'Enter\')buscarPostes()">';
   if(d.preconfig && d.preconfig.length){h+='<div class="src" style="margin:6px 0">Paradas configuradas</div><div class="grid">'+d.preconfig.map(tiemposCard).join('')+'</div>';}
   h+='<div id="bus-res"></div>';
   el.innerHTML=h;
   window.__lineas=L; setTipo('urbano');
  }
 }catch(e){el.innerHTML='<div class="warn">Error cargando datos: '+esc(e.message)+'</div>';}
}
async function museo(id,card){
 const d=await API('museo?id='+encodeURIComponent(id));
 const html=`<div class="row"><b>Horario</b><span>${esc(d.horario||'—')}</span></div><div class="row"><b>Precio</b><span>${esc(d.precio||'consultar fuente')}</span></div>`+(d.web?`<div class="row"><a href="${esc(d.web)}" target="_blank" rel="noopener">Web oficial ↗</a></div>`:'');
 let box=card.querySelector('.det');
 if(box){box.remove();return;}
 box=document.createElement('div');box.className='det';box.style.marginTop='8px';box.innerHTML=html;card.appendChild(box);
}
async function aguaMuestra(id,card){
 let box=card.querySelector('.det');if(box){box.remove();return;}
 box=document.createElement('div');box.className='det';box.style.marginTop='8px';box.innerHTML='<span class="mut">Cargando muestra…</span>';card.appendChild(box);
 const d=await API('agua_boletin?id='+encodeURIComponent(id));
 if(d.error||!d.grupos||!d.grupos.length){box.innerHTML='<div class="mut">Sin detalle de la muestra.</div>';return;}
 let h='';
 d.grupos.forEach(g=>{h+='<div class="src" style="margin:8px 0 2px">'+esc(g.grupo)+'</div>';h+=g.params.map(p=>`<div class="row"><span>${esc(p.nombre)}</span><span class="min">${esc(p.valor)} ${esc(p.unidad||'')}</span></div>`+(p.limite?`<div class="mut" style="margin:-4px 0 2px;text-align:right">límite: ${esc(p.limite)}</div>`:'')).join('');});
 box.innerHTML=h;
}
function setTipo(t){
 window.__tipo=t;
 const bu=document.getElementById('bt-urbano'),bi=document.getElementById('bt-interurbano');
 if(bu)bu.classList.toggle('on',t==='urbano');if(bi)bi.classList.toggle('on',t==='interurbano');
 const sel=document.getElementById('lin-sel');const arr=(window.__lineas||{})[t]||[];
 sel.innerHTML='<option value="">Elige una línea… ('+arr.length+')</option>'+arr.map(l=>`<option value="${esc(l.id)}">${esc(l.label)}</option>`).join('');
 document.getElementById('lin-det').innerHTML='';
}
async function loadLinea(id){
 const det=document.getElementById('lin-det');
 if(!id){det.innerHTML='';return;}
 det.innerHTML='<div class="loading">Cargando línea…</div>';
 const d=await API('linea?id='+encodeURIComponent(id));
 if(d.error){det.innerHTML='<div class="mut">Sin datos de paradas para esta línea.</div>';return;}
 if(!d.sentidos||!d.sentidos.length){
  det.innerHTML=(d.ctaz?ctazCard(d):'')+'<div class="mut">Esta línea no tiene el recorrido cargado en el sistema del Consorcio'+(d.pdf?'; consulta el PDF oficial de arriba.':'.')+'</div>';return;}
 window.__linea=d;
 let hz='';
 if(d.ctaz){hz=ctazCard(d);}
 else{try{const H=await API('horario?linea='+encodeURIComponent(id));if(H&&H.disponible)hz=horarioCard(H);}catch(e){}}
 const tabs=d.sentidos.map((s,i)=>`<button class="tab${i===0?' on':''}" id="sen-${i}" onclick="showSentido(${i})">→ ${esc(s.destino)}</button>`).join(' ');
 det.innerHTML=hz+`<div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px">${tabs}</div><div id="sen-det"></div>`;
 showSentido(0);
}
function horarioCard(H){
 const hasSal=H.sentidos&&H.sentidos.length;
 const dir=hasSal?H.sentidos.map(s=>`<div class="c" style="margin:6px 0"><div class="t">${esc(s.titulo)}</div><div class="mut" style="margin-bottom:4px">Salidas desde <b>${esc(s.cabecera)}</b> · cada ~${s.cada} min (${esc(s.primera)}–${esc(s.ultima)})</div>`+
  (s.proximas&&s.proximas.length?s.proximas.map(p=>`<div class="row"><span>${p.linea==='613'?'🔵 613':'🟢 603'} · ${esc(p.hora)}</span><span class="min">${p.en===0?'ahora':'en '+p.en+' min'}</span></div>`).join(''):'<div class="mut">Sin más salidas hoy</div>')+'</div>').join(''):'';
 const titulo=hasSal?('🕒 Horarios programados — '+esc(H.dia)):('🕒 Horario oficial · '+esc(H.nombre||''));
 const pdf=H.pdf?`<div style="margin-top:8px"><a class="fee" href="${esc(H.pdf)}" target="_blank" rel="noopener">📄 Horario oficial PDF (${esc(H.operador||'CTAZ')})</a></div>`:'';
 return `<div class="c" style="margin-bottom:10px;border-color:var(--gold)"><div class="t">${titulo}</div><div class="mut" style="margin-bottom:8px">${esc(H.nota)}</div>${dir}${pdf}</div>`;
}
function ctazCard(d){
 const pdf=d.pdf?`<div style="margin-top:8px"><a class="fee" href="${esc(d.pdf)}" target="_blank" rel="noopener">📄 Horario oficial PDF (CTAZ)</a></div>`:'';
 return `<div class="c" style="margin-bottom:10px;border-color:var(--gold)"><div class="t">🕒 ${esc(d.title)}</div><div class="mut" style="margin-bottom:6px">${esc(d.nota)}</div>${pdf}</div>`;
}
function hhmmAdd(hhmm,add){let p=hhmm.split(':').map(Number);let t=(p[0]*60+p[1]+add)%1440;if(t<0)t+=1440;return ('0'+Math.floor(t/60)).slice(-2)+':'+('0'+(t%60)).slice(-2);}
function setRef(k){window.__refIdx=k;showSentido(window.__sen);}
function showSentido(i){
 const d=window.__linea;if(!d)return;
 if(window.__sen!==i)window.__refIdx=0;
 window.__sen=i;
 d.sentidos.forEach((_,j)=>{const b=document.getElementById('sen-'+j);if(b)b.classList.toggle('on',i===j);});
 const s=d.sentidos[i];const iu=window.__tipo==='interurbano';const clickable=!iu&&!d.ctaz;
 const hasP=s.proximas&&s.proximas.length;
 let refIdx=window.__refIdx||0;if(refIdx>=(hasP?s.proximas.length:0))refIdx=0;
 const ref=hasP?s.proximas[refIdx]:null;
 let prox='';
 if(hasP){prox='<div class="src" style="margin:6px 0 2px">🚍 Próximas salidas de cabecera'+(s.primera?' ('+esc(s.primera)+'–'+esc(s.ultima)+', '+s.salidas+'/día)':'')+'</div>'+
  s.proximas.map((p,k)=>`<div class="row" style="cursor:pointer${k===refIdx?';color:var(--gold)':''}" onclick="setRef(${k})"><span>${k===refIdx?'▶ ':''}${esc(p.hora)}</span><span class="min">${p.en===0?'ahora':'en '+p.en+' min'}</span></div>`).join('')+
  '<div class="mut" style="margin:2px 0 8px">Horario programado (no es tiempo real). Toca una salida para ver la hora estimada de paso por parada'+(s.duracion?' (trayecto ~'+s.duracion+' min)':'')+'.</div>';}
 const head='<div class="mut" style="margin:4px 0 8px">'+s.paradas.length+' paradas'+(clickable?' · toca una para ver los tiempos':(d.ctaz?(ref?' · horas estimadas desde la salida de las '+esc(ref.hora):' · recorrido oficial del Consorcio'):' · interurbano: sin tiempo real público'))+'</div>';
 const body=s.paradas.map((p,n)=>{
  const clk=clickable?` style="cursor:pointer" onclick="verTiempos('${esc(p.poste)}',this)"`:'';
  const hint=clickable?' <span class="mut" style="color:var(--acc)">· ver tiempos ▾</span>':'';
  let est='';
  if(ref&&p.off!=null){const en=ref.en+p.off;est=`<span class="min">~${hhmmAdd(ref.hora,p.off)} · ${en<=0?'ahora':'en '+en+' min'}</span>`;}
  return `<div class="c" style="margin:6px 0"${clk}><div class="t">${n+1}. ${esc(p.nombre||('Poste '+p.num))}</div><span class="mut">${p.num?('Parada '+esc(p.num)):('Poste '+esc(p.poste))}</span>${hint}${est}</div>`;
 }).join('');
 document.getElementById('sen-det').innerHTML=prox+head+body;
}
function busLineas(t){return (t.lineas||[]).length?`<div class="mut">Líneas: ${t.lineas.map(esc).join(', ')}</div>`:'';}
function busBody(t){return (t.buses&&t.buses.length)?t.buses.map(b=>`<div class="row"><span>${esc(b.linea)} · ${esc(b.destino)}</span><span class="min">${esc(b.tiempo)}</span></div>`).join(''):`<div class="mut">${t.nota?esc(t.nota):'Sin tiempo real ahora.'} <a href="${t.horarios||'#'}" target="_blank" rel="noopener">Horarios →</a></div>`;}
function busTag(iu){return iu?'<span class="pill" style="background:#2a1f3a;color:#c9a7ff">Interurbano</span>':'<span class="pill" style="background:#13263f;color:#7fb4ff">Urbano</span>';}
function tiemposCard(t){return `<div class="c" data-n="${esc(t.nombre||t.poste)}"><div class="t">${esc(t.nombre||t.poste)}</div>${busTag(t.interurbano)} ${busLineas(t)}${busBody(t)}</div>`;}
async function buscarPostes(){
 const q=document.getElementById('q-bus').value.trim();const res=document.getElementById('bus-res');
 if(!q){res.innerHTML='';return;}
 res.innerHTML='<div class="loading">Buscando…</div>';
 try{
  const d=await API('postes?q='+encodeURIComponent(q));
  if(!d.postes||!d.postes.length){res.innerHTML='<div class="c">Sin resultados para «'+esc(q)+'».</div>';return;}
  res.innerHTML='<div class="src" style="margin:12px 0 6px">'+d.postes.length+' paradas</div><div class="grid">'+d.postes.map(p=>`<div class="c" style="cursor:pointer" onclick="verTiempos('${esc(p.id)}',this)"><div class="t">${esc(p.nombre)}</div>${busTag(p.interurbano)} <span class="mut" style="color:var(--acc)">Ver tiempos ▾</span></div>`).join('')+'</div>';
 }catch(e){res.innerHTML='<div class="warn">Error: '+esc(e.message)+'</div>';}
}
async function verTiempos(id,card){
 let box=card.querySelector('.det');if(box){box.remove();return;}
 box=document.createElement('div');box.className='det';box.style.marginTop='8px';box.innerHTML='<span class="mut">Cargando…</span>';card.appendChild(box);
 const t=await API('tiempos?poste='+encodeURIComponent(id));
 box.innerHTML=busLineas(t)+busBody(t);
}
render('piscinas');
</script>
</body></html>
"""


def main():
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print("Ayto ZGZ (no oficial): escuchando en el puerto %d (caché %ds)" % (PORT, CACHE_TTL), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
