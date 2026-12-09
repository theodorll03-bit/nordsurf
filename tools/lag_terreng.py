"""Terrengfliser (Terrarium-kodede PNG) rundt én spot, for 3D-prototypen på spotsiden (R9, 10.12.2026).

Kilde: Kartverkets nasjonale høydemodell, DTM (hoydedata.no), CC BY 4.0, «© Kartverket». Hentes åpent uten konto
eller nøkkel fra Geonorge sin WCS (ArcGIS Server, WCS 1.0.0 virker; 2.0.1 GetCoverage svarer 400):
  https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25833?service=WCS&version=1.0.0&request=GetCoverage
      &coverage=nhm_dtm_topo_25833&crs=EPSG:25833&bbox=xmin,ymin,xmax,ymax&width=W&height=H&format=GeoTIFF
Rutenettet er 1 m; vi ber om 10 m (fin, rundt spoten) og 50 m (grov, horisonten) - tjenesten skalerer selv.
Sjøen er 0 i modellen (DTM dekker bare land) og står som havflate 0 m: ingen dybder i terrenget, så svellkilen
ligger på havflaten. Negative verdier langs fjæra settes til 0.

Fliser: Web Mercator (XYZ), 256 px, Terrarium (R*256 + G + B/256 - 32768). Høyden rundes til hele meter før koding, så
blåkanalen er 0 og PNG-ene blir små (10 m-modellen har uansett ikke finere detaljer i flatt terreng).
z9-10 fra det grove rutenettet (±GROV_M), z11-12 fra det fine (±FIN_M) der det finnes, ellers det grove.
MapLibre forstørrer z12 videre (14 m per piksel ved 68° N, nær modellens 10 m).

Norge i bilder (flyfoto) brukes ikke. Råfilene (GeoTIFF) lagres bare i --cache (ikke i git).

Relieffskyggen bakes inn i egne fliser (skygge/, se skygge()) i stedet for MapLibres hillshade-lag: det laget tegnet
hver ny flis på nytt under bevegelse og ga lange bilder på mobil (se rapporten R9).

Kjør: python3 tools/lag_terreng.py unstad --cache <mappe> (skriver docs/geo/terreng/<spot>/dem|skygge/{z}/{x}/{y}.png)
"""
import argparse
import io
import json
import math
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent.parent
WCS = ("https://wcs.geonorge.no/skwms1/wcs.hoyde-dtm-nhm-25833?service=WCS&version=1.0.0&request=GetCoverage"
       "&coverage=nhm_dtm_topo_25833&crs=EPSG:25833&bbox={x0},{y0},{x1},{y1}&width={w}&height={h}&format=GeoTIFF")
FIN_M, FIN_RES = 7000, 10       # ±7 km rundt spoten, 10 m
GROV_M, GROV_RES = 25000, 50    # ±25 km, 50 m (det som synes mot horisonten når kartet vippes)
ZOOM_GROV, ZOOM_FIN = (9, 10), (11, 12)
TILE = 256
STEG_M = 1.0
MAKS_M = 1300
SKYGGE_RGB, SKYGGE_MAKS = (0x5E, 0x5A, 0x51), 0.85   # --muted (varm grå) på Skum
SKYGGE_OVERDRIV = {9: 2.0, 10: 1.6, 11: 1.3, 12: 1.2}   # grove fliser glatter ut brattheten
TIL_UTM = Transformer.from_crs(4326, 25833, always_xy=True)


def hent(cache, navn, cx, cy, halv, res):
    w = int(2 * halv / res)
    f = Path(cache) / f"{navn}_{halv}_{res}.tif"
    if not f.exists():
        url = WCS.format(x0=cx - halv, y0=cy - halv, x1=cx + halv, y1=cy + halv, w=w, h=w)
        req = urllib.request.Request(url, headers={"User-Agent": "nordsurf-terreng/1"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        if not data.startswith((b"II*", b"MM\x00*")):
            sys.exit(f"WCS svarte ikke med GeoTIFF: {data[:200]!r}")
        f.write_bytes(data)
    a = np.array(Image.open(f), dtype=np.float32)
    # ingen data (sjøen, 3,4e38) er havflaten; tjenestens skalering lager enkelte gale verdier i kanten mot «ingen data»
    # (opptil 4036 m, høyeste topp i Lofoten er 1161 m) - alt over MAKS_M og enkeltpiksler langt over naboene settes til 0
    a = np.where(np.isfinite(a) & (a > -50) & (a < MAKS_M), a, 0.0)
    p = np.pad(a, 1, mode="edge")
    nab = np.max([p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx], axis=0)
    a = np.where(a > nab + 150, nab, a)
    return {"a": np.maximum(a, 0.0), "x0": cx - halv, "y1": cy + halv, "res": res, "n": w}


def sample(g, x, y):
    """bilineær prøve i rutenettet (pikselsentre), NaN utenfor"""
    fx = (x - g["x0"]) / g["res"] - 0.5
    fy = (g["y1"] - y) / g["res"] - 0.5
    inne = (fx >= 0) & (fy >= 0) & (fx <= g["n"] - 1) & (fy <= g["n"] - 1)
    fx = np.clip(fx, 0, g["n"] - 1.001); fy = np.clip(fy, 0, g["n"] - 1.001)
    i0 = fx.astype(int); j0 = fy.astype(int); dx = fx - i0; dy = fy - j0
    a = g["a"]
    v = (a[j0, i0] * (1 - dx) * (1 - dy) + a[j0, i0 + 1] * dx * (1 - dy)
         + a[j0 + 1, i0] * (1 - dx) * dy + a[j0 + 1, i0 + 1] * dx * dy)
    return np.where(inne, v, np.nan)


def tile_lonlat(z, x, y, pad=0):
    n = 2 ** z
    px = (np.arange(-pad, TILE + pad) + 0.5) / TILE
    xs = (x + px) / n
    ys = (y + px) / n
    lon = xs * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * ys))))
    return np.meshgrid(lon, lat)


