"""WW3-arkiv for testlaben (skyøkt 07.10.2026, oppgave 1): henter met.no sin
WAVEWATCH III 4 km (svell/vindsjø hver for seg) for de tidspunktene
testlaben trenger, og lagrer dem kompakt i data/ww3/archive/. Kjøres i
GitHub Actions (.github/workflows/backtest.yml) - thredds.met.no er ikke
nåbar fra skyøkten. Gjenbruker punktsøket i fetcher/ww3_explore.py
(rotert rutenett, nærmeste våte celle), henter BARE enkeltpunkter via
OPeNDAP .ascii, aldri hele filer.

To jobber per kjøring:
1. "Fersk": siste fil i ww3_4km_latest_files, de neste HOURS_AHEAD timene
   for alle spots - arkivet vokser hver uke, så fremtidige observasjoner
   og benchmarks får WW3-tall å sammenligne mot.
2. "Observasjoner": for hvert tidspunkt i backtest.fixed_cases() (og
   loggene, hvis LOGS_REPO finnes) prøves ww3_4km_archive-katalogen for
   den dagen (kjøringene 00/06/12/18Z samme dag, så dagen før). Finnes
   fila, hentes timen. Finnes den ikke (arkivet rekker ikke så langt
   bakover), noteres det - aldri 0.

Filformat (data/ww3/archive/<issued>.json):
  {"issued": "...", "file": "<url>", "time_axis_verified": true, "spots": {spot_id: {"<t UTC>": {hs,dir,tp,phs0,pdir0,ptp0,phs1,pdir1,ptp1, "point": [lat,lon], "dist_km": ..}}}}
Filer uten "time_axis_verified" er fra før tidsakse-oppslaget og lå seks
timer feil - testlaben ignorerer dem, og neste kjøring overskriver dem.
Retningene er allerede "fra" (sea_surface_wave_from_direction, se
ww3_explore.py) - ingen omregning."""
import datetime as dt
import gzip
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ww3_explore as wx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "ww3" / "archive"
POINTS_CACHE = ROOT / "data" / "ww3" / "points.json"
THREDDS = "https://thredds.met.no/thredds"
LATEST_CATALOG = f"{THREDDS}/catalog/ww3_4km_latest_files/catalog.xml"
ARCHIVE_CATALOGS = [f"{THREDDS}/catalog/ww3_4km_archive/catalog.xml", f"{THREDDS}/catalog/fou-hi/ww3_4km_archive/catalog.xml"]
HOURS_AHEAD = 48
UA = {"User-Agent": f"nordsurf-ww3-archive ({os.environ.get('UA_CONTACT', 'ukjent-kontakt')})"}
NS = "{http://www.unidata.ucar.edu/namespaces/thredds/InvCatalog/v1.0}"
XLINK = "{http://www.w3.org/1999/xlink}"


def list_catalog(url):
    r = requests.get(url, headers=UA, timeout=60)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    files = [(d.get("name"), d.get("urlPath")) for d in root.iter(NS + "dataset") if d.get("urlPath")]
    refs = [(c.get(XLINK + "title"), c.get(XLINK + "href")) for c in root.iter(NS + "catalogRef")]
    return files, refs


FIELD_FILE = re.compile(r"^ww3_(?:4km_)?(\d{8})T(\d{2})Z\.nc$")   # latest: ww3_<t>.nc, arkivet: ww3_4km_<t>.nc


def issue_time(name):
    """Utstedelsestid for en RUTENETT-fil (ww3_<dato>T<time>Z.nc). Andre
    filer i samme katalog (f.eks. ww3_POI_SPC_*.nc, punktspektra) gir
    None - de har ikke hs/dir/tp på rutenettet og ga HTTP 400 i første
    Actions-kjøring 07.10.2026."""
    m = FIELD_FILE.match(name or "")
    if not m:
        return None
    return dt.datetime.strptime(m.group(1) + m.group(2), "%Y%m%d%H").replace(tzinfo=dt.timezone.utc)


ROOT_CATALOG = f"{THREDDS}/catalog.xml"
_ARCHIVE_FILES = None   # [(t0, urlPath)], fylles én gang per kjøring


