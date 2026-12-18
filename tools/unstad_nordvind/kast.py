"""S106 b (svar.md 18.12.2026 kl. 08.30): før/etter for kastgrensa i den myke nordkanten på Unstad.

«Før» er rating.py på grenen før S106 (git show $UNSTAD_KAST_FOR:fetcher/rating.py, standard b57aaed), «etter» er
rating.py i treet. Begge med bryteren NORTH_WIND_EDGE_ON på og samme spots.json (de nye feltene max_gust_ms og
gust_fade_ms leses bare av «etter»). Leser bare filer, ingen nett:
  - data/backtest/inputs/*.json.gz (alle kjøringer i arkivet)
  - dagens varsel (UNSTAD_NORDVIND_VARSEL peker på forecast.json; 18.12 kl. 05Z er artifacten «varsel» fra kjøringen
    50231052267: gh run download 50231052267 -n varsel -D <mappe>)
  - kontrollørens regnede timer (runde 3, 16.12): svellet fra fasittimene i test 53/54 med bare vinden byttet

Kjør fra roten av worktreet:
  UNSTAD_NORDVIND_VARSEL=<mappe>/forecast.json python3 tools/unstad_nordvind/kast.py > ut-kast.md"""
import importlib.util
import json
import os
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("sammenlign", Path(__file__).with_name("sammenlign.py"))
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
rating = S.rating
FOR_REF = os.environ.get("UNSTAD_KAST_FOR", "b57aaed")


def for_rating():
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{FOR_REF}:fetcher/rating.py"], capture_output=True, text=True,
                         check=True, timeout=30).stdout
    mod = types.ModuleType("rating_for")
    mod.__file__ = f"{FOR_REF}:fetcher/rating.py"
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


def light_of(h):
    return h.get("light") or "?"


def main():
    rf = for_rating()
    assert rf.NORTH_WIND_EDGE_ON is True and rating.NORTH_WIND_EDGE_ON is True
    runs = S.load_runs()
    print(f"# S106 b: kastgrensa i nordkanten på Unstad, før ({FOR_REF}) og etter (treet)\n")
    n = Counter()
    endret = []
    for key, gen, spots in runs:
        for sid, hours in spots.items():
            spot = S.spot_setup(sid)
            if spot is None:
                continue
            for t, h in hours.items():
                a, b = S.rate_safe(rf, h, spot), S.rate_safe(rating, h, spot)
                n["timer"] += 1
                if sid != "unstad" and S.canon(a) != S.canon(b):
                    n["andre spots endret"] += 1
                if sid == "unstad":
                    n["unstad"] += 1
                    wd = h.get("wind_dir")
                    if wd is not None and (wd % 360) < 80:
                        n["unstad 0-80°"] += 1
                    if S.canon(a) != S.canon(b):
                        endret.append((key, t, h, a, b))
    print(f"- Kjøringer: {len(runs)} (arkivet og dagens varsel sist). Spot-timer: {n['timer']}, av dem Unstad {n['unstad']} "
          f"({n['unstad 0-80°']} med vind fra 0-80°).")
    print(f"- Andre spots med noe endret i svaret fra rate(): **{n['andre spots endret']}**.")
    ds = Counter((b.get("stars") or 0) - (a.get("stars") or 0) for *_, a, b in endret)
    print(f"- Unstad-timer med noe endret i svaret: **{len(endret)}**. Stjerner endret: "
          f"{sum(v for k, v in ds.items() if k)} ({dict(sorted(ds.items()))}).\n")
    if endret:
        print("| kjøring | time | lys | vind (m/s, kast, °) | ★ før | ★ etter | ord før → etter |")
        print("|---|---|---|---|---|---|---|")
        for key, t, h, a, b in endret:
            print(f"| {key} | {t} | {light_of(h)} | {h.get('wind_speed')}, {h.get('gust')}, {h.get('wind_dir')} | "
                  f"{a.get('stars')} | {b.get('stars')} | {a.get('wind_type')} → {b.get('wind_type')} |")
        print()
    print("## Kontrollørens regnede timer (runde 3): svellet fra test 53/54, bare vinden byttet\n")
    sys.path.insert(0, str(ROOT / "fetcher"))
    spots = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    print("| fasittime | vind (m/s, kast, °) | ★ main (uten regel) | ★ før | ★ etter |")
    print("|---|---|---|---|---|")
    u = S.spot_setup("unstad")
    uten = {k: v for k, v in u.items() if k != "north_wind_edge"}
    fasit = [(k, t, h) for (k, g, sp) in runs if k.startswith("2026-12-12") for t, h in sp.get("unstad", {}).items()
             if t.startswith("2026-12-12T08")]
    for (k, t, h) in fasit[:1]:
        for ws, g, wd in ((8.8, 19.2, 60.0), (10.0, 20.0, 66.0), (9.5, 22.0, 69.0), (10.0, 25.0, 65.0),
                          (10.0, 14.0, 60.0), (9.0, 18.0, 60.0), (9.0, 19.0, 60.0)):
            hh = dict(h, wind_speed=ws, gust=g, wind_dir=wd)
            print(f"| {k} {t} | {ws}, {g}, {wd} | {S.rate_safe(rating, hh, uten).get('stars')} | "
                  f"{S.rate_safe(rf, hh, u).get('stars')} | {S.rate_safe(rating, hh, u).get('stars')} |")
    if not fasit:
        print("| (fasittimen 12.12 kl. 08Z finnes ikke i arkivet) | | | | |")


if __name__ == "__main__":
    main()
