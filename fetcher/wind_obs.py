"""Vindmålinger fra met.no Frost (oppgave 2 / Theodors svar 07.10.2026) i
SKYGGEMODUS: hentes, lagres og sammenlignes med met.no-vinden appen bruker -
ALDRI inn i ratingen. Første stasjon: Eggum (SN85470, 5 km fra Unstad, samme
ytterkyst) - de andre spotenes kandidater (STATUS.md) legges til i STATIONS
når de er verifisert mot Frost sin stasjonsliste.

Krever FROST_CLIENT_ID i miljøet (Frost bruker client-id som brukernavn i
HTTP basic auth, tomt passord). Uten den: skriver ingenting, sier det i
loggen - manglende målinger er None, aldri 0.

Skriver:
- data/wind_obs/obs_<YYYY-MM-DD>.json: {"spot": {"<t UTC>": {"speed", "dir",
  "gust", "station"}}} - formatet testlaben (backtest.load_wind_obs(),
  variant vind_korr) leser. Samme dag-fil oppdateres (merge), aldri 0 for
  manglende element.
- data/wind_obs/compare_latest.md: per spot, time for time de siste 48
  timene: målt mot varslet (docs/data/forecast.json sin wind_speed/wind_dir
  for samme time - varselet er det som lå i fila nå, ikke varselet som
  gjaldt da), feil i retning (signert, varsel − målt) og styrke, og snitt.

Kjør: python fetcher/wind_obs.py [--days N] [--dates 2026-09-26,2026-09-28]
  --days N: de siste N døgnene (standard 2).
  --dates: enkeltdøgn i tillegg (f.eks. observasjonsdagene for Unstad), så
  testlaben får målt vind for de faste observasjonene. Tar også to
  spesialord (10.12.2026, så workflowen kan brukes uendret):
    probe     - diagnose: Eggum sin kilde og availableTimeSeries, og de
                nærmeste Frost-stasjonene med vind og kast for hver spot i
                PROBE_SPOTS (sources-endepunktet, geometry nearest). Skriver
                data/wind_obs/frost_probe.md/.json. Henter ingen målinger.
    sisteN    - (f.eks. siste60) de siste N døgnene i ett kall per stasjon,
                i stedet for --days."""
import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "wind_obs"
FORECAST = ROOT / "docs" / "data" / "forecast.json"
FROST = "https://frost.met.no/observations/v0.jsonld"
# spot-id -> (Frost-kilde, navn, oppløsning). Den første per spot er spotens
# HOVEDSTASJON (skrives i obs_<dag>.json, som testlaben leser). Rettet
# 10.12.2026: SN85470 er IKKE Eggum, men KONGSMARKA (68,24N 14,48E, 29 moh) -
# en stasjon uten ett eneste vindelement i availableTimeSeries (45 serier, 0
# vind), derfor 412 hver gang. Frost har ingen Eggum-stasjon. Valgt fra
# frost_probe.md (sources geometry nearest + availableTimeSeries):
# "PT1H" = timeserier i Frost (vind, retning, max(kast PT1H)); "PT10M" =
# vegstasjon med bare 10-minutters serier - aggregeres selv: middel og
# retning = 10-min-verdien kl. hh:00, kast = største 10-min-kast i timen
# (hh-1:00, hh:00], samme mål som max(wind_speed_of_gust PT1H).
STATIONS = {
    "unstad": [("SN85560", "Leknes lufthavn", "PT1H"), ("SN85480", "E10 Gimsøystraumen bru", "PT10M"),
               ("SN86740", "Bø i Vesterålen III", "PT1H")],
    "farstadsanden": [("SN62860", "Fv64 Atlanterhavsvegen", "PT10M"), ("SN62270", "Molde lufthavn", "PT1H"),
                      ("SN62480", "Ona II", "PT1H")],
    "grotfjord": [("SN90270", "Klokkarelvosen", "PT10M"), ("SN90490", "Tromsø - Langnes", "PT1H"),
                  ("SN88690", "Hekkingen fyr", "PT1H")],
    "tromvik": [("SN90295", "Sessøya", "PT10M"), ("SN90270", "Klokkarelvosen", "PT10M")],
    "ersfjordstranda": [("SN88650", "Senja - Botnhamn", "PT1H"), ("SN88690", "Hekkingen fyr", "PT1H")],
    "breivikeidet": [("SN91010", "Fv91 Breivikeidet", "PT10M")],
    "russelv": [("SN91670", "Uløya - Holten", "PT10M"), ("SN90760", "Fakken", "PT1H")],
    "lenangsoyra": [("SN90730", "Grøtsundet - Solheim", "PT10M"), ("SN91670", "Uløya - Holten", "PT10M"),
                    ("SN90760", "Fakken", "PT1H")],
}
ELEMENTS_10M = {"wind_speed": "speed", "wind_from_direction": "dir", "max(wind_speed_of_gust PT10M)": "gust"}
ELEMENTS = {"wind_speed": "speed", "wind_from_direction": "dir", "max(wind_speed_of_gust PT1H)": "gust"}
PROBE_SPOTS = ["unstad", "farstadsanden", "grotfjord", "tromvik", "ersfjordstranda", "breivikeidet", "russelv", "lenangsoyra"]
UA = {"User-Agent": f"nordsurf-wind-obs ({os.environ.get('UA_CONTACT', 'ukjent-kontakt')})"}


