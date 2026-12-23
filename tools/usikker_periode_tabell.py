"""S111 a (svar.md 18.12.2026 kl. 12.10): før/etter for bryteren rating.BW_PERIOD_MISSING_UNCERTAIN.

«Før» er rate() med bryteren av (som main), «etter» med bryteren på. Samme kode og spots ellers. Leser bare filer:
  - data/backtest/inputs/*.json.gz (alle kjøringer i arkivet)
  - dagens varsel (UNSTAD_NORDVIND_VARSEL peker på forecast.json, se tools/unstad_nordvind/sammenlign.py)
To varianter av timene:
  A) som lagret: perioden ved punktet er None der kilden manglet den.
  B) som etter S107 (PR 82): i tillegg blir en periode på 0 i en ekte modelltime None, og de utjevnede nabotimene
     fram til neste ekte modelltime også (bw_interpolate gir None når ett endepunkt mangler).
Teller per spot hvor mange timer med BarentsWatch-høyde regelen treffer, og hvor mange som mister poeng.

Kjør fra roten av worktreet:
  UNSTAD_NORDVIND_VARSEL=<mappe>/forecast.json python3 tools/usikker_periode_tabell.py"""
import importlib.util
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("sammenlign", ROOT / "tools" / "unstad_nordvind" / "sammenlign.py")
S = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(S)
rating = S.rating


def s107(hours):
    """Variant B: periode 0 i en ekte modelltime -> None, og nabotimene (utjevnet) på begge sider til neste ekte time."""
    keys = sorted(hours)
    out = {t: dict(hours[t]) for t in keys}
    zero = [i for i, t in enumerate(keys) if out[t].get("bw_period") == 0 and not out[t].get("bw_interpolated")]
    for i in zero:
        out[keys[i]]["bw_period"] = None
        for step in (-1, 1):
            j = i + step
            while 0 <= j < len(keys) and out[keys[j]].get("bw_interpolated"):
                out[keys[j]]["bw_period"] = None
                j += step
    return out


def rate_sw(h, spot, on):
    old = rating.BW_PERIOD_MISSING_UNCERTAIN
    rating.BW_PERIOD_MISSING_UNCERTAIN = on
    try:
        return S.rate_safe(rating, h, spot)
    finally:
        rating.BW_PERIOD_MISSING_UNCERTAIN = old


def main():
    # S112: bryteren står på i rating.py; tabellen setter den selv av og på per time (rate_sw)
    runs = S.load_runs()
    print("# S111 a: BarentsWatch-høyde uten periode merkes usikker (bryteren av → på)\n")
    print(f"Kjøringer: {len(runs)} (arkivet og dagens varsel sist).\n")
    for navn, conv in (("A, som lagret", lambda hs: hs), ("B, som etter S107", s107)):
        per = defaultdict(Counter)
        ned, opp, mot_main = [], [], Counter()
        for key, gen, spots in runs:
            for sid, hours in spots.items():
                spot = S.spot_setup(sid)
                if spot is None:
                    continue
                for t, h in conv(hours).items():
                    h0 = hours[t]
                    per[sid]["timer"] += 1
                    if h.get("bw_height") is not None:
                        per[sid]["med BW-høyde"] += 1
                    b = rate_sw(h, spot, True)
                    if not b.get("bw_period_missing"):
                        continue
                    a = rate_sw(h, spot, False)
                    per[sid]["treff"] += 1
                    # S107 og S111 samlet mot main i dag (lagret time, bryteren av): kontrollørens hovedmerknad til S107
                    m = rate_sw(h0, spot, False)
                    dm = (b.get("stars") or 0) - (m.get("stars") or 0)
                    mot_main[dm] += 1
                    if dm > 0:
                        per[sid]["opp mot main"] += 1
                    d = (b.get("stars") or 0) - (a.get("stars") or 0)
                    if d < 0:
                        ned.append((key, sid, t, a.get("stars"), b.get("stars"), h.get("light")))
                    elif d > 0:
                        opp.append((key, sid, t, a.get("stars"), b.get("stars"), h.get("light")))
        print(f"## Variant {navn}\n")
        print("| spot | timer | med BarentsWatch-høyde | regelen treffer | mister poeng | opp mot main (S107 + S111) |")
        print("|---|---|---|---|---|---|")
        for sid in sorted(per):
            c = per[sid]
            if c["treff"]:
                m = sum(1 for r in ned if r[1] == sid)
                print(f"| {sid} | {c['timer']} | {c['med BW-høyde']} | {c['treff']} | {m} | {c['opp mot main']} |")
        tot = sum(c["treff"] for c in per.values())
        print(f"\nTreff i alt: **{tot}**, av {sum(c['med BW-høyde'] for c in per.values())} timer med BarentsWatch-høyde. "
              f"Ned: **{len(ned)}**. Opp: **{len(opp)}** (skal være 0). Stjerner med regelen på mot main i dag "
              f"(endring: antall timer): {dict(sorted(mot_main.items()))}.\n")
        if ned:
            print("| kjøring | spot | time | lys | ★ av | ★ på |")
            print("|---|---|---|---|---|---|")
            for key, sid, t, a, b, lys in ned:
                print(f"| {key} | {sid} | {t} | {lys} | {a} | {b} |")
            print()
        assert not opp, opp


if __name__ == "__main__":
    main()