def tiles_for(z, w, s, e, n):
    def tx(lon): return int((lon + 180) / 360 * 2 ** z)
    def ty(lat): return int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z)
    return [(x, y) for x in range(tx(w), tx(e) + 1) for y in range(ty(n), ty(s) + 1)]


def terrarium(h):
    h = np.round(np.nan_to_num(h, nan=0.0) / STEG_M) * STEG_M
    v = h + 32768.0
    r = np.floor(v / 256); g = np.floor(v) - r * 256; b = np.floor((v - np.floor(v)) * 256)
    return np.dstack([r, g, b]).astype(np.uint8)


def skygge(h, z, lat):
    """relieffskyggen bakt inn i egne fliser (papir-stil): bare skygge, som alfa på én varm grå (MapLibre farger den ikke
    om - mørketid demper den med raster-brightness). Lys fra nordvest (315°), 45° over horisonten, som et vanlig
    relieffkart. Flatt land og havet er helt gjennomsiktig. h har én ekstra piksel rundt flisa (ingen skjøter)."""
    px_m = 40075016.686 * math.cos(math.radians(lat)) / 2 ** z / TILE
    ov = SKYGGE_OVERDRIV.get(z, 1.0)
    gy, gx = np.gradient(np.nan_to_num(h, nan=0.0) * ov, px_m)
    gy = -gy   # rad øker mot sør
    helning = np.arctan(np.hypot(gx, gy))
    aspekt = np.arctan2(-gx, -gy)   # retningen bakken heller mot (0 = nord)
    zen, az = math.radians(45), math.radians(315)
    hs = math.cos(zen) * np.cos(helning) + math.sin(zen) * np.sin(helning) * np.cos(az - aspekt)
    a = np.clip(1 - hs / math.cos(zen), 0, 1) ** 0.8
    a = np.round(a[1:-1, 1:-1] * SKYGGE_MAKS * 31) / 31   # 32 nivåer: små PNG-er
    rgba = np.zeros((TILE, TILE, 4), np.uint8)
    rgba[..., 0], rgba[..., 1], rgba[..., 2] = SKYGGE_RGB
    rgba[..., 3] = (a * 255).astype(np.uint8)
    return rgba


def bbox_ll(cx, cy, halv):
    til_ll = Transformer.from_crs(25833, 4326, always_xy=True)
    xs = [cx - halv, cx + halv, cx - halv, cx + halv]; ys = [cy - halv, cy - halv, cy + halv, cy + halv]
    lo, la = til_ll.transform(xs, ys)
    return min(lo), min(la), max(lo), max(la)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spot")
    ap.add_argument("--cache", required=True)
    o = ap.parse_args()
    spots = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    spots = spots if isinstance(spots, list) else spots["spots"]
    s = next(x for x in spots if x["id"] == o.spot)
    lat, lon = s["spot"]["lat"], s["spot"]["lon"]
    cx, cy = (round(v) for v in TIL_UTM.transform(lon, lat))
    fin = hent(o.cache, o.spot, cx, cy, FIN_M, FIN_RES)
    grov = hent(o.cache, o.spot, cx, cy, GROV_M, GROV_RES)
    ut = ROOT / "docs" / "geo" / "terreng" / o.spot
    total, kb, per_z = 0, {}, {}
    for z in ZOOM_GROV + ZOOM_FIN:
        boks = bbox_ll(cx, cy, FIN_M if z in ZOOM_FIN else GROV_M)
        for x, y in tiles_for(z, *boks):
            lo, la = tile_lonlat(z, x, y)
            ux, uy = TIL_UTM.transform(lo, la)
            h = sample(grov, ux, uy)
            if z in ZOOM_FIN:
                f = sample(fin, ux, uy)
                h = np.where(np.isnan(f), h, f)
            lo1, la1 = tile_lonlat(z, x, y, pad=1)
            ux1, uy1 = TIL_UTM.transform(lo1, la1)
            h1 = sample(grov, ux1, uy1)
            if z in ZOOM_FIN:
                f1 = sample(fin, ux1, uy1)
                h1 = np.where(np.isnan(f1), h1, f1)
            for art, bilde in (("dem", terrarium(h)), ("skygge", skygge(h1, z, float(np.mean(la))))):
                p = ut / art / str(z) / str(x) / f"{y}.png"
                p.parent.mkdir(parents=True, exist_ok=True)
                buf = io.BytesIO()
                Image.fromarray(bilde).save(buf, "PNG", optimize=True)
                p.write_bytes(buf.getvalue())
                kb[art] = kb.get(art, 0) + len(buf.getvalue())
            total += 1
            per_z[z] = per_z.get(z, 0) + 1
    gb = bbox_ll(cx, cy, GROV_M)
    fb = bbox_ll(cx, cy, FIN_M)
    print(json.dumps({"spot": o.spot, "fliser_per_sett": total, "per_zoom": per_z, "kB": {k: round(v / 1024) for k, v in kb.items()},
                      "bounds": [round(v, 4) for v in gb], "fin": [round(v, 4) for v in fb],
                      "minzoom": ZOOM_GROV[0], "maxzoom": ZOOM_FIN[-1],
                      "maks_hoyde_m": float(np.nanmax(fin["a"]))}))


if __name__ == "__main__":
    main()
