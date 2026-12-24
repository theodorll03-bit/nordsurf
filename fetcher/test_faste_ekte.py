"""Kopiene av ekte varseltimer i test_rating.py skal være like de lagrede timene (gjennomgangen 24.12.2026, funn 4).

De faste observasjonene i test_rating.py kaller rate() med timer som er skrevet inn for hånd i testfila. Denne testen
sjekker at hver slik kopi, for de observasjonene som bygger på EKTE varseltimer, er lik den lagrede timen i
data/observasjoner/<spot>_timer.json og/eller data/backtest/inputs/<kjøring>.json(.gz), felt for felt:

  - tall: avvik høyst TOL (0,005 - kopiene er rundet til 2-4 desimaler),
  - tekst og sannhetsverdier: like,
  - et felt som bare finnes på én side (og ikke er None der) er et avvik.

Kjente avvik står i KJENTE_AVVIK med begrunnelse. Testen krever at avvikene er NØYAKTIG de kjente: et nytt avvik
(kopien eller fila er endret) feiler, og det gjør også et kjent avvik som har forsvunnet (lista skal ikke råtne).

Kopiene leses fra kildeteksten til test_rating.py (ast), uten å kjøre den fila. Bare tilordningene som trengs kjøres.
Ingen nett, ingen git (CI sjekker ut med dybde 1).

IKKE SJEKKET, fordi inndataene i testen er konstruerte og ikke kopiert fra en lagret time (se KONSTRUERTE):
  Grøtfjord 24.09, Grøtfjord 25.09, Lenangsøyra 26.09, Unstad 26.09 kl. 14:45 (test 16.1) og Farstadsanden 338 grader
  (Nordneset, test 20.3). Unstad 26.09 har fra 24.12.2026 også de ekte timene kl. 12Z og 13Z (test 16.1b, h_2609),
  og de sjekkes her.
IKKE SJEKKET, fordi ingen lagret kjøring i data/ har timen (se UTEN_LAGRET): Breivikeidet 17.11 kl. 07Z og 10Z,
  22.11 kl. 07Z og 11-13Z, 26.11 kl. 07Z, 09Z og 11Z.

Funnet første gang (24.12.2026): Grøtfjord 26.09 i test 8 (g26) er timen kl. 17Z i kjøringen kl. 15Z (commit 04b0a52),
ikke 15Z som kommentaren sier. Den lagrede 15Z-timen gir også 0 stjerner og flatt. Russelv 16.11 (rus_1611) mangler
swell_model, tide og bw_interpolated, men gir samme svar. Alle andre 44 kopier stemmer. Begrensning: de 12 feltene i
g26 står som kjente avvik og sjekkes derfor i praksis ikke (data/ har ingen 17Z-time for Grøtfjord 26.09).

Svakhet: breivikeidet_timer.json (alle sju timene), russelv_timer.json og farstadsanden_timer.json (15.10 kl. 15Z) sier
selv at timene er hentet fra test_rating.py (test 27, 34, 36 og 46) eller fra en privat kopi av det publiserte varselet.
For dem fanger testen at kopiene glir fra hverandre, men er ikke et uavhengig bevis for at tallene var det appen viste.
Farstadsanden 15.10 er dessuten delvis konstruert: ekte kjøring (15.10 kl. 15Z), men BarentsWatch er byttet til det nye
punktet (data/bw_point_search/snitt_2026-10-15.md); kjøringen publiserte selv det gamle punktet med 0,71 m. Unstad
27.09/03.10 og Grøtfjord 26.09 er fra git-historikken til docs/data/forecast.json, og Unstad desember fra
data/backtest/inputs (henterens eget arkiv).

Rå kildesvar (del 2 av oppgaven): ingen observasjon har lagrede rå svar fra kildene sources.py bruker. Det eneste
rå API-svaret er fetcher/fixtures/bw_raw_unstad_2026-09-26.json - én BarentsWatch-time (15:00Z) ved Unstad, uten
Open-Meteo, met.no eller tidevann, og ikke timen for observasjonen (ca. 12:45Z). data/ww3/archive/ har WW3-uttrekk
(hs, retning, tp, svellpartisjoner) for flere observasjonsdager, og data/bw_point_search/snitt_2026-10-15.md har et
BarentsWatch-snitt, men det er uttrekk, ikke svar sources.py kan lese, og WW3 er ingen kilde i ratingen. Derfor finnes
ingen test som kjører en observasjon gjennom sources.py og fetch.py.
"""
import ast
import gzip
import json
import math
import sys
from pathlib import Path

FETCHER = Path(__file__).resolve().parent
ROOT = FETCHER.parent
sys.path.insert(0, str(FETCHER))

TOL = 0.005
SRC = (FETCHER / "test_rating.py").read_text(encoding="utf-8")
TREE = ast.parse(SRC)