def discover_archive_files(max_requests=25):
    """Alle WW3 4 km-rutenettfiler THREDDS har, funnet fra rotkatalogen:
    følger catalogRef-er som nevner 'ww3' (og under dem år/måned-mapper),
    høyst `max_requests` katalogoppslag. De to gjettede arkiv-URL-ene fra
    første versjon (ww3_4km_archive, fou-hi/ww3_4km_archive) ga begge 404
    07.10.2026 - derfor oppdagelse i stedet for gjetting. Skriver hvilke
    kataloger som ble funnet, så loggen viser hvor arkivet faktisk ligger."""
    global _ARCHIVE_FILES
    if _ARCHIVE_FILES is not None:
        return _ARCHIVE_FILES
    found, seen, queue, requests_left = [], set(), [], max_requests
    for cat in ARCHIVE_CATALOGS + [ROOT_CATALOG, LATEST_CATALOG]:
        queue.append((cat, 0))
    while queue and requests_left > 0:
        url, depth = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        requests_left -= 1
        try:
            files, refs = list_catalog(url)
        except Exception as e:
            print(f"  katalog {url}: {str(e)[:80]}")
            continue
        dated = [(issue_time(n), p) for n, p in files if issue_time(n)]
        if dated:
            print(f"  katalog {url}: {len(dated)} rutenettfiler, {min(dated)[0]:%Y-%m-%dT%H} - {max(dated)[0]:%Y-%m-%dT%H}")
            found += dated
        for title, href in refs:
            sub = href if href.startswith("http") else url.rsplit("/", 1)[0] + "/" + href
            blob = f"{title} {href}".lower()
            is_ww3 = "ww3" in blob
            is_folder = re.search(r"\b(19|20)\d{2}\b|^\d{2}$|^\d{4}$|^\d{6}$", (title or "").strip()) is not None
            if depth == 0 and is_ww3 or depth >= 1 and (is_ww3 or is_folder):
                if depth < 3:
                    queue.append((sub, depth + 1))
    _ARCHIVE_FILES = sorted(set(found))
    if not _ARCHIVE_FILES:
        print("  ingen WW3-rutenettfiler funnet i noen katalog")
    return _ARCHIVE_FILES


def find_archive_file(target):
    """URL (dodsC) til en fil som dekker `target` (UTC), eller None. Velger
    den nyeste utstedelsen som ligger før tidspunktet (en fil dekker
    normalt ~3 døgn fra utstedelsen)."""
    candidates = [(t0, path) for t0, path in discover_archive_files() if 0 <= (target - t0).total_seconds() / 3600 < 72]
    if not candidates:
        return None
    t0, path = max(candidates, key=lambda x: x[0])
    return f"{THREDDS}/dodsC/{path}", t0


def latest_file():
    files, _ = list_catalog(LATEST_CATALOG)
    dated = [(issue_time(n), p) for n, p in files if issue_time(n)]
    if not dated:
        raise RuntimeError("ingen daterte filer i ww3_4km_latest_files")
    t0, path = max(dated)
    return f"{THREDDS}/dodsC/{path}", t0


# Urimelige verdier (fyllverdier som -999 og 9,97e36, NaN) skal bli None - aldri et
# tall som ser ut som en måling (grunnregelen). Grenser per variabeltype.
# Høyde og vindstyrke må være OVER 0: en bokstavelig 0,0 er "kilden dekker ikke
# punktet", ikke flatt hav (CLAUDE.md, grunnregelen, 09.12.2026).
LIMITS = {"h": (0.0, 30.0), "t": (1.0, 40.0), "d": (0.0, 360.0), "w": (0.0, 60.0)}   # periode under 1 s = "0 s"-mønsteret, aldri gyldig
STRICT_POSITIVE = ("h", "w")


def var_kind(var):
    if var in ("dir", "dp", "dd") or var.startswith("pdir"):
        return "d"
    if var in ("tp", "t01", "t02", "t0m1") or var.startswith(("ptp", "pt01c", "pt02c")):
        return "t"
    if var == "ff":
        return "w"
    return "h"


def sane(var, value):
    if value is None or value != value:
        return None
    kind = var_kind(var)
    lo, hi = LIMITS[kind]
    if kind in STRICT_POSITIVE and value <= lo:
        return None
    return value if lo <= value <= hi else None


