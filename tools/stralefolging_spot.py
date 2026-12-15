"""Spotfabrikken: strålefølging for en NY spot (S98 d, svar.md 15.12.2026 kl. 07.40). Bare til å se på, for
spotansvarlig. Endrer aldri spots.json, ratingen eller docs/.

Gitt posisjon og facing (og helst havpunktet fra tools/bygg_spot.py) regner verktøyet, med samme modell som
fetcher/stralefolging.py (lineær bølgeteori, Snells lov over dybden, ingen diffraksjon), hvor mye av svellet på dypt
vann som når 10 m og 4 m dyp foran stranda, per retning og periode:

- K10 = H/H0 ved 10 m dyp langs facing (Ks * Kr), glattet over retning (sigma 10 grader, som i rapporten 15.12)
- andel4 = andelen av strålene som når 4 m-linja (brytesona), mot en åpen, rett kyst
- K10/havpunkt = K10 delt på K ved havpunktet (der reserven leser svellet), bare når --havpunkt er gitt

Dybdedata (ALDRI i git): bare Kartverkets 50 m-rutenett (dtm50/tiff/*.tif), dybdekurvene fra «Sjøkart - Dybdedata»
(sjokart/*Dybdekurve*.gml, godkjent av Theodor, svar.md) og EMODnet Bathymetry DTM (emodnet_*.tif).
Dybdedata © Kartverket (CC BY 4.0). EMODnet Digital Bathymetry (DTM), CC BY 4.0.
Rutenettene på 5 m og 25 m innenfor 12 nm er gradert og brukes aldri: verktøyet nekter å kjøre hvis det finner slike
filer i datamappa. Sjøkartets dybdePUNKTER leses ikke (ikke godkjent, spørsmål til Theodor).
Mappa er privat/geodata/dybde/<region>/raa/ (sett NORDSURF_PRIVAT hvis privat/ ligger et annet sted); verktøyet ser
også i privat/dybde/<region>/raa/, der Lofoten-dataene fra 14.12 ligger. Fins ingen data som dekker spoten, sier det
det tydelig og avslutter med kode 2.

  python3 tools/stralefolging_spot.py --sjekk-data --lat 68.107 --lon 13.291
  python3 tools/stralefolging_spot.py --navn skagsanden --lat 68.10708 --lon 13.290916 --facing 319.2 \\
      --havpunkt 68.2069,13.0833 [--retninger 230,50,5] [--perioder 8,10,12,14,16] [--prosesser 6] [--ut fil.json]
  python3 tools/stralefolging_spot.py --kandidat skagsanden      # posisjon, facing og havpunkt fra data/kandidater/bygget/

Krever numpy, matplotlib og pyproj (ikke i CI). Ca. 10-30 s per retning og periode og kjerne.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
sys.path.insert(0, str(ROOT / "tools"))

PRIVAT = Path(os.environ.get("NORDSURF_PRIVAT") or ROOT / "privat")
GEO = PRIVAT / "geodata"
SOK = [GEO / "dybde", PRIVAT / "dybde"]
BYGGET = ROOT / "data" / "kandidater" / "bygget"
GROV_HALV_M = 160_000.0      # grovt rutenett: +-160 km rundt spoten, 200 m
GROV_DX = 200.0
FIN_HALV_M = 6_000.0         # nærområdet: +-6 km rundt spoten, modellens egen interpolasjon til 25 m
FIN_DX = 25.0
DEKNING_M = 60_000.0         # EMODnet må dekke minst så langt ut fra spoten i alle retninger
# Graderte rutenett (5 m og 25 m innenfor 12 nm) skal aldri ligge i datamappa. Navnemønstre fra Kartverket/Geonorge.
FORBUDT = re.compile(r"dtm[_-]?(5|25)(?!\d)|(^|[^0-9])(5|25)m([^a-z0-9]|$)", re.I)


class ManglerData(SystemExit):
    pass


def _feil(msg):
    print(f"FEIL: {msg}", file=sys.stderr)
    raise ManglerData(2)


# ------------------------------------------------------------------ dybdedata
def finn_data(lat, lon, dybde=None):
    """Finner en raa/-mappe med EMODnet-fliser som dekker spoten (+-DEKNING_M). Sjekker datareglene. Returnerer
    (raa_mappe, emodnet_fliser, dtm50_fliser, merknader). Avslutter med kode 2 og en tydelig melding uten data."""
    kandidater =[Path(dybde)] if dybde else [p for base in SOK if base.is_dir() for p in sorted(base.iterdir()) if p.is_dir()]
    sett = []
    for reg in kandidater:
        raa = reg / "raa" if (reg / "raa").is_dir() else reg
        forbudt = [p for p in raa.rglob("*") if p.is_file() and FORBUDT.search(p.name)]
        if forbudt:
            _feil(f"{raa} inneholder filer som ser ut som de graderte rutenettene på 5 m eller 25 m: "
                  f"{', '.join(p.name for p in forbudt[:5])}. De skal aldri hentes eller brukes. Fjern dem fra mappa "
                  f"(verktøyet sletter ingenting selv).")
        tiles = sorted(raa.glob("emodnet_*.tif"))
        sett.append(str(raa))
        if not tiles:
            continue
        top, left, bottom, right = _emodnet_bbox(tiles)
        dlat = DEKNING_M / 111_000.0
        dlon = DEKNING_M / (111_000.0 * math.cos(math.radians(lat)))
        if lat + dlat <= top and lat - dlat >= bottom and lon - dlon >= left and lon + dlon <= right:
            dtm = sorted((raa / "dtm50" / "tiff").glob("*.tif")) if (raa / "dtm50" / "tiff").is_dir() else []
            for t in dtm:
                sc = _pixel_scale(t)
                if sc is None or abs(sc - 50.0) > 0.5:
                    _feil(f"{t} har {sc} m mellom punktene, ikke 50 m. Bare Kartverkets 50 m-rutenett er lov.")
            merk = []
            kurver = sorted((raa / "sjokart").glob("*Dybdekurve*.gml")) if (raa / "sjokart").is_dir() else []
            punkter = sorted((raa / "sjokart").glob("*Dybdepunkt*.gml")) if (raa / "sjokart").is_dir() else []
            if punkter:
                merk.append(f"leser ikke {len(punkter)} filer med sjøkartets dybdepunkter (ikke godkjent, spørsmål til Theodor)")
            andre = [p.name for p in raa.iterdir() if p.is_dir() and p.name not in ("dtm50", "sjokart")]
            if andre:
                merk.append(f"leser ikke {', '.join(andre)}")
            return raa, tiles, dtm, kurver, merk
    hvor = "\n  ".join(sett) if sett else "\n  ".join(str(b) for b in SOK) + "  (finnes ikke)"
    _feil(f"Mangler dybdedata for ({lat:.4f}, {lon:.4f}). Verktøyet trenger EMODnet Bathymetry DTM (emodnet_*.tif) som "
          f"dekker minst {DEKNING_M / 1000:.0f} km rundt spoten, og helst Kartverkets 50 m-rutenett (dtm50/tiff/*.tif), "
          f"i privat/geodata/dybde/<region>/raa/. Så etter i:\n  {hvor}\nHent etter KILDER.md i "
          f"privat/dybde/lofoten/ (åpne data, CC BY 4.0, ingen konto). Aldri rutenettene på 5 m eller 25 m.")


def _pixel_scale(path):
    from PIL import Image
    with Image.open(path) as im:
        s = im.tag_v2.get(33550)
    return float(s[0]) if s else None


def _emodnet_bbox(tiles):
    from PIL import Image
    tops, lefts, bottoms, rights = [], [], [], []
    for t in tiles:
        with Image.open(t) as im:
            mt = im.tag_v2[34264]
            w, h = im.size
        res = mt[0]
        tops.append(mt[7]); lefts.append(mt[3])
        bottoms.append(mt[7] - h * res); rights.append(mt[3] + w * res)
    return max(tops), min(lefts), min(bottoms), max(rights)


def _dtm50_points(tiles):
    import numpy as np
    import stralefolging as sf
    pts = []
    for tif in tiles:
        a, tags = sf._read_tiff(tif)
        t = tags[33922]
        x0, y0 = t[3], t[4]
        a = a.astype(float)
        a[a > 9e4] = np.nan
        jj, ii = np.nonzero(np.isfinite(a))
        pts.append(np.column_stack([x0 + (ii + 0.5) * 50.0, y0 - (jj + 0.5) * 50.0, -a[jj, ii]]))
    return np.vstack(pts) if pts else np.zeros((0, 3))


def _far_from(p, q, r):
    """Sann for punktene i p som ikke har noe punkt i q nærmere enn r (rutenett-hash)."""
    import numpy as np
    if len(q) == 0 or len(p) == 0:
        return np.ones(len(p), bool)
    keys = {}
    for k, (x, y) in enumerate(q[:, :2]):
        keys.setdefault((int(x // r), int(y // r)), []).append(k)
    keep = np.ones(len(p), bool)
    for n, (x, y) in enumerate(p[:, :2]):
        ci, cj = int(x // r), int(y // r)
        hit = False
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for k in keys.get((ci + di, cj + dj), ()):
                    if (q[k, 0] - x) ** 2 + (q[k, 1] - y) ** 2 < r * r:
                        hit = True
                        break
                if hit:
                    break
            if hit:
                break
        keep[n] = not hit
    return keep


def sett_projeksjon(lon, lat):
    """Lokal transvers Mercator sentrert på spoten (modulen sf har én global projeksjon)."""
    import stralefolging as sf
    sf.LON0, sf.LAT0 = float(lon), float(lat)
    sf._TR.clear()
    sf.REF_LL = (float(lon), float(lat))


def bygg_dybde(lat, lon, raa, tiles, dtm_tiles, kurver, ut):
    """Grovt (EMODnet, 200 m) og fint rutenett (Kartverket 50 m + EMODnet, egen lineær interpolasjon til 25 m)."""
    import numpy as np
    import matplotlib.tri as mtri
    import stralefolging as sf
    sett_projeksjon(lon, lat)
    t0 = time.time()
    mos = sf._emodnet_mosaic(raa)
    top, left, res, m = mos

    def emod(lo, la):
        lo, la = np.asarray(lo), np.asarray(la)
        v = sf._sample_ll(mos, lo, la)
        ut_av = (la > top) | (la < top - m.shape[0] * res) | (lo < left) | (lo > left + m.shape[1] * res)
        return np.where(ut_av, np.nan, v)

    xs = np.arange(-GROV_HALV_M, GROV_HALV_M + 1, GROV_DX)
    X, Y = np.meshgrid(xs, xs)
    lo, la = sf.xy_to_ll(X.ravel(), Y.ravel())
    h_coarse = (-emod(lo, la)).reshape(X.shape).astype(np.float32)
    pad = 1500.0
    dtm = _dtm50_points(dtm_tiles)
    if len(dtm):
        x, y = sf.utm_to_xy(dtm[:, 0], dtm[:, 1])
        dtm = np.column_stack([x, y, dtm[:, 2]])
        inn = (np.abs(dtm[:, 0]) < FIN_HALV_M + pad) & (np.abs(dtm[:, 1]) < FIN_HALV_M + pad)
        dtm = dtm[inn]
    kv = np.zeros((0, 3))
    if kurver:
        kv = np.vstack([sf._gml_curves(k) for k in kurver])
        x, y = sf.utm_to_xy(kv[:, 0], kv[:, 1])
        kv = np.column_stack([x, y, kv[:, 2]])
        kv = kv[(np.abs(kv[:, 0]) < FIN_HALV_M + pad) & (np.abs(kv[:, 1]) < FIN_HALV_M + pad)]
        dtm = dtm[_far_from(dtm, kv, 60.0)] if len(dtm) else dtm      # samme kilde: ikke to verdier tett i tett
    dtm = np.vstack([dtm.reshape(-1, 3), kv])
    ex = np.arange(-FIN_HALV_M - pad, FIN_HALV_M + pad + 1, 100.0)
    EX, EY = np.meshgrid(ex, ex)
    lo, la = sf.xy_to_ll(EX.ravel(), EY.ravel())
    em = np.column_stack([EX.ravel(), EY.ravel(), -emod(lo, la)])
    em = em[np.isfinite(em[:, 2])]
    em[:, 2] = np.maximum(em[:, 2], -10.0)
    em = em[_far_from(em, dtm, 150.0)]
    allp = np.vstack([dtm, em])
    tri = mtri.Triangulation(allp[:, 0], allp[:, 1])
    fx = np.arange(-FIN_HALV_M, FIN_HALV_M + 1, FIN_DX)
    FX, FY = np.meshgrid(fx, fx)
    h_fine = np.asarray(mtri.LinearTriInterpolator(tri, allp[:, 2])(FX, FY).filled(np.nan), dtype=np.float32)
    cg = sf.Grid(-GROV_HALV_M, -GROV_HALV_M, GROV_DX, h_coarse)
    hc = cg.sample(FX, FY)
    edge = np.minimum.reduce([FX + FIN_HALV_M, FIN_HALV_M - FX, FY + FIN_HALV_M, FIN_HALV_M - FY])
    w = np.clip(edge / 1000.0, 0, 1)
    h_fine = np.where(np.isfinite(h_fine), w * h_fine + (1 - w) * hc, hc).astype(np.float32)
    kv_andel = float(np.mean(~_far_from(np.column_stack([FX.ravel()[::7], FY.ravel()[::7]]), dtm, 75.0))) if len(dtm) else 0.0
    ut.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(ut, h_coarse=h_coarse, coarse=np.array([-GROV_HALV_M, -GROV_HALV_M, GROV_DX]),
                        h_naer_interp=h_fine, naer_interp=np.array([-FIN_HALV_M, -FIN_HALV_M, FIN_DX]),
                        senter=np.array([lon, lat]), kartverket_andel=np.array([kv_andel]))
    print(f"dybde bygget: {ut} ({ut.stat().st_size / 1e6:.1f} MB, Kartverket (50 m og dybdekurver, {len(kv)} kurvepunkt) "
          f"dekker {kv_andel:.0%} av nærområdet, {len(dtm)} punkt; {time.time() - t0:.0f} s)", flush=True)


# ------------------------------------------------------------------ strålefølgingen
def _jobb(job):
    npz, lon, lat, spot, T, dirs = job
    import stralefolging as sf
    sett_projeksjon(lon, lat)
    grids = sf.load_bathy(npz)
    field = sf.Field(grids, T)
    out = []
    for d in dirs:
        r = sf.run_one(grids, [spot], d, T, field=field)
        out.append(r)
    return out


def retninger(arg, facing):
    if arg:
        a, b, s = (int(x) for x in arg.split(","))
    else:
        a, b, s = int(5 * round((facing - 90) / 5)), int(5 * round((facing + 90) / 5)), 5
    span = (b - a) % 360 or 360
    return [((a + k) % 360) or 360 for k in range(0, span + 1, s)]


def kjor(a):
    import stralefolging as sf
    import stralefolging_rapport as sr
    from multiprocessing import Pool
    raa, tiles, dtm, kurver, merk = finn_data(a.lat, a.lon, a.dybde)
    for m in merk:
        print(f"merk: {m}")
    if not dtm:
        print("merk: Kartverkets 50 m-rutenett mangler i mappa, bare EMODnet (ca. 115 m) brukes nær spoten")
    npz = raa.parent / "bearbeidet" / f"spot_{a.lat:.5f}_{a.lon:.5f}_v2.npz"
    if a.ny_dybde or not npz.exists():
        bygg_dybde(a.lat, a.lon, raa, tiles, dtm, kurver, npz)
    sett_projeksjon(a.lon, a.lat)
    spot = {"id": a.navn, "facing": a.facing, "spot": {"lat": a.lat, "lon": a.lon}, "shadow": None, "ww3": None,
            "bw": ({"lat": a.bw[0], "lon": a.bw[1]} if a.bw else None),
            "gfs": ({"lat": a.havpunkt[0], "lon": a.havpunkt[1]} if a.havpunkt else None)}
    grids = sf.load_bathy(npz)
    sx, sy = sf.ll_to_xy(a.lon, a.lat)
    dyp = {d: sf.facing_point_at_depth(grids, (sx, sy), a.facing, d) for d in (4.0, 10.0)}
    for d, p in dyp.items():
        print(f"{d:.0f} m dyp langs facing: " + (f"{p[2]:.0f} m ut" if p else "ikke funnet innen 5 km (målet mangler)"))
    dirs = retninger(a.retninger, a.facing)
    per = [int(x) for x in a.perioder.split(",")]
    jobs = []
    k = max(1, math.ceil(len(dirs) / 4))
    for T in per:
        for i in range(0, len(dirs), k):
            jobs.append((str(npz), a.lon, a.lat, spot, T, dirs[i:i + k]))
    t0 = time.time()
    with Pool(a.prosesser) as pool:
        runs = [r for part in pool.map(_jobb, jobs) for r in part]
    print(f"{len(runs)} kjøringer på {time.time() - t0:.0f} s", flush=True)
    # dekningssjekken etter kjøringen: med den avstanden startlinja faktisk fikk (R_m), langs hele lengden
    udekket = {(r["retning"], r["periode"]) for r in runs
               if startlinje_udekket(tiles, a.lat, a.lon, [r["retning"]], R=r.get("R_m"))}
    if udekket:
        print(f"merk: EMODnet dekker ikke hele startlinja (±130 km bred) for {sorted(udekket)}: merket «*»")
    tab = {}
    for r in runs:
        for name, v in r["mal"].items():
            L = 2000.0 if name.endswith((":ww3", ":gfs")) else 400.0
            tab[(name, r["retning"], r["periode"])] = {**v, "fluks": v["n"] * r["b0_m"] / L}
    st = sr.smooth_table(tab)
    rows = []
    for d in dirs:
        for T in per:
            g = lambda mal, key: st.get((f"{a.navn}:{mal}", d, T), {}).get(key)
            k10, kg = g("h10", "K"), g("gfs", "K")
            rows.append({"retning": d, "periode": T, "K10": _r(k10), "K4": _r(g("h4", "K")), "andel4": _r(g("h4", "andel")),
                         "K10_havpunkt": None if (k10 is None or kg is None or kg <= 0) else _r(k10 / kg),
                         "K_bw": _r(g("bw", "K")),
                         "dypt_ved_start": next((r["dypt_ved_start"] for r in runs if r["retning"] == d and r["periode"] == T), None),
                         "startlinje_dekket": (d, T) not in udekket,
                         "faa_straler10": bool(g("h10", "faa_straler")), "faa_straler4": bool(g("h4", "faa_straler"))})
    res = {"_om": "Strålefølging for en ny spot (tools/stralefolging_spot.py, S98 d). Bare til å se på. K = H/H0 mot dypt vann, "
                  "glattet over retning (sigma 10 grader). None = mangler. Dybde: Kartverket 50 m og EMODnet (CC BY 4.0).",
           "spot": spot, "dybde": str(raa), "dyp_mal_m_ut": {f"{int(d)}m": (None if p is None else round(p[2])) for d, p in dyp.items()},
           "perioder": per, "retninger": dirs, "rader": rows, "sek": round(time.time() - t0)}
    if a.ut:
        Path(a.ut).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"skrev {a.ut}")
    print(tekst(res))
    return res


def startlinje_udekket(tiles, lat, lon, dirs, R=None, halv=130_000.0):
    """Retningene der startlinja (R_MIN_M ut fra spoten, +-halv bred) går utenfor EMODnet-flisene. Kontrolløren 15.12:
    utenfor dataene blir startlinja liggende grunt eller tom uten tydelig feil."""
    import stralefolging as sf
    top, left, bottom, right = _emodnet_bbox(tiles)
    R = R or sf.R_MIN_M
    ut = []
    for d in dirs:
        t = math.radians(d)
        ux, uy = math.sin(t), math.cos(t)
        us = [-halv + k * halv / 10 for k in range(21)]          # hele lengden, hver 13. km
        xs = [R * ux - uy * u for u in us]
        ys = [R * uy + ux * u for u in us]
        lo, la = sf.xy_to_ll(xs, ys)
        if any(not (bottom <= b <= top and left <= c <= right) for c, b in zip(lo, la)):
            ut.append(d)
    return ut


FAA_STRALER = "<0,2 (få stråler)"


def _merket(r, nokkel):
    v = r[nokkel]
    return v is not None and (v > 1.0 or r.get("dypt_ved_start") is False or r.get("startlinje_dekket") is False)


def _r(v):
    return None if v is None else round(float(v), 3)


def tekst(res):
    f = lambda v: "–" if v is None else f"{v:.2f}".replace(".", ",")
    # kontrolløren 15.12 runde 2: få stråler i skygge betyr «nesten stengt» (K under ca. 0,2), ikke «ukjent»
    fs = lambda v, faa: FAA_STRALER if (v is None and faa) else f(v)
    per = res["perioder"]
    nokkel = "K10_havpunkt" if any(r["K10_havpunkt"] is not None for r in res["rader"]) else "K10"
    navn = {"K10_havpunkt": "K ved 10 m / K ved havpunktet (ikke normalisert: ikke gang med transfer, det teller grunningen to ganger)",
            "K10": "K ved 10 m (mot dypt vann)"}[nokkel]
    by = {(r["retning"], r["periode"]): r for r in res["rader"]}
    L = [f"Strålefølging for {res['spot']['id']} (facing {res['spot']['facing']}°): {navn}, og andelen som når 4 m (brytesona)", "",
         "| Retning | " + " | ".join(f"{T} s" for T in per) + " | andel 4 m (" + ", ".join(f"{T}" for T in per) + " s) |",
         "|---|" + "---|" * len(per) + "---|"]
    for d in res["retninger"]:
        L.append(f"| {d}° | " + " | ".join(fs(by[(d, T)][nokkel], by[(d, T)].get("faa_straler10"))
                                          + ("*" if _merket(by[(d, T)], nokkel) else "") for T in per)
            + " | " + " / ".join(fs(by[(d, T)]["andel4"], by[(d, T)].get("faa_straler4")) for T in per) + " |")
    L += ["", "«*» = ikke til å stole på: over 1 (kaustikk, strålene samles i et fokus, ikke mer svell), eller startlinja lå "
          "ikke på minst 300 m dyp eller utenfor EMODnet-dataene. «<0,2 (få stråler)» = færre enn 5 stråler nådde målet: "
          "nesten stengt (K under ca. 0,2), men tallet er tellestøy. «–» = mangler (ingen stråler, tom korridor eller ingen "
          "data; ikke det samme som 0 energi, for diffraksjon er ikke med). Glattet over ±10°.",
          "Dybdedata © Kartverket (CC BY 4.0). EMODnet Digital Bathymetry (DTM), CC BY 4.0."]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--navn", default="nyspot")
    ap.add_argument("--kandidat", help="id i data/kandidater/bygget/ (posisjon, facing, havpunkt og BarentsWatch-punkt derfra)")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--facing", type=float)
    ap.add_argument("--havpunkt", help="lat,lon for havpunktet (spots.json «offshore»)")
    ap.add_argument("--bw", help="lat,lon for BarentsWatch-punktet (valgfritt)")
    ap.add_argument("--retninger", help="fra,til,steg i grader (standard facing ±90, 5 grader)")
    ap.add_argument("--perioder", default="8,10,12,14,16")
    ap.add_argument("--prosesser", type=int, default=4)
    ap.add_argument("--dybde", help="en bestemt region-mappe (med raa/)")
    ap.add_argument("--ny-dybde", action="store_true", help="bygg dybderutenettet på nytt")
    ap.add_argument("--sjekk-data", action="store_true", help="bare sjekk at dybdedata finnes og følger reglene")
    ap.add_argument("--ut")
    a = ap.parse_args(argv)
    if a.kandidat:
        b = json.loads((BYGGET / f"{a.kandidat}.json").read_text(encoding="utf-8"))["spot"]
        a.navn, a.lat, a.lon, a.facing = a.kandidat, b["spot"]["lat"], b["spot"]["lon"], b["facing"]
        a.havpunkt = a.havpunkt or (f"{b['offshore']['lat']},{b['offshore']['lon']}" if b.get("offshore") else None)
        a.bw = a.bw or (f"{b['barentswatch_point']['lat']},{b['barentswatch_point']['lon']}" if b.get("barentswatch_point") else None)
    if a.lat is None or a.lon is None:
        ap.error("--lat og --lon (eller --kandidat) kreves")
    pair = lambda s: tuple(float(x) for x in s.split(",")) if s else None
    a.havpunkt, a.bw = pair(a.havpunkt), pair(a.bw)
    if a.sjekk_data:
        raa, tiles, dtm, kurver, merk = finn_data(a.lat, a.lon, a.dybde)
        print(f"ok: {raa}: {len(tiles)} EMODnet-fliser, {len(dtm)} Kartverket 50 m-fliser, {len(kurver)} filer med dybdekurver"
              + "".join(f"; {m}" for m in merk))
        return 0
    if a.facing is None:
        ap.error("--facing (eller --kandidat) kreves")
    kjor(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