def frost_hours(client_id, source, day, end_day=None, elements=None):
    """{t: {speed, dir, gust}} fra én stasjon, døgnet `day` (UTC) - eller
    fra `day` til og med `end_day`. Elementer som mangler i svaret blir None
    (aldri 0). Feil → RuntimeError med status og Frost sin grunn (aldri
    nøkkelen). `elements`: {Frost-element: nøkkel}, standard ELEMENTS."""
    elements = elements or ELEMENTS
    start = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    last = end_day or day
    end = dt.datetime(last.year, last.month, last.day, tzinfo=dt.timezone.utc) + dt.timedelta(days=1)
    ref = f"{start:%Y-%m-%dT%H:%M:%SZ}/{end:%Y-%m-%dT%H:%M:%SZ}"
    r = requests.get(FROST, params={"sources": source, "referencetime": ref, "elements": ",".join(elements), "timeresolutions": "PT1H"},
                     auth=(client_id, ""), headers=UA, timeout=90)
    if r.status_code == 412:          # Frost: ingen data for valget - ikke en feil, bare tomt
        print(f"  {source} {ref}: 412 ({_frost_reason(r)})")
        return {}
    if r.status_code != 200:
        raise RuntimeError(f"Frost {r.status_code}: {_frost_reason(r)}")
    out = {}
    for item in r.json().get("data", []):
        t = item.get("referenceTime", "")[:13] + ":00Z"
        row = out.setdefault(t, {"speed": None, "dir": None, "gust": None})
        for ob in item.get("observations", []):
            key = elements.get(ob.get("elementId"))
            if key and ob.get("value") is not None and row[key] is None:
                row[key] = float(ob["value"])
    return out


def frost_hours_10m(client_id, source, day, end_day=None):
    """Som frost_hours, men fra 10-minutters serier (vegstasjoner): middel og
    retning kl. hh:00, kast = maks av 10-min-kastene i (hh-1:00, hh:00].
    En time uten hh:00-verdi får speed/dir None; kast None uten 10-min-kast."""
    start = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    last = end_day or day
    end = dt.datetime(last.year, last.month, last.day, tzinfo=dt.timezone.utc) + dt.timedelta(days=1)
    # 50 min før døgnstart, så kl. 00 får en hel time med 10-min-kast
    ref = f"{start - dt.timedelta(minutes=50):%Y-%m-%dT%H:%M:%SZ}/{end:%Y-%m-%dT%H:%M:%SZ}"
    r = requests.get(FROST, params={"sources": source, "referencetime": ref, "elements": ",".join(ELEMENTS_10M), "timeresolutions": "PT10M"},
                     auth=(client_id, ""), headers=UA, timeout=120)
    if r.status_code == 412:
        print(f"  {source} {ref}: 412 ({_frost_reason(r)})")
        return {}
    if r.status_code != 200:
        raise RuntimeError(f"Frost {r.status_code}: {_frost_reason(r)}")
    out = {}
    for item in r.json().get("data", []):
        t0 = dt.datetime.fromisoformat(item.get("referenceTime", "").replace("Z", "+00:00"))
        on_hour = t0.minute == 0 and t0.second == 0
        hour = t0.replace(minute=0, second=0, microsecond=0) + (dt.timedelta(0) if on_hour else dt.timedelta(hours=1))
        t = f"{hour:%Y-%m-%dT%H:00Z}"
        row = out.setdefault(t, {"speed": None, "dir": None, "gust": None})
        for ob in item.get("observations", []):
            key = ELEMENTS_10M.get(ob.get("elementId"))
            v = ob.get("value")
            if key is None or v is None:
                continue
            if key == "gust":
                row["gust"] = float(v) if row["gust"] is None else max(row["gust"], float(v))
            elif on_hour and row[key] is None:
                row[key] = float(v)
    return {t: row for t, row in out.items() if t >= f"{start:%Y-%m-%dT%H:00Z}" and t < f"{end:%Y-%m-%dT%H:00Z}"}