def drop_empty_partitions(row):
    """En partisjon med periode None (eller 0, gjort til None i sane()) er
    FRAVÆRENDE, ikke et svell på 0 m: da blir høyde, retning og middelperiode
    også None (kontrollørens oppfølging 07.10.2026 - samme grunnregel som
    Unstad 'svell 0,0 m, periode 0 s'). Det samme når høyden mangler.
    Vindretning uten vindstyrke er heller ingen måling."""
    for p in ("0", "1"):
        if row.get("ptp" + p) is None or ("phs" + p in row and row.get("phs" + p) is None):
            for k in ("phs", "pdir", "ptp", "pt01c"):
                if k + p in row:
                    row[k + p] = None
    if row.get("tp") is None or ("hs" in row and row.get("hs") is None):
        for k in ("hs", "dir", "dp", "tp", "t01"):
            if k in row:
                row[k] = None
    if "ff" in row and row.get("ff") is None:
        row["dd"] = None
    return row


def parse_1d(text, varname):
    """Verdiene i en 1-D variabel (f.eks. time) fra en DAP2 .ascii-respons:
    header-linja 'time[48]' etterfulgt av én linje med kommaseparerte tall."""
    marker = f"\n{varname}["
    start = text.index(marker) + 1
    start = text.index("\n", start) + 1
    line = text[start:].splitlines()[0]
    return [float(x) for x in line.split(",") if x.strip()]


def time_axis(base_url):
    """Hele tidsaksen i fila som UTC-datetimes (sekunder siden 1970 hos
    met.no). Første versjon ANTOK at indeks k = utstedelse + k timer - den
    tidsakse-sjekken kontrolløren ba om (07.10.2026) viste at fila utstedt
    06Z begynner kl. 00Z (seks analysetimer først), så alt hentet før
    sjekken lå seks timer feil. Nå slås indeksen alltid opp i aksen."""
    wx.BASE = base_url
    times = parse_1d(wx.fetch_ascii("time"), "time")
    axis = [dt.datetime.fromtimestamp(x, dt.timezone.utc) for x in times]
    if not axis or any(abs((b - a).total_seconds() - 3600) > 1 for a, b in zip(axis, axis[1:])):
        raise RuntimeError("tidsaksen er tom eller ikke hel time per indeks")
    return axis


def index_of(axis, target):
    """Indeksen i tidsaksen for et helt klokkeslett, eller None."""
    for k, t in enumerate(axis):
        if abs((t - target).total_seconds()) < 60:
            return k
    return None


# Alt som lagres ved hver kjøring (oppgave 3, Theodors ja 09.12.2026): total
# (hs, middelretning dir, topperetning dp, topperiode tp, middelperiode t01),
# begge partisjonene i fila (0 = vindsjø, 1 = svell - rutenettfila har bare
# disse to) med høyde/retning/topperiode/middelperiode, og modellvinden.
RUN_VARS = ["hs", "dir", "dp", "tp", "t01",
            "phs0", "pdir0", "ptp0", "pt01c0",
            "phs1", "pdir1", "ptp1", "pt01c1",
            "ff", "dd"]
ROUND = {"h": 2, "t": 1, "d": 0, "w": 1}


def rounded(var, value):
    if value is None:
        return None
    r = round(value, ROUND[var_kind(var)])
    return int(r) if ROUND[var_kind(var)] == 0 else r


def fetch_point_hours(base_url, i, j, idx_from, idx_to, variables=None, compact=False):
    """Rader (dict per time) for tidsindeksene idx_from..idx_to (inkl.).
    `variables` (standard wx.VARS, som før) velger feltene; `compact` runder
    til lagringspresisjon (høyde 2 desimaler, periode og vind 1, retning hel)."""
    variables = variables or wx.VARS
    wx.BASE = base_url
    expr = ",".join(f"{v}.{v}[{idx_from}:1:{idx_to}][{i}][{j}]" for v in variables)
    text = wx.fetch_ascii(expr)
    cols = {}
    for v in variables:
        rows = wx.parse_grid_block(text, v)
        cols[v] = [sane(v, r[0]) if r else None for r in rows]
    n = min(len(c) for c in cols.values())
    rnd = (lambda v, x: rounded(v, x)) if compact else (lambda v, x: round(x, 2))
    return [drop_empty_partitions({v: (None if cols[v][k] is None else rnd(v, cols[v][k])) for v in variables}) for k in range(n)]


