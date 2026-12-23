"""Farstadsanden, kanten mot Nordneset (svar.md 23.12.2026 kl. 23.40 punkt 4, og 21.12.2026 kl. 15.20). Bare analyse.

Spiller av alle inndata-bildene i ROT/data/backtest/inputs/ gjennom rating.rate() for Farstadsanden (samme oppsett som
backtest og tools/stralefolging_rate_sammenlign.py: backtest.prepare_spot() med ROTs exposure_baseline.json,
bw_calibration.json og exposure.json), og skriver for hver lyse time med svell ute fra LAV-HOY grader:
inndata, stjernene i dag, og stjernene med fire tenkte varianter. Endrer ingenting i ROT, spots.json eller rating.py
(variantene settes bare på en kopi av spot-dicten, og sperra er en monkeypatch innenfor ett kall).

Variantene (alle KREVER Theodors ja før de kan bli noe annet enn en tabell):
  tak320 / tak325   exposure_override {fra 320/325 til 358, max 0,05} lagt til (samme mekanisme som Lenangsøyra).
  magnus_w1         bare til sammenligning: Magnus sine local_rules med weight 1,0 i stedet for 0,7.
  sperre320 / 325   som taket, OG blocked_by_near_obstacle() sann for 320/325-358 (Nordneset-sperra som i dag gjelder
                    330-358 fra geometrien, flyttet ned), slik at bw_confirms ikke kan overstyre retningen.

Hver time tas fra bildet med kortest forsprang (siste bilde utstedt før timen; ellers det tidligste etter).
Appens egne stjerner fra ROT/data/forecast_archive/ (kortest forsprang) står ved siden av der de finnes (bare 6.-23.12).

    python3 tools/farstad_kant.py ROT [--lav 305 --hoy 335] [--json UT.json]
    ROT = et utpakket tre av origin/main, f.eks.  mkdir ROT && git archive origin/main | tar -x -C ROT
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import warnings
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("rot")
ap.add_argument("--lav", type=float, default=305)
ap.add_argument("--hoy", type=float, default=335)
ap.add_argument("--json")
a = ap.parse_args()
ROT = Path(a.rot).resolve()
sys.path.insert(0, str(ROT / "fetcher"))
warnings.filterwarnings("ignore")
import backtest  # noqa: E402
import backtest_inputs  # noqa: E402
import calibrate  # noqa: E402
import rating  # noqa: E402

assert Path(rating.__file__).resolve().parent == ROT / "fetcher", rating.__file__
SID = "farstadsanden"
les = lambda p: json.loads((ROT / p).read_text(encoding="utf-8")) if (ROT / p).exists() else {}  # noqa: E731
spots = backtest.load_spots()
BASE = backtest.prepare_spot(SID, spots, les("data/exposure_baseline.json"), les("data/bw_calibration.json"),
                             calibrate.learn(SID, []), exposure_learned=les("data/exposure.json"))
P = lambda t: dt.datetime.fromisoformat(t.replace("Z", "+00:00"))  # noqa: E731


def variant(kant, sperre):
    s = json.loads(json.dumps(BASE))
    s["exposure_override"] = list(s.get("exposure_override") or []) + [{"from": kant, "to": 358, "max": 0.05}]
    return s, (kant if sperre else None)


def magnus_w1():
    s = json.loads(json.dumps(BASE))
    s["local_rules"] = {**s["local_rules"], "weight": 1.0}
    return s, None


VARIANTER = {"i dag": (BASE, None), "tak320": variant(320, False), "tak325": variant(325, False),
             "sperre320": variant(320, True), "sperre325": variant(325, True), "magnus_w1": magnus_w1()}
orig_blocked = rating.blocked_by_near_obstacle


def rate(h, navn):
    s, kant = VARIANTER[navn]
    if kant is None:
        return rating.rate(dict(h), s)
    rating.blocked_by_near_obstacle = lambda d, sp: (d is not None and rating.in_sector(d, [kant, 358])) or orig_blocked(d, sp)
    try:
        return rating.rate(dict(h), s)
    finally:
        rating.blocked_by_near_obstacle = orig_blocked


# kortest forsprang per time
best = {}
for stamp, files in backtest_inputs.snapshot_files(ROT / "data" / "backtest" / "inputs"):
    d = backtest_inputs.read_snapshot(files[0])
    if not d.get("time_axis_verified"):
        continue
    utst = P(d.get("generated") or stamp.replace("T", "T") + ":00Z") if d.get("generated") else None
    for t, h in (d.get("spots", {}).get(SID) or {}).items():
        lead = (P(t) - utst).total_seconds() / 3600 if utst else None
        key = (0 if lead is not None and lead >= 0 else 1, abs(lead) if lead is not None else 1e9)
        if t not in best or key < best[t][0]:
            best[t] = (key, stamp, h, lead)

arkiv = {}
for f in sorted((ROT / "data" / "forecast_archive").glob("*.json")):
    d = json.loads(f.read_text(encoding="utf-8"))
    utst = P(d["issued"])
    for t, row in (d["spots"].get(SID) or {}).items():
        lead = (P(t) - utst).total_seconds() / 3600
        if lead < 0:
            continue
        if t not in arkiv or lead < arkiv[t][0]:
            arkiv[t] = (lead, row[0], row[1], f.stem)

rows = []
for t in sorted(best):
    _, stamp, h, lead = best[t]
    d = h.get("dir_offshore")
    if d is None or not (a.lav <= d <= a.hoy) or not h.get("daylight"):
        continue
    r0 = rate(h, "i dag")
    rad = {"t": t, "bilde": stamp, "forsprang_t": None if lead is None else round(lead),
           "dir_off": d, "svell": h.get("swell_offshore"), "periode": h.get("period"), "total": h.get("total_height_offshore"),
           "bw_h": h.get("bw_height"), "bw_dir": h.get("bw_dir"), "bw_per": h.get("bw_period"),
           "bw_over_svell": (None if h.get("bw_height") is None or not h.get("swell_offshore") else round(h["bw_height"] / h["swell_offshore"], 2)),
           "vind": h.get("wind_dir"), "vind_ms": h.get("wind_speed"), "tide": (h.get("tide") or {}).get("state"),
           "kilde": r0.get("height_source"), "bw_confirms": r0.get("bw_confirms"), "energi_kj": r0.get("energy_swell_kj"),
           "low_reason": r0.get("low_reason"), "arkiv": (arkiv.get(t) or (None, None, None, None))[1:3],
           "stjerner": {}, "surf": {}}
    for navn in VARIANTER:
        r = r0 if navn == "i dag" else rate(h, navn)
        rad["stjerner"][navn] = r["stars"]
        rad["surf"][navn] = r.get("surf_height")
        rad.setdefault("low", {})[navn] = r.get("low_reason")
    rows.append(rad)

f = lambda v, n=2: "–" if v is None else (f"{v:.{n}f}".replace(".", ",") if isinstance(v, float) else str(v))
print(f"Farstadsanden, lyse timer med svell ute {a.lav:.0f}-{a.hoy:.0f}° ({len(rows)} timer, kortest forsprang, ROT={ROT})\n")
print("| Tid (Z) | svell ute | BW ved punktet | BW/svell | vind | tide | energi kJ | kilde, bw_confirms | appen (arkiv) | i dag | tak320 | tak325 | sperre320 | sperre325 | magnus_w1 |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    st = lambda n: f"{r['stjerner'][n]} ({f(r['surf'][n])} m{', ' + r['low'][n] if r['low'][n] else ''})"  # noqa: E731
    ar = r["arkiv"]
    print(f"| {r['t'][:13].replace('T', ' ')} | {f(r['svell'])} m {f(r['periode'], 1)} s {r['dir_off']}° | "
          f"{f(r['bw_h'])} m {f(r['bw_per'], 1)} s {f(r['bw_dir'], 0)}° | {f(r['bw_over_svell'])} | {f(r['vind'], 0)}° {f(r['vind_ms'], 1)} | "
          f"{r['tide'] or '–'} | {f(r['energi_kj'])} | {r['kilde']}, {r['bw_confirms']} | "
          f"{'–' if ar[0] is None else f'{ar[0]} ({f(ar[1])} m)'} | " + " | ".join(st(n) for n in VARIANTER) + " |")
endret = {n: sum(1 for r in rows if r["stjerner"][n] != r["stjerner"]["i dag"]) for n in VARIANTER if n != "i dag"}
print("\nTimer med endrede stjerner mot i dag:", ", ".join(f"{n} {v}" for n, v in endret.items()))
for n in endret:
    ned = [(r["t"][:13], r["stjerner"]["i dag"], r["stjerner"][n]) for r in rows if r["stjerner"][n] != r["stjerner"]["i dag"]]
    print(f"  {n}: " + ("; ".join(f"{t} {x}→{y}" for t, x, y in ned) or "ingen"))
if a.json:
    Path(a.json).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")

# Alle bilder og alle forsprang (ikke bare kortest): hvor ofte endrer variantene stjernene, og i hvilken retning?
alle = {n: {"opp": 0, "ned": 0, "ned2": 0} for n in VARIANTER if n != "i dag"}
n_alle = 0
for stamp, files in backtest_inputs.snapshot_files(ROT / "data" / "backtest" / "inputs"):
    d = backtest_inputs.read_snapshot(files[0])
    if not d.get("time_axis_verified"):
        continue
    for t, h in (d.get("spots", {}).get(SID) or {}).items():
        dd = h.get("dir_offshore")
        if dd is None or not (a.lav <= dd <= a.hoy) or not h.get("daylight"):
            continue
        n_alle += 1
        s0 = rate(h, "i dag")["stars"]
        for n in alle:
            s1 = rate(h, n)["stars"]
            alle[n]["opp"] += s1 > s0
            alle[n]["ned"] += s1 < s0
            alle[n]["ned2"] += s0 - s1 >= 2
print(f"\nAlle bilder og forsprang ({n_alle} lyse bilde-timer {a.lav:.0f}-{a.hoy:.0f}°):",
      "; ".join(f"{n}: {v['ned']} ned ({v['ned2']} med 2 eller mer), {v['opp']} opp" for n, v in alle.items()))
