"""Inndata-arkiv for testlaben (skyøkt 07.10.2026, oppgave 1): en kompakt
kopi av INNDATAENE per time i docs/data/forecast.json (ikke resultatet -
det ligger i data/forecast_archive/), så en benchmark eller logg for et
tidspunkt kan re-rates med andre varianter senere. Leser bare forecast.json
og skriver data/backtest/inputs/<generert>.json.gz. Kjøres av
.github/workflows/backtest.yml (og kan kjøres lokalt).

S52 a (svar.md 27.11.2026 kl. 10.25): nye bilder skrives komprimert (gzip),
og alt som leser mappa leser begge slag (read_snapshot() og
snapshot_files() under - bruk dem, ikke en egen *.json-glob). De gamle
.json-filene blir liggende urørt: ingenting slettes, konverteres eller
skrives om. Fila er lik byte for byte for samme bilde (mtime 0 og tomt
filnavn i gzip-hodet, sorterte nøkler, fast nivå 9), så en ny kjøring med
samme varsel ikke gir støy i git. JSON-en inni er den samme som før, bare
med nøklene sortert: `gunzip -c fil.json.gz` viser den.

S40 (svar.md 24.11.2026 kl. 22.25): lagres også hver dag. «Hent varsel»
(.github/workflows/forecast.yml) kjører `backtest_inputs.py --daglig` etter
publish.py: døgnets første varsel (UTC) lagres, senere kjøringer samme døgn
gjør ingenting. Fila følger med i den commiten boten uansett lager
(«Nytt varsel (læringsdata)»), så det blir ingen ekstra commit. Før lå bare
mandagens bilde i git, og en hendelse som Unstad lørdag 21.11.2026 var ikke
med. Spots med status «hemmelig» lagres aldri her (forecast.json er uten dem
etter publish.py, og main() hopper over dem uansett).

Bare de første INPUT_HOURS timene per spot lagres (benchmarks/logger gjelder
nær nåtid; langtidsrader er anslag uansett)."""
import gzip
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORECAST = ROOT / "docs" / "data" / "forecast.json"
OUT_DIR = ROOT / "data" / "backtest" / "inputs"
INPUT_HOURS = 72
INPUT_KEYS = ("bw_height", "bw_dir", "bw_period", "bw_height_max", "bw_interpolated", "swell_offshore", "height_offshore",
              "dir_offshore", "period", "swell_model", "secondary_swell_height", "secondary_swell_dir", "secondary_swell_period",
              "height_spot_model", "turn", "wind_speed", "wind_dir", "gust", "wind_source", "tide", "light", "daylight",
              # S29 c del 1 (24.11.2026): samlet sjø og vindsjø-del ute, så regelen for lang sjø kan prøves bakover
              "total_model", "bw_period_real_max_3h", "total_height_offshore", "total_dir_offshore", "total_period_offshore",
              "wind_wave_height_offshore", "wind_wave_dir_offshore", "wind_wave_period_offshore",
              # K3 (fysikk-kontrolløren 25.11.2026): regelen for lang sjø hopper over timer der svellet er glattet (M3).
              # Uten merket ville en avspilling av arkivet regnet slike timer annerledes enn henteren gjorde.
              "swell_despiked",
              # 09.12.2026 (svar.md kl. 14.30, krav 7): skyggepunktets rå BarentsWatch-tall (høyde, toppperiode og retning),
              # så flytting av punktet (ROADMAP N) kan måles senere. Ingen endring i ratingen.
              "bw_height_shadow", "bw_period_shadow", "bw_dir_shadow")


def snapshot(fc):
    """Inndata-bildet av et varsel: de første INPUT_HOURS timene per spot, bare INPUT_KEYS, og bare verdier som
    finnes (None lagres ikke, så «mangler» blir aldri et tall). Spots med status «hemmelig» er aldri med."""
    # time_axis_verified: timene er varselets egne («t» i forecast.json, UTC), ikke et oppslag i en modellfil.
    # backtest.load_inputs_archive() leser bare filer med merket (K3: uten det ble arkivet aldri lest av testlaben).
    out = {"generated": fc["generated"], "time_axis_verified": True, "spots": {}}
    for s in fc["spots"]:
        if s.get("status") == "hemmelig":
            continue
        out["spots"][s["id"]] = {h["t"]: {k: h.get(k) for k in INPUT_KEYS if h.get(k) is not None} for h in s["hours"][:INPUT_HOURS]}
    return out