def load_points():
    return json.loads(POINTS_CACHE.read_text(encoding="utf-8")) if POINTS_CACHE.exists() else {}


def ensure_points(spots, base_url):
    """Rutenettindeks per spot (nærmeste våte celle til havpunktet) - søkes én
    gang og mellomlagres i data/ww3/points.json (rutenettet er fast)."""
    pts = load_points()
    wx.BASE = base_url
    for s in spots:
        if s["id"] in pts:
            continue
        o = s["offshore"]
        found = wx.find_point(o["lat"], o["lon"])
        if found:
            i, j, la, lo, dist = found
            pts[s["id"]] = {"i": i, "j": j, "lat": la, "lon": lo, "dist_km": round(dist, 1)}
            print(f"  {s['name']}: punkt ({la:.4f},{lo:.4f}) indeks ({i},{j}), {dist:.1f} km fra havpunktet")
        else:
            print(f"  {s['name']}: ingen våt celle funnet")
        time.sleep(1.0)
    POINTS_CACHE.parent.mkdir(parents=True, exist_ok=True)
    POINTS_CACHE.write_text(json.dumps(pts, ensure_ascii=False, indent=1), encoding="utf-8")
    return pts


def hour_key(t):
    return t.strftime("%Y-%m-%dT%H:00Z")


