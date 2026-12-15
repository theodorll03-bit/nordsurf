"""Rapportgrunnlaget for strålefølgingen (fetcher/stralefolging.py): målte forhold, fasit og figurer.

Bare analyse, ingen virkning på ratingen. Bestilling: privat/kontor/svar.md 14.12.2026 kl. 22.35, punkt 3.

Kjør fra repoets rot (tallene i rapporten kommer herfra):
    python3 tools/stralefolging_rapport.py --ut <mappe> \
        --unstad-uttrekk /Users/theodorlund/nordsurf/privat/kontor/observasjoner/dybde-unstad-2026-12-13/unstad_bw_uttrekk.json \
        --naboer-uttrekk <worktree analyse/unstad-naboer>/data/analyse/unstad_naboer_uttrekk.json.gz

Leser data/stralefolging/eksponering.json.gz (lag den med `python3 fetcher/stralefolging.py kjor`), data/ww3/ og
data/observasjoner/unstad.json. Skriver tall.json, tabeller.md, figurene (PNG) og GeoJSON i --ut.
Manglende verdier er None (vises som «–»), aldri 0.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
import stralefolging as sf  # noqa: E402

PERIODER = sf.PERIODER


# ------------------------------------------------------------------ modellen
def load_model(path=sf.UT_JSON):
    raw = Path(path).read_bytes()
    d = json.loads(gzip.decompress(raw) if str(path).endswith(".gz") else raw)
    tab = {}
    for r in d["kjoringer"]:
        for name, v in r["mal"].items():
            L = 2000.0 if name.endswith((":ww3", ":gfs")) else 400.0
            # fluks: andel av energifluksen per meter av mållinja, mot fluksen per meter bølgekam på dypt vann
            tab[(name, r["retning"], r["periode"])] = {**v, "fluks": v["n"] * r["b0_m"] / L}
    return d, tab


SPREDNING_SIGMA = 10.0   # grader: svellets retningsspredning, brukes til å glatte modellen over retning


def smooth_table(tab, sigma=SPREDNING_SIGMA):
    """Modellen for et svell med retningsspredning: energimiddel (Kr^2 og andel) over nabo-retningene med
    gaussisk vekt (sigma grader). Rå strålefølging for én eksakt retning har kaustikker (fokus) som gir hopp
    fra 5 til 5 grader; et ekte svell er spredt over +-10-20 grader, så det glattede tallet er det som
    sammenlignes med målingene. Ks er uendret (bare dybden)."""
    out = {}
    names = set(k[0] for k in tab)
    dirs = sorted(set(k[1] for k in tab), key=lambda d: d if d >= 180 else d + 360)
    per = sorted(set(k[2] for k in tab))
    lin = {d: (d if d >= 180 else d + 360) for d in dirs}
    for n in names:
        for T in per:
            for d in dirs:
                wsum = kr2 = an = fl = 0.0
                ansum = 0.0
                for d2 in dirs:
                    v = tab.get((n, d2, T))
                    if v is None or v.get("Kr") is None:      # tom korridor eller få stråler: None, ikke 0
                        continue
                    w = math.exp(-0.5 * ((lin[d2] - lin[d]) / sigma) ** 2)
                    if w < 1e-3:
                        continue
                    wsum += w
                    kr2 += w * v["Kr"] ** 2
                    fl += w * v["fluks"]
                    if v.get("andel") is not None:
                        an += w * v["andel"]
                        ansum += w
                v0 = tab.get((n, d, T))
                if v0 is None or wsum == 0:
                    continue
                if v0.get("Kr") is None:                      # selve retningen mangler: forblir None
                    out[(n, d, T)] = {**v0, "Kr_raa": None, "Kr": None, "K": None, "andel": None, "fluks": None}
                    continue
                kr = math.sqrt(kr2 / wsum)
                out[(n, d, T)] = {**v0, "Kr_raa": v0["Kr"], "Kr": kr,
                                  "K": None if v0.get("Ks") is None else v0["Ks"] * kr,
                                  "andel": (an / ansum) if ansum else None, "fluks": fl / wsum}
    return out


def model_val(tab, name, key, direction, period):
    """Bilineær interpolasjon i retning (5 grader) og periode (8-16 s). Utenfor 180-30 grader eller uten
    verdi: None. Perioder utenfor 8-16 s klemmes til kanten."""
    if direction is None or period is None:
        return None
    d = direction % 360
    dd = d if d >= 180 else d + 360            # 180..390
    if dd > 390 or dd < 180:
        return None
    d0 = 5 * math.floor(dd / 5)
    d1 = d0 + 5
    p = min(max(period, PERIODER[0]), PERIODER[-1])
    i = max(0, min(len(PERIODER) - 2, int((p - PERIODER[0]) // 2)))
    p0, p1 = PERIODER[i], PERIODER[i + 1]
    tp = (p - p0) / (p1 - p0)
    td = (dd - d0) / 5.0
    vals = []
    for di, wd in ((d0, 1 - td), (d1, td)):
        for pi, wp in ((p0, 1 - tp), (p1, tp)):
            v = tab.get((name, di % 360 if di % 360 else 360, pi), {}).get(key)
            if v is None:
                return None
            vals.append(v * wd * wp)
    return float(sum(vals))


# ------------------------------------------------------------------ WW3 og BarentsWatch (målt)
def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def tkey(d):
    return d.strftime("%Y-%m-%dT%H:00Z")


def load_ww3(spot):
    runs = []
    for f in sorted(glob.glob(str(ROOT / "data/ww3/archive/*.json*")) + glob.glob(str(ROOT / "data/ww3/runs/*.json*"))):
        op = gzip.open if f.endswith(".gz") else open
        with op(f, "rt", encoding="utf-8") as fh:
            d = json.load(fh)
        u = (d.get("spots") or {}).get(spot)
        if u and "rows" in u:
            t0 = ts(u["start"])
            u = {tkey(t0 + dt.timedelta(hours=i)): dict(zip(d["fields"], row)) for i, row in enumerate(u["rows"])}
        if u:
            runs.append((ts(d["issued"]), u))
    runs.sort(key=lambda r: r[0])
    return runs


def ww3_at(ww3, t):
    best = None
    for issued, u in ww3:
        if issued <= ts(t) and t in u:
            best = u[t]
    if best is None:
        return None
    return {k: best.get(k) for k in ("hs", "tp", "dp", "dir", "phs1", "ptp1", "pdir1", "phs0")}


def unstad_series(path):
    """Én rad per time fra kjøringen med kortest ledetid (samme regel som tools/metning_unstad.py)."""
    u = json.loads(Path(path).read_text(encoding="utf-8"))
    best = {}
    for r in u["kjoringer"]:
        g = ts(r["generated"])
        for t, v in r["timer"].items():
            lead = (ts(t) - g).total_seconds() / 3600
            if lead < 0:
                continue
            if t not in best or lead < best[t]["lead"]:
                best[t] = {"t": t, "lead": lead, **v}
    return [best[t] for t in sorted(best)]


def naboer_series(path, spot):
    d = json.loads(gzip.open(path, "rt", encoding="utf-8").read())
    best = {}
    for run, spots in d["naa"].items():
        g = ts(run + ":00Z") if len(run) == 13 else ts(run)
        s = spots.get(spot)
        if not s:
            continue
        for t, v in s["timer"].items():
            lead = (ts(t) - g).total_seconds() / 3600
            if lead < 0:
                continue
            if t not in best or lead < best[t]["lead"]:
                best[t] = {"t": t, "lead": lead, **v}
    return [best[t] for t in sorted(best)]


def wave_dir_period(w):
    """Retning og periode for hele sjøen ute: toppretning dp og toppperiode tp (WW3). Mangler dp: pdir1/ptp1."""
    d = w.get("dp") if w.get("dp") is not None else w.get("pdir1")
    p = w.get("tp") if w.get("tp") is not None else w.get("ptp1")
    return d, p


def measured_pairs(rows, ww3, spot_id, keys, tab, min_hs=0.8):
    """Målt forhold (BW-punkt / WW3 Hs) mot modellens forhold K_mål / K_ww3-punkt, time for time."""
    out = []
    for r in rows:
        w = ww3_at(ww3, r["t"])
        if not w or w.get("hs") is None or w["hs"] < min_hs:
            continue
        d, p = wave_dir_period(w)
        if d is None or p is None:
            continue
        swell_share = (w["phs1"] / w["hs"]) if w.get("phs1") is not None else None
        row = {"t": r["t"], "hs": w["hs"], "dp": d, "tp": p, "svellandel": swell_share}
        kw = model_val(tab, f"{spot_id}:ww3", "K", d, p)
        row["K_ww3"] = kw
        for key, target in keys:
            v = r.get(key)
            row[f"maalt_{target}"] = None if v is None else v / w["hs"]
            kt = model_val(tab, f"{spot_id}:{target}", "K", d, p)
            row[f"K_{target}"] = kt
            row[f"modell_{target}"] = (kt / kw) if (kt is not None and kw) else None
        out.append(row)
    return out


def sector(d):
    if d is None:
        return None
    d %= 360
    if 200 <= d < 260:
        return "SV (200-259)"
    if 260 <= d < 320:
        return "V-NV (260-319)"
    if d >= 320 or d < 40:
        return "N (320-39)"
    return "annet"


def median(v):
    v = sorted(x for x in v if x is not None)
    if not v:
        return None
    n = len(v)
    return v[n // 2] if n % 2 else 0.5 * (v[n // 2 - 1] + v[n // 2])


def corr(a, b):
    p = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(p) < 3:
        return None
    x, y = np.array(p).T
    if x.std() == 0 or y.std() == 0:
        return None
    return float(np.corrcoef(x, y)[0, 1])


def summarize(pairs, target):
    res = {}
    groups = {}
    for p in pairs:
        groups.setdefault(sector(p["dp"]), []).append(p)
    groups["alle"] = pairs
    for g, ps in groups.items():
        m = [p[f"maalt_{target}"] for p in ps]
        mo = [p[f"modell_{target}"] for p in ps]
        both = [(a, b) for a, b in zip(m, mo) if a is not None and b is not None]
        res[g] = {"timer": len(both), "maalt_median": median([a for a, _ in both]),
                  "modell_median": median([b for _, b in both]),
                  "r": corr([a for a, _ in both], [b for _, b in both])}
    return res


# ------------------------------------------------------------------ fasit
FASIT_EKSTRA = [   # ikke i data/observasjoner/unstad.json ennå (R4), fra svar.md 10.-13.12 og metning_unstad.py
    {"id": "2026-12-10", "timer": ["2026-12-10T09:00Z"], "stjerner": {"min": 3, "max": 3},
     "sagt": "story, flate minst ca. 2 m (fra bilde, usikker)"},
    {"id": "2026-12-11", "timer": ["2026-12-11T08:00Z", "2026-12-11T09:00Z"], "stjerner": {"min": 1, "max": 1},
     "sagt": "morning report, nordsvell"},
    {"id": "2026-12-12", "timer": [f"2026-12-12T{h:02d}:00Z" for h in range(8, 14)], "stjerner": {"min": 3, "max": 3},
     "sagt": "good morning"},
    {"id": "2026-12-13", "timer": ["2026-12-13T08:00Z", "2026-12-13T09:00Z"], "stjerner": {"min": 1, "max": 1},
     "sagt": "another beautiful morning"},
]
FASIT_DAGER = ["2026-10-05", "2026-11-21", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13"]


def fasit(ww3, tab, series_by_t):
    obs = json.loads((ROOT / "data/observasjoner/unstad.json").read_text(encoding="utf-8"))["observasjoner"]
    alle = {o["id"]: o for o in obs}
    for o in FASIT_EKSTRA:
        alle[o["id"]] = o
    rows = []
    for day in FASIT_DAGER:
        o = alle[day]
        for t in o["timer"]:
            w = ww3_at(ww3, t) or {}
            d, p = wave_dir_period(w) if w else (None, None)
            r = {"dag": day, "t": t, "stjerner": o.get("stjerner"), "sagt": o.get("sagt") or o.get("storrelse_sagt"),
                 "hs": w.get("hs"), "dp": d, "tp": p, "phs1": w.get("phs1"), "pdir1": w.get("pdir1"), "ptp1": w.get("ptp1")}
            for tg in ("bw", "skygge", "h4", "h10", "ww3", "gfs"):
                r[f"fluks_{tg}"] = model_val(tab, f"unstad:{tg}", "fluks", d, p)
                r[f"Kr_{tg}"] = model_val(tab, f"unstad:{tg}", "Kr", d, p)
                r[f"K_{tg}"] = model_val(tab, f"unstad:{tg}", "K", d, p)
                r[f"andel_{tg}"] = model_val(tab, f"unstad:{tg}", "andel", d, p)
            # svellpartisjonen alene (pdir1/ptp1), for blandet sjø
            r["Kr_h10_svell"] = model_val(tab, "unstad:h10", "Kr", w.get("pdir1"), w.get("ptp1"))
            s = series_by_t.get(t, {})
            r["bw_250"] = s.get("bw_height")
            r["bw_700"] = s.get("bw_height_shadow")
            r["gfs_svell"] = s.get("swell_offshore")
            r["gfs_dir"] = s.get("dir_offshore")
            rows.append(r)
    return rows


# ------------------------------------------------------------------ figurer
def _land(ax, grids, extent, levels_sea=(0, 5, 10, 20, 50, 100, 200, 300, 500, 1000, 3000)):
    import matplotlib.pyplot as plt  # noqa: F401
    x0, x1, y0, y1 = extent
    use_fine = (x1 - x0) < 30_000
    g = grids[1] if use_fine else grids[0]
    i0 = max(0, int((x0 - g.x0) / g.dx))
    i1 = min(g.nx, int((x1 - g.x0) / g.dx) + 2)
    j0 = max(0, int((y0 - g.y0) / g.dx))
    j1 = min(g.ny, int((y1 - g.y0) / g.dx) + 2)
    a = g.a[j0:j1, i0:i1]
    xs = (g.x0 + np.arange(i0, i1) * g.dx) / 1000
    ys = (g.y0 + np.arange(j0, j1) * g.dx) / 1000
    ax.contourf(xs, ys, np.where(a > 0, a, np.nan), levels=list(levels_sea), cmap="Blues", alpha=0.55)
    ax.contourf(xs, ys, np.where(a <= 0, 1.0, np.nan), levels=[0.5, 1.5], colors=["#d9d3c7"])
    ax.contour(xs, ys, a, levels=[0], colors="#5b5346", linewidths=0.5)
    cl = [5, 10, 20] if use_fine else [100, 300]
    cs = ax.contour(xs, ys, a, levels=cl, colors="#3b6e8f", linewidths=0.4, linestyles="dotted")
    ax.clabel(cs, fontsize=6, fmt="%d m")
    ax.set_xlim(x0 / 1000, x1 / 1000)
    ax.set_ylim(y0 / 1000, y1 / 1000)
    ax.set_aspect("equal")


def ray_runs(grids, spot, theta, T, spacing_overview=1000.0, half=70_000.0):
    """Stråler for figurene: en oversiktsvifte (1 km mellom) og de tette strålene i korridoren mot spoten."""
    field = sf.Field(grids, T)
    ref = sf.ll_to_xy(*sf.REF_LL)
    dense = sf.run_one(grids, [spot], theta, T, keep_every=15, field=field)
    R = dense["R_m"]
    us = np.arange(-half, half + 1, spacing_overview)
    xs, ys, ph = sf.launch_line(theta, ref, R, us)
    ov = sf.trace(field, xs, ys, ph, [], keep_paths=list(range(len(us))))
    return dense, ov, R


def fig_rays(grids, spot, out, cases):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    sx, sy = sf.ll_to_xy(spot["spot"]["lon"], spot["spot"]["lat"])
    bx, by = sf.ll_to_xy(spot["bw"]["lon"], spot["bw"]["lat"])
    store = {}
    for zoom, fname in ((False, "straler_oversikt.png"), (True, "straler_unstad.png")):
        fig, axs = plt.subplots(2, 3, figsize=(15, 10.5))
        for row, T in enumerate((10, 14)):
            for col, th in enumerate((225, 290, 350)):
                ax = axs[row, col]
                if (th, T) not in store:
                    store[(th, T)] = ray_runs(grids, spot, th, T)
                dense, ov, R = store[(th, T)]
                ext = ((sx - 4500, sx + 2500, sy - 3000, sy + 4000) if zoom
                       else (sx - 75_000, sx + 25_000, sy - 50_000, sy + 50_000))
                _land(ax, grids, ext)
                paths = dense["_baner"] if zoom else ov["paths"]
                endc = dense["_endcode"] if zoom else ov["endcode"]
                for k, pts in paths.items():
                    a = np.array(pts)
                    col_ = "#c2410c" if endc[k] == 1 else "#1f2937"
                    ax.plot(a[:, 0] / 1000, a[:, 1] / 1000, lw=0.35 if not zoom else 0.5, color=col_, alpha=0.8)
                ax.plot(sx / 1000, sy / 1000, "o", ms=6, mfc="white", mec="k")
                ax.plot(bx / 1000, by / 1000, "s", ms=4, color="k")
                m = dense["mal"]
                ax.set_title(f"{T} s fra {th}°: Kr {m['unstad:bw']['Kr']:.2f} ved BW-punktet, "
                             f"{m['unstad:h10']['Kr']:.2f} ved 10 m", fontsize=9)
                ax.set_xlabel("km øst (lokal TM 13,5° Ø)", fontsize=7)
                ax.set_ylabel("km nord", fontsize=7)
                ax.tick_params(labelsize=7)
        fig.suptitle(("Unstad, " + ("bukta" if zoom else "oversikt") + ": stråler fra dypt vann (≥ 300 m, ≥ 50 km ut). "
                      "Mørk = levende eller ut av kartet, oransje = stoppet mot land/grunt (< 0,5 m). "
                      "Dybde: Kartverket og EMODnet (CC BY 4.0)\nKr i titlene er fra én figurkjøring med bare Unstads mål, uglattet; "
                      "i skyggede retninger avgjøres tallet av få stråler og av oppsettet (225°/14 s: 0,00 her, 0,13-0,15 i hovedkjøringen)"), fontsize=9)
        fig.tight_layout()
        fig.savefig(out / fname, dpi=110)
        plt.close(fig)
    return store


def geojson_rays(store_entry, out):
    dense, _, R = store_entry
    feats = []
    for k, pts in dense["_baner"].items():
        from shapely.geometry import LineString
        a = np.array(pts)
        if len(a) >= 2:
            a = np.array(LineString(a).simplify(15.0).coords)   # 15 m toleranse i lokale meter
        lon, lat = sf.xy_to_ll(a[:, 0], a[:, 1])
        feats.append({"type": "Feature", "properties": {"straale": int(k), "slutt": ["levende", "land_eller_grunt", "ut_av_kartet", "maks_lengde"][int(dense["_endcode"][k])]},
                      "geometry": {"type": "LineString",
                                   "coordinates": [[round(float(x), 5), round(float(y), 5)] for x, y in zip(lon, lat)]}})
    gj = {"type": "FeatureCollection",
          "name": "unstad_straler_14s_225",
          "properties": {"spot": "unstad", "periode_s": 14, "fra_retning": 225, "startlinje_m": R,
                         "hver_n_straale": 15, "b0_m": dense["b0_m"], "forenklet_m": 15,
                         "kilde": "fetcher/stralefolging.py (prototype). Dybdedata © Kartverket (CC BY 4.0), "
                                  "EMODnet Bathymetry DTM (CC BY 4.0)"},
          "features": feats}
    p = out / "unstad_straler_14s_225.geojson"
    p.write_text(json.dumps(gj, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return p


def fig_exposure(tab, spots, pairs_by_spot, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    dirs = sorted(set(k[1] for k in tab), key=lambda d: d if d >= 180 else d + 360)
    xs = [d if d >= 180 else d + 360 for d in dirs]
    cols = {8: "#9ca3af", 10: "#60a5fa", 12: "#2563eb", 14: "#1e3a8a", 16: "#000000"}
    files = []
    for sp in spots:
        sid = sp["id"]
        tgts = [("bw", "BarentsWatch-punktet"), ("h10", "10 m dyp langs facing")]
        if sid == "unstad":
            tgts = [("bw", "BarentsWatch-punktet (250 m, 4 m)"), ("skygge", "skyggepunktet (700 m, 10,7 m)")]
        fig, axs = plt.subplots(1, 3, figsize=(17, 5))
        for ax, (tg, lab) in zip(axs[:2], tgts):
            for T in PERIODER:
                y = [tab.get((f"{sid}:{tg}", d, T), {}).get("K") for d in dirs]
                yw = [tab.get((f"{sid}:ww3", d, T), {}).get("K") for d in dirs]
                rat = [(a / b) if (a is not None and b) else None for a, b in zip(y, yw)]
                ax.plot(xs, [np.nan if v is None else v for v in y], color=cols[T], lw=1.4, label=f"K = Ks·Kr, {T} s")
                ax.plot(xs, [np.nan if v is None else v for v in rat], color=cols[T], lw=0.8, ls="--")
                yr = [(tab.get((f"{sid}:{tg}", d, T)) or {}).get("Kr_raa") for d in dirs]
                ax.plot(xs, [np.nan if v is None else v for v in yr], color=cols[T], lw=0.4, alpha=0.35)
            ps = pairs_by_spot.get(sid) or []
            mx = [(p["dp"] if p["dp"] >= 180 else p["dp"] + 360) for p in ps if p.get(f"maalt_{tg}") is not None]
            my = [p[f"maalt_{tg}"] for p in ps if p.get(f"maalt_{tg}") is not None]
            mc = [cols[min(PERIODER, key=lambda T: abs(T - p["tp"]))] for p in ps if p.get(f"maalt_{tg}") is not None]
            ax.scatter(mx, my, s=9, c=mc, alpha=0.6, marker="o", edgecolors="none",
                       label="målt BW / WW3 Hs (farge = nærmeste periode)")
            w = sp.get("window")
            if w:
                a, b = (w[0] if w[0] >= 180 else w[0] + 360), (w[1] if w[1] >= 180 else w[1] + 360)
                ax.axvspan(a, b, color="#fde68a", alpha=0.3, lw=0)
            ax.axvline(sp["facing"] if sp["facing"] >= 180 else sp["facing"] + 360, color="k", lw=0.6, ls=":")
            ax.set_title(f"{sid}: {lab}", fontsize=9)
            ax.set_xlim(180, 390)
            ax.set_ylim(0, 2.0)
            ax.set_xticks(range(180, 391, 30))
            ax.set_xticklabels([str(t % 360) for t in range(180, 391, 30)], fontsize=7)
            ax.set_xlabel("svellretning ute (fra, grader)", fontsize=8)
            ax.set_ylabel("H / H0", fontsize=8)
            ax.legend(fontsize=6, loc="upper left")
        ax = axs[2]
        for T in PERIODER:
            y = [tab.get((f"{sid}:h4", d, T), {}).get("fluks") for d in dirs]
            ax.plot(xs, [np.nan if v is None else v for v in y], color=cols[T], lw=1.4, label=f"{T} s")
        ax.set_title(f"{sid}: andel av energien som når brytesona (4 m dyp)\n(stråler per meter langs 4 m-linja / per meter kam på dypt vann)", fontsize=9)
        ax.set_xlim(180, 390)
        ax.set_ylim(0, 1.2)
        ax.set_xticks(range(180, 391, 30))
        ax.set_xticklabels([str(t % 360) for t in range(180, 391, 30)], fontsize=7)
        ax.set_xlabel("svellretning ute (fra, grader)", fontsize=8)
        ax.legend(fontsize=6)
        fig.suptitle(f"{sid}: heltrukket = modellens K (mot dypt vann, glattet over ±10° spredning; tynn = rå Kr), stiplet = K / K ved WW3-punktet (sammenlignes med "
                     "prikkene). Gult = svellvinduet i spots.json, prikket = facing", fontsize=9)
        fig.tight_layout()
        f = out / f"eksponering_{sid}.png"
        fig.savefig(f, dpi=110)
        plt.close(fig)
        files.append(f.name)
    return files


# ------------------------------------------------------------------ hovedprogram
def _f(v, n=2):
    return "–" if v is None else f"{v:.{n}f}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ut", required=True)
    ap.add_argument("--unstad-uttrekk", required=True)
    ap.add_argument("--naboer-uttrekk", required=True)
    ap.add_argument("--modell", default=str(sf.UT_JSON))
    ap.add_argument("--uten-figurer", action="store_true")
    a = ap.parse_args()
    out = Path(a.ut)
    out.mkdir(parents=True, exist_ok=True)
    meta, tab_raa = load_model(a.modell)
    tab = smooth_table(tab_raa)
    spots = sf.load_spots(meta["spots"])
    res = {"modell": {"laget": meta["laget"], "sek": meta["sek_totalt"]}}

    # målt
    pairs_by_spot = {}
    ser_u = unstad_series(a.unstad_uttrekk)
    ww3_u = load_ww3("unstad")
    pairs_by_spot["unstad"] = measured_pairs(ser_u, ww3_u, "unstad",
                                             [("bw_height", "bw"), ("bw_height_shadow", "skygge")], tab)
    for sp in spots:
        if sp["id"] == "unstad":
            continue
        rows = naboer_series(a.naboer_uttrekk, sp["id"])
        pairs_by_spot[sp["id"]] = measured_pairs(rows, load_ww3(sp["id"]), sp["id"], [("bw_height", "bw")], tab)
    res["maalt"] = {sid: {tg: summarize(ps, tg) for tg in (("bw", "skygge") if sid == "unstad" else ("bw",))}
                    for sid, ps in pairs_by_spot.items()}
    res["maalt_timer"] = {sid: ps for sid, ps in pairs_by_spot.items()}

    # fasit
    res["fasit"] = fasit(ww3_u, tab, {r["t"]: r for r in ser_u})

    # modelltabell (kompakt): Kr og K per retning og periode ved h10 og bw
    res["tabell"] = {}
    for sp in spots:
        for tg in ("bw", "h4", "h10", "skygge", "ww3"):
            name = f"{sp['id']}:{tg}"
            rows = {}
            for (n, d, T), v in tab.items():
                if n == name:
                    rows.setdefault(d, {})[T] = {"Kr": round(v["Kr"], 3), "fluks": round(v["fluks"], 3), "Kr_raa": v["Kr_raa"],
                                                 "K": None if v["K"] is None else round(v["K"], 3), "andel": None if v["andel"] is None else round(v["andel"], 3), "n": v["n"],
                                                 "retning_ved_mal": v["retning_ved_mal"], "h": v["h"]}
            if rows:
                res["tabell"][name] = rows

    if not a.uten_figurer:
        grids = sf.load_bathy()
        uns = next(s for s in spots if s["id"] == "unstad")
        store = fig_rays(grids, uns, out, None)
        res["geojson"] = geojson_rays(store[(225, 14)], out).name
        res["figurer"] = ["straler_oversikt.png", "straler_unstad.png"] + fig_exposure(tab, spots, pairs_by_spot, out)
        res["figur_kjoringer"] = {f"{k[0]}_{k[1]}s": {kk: vv for kk, vv in v[0].items() if not kk.startswith("_")}
                                  for k, v in store.items()}
    (out / "tall.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    print(f"skrev {out}/tall.json")


if __name__ == "__main__":
    main()
