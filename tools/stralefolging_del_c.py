"""Del C (geometrisk eksponering) for Lofoten-naboene, bare som referanse i strålefølgingen (R2, svar.md 16.12.2026).

Samme metode og samme kystdata som fetcher/exposure_baseline.py (GSHHS i full oppløsning via basemap, se
build_spot_baseline()), men for Utakleiv, Eggum, Vikten og Haukland, og skrevet til en EGEN fil:

    data/stralefolging/del_c_naboer.json

Ikke data/exposure_baseline.json: den leser fetch.py og backtest.py inn i ratingen (resolve_exposure()), så en
oppføring der ville endret stjernene for disse spotene. Den egne fila leses bare av tools/stralefolging_kandidat.py,
for å velge referanseretningene (geometrisk eksponering minst 0,95). Ingen nettverkskall.

Unstad bygges også, bare som kontroll: «smoothed» skal være lik den i data/exposure_baseline.json (skrives ikke ut).

    python3 tools/stralefolging_del_c.py            # krever basemap, basemap-data-hires og shapely (som exposure_baseline.py)
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
import exposure_baseline as eb  # noqa: E402

UT = ROOT / "data" / "stralefolging" / "del_c_naboer.json"
NABOER = ("utakleiv", "eggum", "vikten", "haukland")


def main():
    spots = {s["id"]: s for s in json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"]}
    out = {"_om": ("Geometrisk eksponering (del C, fetcher/exposure_baseline.py sin metode, GSHHS full oppløsning) for "
                   "Lofoten-naboene. Bare referanse for strålefølgingen (tools/stralefolging_kandidat.py). Leses ALDRI av "
                   "ratingen eller henteren. Lages av tools/stralefolging_del_c.py."),
           "kystdata": "GSHHS full oppløsning (basemap-data-hires)", "spots": {}}
    for sid in NABOER:
        t0 = time.time()
        out["spots"][sid] = eb.build_spot_baseline(spots[sid])
        print(f"{sid}: {time.time() - t0:.0f} s", flush=True)
    t0 = time.time()
    kontroll = eb.build_spot_baseline(spots["unstad"])["smoothed"]
    gml = json.loads((ROOT / "data" / "exposure_baseline.json").read_text(encoding="utf-8"))["unstad"]["smoothed"]
    avvik = max(abs(a - b) for a, b in zip(kontroll, gml))
    print(f"unstad (kontroll, {time.time() - t0:.0f} s): største avvik mot exposure_baseline.json {avvik:.3f}")
    UT.parent.mkdir(parents=True, exist_ok=True)
    UT.write_text(json.dumps(out, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    print(f"skrev {UT}")


if __name__ == "__main__":
    main()