# ---------------------------------------------------------------------------
# Kopiene i test_rating.py
# ---------------------------------------------------------------------------

def _binds(node):
    """Navnene en toppnivå-setning binder."""
    if isinstance(node, ast.Assign):
        return {t.id for t in node.targets if isinstance(t, ast.Name)}
    if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
        return {node.name}
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return {(a.asname or a.name).split(".")[0] for a in node.names}
    return set()


def _run_defs(names):
    """Kjør bare de toppnivå-setningene i test_rating.py som binder `names`, i rekkefølge. Gir navnerommet."""
    stmts = [n for n in TREE.body if _binds(n) & set(names)]
    missing = set(names) - set().union(*(_binds(n) for n in stmts))
    assert not missing, f"fant ikke {missing} i test_rating.py"
    ns = {}
    exec(compile(ast.Module(body=stmts, type_ignores=[]), "test_rating.py", "exec"), ns)
    return ns


def _inline_rate_arg(name):
    """Første argument til rate() i `name = rate({...}, ...)` (timen står rett i kallet)."""
    for n in TREE.body:
        if isinstance(n, ast.Assign) and _binds(n) == {name} and isinstance(n.value, ast.Call):
            return ast.literal_eval(n.value.args[0])
    raise AssertionError(f"fant ikke {name} = rate(...) i test_rating.py")


NS = _run_defs(["h_2609", "h_2709", "h_0310", "H27", "rus_1611", "bre_1711", "_dt36", "_tide36", "ev36", "tide36", "rad36",
                "bre_2211", "rad46", "bre_2611", "H38"])


# ---------------------------------------------------------------------------
# De lagrede timene
# ---------------------------------------------------------------------------

def _timer(spot, t):
    d = json.loads((ROOT / "data" / "observasjoner" / f"{spot}_timer.json").read_text(encoding="utf-8"))
    entry = d["timer"].get(t)
    assert entry is not None and entry.get("inndata"), f"{spot}_timer.json har ikke {t}"
    return entry["inndata"]


def _inputs(run, spot, t):
    base = ROOT / "data" / "backtest" / "inputs" / run
    path = base.with_suffix(".json")
    if path.exists():
        d = json.loads(path.read_text(encoding="utf-8"))
    else:
        with gzip.open(base.with_suffix(".json.gz"), "rt", encoding="utf-8") as f:
            d = json.load(f)
    hour = d["spots"][spot].get(t)
    assert hour is not None, f"data/backtest/inputs/{run} har ikke {spot} {t}"
    return hour


# ---------------------------------------------------------------------------
# Sammenligningen
# ---------------------------------------------------------------------------

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def diff(kopi, lagret, prefix=""):
    """{felt: tekst} for hvert felt som ikke stemmer. Felt som er None på én side og mangler på den andre, er like."""
    out = {}
    for k in sorted(set(kopi) | set(lagret)):
        if k == "t" and not prefix:
            continue   # klokkeslettet er nøkkelen i oppslaget, ikke et inndatafelt
        a, b = kopi.get(k), lagret.get(k)
        key = prefix + k
        if a is None and b is None:
            continue
        if a is None:
            out[key] = f"mangler i kopien (lagret {b!r})"
        elif b is None:
            out[key] = f"bare i kopien ({a!r})"
        elif isinstance(a, dict) and isinstance(b, dict):
            out.update(diff(a, b, key + "."))
        elif _num(a) and _num(b):
            if not math.isclose(a, b, abs_tol=TOL):
                out[key] = f"kopi {a!r}, lagret {b!r}"
        elif a != b:
            out[key] = f"kopi {a!r}, lagret {b!r}"
    return out


# ---------------------------------------------------------------------------
# Tilfellene
# ---------------------------------------------------------------------------