SUFFIX_GZ = ".json.gz"     # nye bilder (S52 a)
SUFFIX_JSON = ".json"      # bildene fra før 27.11.2026 - leses som før, skrives aldri


def encode(out):
    """Bildet som gzip-bytes. Samme bilde gir alltid samme bytes (med samme zlib): mtime 0 og tomt filnavn i hodet,
    sorterte nøkler og fast nivå. Nøkkelrekkefølgen er eneste forskjell fra den gamle .json-fila - dataene er de samme."""
    raw = json.dumps(out, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode("utf-8")
    buf = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", compresslevel=9, fileobj=buf, mtime=0) as g:
        g.write(raw)
    return buf.getvalue()


def read_snapshot(path):
    """Leser ett bilde, komprimert eller ikke. En ødelagt eller avkuttet fil gir en feil (EOFError, gzip.BadGzipFile,
    zlib.error eller ValueError) - aldri et halvt bilde: gzip sjekker både slutten av strømmen og kontrollsummen."""
    path = Path(path)
    data = path.read_bytes()
    if path.name.endswith(".gz"):
        data = gzip.decompress(data)
    d = json.loads(data.decode("utf-8"))
    if not isinstance(d, dict):
        raise ValueError(f"{path.name}: ikke et inndata-bilde (venter et objekt, fikk {type(d).__name__})")
    return d


def snapshot_files(inputs_dir):
    """[(tidsstempel, [stier])] sortert etter tidsstempel, for begge slag. Finnes samme tidsstempel i begge slag, står
    den komprimerte fila først (det er den som brukes - se backtest.load_inputs_archive()). Andre filer i mappa
    (f.eks. en .tmp etter en avbrutt skriving) er ikke med."""
    by_stamp = {}
    for suffix in (SUFFIX_GZ, SUFFIX_JSON):
        for f in Path(inputs_dir).glob(f"*{suffix}"):
            by_stamp.setdefault(f.name[:-len(suffix)], []).append(f)
    return sorted(by_stamp.items())


def has_day(out_dir, generated):
    """Finnes det allerede et bilde fra samme døgn (UTC) som dette varselet - komprimert eller ikke?"""
    return any(any(Path(out_dir).glob(f"{generated[:10]}T*{suffix}")) for suffix in (SUFFIX_GZ, SUFFIX_JSON))


def main(argv=None, forecast_path=FORECAST, out_dir=OUT_DIR):
    """Skriver bildet (komprimert) og returnerer stien. Ingenting (None) når døgnet allerede har et bilde (--daglig),
    eller når nøyaktig denne timen alt ligger ukomprimert fra før (den fila røres aldri, og timen skal ikke ligge dobbelt)."""
    argv = sys.argv[1:] if argv is None else argv
    fc = json.loads(Path(forecast_path).read_text(encoding="utf-8"))
    out_dir = Path(out_dir)
    if "--daglig" in argv and has_day(out_dir, fc["generated"]):
        print(f"Døgnet {fc['generated'][:10]} har allerede et inndata-bilde, skriver ikke et nytt")
        return None
    out = snapshot(fc)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = fc["generated"][:13].replace(":", "")
    old = out_dir / f"{stamp}{SUFFIX_JSON}"
    if old.exists():
        print(f"{old.name} finnes fra før (ukomprimert) og røres ikke, skriver ikke {stamp}{SUFFIX_GZ} ved siden av")
        return None
    path = out_dir / f"{stamp}{SUFFIX_GZ}"
    data = encode(out)
    if path.exists() and path.read_bytes() == data:
        print(f"{path} er uendret ({len(data) // 1024} KB)")
        return path
    # skriv ved siden av og bytt navn: en avbrutt kjøring skal ikke etterlate en avkuttet .json.gz som opptar døgnet
    tmp = out_dir / f"{stamp}{SUFFIX_GZ}.tmp"
    try:
        tmp.write_bytes(data)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    print(f"Skrev {path} ({len(data) // 1024} KB komprimert, {len(gzip.decompress(data)) // 1024} KB ukomprimert)")
    return path


if __name__ == "__main__":
    main()
