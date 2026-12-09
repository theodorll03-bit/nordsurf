"""Tester for WW3-høydemodellen for Unstad (PROTOTYPE, proto/unstad-ww3-hoyde, svar.md 09.12.2026 kl. 21.30 oppgave 6).

Låser at bryteren står av, at den bare kan gjelde Unstad, at ingen andre spots endres når den er på, og at fasiten
holder med modellen på (28.09 kl. 13-14Z løftes ikke, de blåste dagene 3.-7.12 høyst 1). Kjør:
  perl -e 'alarm 300; exec @ARGV or die' python3 fetcher/test_ww3_hoyde.py
"""
import gzip
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402
import rating  # noqa: E402
import ww3_hoyde_rapport as wr  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
n_ok = 0


def ok(cond, msg):
    global n_ok
    assert cond, msg
    n_ok += 1


def on(spots=frozenset({"unstad"})):
    class _On:
        def __enter__(self):
            self.old = rating.WW3_HEIGHT_SPOTS
            rating.WW3_HEIGHT_SPOTS = frozenset(spots)

        def __exit__(self, *a):
            rating.WW3_HEIGHT_SPOTS = self.old
    return _On()


# 1. Bryteren står av, og er låst til Unstad
ok(rating.WW3_HEIGHT_SPOTS == frozenset(), "bryteren skal stå AV på grenen (prototype)")
ok(rating.WW3_HEIGHT_ALLOWED == frozenset({"unstad"}), "bare Unstad kan slås på")
ok(rating.WW3_TP_TO_T == 0.8, "T = 0,8 × Tp (bestillingen)")

U = wr.unstad_spot()
W = {"phs0": 0.6, "ptp0": 4.6, "pdir0": 236.0, "phs1": 3.45, "ptp1": 15.7, "pdir1": 256.0}

# 2. Systemene: manglende felt er fraværende, aldri 0 m
ok(len(rating.ww3_systems({"ww3": W})) == 2, "to partisjoner")
ok(len(rating.ww3_systems({"ww3": dict(W, phs0=None, ptp0=None, pdir0=None)})) == 1, "partisjon uten alle felt er fraværende")
ok(rating.ww3_systems({"ww3": dict(W, ptp1=None)}) == [], "halvt svellsystem er et datahull: modellen gjelder ikke (aldri «bare vindsjø»)")
ok(rating.ww3_systems({"ww3": {}}) == [] and rating.ww3_systems({}) == [], "ingen WW3-tall: ingen systemer")
with on():
    ok(rating.ww3_height({}, U) is None, "uten WW3-tall gjelder modellen ikke (main-regningen står)")
    ok(rating.ww3_height({"ww3": W}, dict(U, id="farstadsanden")) is None, "annen spot: aldri")
    # sammensetning: to like systemer gir √2 × Hb for ett
    one = rating.ww3_height({"ww3": {"phs1": 2.0, "ptp1": 12.0, "pdir1": 295.0}}, U)
    two = rating.ww3_height({"ww3": {"phs0": 2.0, "ptp0": 12.0, "pdir0": 295.0, "phs1": 2.0, "ptp1": 12.0, "pdir1": 295.0}}, U)
    ok(abs(two["hb"] - math.sqrt(2) * one["hb"]) < 1e-9, "Hb = √(ΣHb_i²)")
    # Komar og Gaughan per system med T = 0,8 Tp og eksponeringen for systemets egen retning
    e = rating.exposure(295.0, U, 9.6)
    ok(abs(one["hb"] - rating.breaking_height(2.0 * e, 9.6)) < 1e-9, "KG på e·H med 0,8 Tp")
    ok(abs(one["surf_height"] - rating.WW3_HEIGHT_K * one["hb"]) < 1e-9, "surfehøyde = k × Hb")
ok(rating.ww3_height({"ww3": W}, U) is None, "bryteren av: modellen gjelder ikke")

# 3. Ingen hard kant ved vinduet (253°): faktoren glir jevnt 240-255°
steg = [abs(rating.exposure(d + 1, U, 12) - rating.exposure(d, U, 12)) for d in range(238, 257)]
ok(max(steg) < 0.03, f"eksponeringen glir jevnt 238-257° (største steg {max(steg):.3f})")
with on():
    hb = [rating.ww3_height({"ww3": {"phs1": 2.5, "ptp1": 13.0, "pdir1": float(d)}}, U)["hb"] for d in range(240, 256)]