def write_archive(issued, file_url, spots_data):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUT_DIR / f"{issued:%Y-%m-%dT%H}.json"
    existing = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"issued": issued.isoformat(), "file": file_url, "spots": {}}
    if not existing.get("time_axis_verified"):
        # fila er fra før tidsakse-oppslaget (07.10.2026): alt i den lå seks
        # timer feil - kast innholdet, behold bare det som hentes nå
        existing = {"issued": issued.isoformat(), "file": file_url, "spots": {}}
    existing["time_axis_verified"] = True
    for sid, hours in spots_data.items():
        existing["spots"].setdefault(sid, {}).update(hours)
    path.write_text(json.dumps(existing, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# Lagring ved hver «Hent varsel» (oppgave 3, Theodors ja 09.12.2026)
# ---------------------------------------------------------------------------
# Én fil per WW3-utstedelse (ikke per varselkjøring): data/ww3/runs/<utstedt>.json.gz.
# Varselet kjører hver tredje time, WW3 kommer 2-4 ganger i døgnet - en kjøring
# som finner utstedelsen allerede lagret, leser den fra disk og henter bare spots
# som mangler. Kompakt: én liste per time i RUN_VARS-rekkefølge, gzip.
RUNS_DIR = ROOT / "data" / "ww3" / "runs"
STORE_HOURS = 66


def run_path(issued, runs_dir=None):
    return Path(runs_dir or RUNS_DIR) / f"{issued:%Y-%m-%dT%H}.json.gz"


def load_run(issued, runs_dir=None):
    """{spot_id: {"<t UTC>": {felt: verdi}}} for en lagret utstedelse, eller {}."""
    path = run_path(issued, runs_dir)
    if not path.exists():
        return {}
    try:
        d = json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
    except Exception as e:
        print(f"  WW3-lager {path.name} kunne ikke leses: {e}")
        return {}
    fields, out = d["fields"], {}
    for sid, sp in d.get("spots", {}).items():
        t0 = dt.datetime.strptime(sp["start"], "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
        out[sid] = {hour_key(t0 + dt.timedelta(hours=k)): dict(zip(fields, row)) for k, row in enumerate(sp["rows"])}
    return out


def write_run(issued, file_url, spot_hours, points, runs_dir=None):
    """Skriver/oppdaterer lageret for én utstedelse. spot_hours = {spot_id:
    {"<t UTC>": rad}} med påfølgende hele timer. Manglende verdier er null
    (None), aldri 0. Returnerer stien."""
    path = run_path(issued, runs_dir)
    path.parent.mkdir(parents=True, exist_ok=True)
    spots = {}
    for sid, hours in sorted(spot_hours.items()):
        if not hours:
            continue
        keys = sorted(hours)
        p = points.get(sid, {})
        spots[sid] = {"start": keys[0], "point": [p.get("lat"), p.get("lon")], "dist_km": p.get("dist_km"),
                      "rows": [[hours[k].get(v) for v in RUN_VARS] for k in keys]}
    doc = {"issued": issued.isoformat(), "file": file_url, "fields": RUN_VARS, "time_axis_verified": True,
           "note": "Retninger er fra-retninger. 0 = vindsjø, 1 = svell. null = mangler (aldri 0).", "spots": spots}
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    path.write_bytes(gzip.compress(raw, compresslevel=9, mtime=0))
    return path


def store_latest(spots, deadline, url=None, t0=None, axis=None, points=None, runs_dir=None, fetch=None, clock=time.monotonic):
    """Henter (eller leser fra lageret) WW3 for siste utstedelse for alle
    `spots` (dicts med "id"), STORE_HOURS timer fra utstedelsen, og lagrer.
    Returnerer (url, t0, {spot_id: {t: rad}}, notater). Spots som ikke rekkes
    før `deadline` (monotonic) får et notat, ikke tall. Kaster aldri for en
    enkelt spot - kalleren pakker hele kallet i try/except."""
    if url is None:
        url, t0 = latest_file()
    if axis is None:
        axis = time_axis(url)
    k0 = index_of(axis, t0)
    if k0 is None:
        raise RuntimeError("utstedelsestiden finnes ikke i tidsaksen")
    pts = load_points() if points is None else points
    fetch = fetch or fetch_point_hours
    have = load_run(t0, runs_dir)
    k1 = min(k0 + STORE_HOURS - 1, len(axis) - 1)
    out, notes, new = {}, [], 0
    for s in spots:
        sid = s["id"]
        if sid in have and len(have[sid]) >= k1 - k0 + 1:
            out[sid] = have[sid]
            continue
        if clock() > deadline:
            notes.append((sid, "tidsgrense nådd"))
            continue
        p = pts.get(sid)
        if not p:
            notes.append((sid, "ingen WW3-punkt i data/ww3/points.json"))
            continue
        try:
            rows = fetch(url, p["i"], p["j"], k0, k1, variables=RUN_VARS, compact=True)
            out[sid] = {hour_key(axis[k0 + k]): rows[k] for k in range(len(rows))}
            new += 1
        except Exception as e:
            notes.append((sid, f"feil: {str(e)[:100]}"))
    if new:
        merged = {**have, **out}
        write_run(t0, url, merged, pts, runs_dir)
    return url, t0, out, notes


# ---------------------------------------------------------------------------
# Fasitdatoer fra thredds-arkivet (oppgave 3): hele døgnet, time for time
# ---------------------------------------------------------------------------
ARCHIVE_FILES = f"{THREDDS}/dodsC/ww3_4km_archive_files"


def archive_url(issued):
    return f"{ARCHIVE_FILES}/{issued:%Y/%m/%d}/ww3_4km_{issued:%Y%m%dT%H}Z.nc"


def backfill_day(day, spot_ids, pts):
    """WW3 for hele døgnet `day` (date, UTC) time for time for spot_ids, fra
    arkivfila utstedt kl. 00Z samme dag (ellers 18Z eller 12Z dagen før, som
    også dekker 00-23). Skriver til data/ww3/archive/<utstedt>.json (samme format som
    testlaben leser, med alle RUN_VARS). Returnerer (utstedt, antall timer
    per spot) eller (None, grunn)."""
    start = dt.datetime(day.year, day.month, day.day, tzinfo=dt.timezone.utc)
    wx.TIMEOUT_S = max(wx.TIMEOUT_S, 240)   # bare i arkivhentingen - varselkjøringen beholder 60 s
    tried = []
    for issued in (start, start - dt.timedelta(hours=6), start - dt.timedelta(hours=12)):
        url = archive_url(issued)
        try:
            axis = time_axis(url)
        except Exception as e:
            tried.append(f"{issued:%Y-%m-%dT%H}Z: {str(e)[:60]}")
            continue
        ka, kb = index_of(axis, start), index_of(axis, start + dt.timedelta(hours=23))
        if ka is None or kb is None:
            tried.append(f"{issued:%Y-%m-%dT%H}Z: dekker ikke hele døgnet")
            continue
        data, counts = {}, {}
        for sid in spot_ids:
            p = pts.get(sid)
            if not p:
                counts[sid] = "intet punkt"
                continue
            for attempt in range(3):
                try:
                    rows = fetch_point_hours(url, p["i"], p["j"], ka, kb, variables=RUN_VARS, compact=True)
                    break
                except Exception as e:
                    rows = None
                    err = str(e)[:60]
                    if attempt < 2:
                        time.sleep(5)
            if rows is None:
                counts[sid] = f"feil: {err}"
                continue
            data[sid] = {hour_key(axis[ka + k]): {**rows[k], "point": [p["lat"], p["lon"]], "dist_km": p["dist_km"]} for k in range(len(rows))}
            counts[sid] = len(rows)
        if data:
            write_archive(issued, url, data)
        return issued, counts
    return None, "; ".join(tried)


def main():
    spots = [s for s in json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"] if s.get("enabled")]
    # 1. fersk
    try:
        url, t0 = latest_file()
        print("Siste fil:", url, t0)
        axis = time_axis(url)
        k0 = index_of(axis, t0)
        if k0 is None:
            raise RuntimeError(f"utstedelsestiden {t0:%Y-%m-%dT%H}Z finnes ikke i tidsaksen ({axis[0]:%Y-%m-%dT%H}Z - {axis[-1]:%Y-%m-%dT%H}Z)")
        print(f"  tidsakse: {len(axis)} timer fra {axis[0]:%Y-%m-%dT%H}Z, utstedelsen er indeks {k0}")
        pts = ensure_points(spots, url)
        data = {}
        for s in spots:
            p = pts.get(s["id"])
            if not p:
                continue
            k1 = min(k0 + HOURS_AHEAD - 1, len(axis) - 1)
            rows = fetch_point_hours(url, p["i"], p["j"], k0, k1)
            data[s["id"]] = {hour_key(axis[k0 + k]): {**rows[k], "point": [p["lat"], p["lon"]], "dist_km": p["dist_km"]} for k in range(len(rows))}
            print(f"  {s['name']}: {len(rows)} timer")
            time.sleep(1.0)
        print("Skrev", write_archive(t0, url, data))
    except Exception as e:
        print("Fersk henting feilet:", e)
        pts = load_points()
    # 2. observasjonstidspunkter
    import backtest
    targets = {}
    for c in backtest.fixed_cases():
        targets.setdefault(c["spot"], set()).add(c["t"])
    if os.environ.get("LOGS_REPO") and os.environ.get("LOGS_TOKEN"):
        try:
            import sources
            for c in backtest.log_cases(sources.github_logs()):
                targets.setdefault(c["spot"], set()).add(c["t"])
        except Exception as e:
            print("Logger kunne ikke hentes:", e)
    have = backtest.load_ww3_archive()   # bare filer med verifisert tidsakse - resten hentes på nytt og overskrives
    missing = {sid: sorted(t for t in ts if t not in have.get(sid, {})) for sid, ts in targets.items()}
    by_file = {}
    for sid, ts in missing.items():
        p = pts.get(sid)
        if not p:
            continue
        for t in ts:
            target = dt.datetime.strptime(t, "%Y-%m-%dT%H:%MZ").replace(tzinfo=dt.timezone.utc)
            found = find_archive_file(target)
            if not found:
                print(f"  {sid} {t}: ingen arkivfil dekker tidspunktet")
                continue
            url, t0 = found
            by_file.setdefault((url, t0), []).append((sid, target))
    for (url, t0), items in by_file.items():
        data = {}
        try:
            axis = time_axis(url)
        except Exception as e:
            print(f"  {url}: {e} - hopper over fila")
            continue
        for sid, target in items:
            p = pts[sid]
            k = index_of(axis, target)
            if k is None:
                print(f"  {sid} {hour_key(target)}: ikke i tidsaksen til {url}")
                continue
            try:
                rows = fetch_point_hours(url, p["i"], p["j"], k, k)
            except Exception as e:
                print(f"  {sid} {target}: {e}")
                continue
            if rows:
                data.setdefault(sid, {})[hour_key(target)] = {**rows[0], "point": [p["lat"], p["lon"]], "dist_km": p["dist_km"]}
                print(f"  {sid} {hour_key(target)}: svell {rows[0]['phs1']} m/{rows[0]['ptp1']} s fra {rows[0]['pdir1']}°, vindsjø {rows[0]['phs0']} m")
            time.sleep(1.0)
        if data:
            print("Skrev", write_archive(t0, url, data))


if __name__ == "__main__":
    main()