def fetch_range(client_id, source, res, first, last, chunk_days=20):
    """Henter [first, last] i biter på chunk_days døgn (Frost-grensen)."""
    out, day = {}, first
    while day <= last:
        end = min(last, day + dt.timedelta(days=chunk_days - 1))
        try:
            out.update(frost_hours_10m(client_id, source, day, end) if res == "PT10M" else frost_hours(client_id, source, day, end))
        except Exception as e:
            print(f"  {source} {day}-{end}: {e}")
        day = end + dt.timedelta(days=1)
    return out


def write_station(source, name, res, hours):
    """Alle timer for én stasjon: data/wind_obs/stasjon_<SN>.json (merge)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"stasjon_{source}.json"
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"station": source, "name": name, "resolution": res, "hours": {}}
    data["hours"].update(hours)
    data["hours"] = dict(sorted(data["hours"].items()))
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path.name


def _frost_reason(r):
    """Frost sin feilgrunn (error.reason/message) - aldri forespørselen selv."""
    try:
        e = r.json().get("error", {})
        return f"{e.get('reason', '')} {e.get('message', '')}".strip()[:200]
    except Exception:
        return (r.text or "")[:200]


def _get(client_id, url, params):
    r = requests.get(url, params=params, auth=(client_id, ""), headers=UA, timeout=90)
    try:
        body = r.json()
    except Exception:
        body = {}
    return r.status_code, body if isinstance(body, dict) else {}, r


def _km(lat1, lon1, lat2, lon2):
    import math
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lon2 - lon1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(a))


def probe(client_id):
    """Diagnose (10.12.2026): hvorfor Eggum ga tomt, og hvilke Frost-
    stasjoner nær spotene som har vind, retning og kast time for time."""
    base = "https://frost.met.no"
    lines, js = ["# Frost-sondering", f"Kjørt {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC", ""], {"eggum": {}, "spots": {}}
    # 1) Eggum
    st, d, r = _get(client_id, f"{base}/sources/v0.jsonld", {"ids": "SN85470"})
    lines += ["## Eggum (SN85470)", "", f"sources?ids=SN85470: {st} {_frost_reason(r) if st != 200 else ''}"]
    for x in d.get("data", []):
        lines.append(f"- {x.get('id')} {x.get('name')} {x.get('geometry', {}).get('coordinates')} masl {x.get('masl')} gyldig {x.get('validFrom')} - {x.get('validTo')} type {x.get('@type')}")
    js["eggum"]["source"] = d.get("data", [])
    st, d, r = _get(client_id, f"{base}/sources/v0.jsonld", {"name": "EGGUM*"})
    lines.append(f"sources?name=EGGUM*: {st}")
    for x in d.get("data", []):
        lines.append(f"- {x.get('id')} {x.get('name')} {x.get('geometry', {}).get('coordinates')} gyldig {x.get('validFrom')} - {x.get('validTo')}")
    st, d, r = _get(client_id, f"{base}/observations/availableTimeSeries/v0.jsonld", {"sources": "SN85470"})
    lines += ["", f"availableTimeSeries?sources=SN85470: {st} {_frost_reason(r) if st != 200 else ''}"]
    ats = d.get("data", [])
    js["eggum"]["available"] = ats
    for x in ats:
        if "wind" in x.get("elementId", ""):
            lines.append(f"- `{x.get('elementId')}` {x.get('timeResolution')} {x.get('timeOffset')} {x.get('validFrom')} - {x.get('validTo')} sensor {x.get('sensorLevelValue')}{x.get('sensorLevelUnit') or ''} perf {x.get('performanceCategory')} exp {x.get('exposureCategory')}")
    wind_elems = sorted({x["elementId"] for x in ats if "wind" in x.get("elementId", "")})
    lines.append(f"({len(ats)} tidsserier totalt, {len(wind_elems)} vindelementer)")
    y = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    ref = f"{y}T00:00:00Z/{y + dt.timedelta(days=1)}T00:00:00Z"
    lines += ["", f"Observasjonskall for {y}, ett element av gangen:", ""]
    for el in list(ELEMENTS) + [e for e in wind_elems if e not in ELEMENTS]:
        for tr in ("PT1H", None):
            params = {"sources": "SN85470", "referencetime": ref, "elements": el}
            if tr:
                params["timeresolutions"] = tr
            st, d, r = _get(client_id, FROST, params)
            n = len(d.get("data", [])) if st == 200 else 0
            lines.append(f"- `{el}` timeresolutions={tr}: {st}, {n} tidspunkt {'' if st == 200 else _frost_reason(r)}")
    st, d, r = _get(client_id, FROST, {"sources": "SN85470", "referencetime": ref, "elements": ",".join(ELEMENTS), "timeresolutions": "PT1H"})
    lines.append(f"- dagens kall (alle tre, PT1H): {st}, {len(d.get('data', [])) if st == 200 else 0} tidspunkt {'' if st == 200 else _frost_reason(r)}")
    lines.append("")
    # 2) nærmeste stasjoner per spot
    spots = {s["id"]: s for s in _load_spots()}
    for sid in PROBE_SPOTS:
        sp = spots.get(sid, {}).get("spot")
        if not sp:
            continue
        lat, lon = sp["lat"], sp["lon"]
        st, d, r = _get(client_id, f"{base}/sources/v0.jsonld",
                        {"types": "SensorSystem", "geometry": f"nearest(POINT({lon} {lat}))", "nearestmaxcount": 25, "validtime": "now"})
        srcs = d.get("data", [])
        lines += [f"## {sid} ({lat:.4f}N {lon:.4f}E)", "", f"sources nearest: {st} {_frost_reason(r) if st != 200 else ''}, {len(srcs)} stasjoner", ""]
        ids = [x["id"] for x in srcs]
        avail = {}
        for k in range(0, len(ids), 10):
            st2, d2, r2 = _get(client_id, f"{base}/observations/availableTimeSeries/v0.jsonld",
                               {"sources": ",".join(ids[k:k + 10]), "elements": "wind_speed,wind_from_direction,max(wind_speed_of_gust PT1H),max(wind_speed_of_gust PT10M),max_wind_speed(wind_from_direction PT1H)"})
            for x in d2.get("data", []):
                if x.get("validTo"):
                    continue
                avail.setdefault(x["sourceId"].split(":")[0], set()).add(f"{x['elementId']}@{x.get('timeResolution')}")
        lines += ["| Stasjon | Navn | km | moh | Vind PT1H | Retning PT1H | Kast PT1H | Alle vindserier |", "|---|---|---|---|---|---|---|---|"]
        rows = []
        for x in srcs:
            c = x.get("geometry", {}).get("coordinates") or [None, None]
            km = _km(lat, lon, c[1], c[0]) if c[0] is not None else None
            a = avail.get(x["id"], set())
            row = {"id": x["id"], "name": x.get("name"), "km": round(km, 1) if km is not None else None, "masl": x.get("masl"),
                   "lat": c[1], "lon": c[0], "series": sorted(a), "county": x.get("county"), "municipality": x.get("municipality")}
            rows.append(row)
            if a:
                lines.append(f"| {x['id']} | {x.get('name')} | {row['km']} | {x.get('masl')} | {'ja' if 'wind_speed@PT1H' in a else '-'} | "
                             f"{'ja' if 'wind_from_direction@PT1H' in a else '-'} | {'ja' if 'max(wind_speed_of_gust PT1H)@PT1H' in a else '-'} | {', '.join(sorted(a))} |")
        lines.append("")
        js["spots"][sid] = rows
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "frost_probe.md").write_text("\n".join(lines), encoding="utf-8")
    (OUT_DIR / "frost_probe.json").write_text(json.dumps(js, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(lines))
    return 0


def _load_spots():
    d = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    return d["spots"] if isinstance(d, dict) else d


def parse_hour_key(t):
    return dt.datetime.strptime(t, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)


def write_obs(spot_id, station, hours):
    """Merger timene inn i dag-filene (én fil per UTC-døgn)."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    by_day = {}
    for t, row in hours.items():
        by_day.setdefault(t[:10], {})[t] = {**row, "station": station}
    written = []
    for day, rows in by_day.items():
        path = OUT_DIR / f"obs_{day}.json"
        data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        data.setdefault(spot_id, {}).update(rows)
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        written.append(path.name)
    return written