ok(all(b > a for a, b in zip(hb, hb[1:])) and max(b / a for a, b in zip(hb, hb[1:])) < 1.04,
   "Hb øker jevnt 240-255°, ingen hopp ved 253°")

# 4. Bryteren av: et WW3-felt i timen endrer ingenting, for noen spot
inn, ww3 = wr.last()
for t, r in inn.items():
    h = r["hour"]
    ok(rating.rate(dict(h), U) == rating.rate(dict(h, ww3=W), U), f"av: WW3-feltet endrer ingenting ({t})")

# 5. Andre spots endres ikke når bryteren er på (også om noen prøver å slå på en annen spot): hele varselet 9.12 kl. 14Z
cfg = {s["id"]: s for s in json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"]}
base = json.loads((ROOT / "data" / "exposure_baseline.json").read_text(encoding="utf-8"))
d = json.load(gzip.open(ROOT / "data" / "backtest" / "inputs" / "2026-12-09T14.json.gz"))
n_andre = 0
for sid, hours in d["spots"].items():
    if sid not in cfg:
        continue
    sp = json.loads(json.dumps(cfg[sid]))
    sm, raw, _ = fetch.resolve_exposure(sp, base, sp["name"])
    if sm is not None:
        sp["exposure_smoothed"], sp["exposure_raw"] = sm, raw
    sp.setdefault("transfer", 0.6)
    for t, h in hours.items():
        av = rating.rate(dict(h), sp)
        with on({"unstad", sid}):
            paa = rating.rate(dict(h, ww3=W), sp)
        if sid == "unstad":
            continue
        ok(paa == av, f"{sid} {t}: endret med bryteren på")
        n_andre += 1
ok(n_andre > 500, f"sammenlignet {n_andre} timer for andre spots")

# 6. Fasiten med modellen på (når WW3-tallene finnes): 28.09 13-14Z løftes ikke, blåste dager høyst 1, 26.09 minst 3
fasit_ww3 = 0
for p in wr.POSTER:
    for t in p["timer"]:
        if t not in inn or t not in ww3:
            continue
        m, n = wr.rate_begge(inn[t]["hour"], ww3[t], U)
        fasit_ww3 += 1
        ok("ww3_height" in n or n.get("blown_out"), f"{t}: WW3-modellen brukt (eller blåst ut som før)")
        if p["id"] == "28.09 13-14Z":
            ok(n["stars"] <= m["stars"], f"{t}: skal ikke løftes ({m['stars']} → {n['stars']})")
        if p["id"] in ("3.12", "5.12", "6.12", "7.12"):
            ok(n["stars"] <= 1, f"{t}: blåst ut, høyst 1 (fikk {n['stars']})")
        if p["id"] == "26.09":
            ok(n["stars"] >= 3 and 1.8 <= n["surf_height"] <= 3.6, f"{t}: 26.09 minst 3 og over hodet ({n['stars']}, {n['surf_height']})")
        if p["id"] == "21.11":
            # KJENT BOM (fysikeren 09.12): nordsvell fra 359-360° ligger utenfor vinduet (eksponering 0,01), så modellen gir
            # nesten flatt der main gir 2-3 (lang sjø, S40). Venter på oppgave 7 (nordsvell 337-10°). Ikke slå på før det.
            ok(n["stars"] < m["stars"] and n["surf_height"] < 0.5, f"{t}: 21.11 er den kjente bommen ({n['stars']}, {n['surf_height']})")
        if p["id"] == "9.12":
            ok(n["stars"] <= 2, f"{t}: 9.12 var 1★ (fikk {n['stars']})")
ok(fasit_ww3 >= 6, f"fasittimer med WW3: {fasit_ww3}")

# 7. k i koden er innenfor spennet fasiten gir
k, per, sd = wr.kalibrer(inn, ww3, U)
if k is not None:
    kk = [v[1] for v in per.values()]
    ok(min(kk) - 0.05 <= rating.WW3_HEIGHT_K <= max(kk) + 0.05, f"k {rating.WW3_HEIGHT_K} utenfor fasitens spenn {min(kk):.2f}-{max(kk):.2f}")

print(f"test_ww3_hoyde: {n_ok} påstander OK")
