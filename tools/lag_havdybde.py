"""Havdybden ut til åpent hav for 3D-kartet på spotsiden (PROTOTYPE, grenen proto/3d-kart, ikke live).

svar.md 14.12.2026 kl. 22.35, R2: «3D-kartet: vis dybden fra EMODnet ut til havet for Unstad, med strålene fra punkt 3
for 14 s fra 225° som et eget lag.»

Leser rådataene fra strålefølgingen (privat/dybde/lofoten/raa/, KILDER.md der, ikke i git):
- EMODnet Digital Bathymetry (DTM), `emodnet__mean`, 1/16 bueminutt (ca. 115 m nord-sør, 43 m øst-vest her), CC BY 4.0.
- Kartverket, Dybdedata - terrengmodeller 50 meters grid (cellene NHS-D2625/2626/2627/2726/2727), CC BY 4.0.
  Brukes i stedet for EMODnet der cellene har en verdi (nærmere land).

Skriver to små bilder (ett per tema) i Web Mercator, så MapLibre kan legge dem rett ut som en image-kilde:
docs/geo/terreng/<spot>/hav/{lys,mork}.png, og strålene (ned-samplet) til docs/geo/terreng/<spot>/hav/straler_14s_225.geojson.
Skriver bounds og tall som JSON til stdout (limes inn i TERRENG.<spot>.hav i docs/js/terreng3d.js).

Stilen følger havbunnen fra 13.12 (tools/lag_dybde.py): grunt vann i --data, dypt i papir (gjennomsiktig over havfargen),
pluss skyggerelieff av havbunnen og tynne kurver ved 50, 100, 200, 500, 1000 og 2000 m. Land får landfargen fra kartet (OSM-landet
og Kartverkets relieff ligger over). Inne i Kartverkets sjøkart-område ved Unstad (lag_dybde.py) tones fargen ut, så
fargetrinnene der ikke telles to ganger; skyggen og kurvene står.

Datum: EMODnet er ca. LAT, Kartverket sjøkartnull. Forskjellen (under 1 m) er ikke rettet; den synes ikke i dette bildet.

bruk: python3 -I tools/lag_havdybde.py [--raa DIR] [--straler GEOJSON] [--bredde 1536]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MAIN = Path("/Users/theodorlund/nordsurf")
RAA = MAIN / "privat" / "dybde" / "lofoten" / "raa"
STRALER = MAIN / "privat" / "kontor" / "observasjoner" / "stralefolging-2026-12-15" / "unstad_straler_14s_225.geojson"

# området: hele strålefeltet (8,76-16,53° Ø, 67,08-69,65° N) innenfor EMODnet-flisene (8,5-16,5° Ø, 66,5-69,7° N)
LON0, LON1, LAT0, LAT1 = 8.5, 16.5, 67.0, 69.7
# Kartverkets sjøkart-område ved Unstad (tools/lag_dybde.py, EPSG:25833) og utoningen der (400 m)
SJOKART = (437000.0, 7571000.0, 444000.0, 7577500.0)
SJOKART_FADE = 400.0
KURVER = [50, 100, 200, 500, 1000, 2000]

DATA = (0xB6, 0xDF, 0xED)
BLEKK = (0x00, 0x29, 0x41)
PAPIR = (0xF2, 0xEF, 0xE8)
LAND_LYS = (0xE2, 0xDC, 0xD0)    # terreng3d.js: land om dagen
LAND_MORK = (0xE3, 0xD3, 0xB0)   # --kartland i mørketid


def _emodnet(raa):
    tiles = sorted(raa.glob("emodnet_mean_lat*_lon*.tif"))
    if not tiles:
        raise SystemExit(f"fant ingen EMODnet-fliser i {raa}")
    info = []
    for t in tiles:
        im = Image.open(t)
        a = np.array(im, dtype=np.float32)
        mt = im.tag_v2[34264]          # ModelTransformationTag: res, ..., venstre, ..., topp
        info.append((mt[7], mt[3], mt[0], a))
    res = info[0][2]
    top = max(i[0] for i in info)
    left = min(i[1] for i in info)
    bottom = min(i[0] - i[3].shape[0] * res for i in info)
    right = max(i[1] + i[3].shape[1] * res for i in info)
    m = np.full((int(round((top - bottom) / res)), int(round((right - left) / res))), np.nan, dtype=np.float32)
    for t0, l0, _, a in info:
        r0, c0 = int(round((top - t0) / res)), int(round((l0 - left) / res))
        m[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = a
    m[np.abs(m) > 2e4] = np.nan
    return top, left, res, m


def _bilin(m, fr, fc):
    r = np.clip(np.floor(fr).astype(int), 0, m.shape[0] - 2)
    c = np.clip(np.floor(fc).astype(int), 0, m.shape[1] - 2)
    tr, tc = np.clip(fr - r, 0, 1), np.clip(fc - c, 0, 1)
    return (m[r, c] * (1 - tr) * (1 - tc) + m[r, c + 1] * (1 - tr) * tc
            + m[r + 1, c] * tr * (1 - tc) + m[r + 1, c + 1] * tr * tc)


def _dtm50(raa):
    """Kartverkets 50 m-celler: liste av (x0, y0, høyde) i EPSG:25833, nodata som nan."""
    out = []
    for tif in sorted((raa / "dtm50" / "tiff").glob("*.tif")):
        im = Image.open(tif)
        a = np.array(im, dtype=np.float32)
        a[a > 9e4] = np.nan
        t = im.tag_v2[33922]
        out.append((t[3], t[4], a))
    return out


def merc_y(lat):
    return np.log(np.tan(np.pi / 4 + np.radians(lat) / 2))


def lat_fra_merc(y):
    return np.degrees(2 * np.arctan(np.exp(y)) - np.pi / 2)


def bygg(raa, bredde):
    from pyproj import Transformer
    mos = _emodnet(raa)
    top, left, res, em = mos
    y0, y1 = merc_y(LAT0), merc_y(LAT1)
    x_rad = math.radians(LON1 - LON0)
    hoyde = int(round(bredde * (y1 - y0) / x_rad))
    lons = LON0 + (np.arange(bredde) + 0.5) / bredde * (LON1 - LON0)
    lats = lat_fra_merc(y1 - (np.arange(hoyde) + 0.5) / hoyde * (y1 - y0))
    LON, LAT = np.meshgrid(lons, lats)
    elev = _bilin(em, (top - LAT) / res - 0.5, (LON - left) / res - 0.5)
    kilde_em = np.isfinite(elev)

    # Kartverket 50 m der cellene har en verdi (middel av 3x3 celler, nær pikselstørrelsen her)
    tr = Transformer.from_crs("EPSG:4326", "EPSG:25833", always_xy=True)
    E, N = tr.transform(LON.ravel(), LAT.ravel())
    E, N = np.asarray(E).reshape(LON.shape), np.asarray(N).reshape(LON.shape)
    kv = np.zeros(LON.shape, bool)
    for x0, yt, a in _dtm50(raa):
        # 3x3-middel med nan
        p = np.pad(a, 1, constant_values=np.nan)
        stk = np.stack([p[i:i + a.shape[0], j:j + a.shape[1]] for i in range(3) for j in range(3)])
        with np.errstate(invalid="ignore"):
            n = np.sum(np.isfinite(stk), axis=0)
            mid = np.where(n > 0, np.nansum(stk, axis=0) / np.maximum(n, 1), np.nan)
        mid[~np.isfinite(a)] = np.nan
        c = np.floor((E - x0) / 50.0).astype(int)
        r = np.floor((yt - N) / 50.0).astype(int)
        inne = (r >= 0) & (r < a.shape[0]) & (c >= 0) & (c < a.shape[1])
        v = np.full(LON.shape, np.nan, np.float32)
        v[inne] = mid[r[inne], c[inne]]
        ok = np.isfinite(v) & (v < 0)
        elev = np.where(ok, v, elev)
        kv |= ok
    dybde = -elev                                  # positiv nedover; land er negativ
    sjo = np.isfinite(dybde) & (dybde > 0)

    # pikselstørrelse på bakken (Mercator er konform: lik i x og y)
    piks_m = 6371000.0 * x_rad / bredde * np.cos(np.radians(LAT))
    return dict(LON=LON, LAT=LAT, E=E, N=N, dybde=dybde, sjo=sjo, kv=kv, em=kilde_em, piks_m=piks_m, hoyde=hoyde)


def skygge(dybde, sjo, piks_m, z=4.0, az=315.0, alt=45.0):
    """Skyggerelieff av havbunnen (z ganger overdrevet), 0..1, 0,5 ≈ flatt. Land fylles med 0 m så kysten ikke blir en vegg."""
    h = np.where(sjo, -dybde, 0.0).astype(np.float64)
    gy, gx = np.gradient(h)
    gx, gy = gx / piks_m * z, gy / piks_m * z
    slope = np.arctan(np.hypot(gx, gy))
    aspect = np.arctan2(-gx, gy)            # rad, radene går sørover
    a, e = np.radians(360.0 - az + 90.0), np.radians(alt)
    s = np.sin(e) * np.cos(slope) + np.cos(e) * np.sin(slope) * np.cos(a - aspect)
    flat = math.sin(e)
    return np.clip(s - flat, -1, 1)           # 0 = flatt, negativ = i skygge


def tint_alfa(d):
    """Grunt vann i --data, samme trinn som lag_dybde.py nær land (0,70/0,50/0,32/0,16 for 0-2/2-5/5-10/10-20 m), og videre
    svakere ut til 200 m. Dypere enn 200 m: ingen farge (papir), skyggen og kurvene viser skråningen."""
    xs = [0, 2, 5, 10, 20, 50, 100, 200]
    ys = [0.70, 0.60, 0.42, 0.26, 0.16, 0.10, 0.06, 0.0]
    return np.interp(np.log1p(np.clip(d, 0, None)), np.log1p(xs), ys)


def kurvemaske(dybde, sjo):
    m = np.zeros(dybde.shape, bool)
    d = np.where(sjo, dybde, 0.0)
    for k in KURVER:
        o = d >= k
        m[:, 1:] |= o[:, 1:] != o[:, :-1]
        m[1:, :] |= o[1:, :] != o[:-1, :]
    return m & sjo


def sjokart_vekt(E, N):
    """1 utenfor Kartverkets sjøkart-område ved Unstad, 0 inne i det (der lag_dybde.py sin farge ligger), utonet over 400 m."""
    x0, y0, x1, y1 = SJOKART
    inn = np.minimum.reduce([E - x0, x1 - E, N - y0, y1 - N])
    return np.clip(1 - inn / SJOKART_FADE, 0, 1)


def bilde(b, tema):
    d, sjo = b["dybde"], b["sjo"]
    s = skygge(d, sjo, b["piks_m"])
    k = kurvemaske(d, sjo)
    mork = tema == "mork"
    ta = tint_alfa(d) * sjokart_vekt(b["E"], b["N"]) * (0.4 if mork else 1.0)
    rgb = np.zeros(d.shape + (3,), np.float64)
    a = np.zeros(d.shape, np.float64)

    def over(farge, alfa):
        nonlocal rgb, a
        alfa = np.clip(alfa, 0, 1)[..., None]
        f = np.array(farge, np.float64)[None, None, :] / 255.0
        ny_a = alfa[..., 0] + a * (1 - alfa[..., 0])
        rgb = np.where(ny_a[..., None] > 0, (f * alfa + rgb * a[..., None] * (1 - alfa)) / np.maximum(ny_a[..., None], 1e-9), 0)
        a = ny_a

    over(DATA, ta)
    # skyggen: mørk side i blekk (svart i mørketid), lys side i papir; svakt, så kartet er rolig
    skygge_farge = (0, 0, 0) if mork else BLEKK
    over(skygge_farge, np.clip(-s, 0, None) * (0.8 if mork else 0.45))
    over(PAPIR, np.clip(s, 0, None) * (0.35 if mork else 0.5))
    over(PAPIR if mork else BLEKK, np.where(k, 0.30 if mork else 0.22, 0.0))
    # land: samme farge som landet i kartet (terreng3d.js farger().land), så små øyer som OSM-landet ikke har på lav
    # zoom, ikke blir hull i havet; OSM-landet og relieffet ligger over der de finnes
    land = np.isfinite(d) & ~sjo
    rgb = np.where(land[..., None], np.array(LAND_MORK if mork else LAND_LYS, np.float64)[None, None, :] / 255.0, rgb)
    a = np.where(sjo, a, np.where(land, 1.0, 0.0))
    ut = np.dstack([np.clip(rgb * 255 + 0.5, 0, 255), np.clip(a * 255 + 0.5, 0, 255)]).astype(np.uint8)
    im = Image.fromarray(ut)
    return im.quantize(colors=128, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)


def straler(kilde, ut):
    g = json.loads(Path(kilde).read_text(encoding="utf-8"))
    f = []
    for x in g["features"]:
        c = [[round(p[0], 4), round(p[1], 4)] for p in x["geometry"]["coordinates"]]
        ren = [c[0]] + [p for i, p in enumerate(c[1:], 1) if p != c[i - 1]]
        f.append({"type": "Feature", "properties": {"slutt": x["properties"]["slutt"]},
                  "geometry": {"type": "LineString", "coordinates": ren}})
    p = g["properties"]
    ny = {"type": "FeatureCollection",
          "properties": {k: p[k] for k in ("spot", "periode_s", "fra_retning", "hver_n_straale", "b0_m", "forenklet_m")},
          "features": f}
    ut.write_text(json.dumps(ny, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    from collections import Counter
    return {"straler": len(f), "slutt": dict(Counter(x["properties"]["slutt"] for x in f)), "bytes": ut.stat().st_size}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--spot", default="unstad")
    ap.add_argument("--raa", type=Path, default=RAA)
    ap.add_argument("--straler", type=Path, default=STRALER)
    ap.add_argument("--bredde", type=int, default=1536)
    a = ap.parse_args(argv)
    ut = ROOT / "docs" / "geo" / "terreng" / a.spot / "hav"
    ut.mkdir(parents=True, exist_ok=True)
    b = bygg(a.raa, a.bredde)
    stor = {}
    for tema in ("lys", "mork"):
        p = ut / f"{tema}.png"
        bilde(b, tema).save(p, optimize=True)
        stor[tema] = p.stat().st_size
    sjo = b["sjo"]
    res = {
        "bounds": [LON0, LAT0, LON1, LAT1],
        "bilde_px": [a.bredde, b["hoyde"]],
        "piksel_m_midt": round(float(np.median(b["piks_m"])), 1),
        "andel_sjo_kartverket_50m": round(float(np.mean(b["kv"][sjo])), 3),
        "storste_dybde_m": round(float(np.nanmax(np.where(sjo, b["dybde"], np.nan))), 0),
        "bytes": stor,
        "straler": straler(a.straler, ut / "straler_14s_225.geojson"),
    }
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