def signed_diff(a, b):
    return ((a - b + 180) % 360) - 180


def compare(spot_id, obs, forecast_hours, max_hours=48):
    """Rader (markdown) og snitt: varsel − målt per time, de siste max_hours."""
    rows, dirs, speeds = [], [], []
    fc = {h["t"]: h for h in forecast_hours}
    for t in sorted(obs)[-max_hours:]:
        o, f = obs[t], fc.get(t)
        if not f or o.get("speed") is None or f.get("wind_speed") is None:
            continue
        dd = signed_diff(f["wind_dir"], o["dir"]) if o.get("dir") is not None and f.get("wind_dir") is not None else None
        ds = f["wind_speed"] - o["speed"]
        rows.append(f"| {t} | {o['speed']:.1f} m/s fra {o['dir']:.0f}° | {f['wind_speed']:.1f} m/s fra {f['wind_dir']:.0f}° | {dd:+.0f}° | {ds:+.1f} m/s |"
                    if dd is not None else f"| {t} | {o['speed']:.1f} m/s (retning mangler) | {f['wind_speed']:.1f} m/s fra {f.get('wind_dir')}° | – | {ds:+.1f} m/s |")
        speeds.append(ds)
        if dd is not None:
            dirs.append(dd)
    summary = (f"{len(rows)} timer: retningsfeil snitt {sum(dirs) / len(dirs):+.0f}° (|snitt| {sum(abs(x) for x in dirs) / len(dirs):.0f}°), "
               f"styrkefeil snitt {sum(speeds) / len(speeds):+.1f} m/s" if rows and dirs else f"{len(rows)} timer med felles data")
    return rows, summary


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=2)
    ap.add_argument("--dates", default="")
    args = ap.parse_args(argv)
    client_id = os.environ.get("FROST_CLIENT_ID")
    if not client_id:
        print("FROST_CLIENT_ID mangler - ingen vindmålinger hentet (skyggemodus, ingenting skrevet)")
        return 0
    tokens = [x.strip() for x in args.dates.split(",") if x.strip()]
    if "probe" in tokens:
        return probe(client_id)
    today = dt.datetime.now(dt.timezone.utc).date()
    n_days = args.days
    for x in tokens:
        if x.startswith("siste") and x[5:].isdigit():
            n_days = int(x[5:])
    days = [today - dt.timedelta(days=k) for k in range(n_days)]
    days += [dt.date.fromisoformat(x) for x in tokens if not x.startswith("siste")]
    forecast = json.loads(FORECAST.read_text(encoding="utf-8")) if FORECAST.exists() else {"spots": []}
    fc_hours = {s["id"]: s["hours"] for s in forecast["spots"]}
    lines = [f"# Vindmålinger (Frost) mot met.no-varselet - {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC", "",
             "Skyggemodus: målingene brukes ikke i ratingen. Varselet er det som ligger i forecast.json nå.", ""]
    # sammenhengende blokk (de siste n_days) i ett kall per stasjon, enkeltdøgn hver for seg
    blocks = [(today - dt.timedelta(days=n_days - 1), today)] if n_days > 0 else []
    blocks += [(d, d) for d in sorted(set(days)) if not blocks or not (blocks[0][0] <= d <= blocks[0][1])]
    cache = {}
    for spot_id, stations in STATIONS.items():
        for k, (source, name, res) in enumerate(stations):
            if source not in cache:
                obs = {}
                for a, b in blocks:
                    obs.update(fetch_range(client_id, source, res, a, b))
                cache[source] = obs
                if obs:
                    print(f"  {name} ({source}, {res}): {len(obs)} timer, skrev {write_station(source, name, res, obs)}")
            obs = cache[source]
            if k > 0:
                continue
            if not obs:
                print(f"  {name}: ingen målinger")
                lines += [f"## {spot_id} - {name} ({source})", "", "ingen målinger hentet", ""]
                continue
            print(f"  {spot_id}: hovedstasjon {name}, skrev {len(write_obs(spot_id, f'{name} {source}', obs))} dag-filer")
            rows, summary = compare(spot_id, obs, fc_hours.get(spot_id, []))
            lines += [f"## {spot_id} - {name} ({source})", "", summary, "", "| Time (UTC) | Målt | Varslet (met.no) | Retning varsel − målt | Styrke varsel − målt |", "|---|---|---|---|---|"] + rows + [""]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "compare_latest.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
