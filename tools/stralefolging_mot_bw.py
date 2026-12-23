"""Strålefølgingen mot arkivet: K(BarentsWatch-punktet) / K(GFS-punktet) fra strålene, mot forholdet
BarentsWatch-høyde / svell ute i arkivet, per retning og periode (svar.md 23.12.2026 kl. 23.40 punkt 6). Bare analyse.

Modellen: Lofoten-spotene fra data/stralefolging/eksponering.json.gz (kjøringen 14.12, glattet med
stralefolging_rapport.smooth_table, sigma 10 grader, som kandidatfila), Farstadsanden fra JSON-en
tools/stralefolging_spot.py skrev (--farstad). K_gfs for Farstadsanden = K10 / (K10/havpunkt).

Arkivet: ROT/data/backtest/inputs/, hver time fra bildet med kortest forsprang (siste bilde før timen). Bare timer der
alle disse er kjente (None hoppes over, aldri 0): bw_height, bw_period, swell_offshore, total_height_offshore,
dir_offshore, period. Filter, så forholdet handler om svell og ikke vindsjø: svell ute / total ute minst 0,8 og
BarentsWatch-periode minst 7 s. Retning til nærmeste 10 grader, periode (GFS middelperiode ute) til nærmeste
modellperiode. Modellverdien er den glattede verdien i retningen midt i bøtta.

Strålene har ingen diffraksjon og ingen vindsjø; BarentsWatch er totalhøyde ved punktet. Forholdet arkiv/modell er
derfor ikke en kalibrering, bare et mål på om formen per retning er lik.

    python3 tools/stralefolging_mot_bw.py ROT --farstad privat/kontor/observasjoner/farstad-kant-2026-12-24/stral_farstadsanden.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import gzip
import json
import statistics as stt
import sys
from pathlib import Path

HER = Path(__file__).resolve().parent
sys.path.insert(0, str(HER))
import stralefolging_rapport as sr  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("rot")
ap.add_argument("--farstad")
ap.add_argument("--min-n", type=int, default=3)
a = ap.parse_args()
ROT = Path(a.rot).resolve()
sys.path.insert(0, str(ROT / "fetcher"))
import backtest_inputs  # noqa: E402

LOF = ("unstad", "utakleiv", "eggum", "vikten", "haukland")
P = lambda t: dt.datetime.fromisoformat(t.replace("Z", "+00:00"))  # noqa: E731

# ---- modellen
modell = {}   # sid -> {(retning, periode): K_bw/K_gfs}
perioder = {}
e = json.loads(gzip.open(HER.parent / "data" / "stralefolging" / "eksponering.json.gz").read())
tab = {}
for r in e["kjoringer"]:
    for name, v in r["mal"].items():
        L = 2000.0 if name.endswith((":ww3", ":gfs")) else 400.0
        tab[(name, r["retning"], r["periode"])] = {**v, "fluks": v["n"] * r["b0_m"] / L}
st = sr.smooth_table(tab)
for sid in LOF:
    perioder[sid] = e["perioder"]
    m = {}
    for d in e["retninger"]:
        for T in e["perioder"]:
            kb = st.get((f"{sid}:bw", d, T), {}).get("K")
            kg = st.get((f"{sid}:gfs", d, T), {}).get("K")
            m[(d % 360, T)] = None if (kb is None or kg is None or kg <= 0) else kb / kg
    modell[sid] = m
if a.farstad:
    f = json.loads(Path(a.farstad).read_text(encoding="utf-8"))
    perioder["farstadsanden"] = [T for T in f["perioder"] if T in (8, 10, 12, 14)]
    m = {}
    for r in f["rader"]:
        k10, kh, kb = r["K10"], r["K10_havpunkt"], r["K_bw"]
        kg = None if (k10 is None or not kh) else k10 / kh
        m[(r["retning"] % 360, r["periode"])] = None if (kb is None or kg is None or kg <= 0) else kb / kg
    modell["farstadsanden"] = m

# ---- arkivet
best = {}
for stamp, files in backtest_inputs.snapshot_files(ROT / "data" / "backtest" / "inputs"):
    d = backtest_inputs.read_snapshot(files[0])
    if not d.get("time_axis_verified"):
        continue
    utst = P(d["generated"]) if d.get("generated") else None
    for sid in modell:
        for t, h in (d.get("spots", {}).get(sid) or {}).items():
            lead = (P(t) - utst).total_seconds() / 3600 if utst else 1e9
            key = (0 if lead >= 0 else 1, abs(lead))
            if (sid, t) not in best or key < best[(sid, t)][0]:
                best[(sid, t)] = (key, h)

f2 = lambda v, n=2: "–" if v is None else f"{v:.{n}f}".replace(".", ",")  # noqa: E731
print("Strålefølgingen (K ved BarentsWatch-punktet / K ved GFS-punktet) mot arkivet (BarentsWatch / svell ute), "
      f"ROT={ROT}\n")
sammendrag = []
for sid in modell:
    celler = {}
    dager = {}
    n_tot = n_bruk = 0
    for (s, t), (_, h) in best.items():
        if s != sid:
            continue
        n_tot += 1
        v = [h.get(k) for k in ("bw_height", "bw_period", "swell_offshore", "total_height_offshore", "dir_offshore", "period")]
        if any(x is None for x in v):
            continue
        bw, bwp, sw, tot, dr, per = v
        if sw <= 0 or tot <= 0 or sw / tot < 0.8 or bwp < 7:
            continue
        n_bruk += 1
        b = int(10 * round(dr / 10)) % 360
        T = min(perioder[sid], key=lambda p: abs(p - per))
        celler.setdefault((b, T), []).append(bw / sw)
        dager.setdefault((b, T), set()).add(t[:10])
    print(f"## {sid}: {n_bruk} av {n_tot} timer etter filteret\n")
    print("| Retning | Periode | n (dager) | BW/svell, median (kvartiler) | strålene K_bw/K_gfs | arkiv / stråler |")
    print("|---|---|---|---|---|---|")
    par = []
    for (b, T) in sorted(celler, key=lambda k: ((k[0] - 180) % 360, k[1])):
        x = sorted(celler[(b, T)])
        if len(x) < a.min_n:
            continue
        med = stt.median(x)
        q = stt.quantiles(x, n=4) if len(x) >= 4 else [x[0], None, x[-1]]
        mv = modell[sid].get((b, T))
        if mv is not None:
            par.append((med, mv))
        print(f"| {b}° | {T} s | {len(x)} ({len(dager[(b, T)])}) | {f2(med)} ({f2(q[0])}-{f2(q[-1])}) | {f2(mv)} | {f2(None if mv is None else med / mv)} |")
    rho = None
    if len(par) >= 4:
        def rang(v):
            o = sorted(range(len(v)), key=lambda i: v[i])
            r = [0.0] * len(v)
            for k, i in enumerate(o):
                r[i] = k
            return r
        ra, rb = rang([p[0] for p in par]), rang([p[1] for p in par])
        ma, mb = stt.mean(ra), stt.mean(rb)
        sab = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
        saa, sbb = sum((x - ma) ** 2 for x in ra), sum((y - mb) ** 2 for y in rb)
        rho = sab / (saa * sbb) ** 0.5 if saa > 0 and sbb > 0 else None
    forh = [p[0] / p[1] for p in par]
    print(f"\nCeller med begge: {len(par)}. Spearman (rang) arkiv mot stråler: {f2(rho)}. "
          f"Arkiv/stråler: median {f2(stt.median(forh) if forh else None)}, spenn {f2(min(forh) if forh else None)}-"
          f"{f2(max(forh) if forh else None)}.\n")
    sammendrag.append((sid, n_bruk, len(par), rho, stt.median(forh) if forh else None))
print("## Sammendrag\n\n| Spot | timer etter filteret | celler med begge | Spearman | arkiv/stråler, median |\n|---|---|---|---|---|")
for sid, n, c, rho, m in sammendrag:
    print(f"| {sid} | {n} | {c} | {f2(rho)} | {f2(m)} |")