def _cases():
    c = []   # (navn, spot, tid, kopi, [(kildenavn, lagret time)])
    c.append(("Grøtfjord 26.09 kl. 15Z (test 8, g26)", "grotfjord", "2026-09-26T15:00Z", _inline_rate_arg("g26"),
              [("grotfjord_timer.json", _timer("grotfjord", "2026-09-26T15:00Z"))]))
    for h in NS["h_2609"]:
        t = f"2026-09-26T{h['t']}Z"
        c.append((f"Unstad 26.09 kl. {h['t']}Z (test 16.1b, h_2609)", "unstad", t, h, [("unstad_timer.json", _timer("unstad", t))]))
    for h in NS["h_2709"]:
        t = f"2026-09-27T{h['t']}Z"
        c.append((f"Unstad 27.09 kl. {h['t']}Z (test 16.2, h_2709)", "unstad", t, h, [("unstad_timer.json", _timer("unstad", t))]))
    for h in NS["h_0310"]:
        t = f"2026-10-03T{h['t']}Z"
        c.append((f"Unstad 03.10 kl. {h['t']}Z (test 17, h_0310)", "unstad", t, h, [("unstad_timer.json", _timer("unstad", t))]))
    t = NS["H27"]["t"]
    c.append(("Farstadsanden 15.10 kl. 15Z (test 27, H27)", "farstadsanden", t, NS["H27"],
              [("farstadsanden_timer.json", _timer("farstadsanden", t))]))
    c.append(("Russelv 16.11 kl. 11Z (test 29/31, rus_1611)", "russelv", "2026-11-16T11:00Z", NS["rus_1611"],
              [("russelv_timer.json", _timer("russelv", "2026-11-16T11:00Z"))]))
    for hh in (8, 9):
        t = f"2026-11-17T{hh:02d}:00Z"
        c.append((f"Breivikeidet 17.11 kl. {hh:02d}Z (test 34, bre_1711)", "breivikeidet", t, NS["bre_1711"][hh],
                  [("breivikeidet_timer.json", _timer("breivikeidet", t))]))
    for hh in (8, 9, 10):
        t = f"2026-11-22T{hh:02d}:00Z"
        c.append((f"Breivikeidet 22.11 kl. {hh:02d}Z (test 36, bre_2211)", "breivikeidet", t, NS["bre_2211"][hh],
                  [("breivikeidet_timer.json", _timer("breivikeidet", t))]))
    for hh in (8, 10):
        t = f"2026-11-26T{hh:02d}:00Z"
        c.append((f"Breivikeidet 26.11 kl. {hh:02d}Z (test 46, bre_2611)", "breivikeidet", t, NS["bre_2611"][hh],
                  [("breivikeidet_timer.json", _timer("breivikeidet", t))]))
    for k, h in NS["H38"].items():
        t = h["t"]
        run = f"{t[:10]}T02"     # «varselet fra samme dag kl. 02Z, data/backtest/inputs/» (test 38.4)
        c.append((f"Unstad {t[8:10]}.12 kl. {t[11:13]}Z (test 38.4, H38)", "unstad", t, h,
                  [(f"backtest/inputs/{run}", _inputs(run, "unstad", t))]))
    return c


KONSTRUERTE = {
    "Grøtfjord 24.09": "met.no 1,9 m / BarentsWatch 0,3 m / Windy 1,7 m, runde tall skrevet inn for hånd",
    "Grøtfjord 25.09": "313 grader, konstruert time",
    "Lenangsøyra 26.09": "konstruert (0,7 m, 277/290 grader)",
    "Unstad 26.09 kl. 14:45 (test 16.1)": "Theodors rekonstruksjon (3,48 m / 15 s), bw_dir = facing, vinden midt i sektoren",
    "Farstadsanden 338 grader (test 20.3)": "syntetisk, merket synthetic i backtest",
}

UTEN_LAGRET = {
    "Breivikeidet 17.11 kl. 07Z og 10Z": "07Z er ikke i breivikeidet_timer.json (ikke observert); 10Z er fra kjøringen 17.11 kl. 11Z, "
                                         "som ikke er lagret i data/",
    "Breivikeidet 22.11 kl. 07Z og 11-13Z": "kjøringen 21.11 kl. 11Z er ikke i data/backtest/inputs, og timer-fila har bare 08-10Z",
    "Breivikeidet 26.11 kl. 07Z, 09Z og 11Z": "kjøringen 25.11 kl. 23Z er ikke i data/backtest/inputs, og timer-fila har bare 08Z og 10Z",
}

# Felt som rating.py aldri leser (bare visning og kildeoversikt). Et avvik i dem endrer ikke rate(), så de sammenlignes
# ikke. test_ulest_felt_leses_ikke() sjekker at rating.py fortsatt ikke nevner dem.
ULEST = ("wind_source", "light", "daylight", "secondary_swell_height", "secondary_swell_dir", "secondary_swell_period")

_G26 = ("Kopien er timen kl. 17Z i kjøringen 26.09 kl. 15Z (commit 04b0a52), ikke kl. 15Z som kommentaren i test 8 og "
        "grotfjord_timer.json sier. Lagret 15Z-time gir også 0 stjerner og flatt, se test_grotfjord_2609_lagret_time().")
_RUS = "Kopien har bare de feltene test 29/31 trenger. rate() gir det samme med hele den lagrede timen (test_samme_svar_uten_feltene)."

# {navn: {felt: begrunnelse}}. Avvikene testen fant første gang (24.12.2026), hver med grunn.
KJENTE_AVVIK = {
    "Grøtfjord 26.09 kl. 15Z (test 8, g26)": {f: _G26 for f in (
        "bw_height_max", "bw_interpolated", "bw_period_real_max_3h", "gust", "height_offshore", "period", "swell_model",
        "swell_offshore", "tide.level", "turn", "wind_dir", "wind_speed")},
    "Russelv 16.11 kl. 11Z (test 29/31, rus_1611)": {f: _RUS for f in ("bw_interpolated", "swell_model", "tide")},
}


