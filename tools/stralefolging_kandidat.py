"""Lager den lille tabellen kilderapporten leser for strålefølgingen (S98 b, svar.md 15.12.2026 kl. 07.40).

Leser data/stralefolging/eksponering.json.gz (fetcher/stralefolging.py kjor), glatter over retning som i rapporten
(tools/stralefolging_rapport.smooth_table, sigma 10 grader, energimiddel av Kr^2) og skriver per spot, retning og
periode forholdet

    eksponering = K(10 m dyp langs facing) / K(GFS-punktet)

der K = Ks * Kr = H/H0 mot dypt vann. Reserven bruker svellet ved GFS-punktet (spots.json «offshore»), derfor deles
det på K ved GFS-punktet, ikke WW3 (kontrollørens punkt 3, 15.12). Mangler K ved ett av punktene, eller er K ved
GFS-punktet 0, er forholdet None (vises som «–»), aldri 0.

Skriver data/stralefolging/kandidat_reserve.json (liten, i git). Ingen virkning på ratingen: fetch.py leser den bare
når bryteren STRALEFOLGING_I_KILDERAPPORT er på, og bare til kilderapporten.

    python3 tools/stralefolging_kandidat.py            # krever numpy (som rapportskriptet)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import stralefolging_rapport as sr  # noqa: E402

UT = ROOT / "data" / "stralefolging" / "kandidat_reserve.json"
# Kontrolløren 15.12: bygd fra kjøringen UTEN sjøkartets dybdepunkter (50 m-rutenettet, dybdekurvene og EMODnet).
MODELL = ROOT / "data" / "stralefolging" / "eksponering_uten_punkter.json.gz"
DEL_C_NABOER = ROOT / "data" / "stralefolging" / "del_c_naboer.json"
MAL = "h10"
REF_MIN_GEOMETRI = 0.95   # referanseretninger: geometrisk eksponering (del C) minst så høy (fri sikt)
REF_HALV = 15             # uten del C: retninger innen +-15 grader av midten av svellvinduet
F_REF_MIN = 0.8           # kontrolløren 15.12 runde 2: f_ref under dette er ikke fri sikt -> ingen tall for perioden
REF_FACING_HALV = 30      # kontrolløren 16.12 runde 4, punkt 3: referanse = fri sikt OG innen +-30 grader av facing
KAUSTIKK_OVER = 1.2       # kontrolløren 16.12 runde 4, punkt 4: over dette er tallet en kaustikk og ikke robust -> None + merke
# Kontrolløren 16.12 runde 4, punkt 2: åpninger del C ser, men som er for smale til å nå 0,95 etter glatting.
SMAL_APNING = {"haukland": {"fra": 251, "til": 265, "kilde": "Kartverket 50 m (GSHHS sier 251-277°, men det er en holme ved "
                                                             "266-272° og land 0,55-1,1 km unna fra 274°)"}}
# Kjent avvik: nord gir 2x det som er målt ved Unstads skyggepunkt (rapporten 15.12), og diffraksjon mangler.
# samme som AVVIK_STANDARD i fetcher/stralefolging_kandidat.py (samme modulnavn, kan ikke importeres herfra)
AVVIK = {"fra": 340, "til": 30, "grunn": "nord: ingen diffraksjon i modellen, og den gir ca. 2× det som er målt ved Unstads skyggepunkt"}


def _ref_dirs(sid, dirs, spot, base):
    sm = (base.get(sid) or {}).get("smoothed")
    if sm:
        fac = spot["facing"]
        ref = [d for d in dirs if sm[d % 360] >= REF_MIN_GEOMETRI and abs(((d - fac + 180) % 360) - 180) <= REF_FACING_HALV]
        if ref:
            return ref, f"geometrisk eksponering (del C) minst {REF_MIN_GEOMETRI} og innen ±{REF_FACING_HALV}° av facing", True
        # R2 16.12: del C finnes, men ingen retning har fri sikt nær facing (Haukland, høyst 0,82: smal åpning). Da finnes
        # ingen referanse, og reserven ±15 grader skal IKKE brukes (den ga Haukland f_ref 0,23-0,33). Tom liste -> ingen tall.
        return [], f"del C finnes, men ingen retning innen ±{REF_FACING_HALV}° av facing har geometrisk eksponering minst {REF_MIN_GEOMETRI} (høyst {max(sm):.2f})", True
    w = spot.get("swell_window")
    a, b = (w[0], w[1]) if w and not isinstance(w[0], list) else (w[0][0], w[-1][1])
    mid = (a + ((b - a) % 360) / 2) % 360
    ref = [d for d in dirs if abs(((d - mid + 180) % 360) - 180) <= REF_HALV]
    return ref, f"innen ±{REF_HALV}° av midten av svellvinduet ({mid:.0f}°), del C mangler", False


def raa_forhold(st, sid, r, T):
    a = st.get((f"{sid}:{MAL}", r, T), {}).get("K")
    g = st.get((f"{sid}:gfs", r, T), {}).get("K")
    return None if (a is None or g is None or g <= 0) else a / g


def lag(model_path=MODELL):
    d, tab = sr.load_model(model_path)
    st = sr.smooth_table(tab)
    spots = {s["id"]: s for s in json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"]}
    base = json.loads((ROOT / "data" / "exposure_baseline.json").read_text(encoding="utf-8"))
    # R2 16.12: del C for Lofoten-naboene ligger i en egen fil (tools/stralefolging_del_c.py), ikke i
    # exposure_baseline.json, fordi ratingen leser den. exposure_baseline.json går foran hvis begge har spoten.
    naboer = DEL_C_NABOER if DEL_C_NABOER.exists() else None
    if naboer:
        for sid, v in json.loads(naboer.read_text(encoding="utf-8"))["spots"].items():
            base.setdefault(sid, v)
    out = {"_om": ("Strålefølgingens eksponering som kandidat for reserven (S98 b). eksponering(d,T) = f(d,T) / f_ref(T), der "
                   "f = K(10 m dyp langs facing) / K(GFS-punktet), glattet over retning (sigma 10 grader), og f_ref er medianen av f "
                   "i referanseretningene (fri sikt, der transferen er lært), så grunningen fra GFS-punktet inn til kysten ikke "
                   "telles to ganger. Over 1 = fokusering, ikke mer svell. None = mangler. Bare kilderapporten leser dette, "
                   "aldri ratingen. Lages av tools/stralefolging_kandidat.py."),
           "modell": Path(model_path).name, "modell_bathy": d.get("bathy"), "modell_laget": d.get("laget"),
           "dybde": "Kartverket 50 m-rutenett og dybdekurver (Sjøkart - Dybdedata), Dybdedata © Kartverket (CC BY 4.0); EMODnet Bathymetry (CC BY 4.0). Uten dybdepunktene.",
           "sigma_grader": sr.SPREDNING_SIGMA, "perioder": d["perioder"], "retninger": d["retninger"], "mal": MAL,
           "avvik": AVVIK, "f_ref_min": F_REF_MIN, "kaustikk_over": KAUSTIKK_OVER, "spots": {}, "referanse": {}, "kaustikk": {}}
    for sid in d["spots"]:
        ref, hvordan, del_c = _ref_dirs(sid, d["retninger"], spots[sid], base)
        f_raa, f_ref, f_ok = {}, {}, {}
        for T in d["perioder"]:
            v = sorted(x for x in (raa_forhold(st, sid, r, T) for r in ref) if x is not None)
            fr = None if not v else (v[len(v) // 2] if len(v) % 2 else 0.5 * (v[len(v) // 2 - 1] + v[len(v) // 2]))
            f_raa[str(T)] = fr
            f_ref[str(T)] = None if fr is None else round(fr, 3)
            # kontrolløren 16.12 runde 4, punkt 5: sperren sammenligner det UAVRUNDEDE tallet (Utakleiv 8 s: 0,79996)
            f_ok[str(T)] = bool(del_c and fr is not None and fr >= F_REF_MIN)
        rows, kaust = {}, {}
        for r in d["retninger"]:
            per = {}
            for T in d["perioder"]:
                f, fr = raa_forhold(st, sid, r, T), f_raa[str(T)]
                val = None if (f is None or not f_ok[str(T)]) else f / fr   # ingen tall uten fri-sikt-referanse
                if val is not None and val > KAUSTIKK_OVER:
                    kaust.setdefault(str(r), {})[str(T)] = round(val, 3)    # vises som «kaustikk, usikker», aldri som tall
                    val = None
                per[str(T)] = None if val is None else round(val, 3)
            rows[str(r)] = per
        out["spots"][sid] = rows
        out["kaustikk"][sid] = kaust
        out["referanse"][sid] = {"retninger": ref, "hvordan": hvordan, "del_c": del_c, "f_ref": f_ref, "f_ref_ok": f_ok,
                                 "smal_apning": SMAL_APNING.get(sid) if not ref else None}
    return out


def main():
    out = lag(sys.argv[1]) if len(sys.argv) > 1 else lag()
    UT.parent.mkdir(parents=True, exist_ok=True)
    UT.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    n = sum(1 for s in out["spots"].values() for p in s.values() for v in p.values() if v is not None)
    tot = sum(1 for s in out["spots"].values() for p in s.values() for v in p.values())
    print(f"skrev {UT}: {len(out['spots'])} spots, {n} av {tot} verdier (resten None)")


if __name__ == "__main__":
    main()
