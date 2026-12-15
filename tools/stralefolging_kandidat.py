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
MAL = "h10"


def lag(model_path=sr.sf.UT_JSON):
    d, tab = sr.load_model(model_path)
    st = sr.smooth_table(tab)
    out = {"_om": ("Strålefølgingens eksponering som kandidat for reserven (S98 b). eksponering = K(10 m dyp langs facing) / "
                   "K(GFS-punktet), glattet over retning (sigma 10 grader). None = mangler. Bare kilderapporten leser dette, "
                   "aldri ratingen. Lages av tools/stralefolging_kandidat.py fra data/stralefolging/eksponering.json.gz."),
           "modell_laget": d.get("laget"), "sigma_grader": sr.SPREDNING_SIGMA, "perioder": d["perioder"],
           "retninger": d["retninger"], "mal": MAL, "spots": {}}
    for sid in d["spots"]:
        rows = {}
        for r in d["retninger"]:
            per = {}
            for T in d["perioder"]:
                a = st.get((f"{sid}:{MAL}", r, T), {}).get("K")
                g = st.get((f"{sid}:gfs", r, T), {}).get("K")
                per[str(T)] = None if (a is None or g is None or g <= 0) else round(a / g, 3)
            rows[str(r)] = per
        out["spots"][sid] = rows
    return out


def main():
    out = lag()
    UT.parent.mkdir(parents=True, exist_ok=True)
    UT.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    n = sum(1 for s in out["spots"].values() for p in s.values() for v in p.values() if v is not None)
    tot = sum(1 for s in out["spots"].values() for p in s.values() for v in p.values())
    print(f"skrev {UT}: {len(out['spots'])} spots, {n} av {tot} verdier (resten None)")


if __name__ == "__main__":
    main()