def _uten_ulest(h):
    return {k: v for k, v in h.items() if k not in ULEST}


def test_kopiene_er_like_de_lagrede_timene():
    funnet = {}
    for navn, _spot, _t, kopi, lagret in _cases():
        for kilde, hour in lagret:
            d = diff(_uten_ulest(kopi), _uten_ulest(hour))
            if d:
                funnet[navn] = d
    feil = []
    for navn in sorted(set(funnet) | set(KJENTE_AVVIK)):
        f, k = funnet.get(navn, {}), KJENTE_AVVIK.get(navn, {})
        for felt in sorted(set(f) - set(k)):
            feil.append(f"{navn}: {felt}: {f[felt]} (nytt avvik)")
        for felt in sorted(set(k) - set(f)):
            feil.append(f"{navn}: {felt}: står i KJENTE_AVVIK, men stemmer nå - fjern det fra lista")
    assert not feil, "\n".join(feil)


def test_ulest_felt_leses_ikke():
    rating_src = (FETCHER / "rating.py").read_text(encoding="utf-8")
    for f in ULEST:
        assert f'"{f}"' not in rating_src and f"'{f}'" not in rating_src, f"rating.py leser {f} nå - ta det ut av ULEST"


def _spots():
    return {s["id"]: s for s in json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"]}


def test_grotfjord_2609_lagret_time():
    """Fast observasjon «Grøtfjord 26.09: helt flatt» holder også med den lagrede 15Z-timen (kopien i test 8 er 17Z)."""
    from rating import rate
    r = rate(dict(_timer("grotfjord", "2026-09-26T15:00Z")), _spots()["grotfjord"])
    assert r["stars"] == 0 and r["likely_flat"] and r["height_source"] == "barentswatch", (r["stars"], r["likely_flat"])


def test_samme_svar_uten_feltene():
    """Russelv 16.11 (test 31): kopien uten swell_model, tide og bw_interpolated gir samme svar som den lagrede timen."""
    from rating import rate
    R = _spots()["russelv"]
    a = rate(dict(_timer("russelv", "2026-11-16T11:00Z")), R)
    b = rate(dict(NS["rus_1611"]), R)
    for k in ("stars", "height", "surf_height", "gap_floor", "uncertain", "low_reason"):
        assert a.get(k) == b.get(k), (k, a.get(k), b.get(k))
    assert a["stars"] in (1, 2) and a["height"] == 0.53     # kravet i test 31.1


def test_diff_selv():
    assert diff({"a": 1.0, "t": "x"}, {"a": 1.004}) == {}
    assert diff({"a": 1.0}, {"a": 1.006}) == {"a": "kopi 1.0, lagret 1.006"}
    assert diff({"a": None}, {}) == {} and diff({}, {"a": None}) == {}
    assert set(diff({"a": 0.0}, {})) == {"a"}                     # 0 er ikke det samme som mangler
    assert set(diff({}, {"b": 2})) == {"b"}
    assert diff({"tide": {"level": 0.1}}, {"tide": {"level": 0.2}}) == {"tide.level": "kopi 0.1, lagret 0.2"}
    assert diff({"s": "gfs"}, {"s": "standard"}) == {"s": "kopi 'gfs', lagret 'standard'"}


def test_tilfellene_finnes():
    navn = [c[0] for c in _cases()]
    assert len(navn) == len(set(navn)), "to tilfeller har samme navn"
    # Grøtfjord 1, Unstad 26.09 2 (test 16.1b), 27.09 3 og 03.10 4, Farstadsanden 1, Russelv 1, Breivikeidet 2 + 3 + 2, Unstad des. 29
    assert len(navn) == 48, len(navn)


if __name__ == "__main__":
    test_diff_selv()
    test_tilfellene_finnes()
    test_ulest_felt_leses_ikke()
    test_grotfjord_2609_lagret_time()
    test_samme_svar_uten_feltene()
    if "--vis" in sys.argv:
        for navn, _s, _t, kopi, lagret in _cases():
            for kilde, hour in lagret:
                print(navn, "<->", kilde, json.dumps(diff(_uten_ulest(kopi), _uten_ulest(hour)), ensure_ascii=False))
    test_kopiene_er_like_de_lagrede_timene()
    print(f"test_faste_ekte: {len(_cases())} kopierte timer sjekket mot data/, {len(KONSTRUERTE)} konstruerte "
          f"observasjoner og {len(UTEN_LAGRET)} grupper uten lagret time hoppet over - OK")
