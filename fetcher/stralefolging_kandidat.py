"""Strålefølgingens eksponering som KANDIDAT for reserven fra dag 3 (S98 b, svar.md 15.12.2026 kl. 07.40).

Bare til kilderapporten, aldri til ratingen. Ren Python (ingen numpy), så henteren i Actions kan lese den.
Leser data/stralefolging/kandidat_reserve.json (lages av tools/stralefolging_kandidat.py):
eksponering = K(10 m dyp langs facing) / K(GFS-punktet) per spot, retning (5 grader) og periode (8-16 s),
glattet over retning (sigma 10 grader).

Mangler noe (spoten er ikke dekket, retningen er utenfor 180-30 grader, perioden er utenfor 8-16 s, eller et av
hjørnene i interpolasjonen er None), er svaret None, og kilderapporten viser «–». Aldri 0 for noe som mangler.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABELL = ROOT / "data" / "stralefolging" / "kandidat_reserve.json"
DAG_FRA = 3          # reserven fra dag 3 (day >= 3 i timene, 24-timers bolker fra kjøringen)
_cache = {}


def last(path=TABELL):
    key = str(path)
    if key not in _cache:
        p = Path(path)
        _cache[key] = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
    return _cache[key]


def dekket(spot_id, tab=None):
    tab = tab if tab is not None else last()
    return bool(tab) and spot_id in tab.get("spots", {})


F_REF_MIN = 0.8      # kontrolløren 15.12 runde 2: under dette er referansen ikke fri sikt, og perioden gir ingen tall


def har_referanse(spot_id, tab=None):
    """Sann bare når referanseretningene er fri sikt fra del C (geometrien), og minst én periode har f_ref minst
    F_REF_MIN. Uten det gir kandidaten ingen tall (R2 16.12: Haukland har del C, men ingen retning med fri sikt)."""
    return mangler_referanse(spot_id, tab) is None


def mangler_referanse(spot_id, tab=None):
    """None når spoten har referanse, ellers en kort grunn til kilderapporten."""
    tab = tab if tab is not None else last()
    ref = ((tab or {}).get("referanse") or {}).get(spot_id) or {}
    if not ref.get("del_c"):
        return "referanse mangler (del C ikke bygget), ingen tall"
    if not ref.get("retninger"):
        smal = ref.get("smal_apning")
        if smal:   # kontrolløren 16.12 runde 4, punkt 2 (Haukland)
            return (f"referanse mangler (smal åpning, ca. {smal['fra']}–{smal['til']}°, for smal til referanse), ingen tall")
        return "referanse mangler (ingen retning med fri sikt nær facing i del C), ingen tall"
    f_ref = ref.get("f_ref")
    if f_ref is None:        # kontrolløren 16.12 runde 4, punkt 5: grunnen skal vises, ikke bare «–»
        return "referanse mangler (f_ref ikke regnet ut i tabellen), ingen tall"
    if not any(_ok(ref, p) for p in f_ref):
        return f"referanse mangler (f_ref under {F_REF_MIN} i alle perioder), ingen tall"
    return None


def _ok(ref, periode):
    """Sperren F_REF_MIN. Tabellen har f_ref_ok regnet av det uavrundede tallet (kontrolløren 16.12 runde 4, punkt 5);
    eldre og syntetiske tabeller uten feltet sammenligner f_ref."""
    ok = (ref.get("f_ref_ok") or {}).get(str(periode))
    if ok is not None:
        return bool(ok)
    v = (ref.get("f_ref") or {}).get(str(periode))
    return v is not None and v >= F_REF_MIN


def _f_ref_ok(spot_id, periode, tab):
    ref = ((tab or {}).get("referanse") or {}).get(spot_id)
    if ref is None:          # syntetiske tabeller uten referanse (testene): ingen sperre her, har_referanse() styrer visningen
        return True
    return _ok(ref, periode)


def eksponering(spot_id, retning, periode, tab=None):
    """Bilineær interpolasjon i retning og periode. None når noe mangler (se modulens docstring)."""
    tab = tab if tab is not None else last()
    if not tab or retning is None or periode is None or spot_id not in tab.get("spots", {}):
        return None
    per = sorted(tab["perioder"])
    if periode < per[0] or periode > per[-1]:
        return None
    h = _hjorner(tab, retning, periode)
    if h is None:                            # retning utenfor 180-30 grader
        return None
    tot = 0.0
    for key, pi, w in h:
        v = tab["spots"][spot_id].get(key, {}).get(str(pi)) if _f_ref_ok(spot_id, pi, tab) else None
        if v is None:
            return None
        tot += v * w
    return tot


def kaustikk(spot_id, retning, periode, tab=None):
    """Sann når et hjørne i interpolasjonen er over KAUSTIKK_OVER (1,2) og derfor står som None i tabellen
    (kontrolløren 16.12 runde 4, punkt 4). Kilderapporten viser da «kaustikk, usikker», ikke et stille «–»."""
    tab = tab if tab is not None else last()
    if not tab or retning is None or periode is None:
        return False
    k = (tab.get("kaustikk") or {}).get(spot_id) or {}
    per = sorted(tab["perioder"])
    if not k or periode < per[0] or periode > per[-1]:
        return False
    h = _hjorner(tab, retning, periode) or []
    return any(str(pi) in k.get(key, {}) for key, pi, w in h)


def _hjorner(tab, retning, periode):
    """(retningsnøkkel, periode, vekt) for hjørnene med vekt over 0 i den bilineære interpolasjonen."""
    per = sorted(tab["perioder"])
    d = retning % 360
    dd = d if d >= 180 else d + 360          # 180..390 (= 30 grader)
    if dd < 180 or dd > 390:
        return None
    d0 = 5 * math.floor(dd / 5)
    d1 = min(d0 + 5, 390)
    td = (dd - d0) / 5.0 if d1 > d0 else 0.0
    i = max(0, min(len(per) - 2, next((k for k in range(len(per) - 1) if per[k] <= periode <= per[k + 1]), 0)))
    p0, p1 = per[i], per[i + 1]
    tp = (periode - p0) / (p1 - p0)
    out = []
    for di, wd in ((d0, 1 - td), (d1, td)):
        key = str(di % 360 if di % 360 else 360)
        for pi, wp in ((p0, 1 - tp), (p1, tp)):
            if wd * wp:
                out.append((key, pi, wd * wp))
    return out


AVVIK_STANDARD = {"fra": 340, "til": 30, "grunn": "nord: ingen diffraksjon i modellen, og den gir ca. 2× det som er målt ved Unstads skyggepunkt"}
SEKTORER = (("SV", 200, 259), ("V-NV", 260, 319), ("N", 320, 39))


def _mellom(d, a, b):
    return (d - a) % 360 <= (b - a) % 360


def i_vinduet(d, window):
    """swell_window som [fra, til] (kan gå over nord) eller liste av slike."""
    if d is None or not window:
        return False
    par = window if isinstance(window[0], (list, tuple)) else [window]
    return any(_mellom(d, a, b) for a, b in par)


def sektor(d):
    return None if d is None else next(n for n, a, b in SEKTORER if _mellom(d, a, b))


def merknad(retning, window, tab=None):
    """Grunnen til at kandidaten ikke skal leses for denne retningen, eller None. Kontrolløren 15.12, punkt 1."""
    tab = tab if tab is not None else last()
    if retning is None:
        return None
    av = (tab or {}).get("avvik") or AVVIK_STANDARD      # også en eldre tabell uten feltet får nord-merknaden
    if av and _mellom(retning, av["fra"], av["til"]):
        return av["grunn"]
    if not i_vinduet(retning, window):
        return "utenfor svellvinduet: ingen diffraksjon i modellen"
    return None
