"""S110 b (svar.md 18.12.2026 kl. 12.10, S108): før/etter for bryteren rating.LONG_SEA_GFS_EMPTY.

«Før» er rate() med bryteren av (som main), «etter» med bryteren på. Samme kode og spots ellers. Leser bare filer:
  1. data/backtest/inputs/*.json.gz (alle kjøringer i arkivet) og dagens varsel (UNSTAD_NORDVIND_VARSEL peker på
     forecast.json, se tools/unstad_nordvind/sammenlign.py)
  2. fasiten (fetcher/treffrapport.py, data/observasjoner)
  3. de blåste dagene 3.12 og 5.-7.12.2026 (lyse timer kl. 08-13Z i kjøringene samme dag kl. 02Z): høyst 1 poeng
Lister alle timer som endres, og egen liste over timer som går opp 2 poeng eller mer.

Kjør fra roten av worktreet:
  UNSTAD_NORDVIND_VARSEL=<mappe>/forecast.json python3 tools/lang_sjo_gfs_tom_tabell.py"""
import importlib.util
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("sammenlign", ROOT / "tools" / "unstad_nordvind" / "sammenlign.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
rating = S.rating
treffrapport = S.treffrapport
BLAAST = ("2026-12-03", "2026-12-05", "2026-12-06", "2026-12-07")


class Bryter:
    def __init__(self, on):
        self.on = on

    def __enter__(self):
        self.old = rating.LONG_SEA_GFS_EMPTY
        rating.LONG_SEA_GFS_EMPTY = self.on

    def __exit__(self, *a):
        rating.LONG_SEA_GFS_EMPTY = self.old


def rate_sw(h, spot, on):
    with Bryter(on):
        return S.rate_safe(rating, h, spot)


def f(v, d=2):
    return S.fmt(v, d)


def main():
    assert rating.LONG_SEA_GFS_EMPTY is False
    runs = S.load_runs()
    print("# S110 b: lang sjø når GFS sitt svellfelt er tomt (bryteren av → på)\n")
    print(f"Kjøringer: {len(runs)} (arkivet, og dagens varsel sist).\n")
    n, endret, kandidat = Counter(), [], Counter()
    for key, gen, spots in runs:
        for sid, hours in spots.items():
            spot = S.spot_setup(sid)
            if spot is None:
                continue
            for t, h in hours.items():
                n["timer"] += 1
                if sid == "unstad" and h.get("swell_model") == "standard" and h.get("total_model") == "gfs":
                    kandidat["standard + GFS-total"] += 1
                    if h.get("bw_height") is not None:
                        kandidat["… med BarentsWatch"] += 1
                if sid != "unstad" and h.get("swell_model") != "standard":
                    continue
                a, b = rate_sw(h, spot, False), rate_sw(h, spot, True)
                if S.canon(a) != S.canon(b):
                    if sid != "unstad":
                        n["andre spots endret"] += 1
                    endret.append((key, sid, t, h, a, b))
    print(f"- Spot-timer: {n['timer']}. Unstad-timer der GFS sitt svellfelt er tomt og totalen er GFS sin: "
          f"{kandidat['standard + GFS-total']}, av dem {kandidat['… med BarentsWatch']} med BarentsWatch-tall.")
    print(f"- Andre spots med noe endret: **{n['andre spots endret']}** (skal være 0).")
    ds = Counter((b.get("stars") or 0) - (a.get("stars") or 0) for *_, a, b in endret)
    print(f"- Timer med noe endret i svaret fra rate(): **{len(endret)}**. Endring i stjerner (endring: timer): "
          f"{dict(sorted(ds.items()))}.\n")
    if endret:
        print("| kjøring | time | lys | GFS vindsjø (m, s, °) | GFS total | BW (m, s) | vind (m/s, °) | ★ av | ★ på | usikker |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for key, sid, t, h, a, b in endret:
            print(f"| {key} | {t} | {h.get('light')} | {f(h.get('wind_wave_height_offshore'))}, "
                  f"{f(h.get('wind_wave_period_offshore'), 1)}, {f(h.get('wind_wave_dir_offshore'), 0)} | "
                  f"{f(h.get('total_height_offshore'))} | {f(h.get('bw_height'))}, {f(h.get('bw_period'), 1)} | "
                  f"{f(h.get('wind_speed'), 1)}, {f(h.get('wind_dir'), 0)} | {a.get('stars')} | {b.get('stars')} | "
                  f"{b.get('uncertain')} |")
        print()
    opp2 = [e for e in endret if (e[5].get("stars") or 0) - (e[4].get("stars") or 0) >= 2]
    print(f"## Timer som går opp 2 poeng eller mer: {len(opp2)}\n")
    for key, sid, t, h, a, b in opp2:
        print(f"- {key} {t} ({h.get('light')}): {a.get('stars')} → {b.get('stars')}")
    print()

    print("## Blåste dager 3.12 og 5.-7.12.2026 (lyse timer kl. 08-13Z, kjøringen kl. 02Z samme dag): høyst 1\n")
    brudd = 0
    for key, gen, spots in runs:
        dag = key[:10]
        if dag not in BLAAST or not key.startswith(dag + "T02"):
            continue
        u = S.spot_setup("unstad")
        rader = []
        for t, h in sorted(spots.get("unstad", {}).items()):
            if t.startswith(dag) and 8 <= int(t[11:13]) <= 13:
                a, b = rate_sw(h, u, False), rate_sw(h, u, True)
                rader.append(f"{t[11:13]}Z {a.get('stars')}→{b.get('stars')}")
                brudd += (b.get("stars") or 0) > 1
        print(f"- {key}: {', '.join(rader) if rader else '(ingen timer)'}")
    print(f"\nTimer over 1 poeng med bryteren på: **{brudd}** (skal være 0).\n")

    print("## Fasiten (fetcher/treffrapport.py, data/observasjoner)\n")
    spot = S.spot_setup("unstad")
    with Bryter(False):
        fa = treffrapport.vurder("unstad", obs_dir=treffrapport.OBS_DIR, spot=spot)
    with Bryter(True):
        fb = treffrapport.vurder("unstad", obs_dir=treffrapport.OBS_DIR, spot=spot)
    tot, end = Counter(), []
    for ra, rb in zip(fa, fb):
        for ta, tb in zip(ra["timer"], rb["timer"]):
            if ta.get("mangler"):
                continue
            tot["timer"] += 1
            if ta["stars"] != tb["stars"]:
                end.append((ra["obs"]["id"], ta["t"], ta["stars"], tb["stars"], ra["obs"].get("stjerner")))
    print(f"- {tot['timer']} timer med data. Timer med endrede stjerner: **{len(end)}**.")
    for e in end:
        print(f"  - {e}")


if __name__ == "__main__":
    main()
