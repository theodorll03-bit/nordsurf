"""Strålefølging (bølgerefraksjon) fra dypt vann inn til spoten. PROTOTYPE, ingen virkning på ratingen.

Bestilling: privat/kontor/svar.md 14.12.2026 kl. 22.35, punkt 3 («Dybdemodell ut til åpent hav»).
Ingenting her importeres av fetch.py, rating.py eller publish.py. Modulen trenger numpy, matplotlib og pyproj
(ikke i CI), og leser dybdedata som ligger utenfor git (privat/dybde/, se KILDER.md der).

Fysikk (lineær bølgeteori, ingen diffraksjon, ingen brytning, ingen strøm, ingen vind):
- Dispersjonsrelasjonen: omega^2 = g k tanh(k h). Løses med Guo (2002) som startverdi og Newton-iterasjoner.
- Fasefart c = omega/k, gruppefart cg = c/2 (1 + 2kh/sinh 2kh).
- Stråleligningene (bølgestråler = ortogonaler til bølgekammene) i et plant, lokalt koordinatsystem
  (transvers Mercator med sentralmeridian 13,5 Ø, x øst, y nord), parametrisert med buelengden s:
      dx/ds = cos(phi),  dy/ds = sin(phi),  dphi/ds = (sin(phi) dc/dx - cos(phi) dc/dy) / c
  der phi er forplantningsretningen (matematisk vinkel, mot klokka fra øst). Over rette, parallelle dybdekoter
  gir dette Snells lov sin(a)/c = konstant (testet i test_stralefolging.py).
- Refraksjonskoeffisienten Kr fra stråletettheten: stråler startes med avstand b0 på en linje på dypt vann.
  Energifluksen mellom to naboer er bevart, så midlet over et målesegment med lengde L blir
      Kr^2 = (1/L) * sum_i b0 / cos(a_i)
  der a_i er vinkelen mellom strålen og segmentets normal der den krysser. Hver stråle telles bare første gang
  den krysser segmentet innover. Grunnhetsfaktoren Ks = sqrt(cg0 / cg(h)). Høyden ved målet: H/H0 = Ks * Kr.
- «Andel» = antall stråler som krysser målet / antallet som ville krysset uten bunn og land (rette stråler,
  b0 og vinkelen mellom svellretningen og facing). 1 = som på en åpen, rett kyst; 0 = ingenting når fram.

Retninger inn og ut er nautiske FRA-retninger (0 = nord, med klokka), som i resten av Nordsurf.

Kommandoer (fra repoets rot, tidsgrense satt utenfor):
    python3 fetcher/stralefolging.py bygg      # rådata -> privat/dybde/lofoten/bearbeidet/bathy.npz
    python3 fetcher/stralefolging.py kjor --spots unstad [--prosesser 4]   # -> data/stralefolging/eksponering.json.gz
    python3 fetcher/stralefolging.py baner --spot unstad --retning 225 --periode 14 --ut fil.json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
MAIN_ROOT = Path("/Users/theodorlund/nordsurf")          # privat/ ligger i hovedmappa, ikke i hvert worktree
DYBDE = MAIN_ROOT / "privat" / "dybde"
RAA_LOFOTEN = DYBDE / "lofoten" / "raa"
RAA_UNSTAD = DYBDE / "unstad" / "raa"
BATHY_NPZ = DYBDE / "lofoten" / "bearbeidet" / "bathy.npz"
# S98 (kontrolløren 15.12, svar.md linje 174): uten sjøkartets dybdePUNKTER (ikke godkjent eksplisitt) - bare 50 m-rutenettet,
# dybdekurvene («Sjøkart - Dybdedata», CC BY 4.0, godkjent) og EMODnet. Den gamle bathy.npz (med punktene) står urørt.
BATHY_UTEN_PUNKTER_NPZ = DYBDE / "lofoten" / "bearbeidet" / "bathy_uten_punkter.npz"
N_MIN_STRALER = 5        # færre stråler enn dette over et mål: Kr er støy, gis som None (ikke 0)
UT_JSON = ROOT / "data" / "stralefolging" / "eksponering.json.gz"

G = 9.81
PERIODER = [8, 10, 12, 14, 16]
# 180-360 som bestilt, pluss 5-30 (nord til nordnordøst) for å kunne prøve nordsvellet 11.12 (7-12 grader)
RETNINGER = list(range(180, 361, 5)) + list(range(5, 31, 5))
DEEP_MIN_M = 300.0        # startlinja skal ligge på minst så dypt vann
R_MIN_M = 50_000.0        # og minst så langt ut
H_MIN_M = 0.5             # strålen stopper (land eller fjære) når glattet dybde er under dette
LON0, LAT0 = 13.5, 68.2   # lokal transvers Mercator

# ------------------------------------------------------------------ projeksjon
_TR = {}


def _tr(kind):
    if kind not in _TR:
        from pyproj import Transformer
        tm = f"+proj=tmerc +lat_0={LAT0} +lon_0={LON0} +k=1 +x_0=0 +y_0=0 +ellps=GRS80 +units=m +no_defs"
        _TR["fwd"] = Transformer.from_crs("EPSG:4326", tm, always_xy=True)
        _TR["inv"] = Transformer.from_crs(tm, "EPSG:4326", always_xy=True)
        _TR["utm"] = Transformer.from_crs("EPSG:25833", tm, always_xy=True)
    return _TR[kind]


def ll_to_xy(lon, lat):
    return _tr("fwd").transform(lon, lat)


def xy_to_ll(x, y):
    return _tr("inv").transform(x, y)


def utm_to_xy(e, n):
    return _tr("utm").transform(e, n)


# ------------------------------------------------------------------ lineær bølgeteori
def wavenumber(T, h):
    """Bølgetallet k (1/m) for perioden T (s) og dybden h (m). h <= 0 gir nan. Virker på numpy-arrays."""
    h = np.asarray(h, dtype=float)
    w = 2 * np.pi / T
    out = np.full(h.shape, np.nan)
    ok = h > 0
    hh = h[ok]
    x = w * w * hh / G
    # Guo (2002): kh ~ x (1 - exp(-x^(5/4)))^(-2/5), feil under 0,75 %
    kh = x * (1.0 - np.exp(-np.power(x, 1.25))) ** (-0.4)
    for _ in range(3):   # Newton på f(kh) = kh tanh(kh) - x
        t = np.tanh(kh)
        f = kh * t - x
        df = t + kh * (1 - t * t)
        kh = kh - f / df
    out[ok] = kh / hh
    return out if out.ndim else float(out)


def phase_speed(T, h):
    return (2 * np.pi / T) / wavenumber(T, h)


def group_speed(T, h):
    k = wavenumber(T, h)
    kh = k * np.asarray(h, dtype=float)
    c = (2 * np.pi / T) / k
    n = 0.5 * (1 + np.where(kh < 50, 2 * kh / np.sinh(np.minimum(2 * kh, 700)), 0.0))
    return c * n


def deep_c(T):
    return G * T / (2 * np.pi)


def deep_cg(T):
    return 0.5 * deep_c(T)


def shoaling(T, h):
    """Ks = sqrt(cg0 / cg(h))."""
    return np.sqrt(deep_cg(T) / group_speed(T, h))


# ------------------------------------------------------------------ rutenett
class Grid:
    """Regulært rutenett i lokale meter: verdien a[j, i] gjelder punktet (x0 + i dx, y0 + j dx)."""

    def __init__(self, x0, y0, dx, a):
        self.x0, self.y0, self.dx = float(x0), float(y0), float(dx)
        self.a = a
        self.ny, self.nx = a.shape[:2]

    @property
    def x1(self):
        return self.x0 + (self.nx - 1) * self.dx

    @property
    def y1(self):
        return self.y0 + (self.ny - 1) * self.dx

    def inside(self, x, y, margin=0.0):
        m = margin * self.dx
        return (x >= self.x0 + m) & (x <= self.x1 - m) & (y >= self.y0 + m) & (y <= self.y1 - m)

    def sample(self, x, y, arr=None):
        """Bilineær interpolasjon. Utenfor rutenettet: nan. arr kan ha en ekstra akse (ny, nx, k)."""
        a = self.a if arr is None else arr
        fx = (np.asarray(x, dtype=float) - self.x0) / self.dx
        fy = (np.asarray(y, dtype=float) - self.y0) / self.dx
        ok = (fx >= 0) & (fx <= self.nx - 1) & (fy >= 0) & (fy <= self.ny - 1)
        i = np.clip(np.floor(fx).astype(int), 0, self.nx - 2)
        j = np.clip(np.floor(fy).astype(int), 0, self.ny - 2)
        tx = (fx - i)
        ty = (fy - j)
        if a.ndim == 3:
            tx = tx[..., None]
            ty = ty[..., None]
        v = (a[j, i] * (1 - tx) * (1 - ty) + a[j, i + 1] * tx * (1 - ty)
             + a[j + 1, i] * (1 - tx) * ty + a[j + 1, i + 1] * tx * ty)
        if a.ndim == 3:
            v = np.where(ok[..., None], v, np.nan)
        else:
            v = np.where(ok, v, np.nan)
        return v


def gaussian_smooth(a, sigma_cells):
    """Separabel gaussisk glatting uten scipy. nan behandles som manglende (normalisert vekt)."""
    if sigma_cells <= 0:
        return a.copy()
    r = int(math.ceil(3 * sigma_cells))
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma_cells) ** 2)
    k /= k.sum()
    m = np.isfinite(a).astype(float)
    v = np.where(np.isfinite(a), a, 0.0)

    def conv(arr, axis):
        pad = [(0, 0), (0, 0)]
        pad[axis] = (r, r)
        p = np.pad(arr, pad, mode="edge")
        out = np.zeros_like(arr)
        for o, w in enumerate(k):
            sl = [slice(None), slice(None)]
            sl[axis] = slice(o, o + arr.shape[axis])
            out += w * p[tuple(sl)]
        return out

    num = conv(conv(v, 0), 1)
    den = conv(conv(m, 0), 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = num / den
    out[den < 1e-6] = np.nan
    return out


# ------------------------------------------------------------------ bygg dybden
def _read_tiff(path):
    from PIL import Image
    im = Image.open(path)
    a = np.array(im, dtype=np.float32)
    return a, im.tag_v2


def _emodnet_mosaic(raa):
    """EMODnet-flisene (lat/lon, 1/960 grad) satt sammen. Returnerer (lat_top, lon_left, res, elev)."""
    tiles = sorted(raa.glob("emodnet_mean_lat*_lon*.tif"))
    if not tiles:
        raise SystemExit(f"fant ingen EMODnet-fliser i {raa}")
    info = []
    for t in tiles:
        a, tags = _read_tiff(t)
        mt = tags[34264]          # ModelTransformationTag
        res = mt[0]
        info.append((mt[7], mt[3], res, a))
    res = info[0][2]
    top = max(i[0] for i in info)
    left = min(i[1] for i in info)
    bottom = min(i[0] - i[3].shape[0] * res for i in info)
    right = max(i[1] + i[3].shape[1] * res for i in info)
    ny = int(round((top - bottom) / res))
    nx = int(round((right - left) / res))
    m = np.full((ny, nx), np.nan, dtype=np.float32)
    for t0, l0, _, a in info:
        r0 = int(round((top - t0) / res))
        c0 = int(round((l0 - left) / res))
        m[r0:r0 + a.shape[0], c0:c0 + a.shape[1]] = a
    m[np.abs(m) > 2e4] = np.nan
    return top, left, res, m


def _sample_ll(mos, lon, lat):
    top, left, res, m = mos
    # pikselsentrum: (top - (r+0.5) res, left + (c+0.5) res)
    fr = (top - lat) / res - 0.5
    fc = (lon - left) / res - 0.5
    r = np.clip(np.floor(fr).astype(int), 0, m.shape[0] - 2)
    c = np.clip(np.floor(fc).astype(int), 0, m.shape[1] - 2)
    tr = np.clip(fr - r, 0, 1)
    tc = np.clip(fc - c, 0, 1)
    return (m[r, c] * (1 - tr) * (1 - tc) + m[r, c + 1] * (1 - tr) * tc
            + m[r + 1, c] * tr * (1 - tc) + m[r + 1, c + 1] * tr * tc)


def _gml_points(path):
    t = path.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"<gml:pos>([-\d.]+) ([-\d.]+)</gml:pos>\s*</gml:Point>\s*</app:posisjon>\s*<app:dybde>([-\d.]+)</app:dybde>", t):
        out.append((float(m.group(1)), float(m.group(2)), float(m.group(3))))
    return np.array(out).reshape(-1, 3)


def _gml_curves(path, step=20.0):
    t = path.read_text(encoding="utf-8")
    out = []
    for m in re.finditer(r"<wfs:member>(.*?)</wfs:member>", t, re.S):
        b = m.group(1)
        d = re.search(r"<app:dybde>([-\d.]+)</app:dybde>", b)
        if not d:
            continue
        dep = float(d.group(1))
        for pl in re.findall(r"<gml:posList[^>]*>([^<]+)</gml:posList>", b):
            v = np.array([float(x) for x in pl.split()]).reshape(-1, 2)
            for a, b2 in zip(v[:-1], v[1:]):
                L = float(np.hypot(*(b2 - a)))
                n = max(1, int(L // step))
                for s in np.arange(n) / n:
                    p = a + s * (b2 - a)
                    out.append((p[0], p[1], dep))
            out.append((v[-1, 0], v[-1, 1], dep))
    return np.array(out).reshape(-1, 3)


def _dtm50_points():
    pts = []
    for tif in sorted((RAA_LOFOTEN / "dtm50" / "tiff").glob("*.tif")):
        a, tags = _read_tiff(tif)
        t = tags[33922]
        x0, y0 = t[3], t[4]
        a = a.astype(float)
        a[a > 9e4] = np.nan
        jj, ii = np.nonzero(np.isfinite(a))
        e = x0 + (ii + 0.5) * 50.0
        n = y0 - (jj + 0.5) * 50.0
        pts.append(np.column_stack([e, n, -a[jj, ii]]))     # dybde positiv nedover
    return np.vstack(pts) if pts else np.zeros((0, 3))


# Domenet (lokale meter). Grovt: hele området EMODnet-flisene dekker, 200 m. NAER_INTERP: modellens EGEN lineære
# interpolasjon til 25 m rundt de fem spotene, laget her av Kartverkets åpne punkt/kurver (ca. 50 m mellom), det åpne
# 50 m-rutenettet og EMODnet. Det er IKKE Kartverkets graderte 25 m-rutenett (det er verken hentet eller brukt).
COARSE = dict(x0=-200_000.0, y0=-185_000.0, x1=118_000.0, y1=162_000.0, dx=200.0)
NAER_INTERP = dict(x0=-15_000.0, y0=-12_000.0, x1=12_000.0, y1=18_000.0, dx=25.0)


def build(args=None):
    """Leser rådata (privat/dybde/...), lager grovt og fint dybderutenett og lagrer det som npz (utenfor git)."""
    import matplotlib.tri as mtri
    t0 = time.time()
    mos = _emodnet_mosaic(RAA_LOFOTEN)
    print(f"EMODnet-mosaikk {mos[3].shape}, {time.time() - t0:.0f} s", flush=True)

    # grovt rutenett
    c = COARSE
    xs = np.arange(c["x0"], c["x1"] + 1, c["dx"])
    ys = np.arange(c["y0"], c["y1"] + 1, c["dx"])
    X, Y = np.meshgrid(xs, ys)
    lon, lat = xy_to_ll(X.ravel(), Y.ravel())
    elev = _sample_ll(mos, np.asarray(lon), np.asarray(lat)).reshape(X.shape)
    h_coarse = (-elev).astype(np.float32)
    print(f"grovt {h_coarse.shape}, {time.time() - t0:.0f} s", flush=True)

    # nærområdet (egen interpolasjon, 25 m): Kartverket (sjøkart-punkt og -kurver, 50 m-rutenettet) + EMODnet der Kartverket mangler
    med_punkter = not getattr(args, "uten_punkter", False)
    ut_npz = BATHY_NPZ if med_punkter else BATHY_UTEN_PUNKTER_NPZ
    sj = []
    if med_punkter:
        for p in [RAA_UNSTAD / "sjokart_Dybdepunkt_unstad_25833.gml"] + sorted((RAA_LOFOTEN / "sjokart").glob("sjokart_Dybdepunkt_*.gml")):
            sj.append(_gml_points(p))
    for p in [RAA_UNSTAD / "sjokart_Dybdekurve_unstad_25833.gml"] + sorted((RAA_LOFOTEN / "sjokart").glob("sjokart_Dybdekurve_*.gml")):
        sj.append(_gml_curves(p))
    sj = np.vstack(sj)
    dtm = _dtm50_points()
    f = NAER_INTERP
    pad = 1500.0

    def to_local(arr):
        x, y = utm_to_xy(arr[:, 0], arr[:, 1])
        return np.column_stack([x, y, arr[:, 2]])

    sj = to_local(sj)
    dtm = to_local(dtm)

    def in_box(p):
        return (p[:, 0] > f["x0"] - pad) & (p[:, 0] < f["x1"] + pad) & (p[:, 1] > f["y0"] - pad) & (p[:, 1] < f["y1"] + pad)

    sj = sj[in_box(sj)]
    dtm = dtm[in_box(dtm)]
    # fjern 50 m-celler som ligger nær et sjøkartpunkt (samme kilde, unngå to verdier tett i tett)
    def far_from(p, q, r):
        if len(q) == 0 or len(p) == 0:
            return np.ones(len(p), bool)
        cell = r
        keys = {}
        for k, (x, y) in enumerate(q[:, :2]):
            keys.setdefault((int(x // cell), int(y // cell)), []).append(k)
        keep = np.ones(len(p), bool)
        for n, (x, y) in enumerate(p[:, :2]):
            ci, cj = int(x // cell), int(y // cell)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    for k in keys.get((ci + di, cj + dj), ()):
                        if (q[k, 0] - x) ** 2 + (q[k, 1] - y) ** 2 < r * r:
                            keep[n] = False
                            break
                    if not keep[n]:
                        break
                if not keep[n]:
                    break
        return keep

    dtm = dtm[far_from(dtm, sj, 60.0)]
    kv = np.vstack([sj, dtm])
    # EMODnet-noder (inkl. land, høyde > 0 som negativ dybde) der Kartverket ikke har noe innen 150 m
    ex = np.arange(f["x0"] - pad, f["x1"] + pad + 1, 100.0)
    ey = np.arange(f["y0"] - pad, f["y1"] + pad + 1, 100.0)
    EX, EY = np.meshgrid(ex, ey)
    lon, lat = xy_to_ll(EX.ravel(), EY.ravel())
    ee = _sample_ll(mos, np.asarray(lon), np.asarray(lat))
    em = np.column_stack([EX.ravel(), EY.ravel(), -ee])
    em = em[np.isfinite(em[:, 2])]
    em[:, 2] = np.maximum(em[:, 2], -10.0)
    em = em[far_from(em, kv, 150.0)]
    allp = np.vstack([kv, em])
    print(f"fint: sjøkart {len(sj)}, 50 m-rutenett {len(dtm)}, EMODnet {len(em)} punkt, {time.time() - t0:.0f} s", flush=True)
    tri = mtri.Triangulation(allp[:, 0], allp[:, 1])
    interp = mtri.LinearTriInterpolator(tri, allp[:, 2])
    fx = np.arange(f["x0"], f["x1"] + 1, f["dx"])
    fy = np.arange(f["y0"], f["y1"] + 1, f["dx"])
    FX, FY = np.meshgrid(fx, fy)
    h_fine = np.asarray(interp(FX, FY).filled(np.nan), dtype=np.float32)
    # myk overgang mot det grove rutenettet langs kanten (1 km)
    cg = Grid(c["x0"], c["y0"], c["dx"], h_coarse)
    hc = cg.sample(FX, FY)
    dist_edge = np.minimum.reduce([FX - f["x0"], f["x1"] - FX, FY - f["y0"], f["y1"] - FY])
    w = np.clip(dist_edge / 1000.0, 0, 1)
    h_fine = np.where(np.isfinite(h_fine), w * h_fine + (1 - w) * hc, hc).astype(np.float32)
    # kilde per fin celle (for rapporten): 1 = Kartverket innen 75 m, 0 = EMODnet
    src = (~far_from(np.column_stack([FX.ravel(), FY.ravel()]), kv, 75.0)).reshape(FX.shape)
    ut_npz.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(ut_npz, h_coarse=h_coarse, coarse=np.array([c["x0"], c["y0"], c["dx"]]),
                        h_naer_interp=h_fine, naer_interp=np.array([f["x0"], f["y0"], f["dx"]]), naer_interp_kilde_kartverket=src)
    print(f"lagret {ut_npz} ({ut_npz.stat().st_size / 1e6:.1f} MB, sjøkartpunkter {'med' if med_punkter else 'uten'}), {time.time() - t0:.0f} s")


# ------------------------------------------------------------------ felt for strålefølgingen
class Field:
    """c, dc/dx, dc/dy og glattet dybde for én periode, på grovt og fint rutenett."""

    def __init__(self, grids_h, T, sigma_m=(300.0, 40.0)):
        self.T = T
        self.levels = []
        for (g, sig) in zip(grids_h, sigma_m):
            hs = gaussian_smooth(g.a.astype(float), sig / g.dx)
            hh = np.where(np.isfinite(hs), hs, -1.0)
            c = phase_speed(T, np.maximum(hh, H_MIN_M))
            cy, cx = np.gradient(c, g.dx)
            arr = np.stack([c, cx, cy, hh], axis=-1)
            self.levels.append(Grid(g.x0, g.y0, g.dx, arr))

    def sample(self, x, y):
        """Returnerer (c, cx, cy, h) for hver stråle; finaste rutenett som dekker punktet brukes."""
        out = np.full((len(x), 4), np.nan)
        todo = np.ones(len(x), bool)
        for g in reversed(self.levels):          # fint først
            m = todo & g.inside(x, y, margin=1)
            if m.any():
                out[m] = g.sample(x[m], y[m])
                todo &= ~m
        return out

    def in_fine(self, x, y):
        return self.levels[-1].inside(x, y, margin=1) if len(self.levels) > 1 else np.zeros(len(x), bool)


def load_bathy(path=BATHY_NPZ):
    d = np.load(path)
    c = d["coarse"]
    f = d["naer_interp"]
    return [Grid(c[0], c[1], c[2], d["h_coarse"]), Grid(f[0], f[1], f[2], d["h_naer_interp"])]


# ------------------------------------------------------------------ mål (segmenter)
def from_dir_to_prop_angle(theta_from):
    """Nautisk fra-retning (grader) -> matematisk forplantningsvinkel phi (radianer, mot klokka fra øst)."""
    # bølgene går mot theta+180; enhetsvektor (sin(theta+180), cos(theta+180)) = (-sin, -cos)
    t = math.radians(theta_from)
    return math.atan2(-math.cos(t), -math.sin(t))


def prop_angle_to_from_dir(phi):
    """Matematisk forplantningsvinkel -> nautisk fra-retning (grader 0-360)."""
    dx, dy = np.cos(phi), np.sin(phi)
    return (np.degrees(np.arctan2(-dx, -dy)) + 360.0) % 360.0


class Target:
    """Målesegment med lengde L, sentrert i (x, y). inn = enhetsvektor for «innover» (stråler som krysser med
    positiv komponent langs inn telles). Segmentet står vinkelrett på inn."""

    def __init__(self, name, x, y, inn, L):
        self.name, self.x, self.y, self.L = name, float(x), float(y), float(L)
        self.inn = np.array(inn, float) / np.linalg.norm(inn)
        t = np.array([-self.inn[1], self.inn[0]])
        self.a = np.array([x, y]) - 0.5 * L * t
        self.b = np.array([x, y]) + 0.5 * L * t


def facing_target(name, x, y, facing, L):
    """Segment ved et kystnært punkt: «innover» er motsatt av facing (mot land)."""
    t = math.radians(facing)
    return Target(name, x, y, (-math.sin(t), -math.cos(t)), L)


def open_target(name, x, y, theta_from, L):
    """Segment på åpent hav (WW3-/GFS-punktet): vinkelrett på den innkommende retningen."""
    phi = from_dir_to_prop_angle(theta_from)
    return Target(name, x, y, (math.cos(phi), math.sin(phi)), L)


def _crossings(x0, y0, x1, y1, tg):
    """Hvilke stråler krysser segmentet tg på steget (x0,y0)->(x1,y1)."""
    ax, ay = tg.a
    bx, by = tg.b
    rx, ry = x1 - x0, y1 - y0
    sx, sy = bx - ax, by - ay
    den = rx * sy - ry * sx
    with np.errstate(divide="ignore", invalid="ignore"):
        qpx, qpy = ax - x0, ay - y0
        t = (qpx * sy - qpy * sx) / den
        u = (qpx * ry - qpy * rx) / den
    return (np.abs(den) > 1e-12) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)


# ------------------------------------------------------------------ selve strålefølgingen
def trace(field, xs, ys, phis, targets, ds_coarse=150.0, ds_fine=12.5, smax=450_000.0, hmin=H_MIN_M,
          capture=None, keep_paths=None, max_steps=20000):
    """Følger strålene (vektorisert, midtpunktmetoden). Returnerer dict med:
    hits[name] = liste av (stråle-indeks, cos(a), phi ved kryssing, h ved kryssing)
    mind[name] = minste avstand til målets sentrum per stråle (hvis capture er satt)
    endcode: 0 = levende ved stopp, 1 = land/grunt, 2 = ut av domenet, 3 = maks lengde
    paths: {stråle-indeks: [(x, y), ...]} for strålene i keep_paths."""
    n = len(xs)
    x = np.array(xs, float)
    y = np.array(ys, float)
    phi = np.array(phis, float)
    s = np.zeros(n)
    alive = np.ones(n, bool)
    endcode = np.zeros(n, int)
    idx = np.arange(n)
    hits = {tg.name: [] for tg in targets}
    done = {tg.name: np.zeros(n, bool) for tg in targets}
    mind = {tg.name: np.full(n, np.inf) for tg in targets} if capture else None
    paths = {int(k): [(float(x[k]), float(y[k]))] for k in (keep_paths or [])}

    def rhs(xx, yy, pp):
        v = field.sample(xx, yy)
        c, cx, cy, h = v[:, 0], v[:, 1], v[:, 2], v[:, 3]
        dphi = (np.sin(pp) * cx - np.cos(pp) * cy) / c
        return dphi, h

    # død ved start (land eller utenfor)
    v0 = field.sample(x, y)
    bad = ~np.isfinite(v0[:, 3]) | (v0[:, 3] < hmin)
    alive[bad] = False
    endcode[bad] = np.where(~np.isfinite(v0[bad, 3]), 2, 1)

    steps = 0
    while alive.any() and steps < max_steps:
        steps += 1
        a = idx[alive]
        xa, ya, pa = x[a], y[a], phi[a]
        ds = np.where(field.in_fine(xa, ya), ds_fine, ds_coarse)
        k1, _ = rhs(xa, ya, pa)
        xm = xa + 0.5 * ds * np.cos(pa)
        ym = ya + 0.5 * ds * np.sin(pa)
        pm = pa + 0.5 * ds * k1
        k2, _ = rhs(xm, ym, pm)
        k2 = np.where(np.isfinite(k2), k2, 0.0)
        xn = xa + ds * np.cos(pm)
        yn = ya + ds * np.sin(pm)
        pn = pa + ds * k2
        # kryssinger
        for tg in targets:
            nd = ~done[tg.name][a]
            if not nd.any():
                continue
            cr = nd & _crossings(xa, ya, xn, yn, tg)
            if cr.any():
                dirx, diry = np.cos(pn[cr]), np.sin(pn[cr])
                cosa = dirx * tg.inn[0] + diry * tg.inn[1]
                inward = cosa > 0
                ii = a[cr][inward]
                done[tg.name][ii] = True
                vv = field.sample(xn[cr][inward], yn[cr][inward])
                for k, ca, pp, hh in zip(ii, cosa[inward], pn[cr][inward], vv[:, 3]):
                    hits[tg.name].append((int(k), float(ca), float(pp), float(hh)))
            if capture:
                d = np.hypot(xn - tg.x, yn - tg.y)
                mind[tg.name][a] = np.minimum(mind[tg.name][a], d)
        x[a], y[a], phi[a] = xn, yn, pn
        s[a] += ds
        for k in paths:
            if alive[k]:
                paths[k].append((float(x[k]), float(y[k])))
        v = field.sample(xn, yn)
        h = v[:, 3]
        out = ~np.isfinite(h)
        land = np.isfinite(h) & (h < hmin)
        far = s[a] > smax
        stop = out | land | far
        endcode[a[out]] = 2
        endcode[a[land]] = 1
        endcode[a[far & ~out & ~land]] = 3
        alive[a[stop]] = False
    return {"hits": hits, "mind": mind, "endcode": endcode, "paths": paths, "steps": steps}


def kr_from_hits(hits, b0, L, cos_min=0.17):
    """Kr^2 = (1/L) sum b0_i / cos(a_i). b0 kan være tall eller array per stråle."""
    if not hits:
        return 0.0
    k = np.array([h[0] for h in hits])
    ca = np.maximum(np.array([h[1] for h in hits]), cos_min)
    bb = b0[k] if isinstance(b0, np.ndarray) else np.full(len(k), b0)
    return float(math.sqrt(np.sum(bb / ca) / L))


# ------------------------------------------------------------------ spots og mål
SPOT_IDS = ["unstad", "utakleiv", "eggum", "vikten", "haukland"]
REF_LL = (13.55, 68.24)   # midt mellom spotene; startlinja måles fra her


def load_spots(ids=None):
    d = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    sp = d["spots"] if isinstance(d, dict) else d
    ww3 = json.loads((ROOT / "data" / "ww3" / "points.json").read_text(encoding="utf-8"))
    out = []
    for s in sp:
        if s["id"] in (ids or SPOT_IDS):
            r = {"id": s["id"], "facing": s["facing"], "window": s.get("swell_window"),
                 "spot": s["spot"], "bw": s.get("barentswatch_point"), "shadow": s.get("barentswatch_point_shadow"),
                 "gfs": s.get("offshore"), "ww3": ({"lat": ww3[s["id"]]["lat"], "lon": ww3[s["id"]]["lon"]}
                                                    if s["id"] in ww3 else None)}
            out.append(r)
    return out


def facing_point_at_depth(grids, spot_xy, facing, depth, step=10.0, max_m=5000.0):
    """Første punkt langs facing (fra stranda og ut) der dybden (rå, ikke glattet) er minst depth."""
    f = grids[1]
    t = math.radians(facing)
    ux, uy = math.sin(t), math.cos(t)
    for m in np.arange(0, max_m, step):
        h = f.sample(np.array([spot_xy[0] + m * ux]), np.array([spot_xy[1] + m * uy]))[0]
        if np.isfinite(h) and h >= depth:
            return spot_xy[0] + m * ux, spot_xy[1] + m * uy, float(m)
    return None


def targets_for(spot, grids, theta_from):
    """Målene for én spot og én retning. Kystnære segmenter er 400 m, åpne 2 km."""
    sx, sy = ll_to_xy(spot["spot"]["lon"], spot["spot"]["lat"])
    out = []
    if spot.get("bw"):
        x, y = ll_to_xy(spot["bw"]["lon"], spot["bw"]["lat"])
        out.append(facing_target(f"{spot['id']}:bw", x, y, spot["facing"], 400.0))
    if spot.get("shadow"):
        x, y = ll_to_xy(spot["shadow"]["lon"], spot["shadow"]["lat"])
        out.append(facing_target(f"{spot['id']}:skygge", x, y, spot["facing"], 400.0))
    for dep in (4.0, 10.0):
        p = facing_point_at_depth(grids, (sx, sy), spot["facing"], dep)
        if p:
            out.append(facing_target(f"{spot['id']}:h{int(dep)}", p[0], p[1], spot["facing"], 400.0))
    for key in ("ww3", "gfs"):
        if spot.get(key):
            x, y = ll_to_xy(spot[key]["lon"], spot[key]["lat"])
            out.append(open_target(f"{spot['id']}:{key}", x, y, theta_from, 2000.0))
    return out


def launch_distance(grids, theta_from, ref_xy):
    """Minst R_MIN_M ut, og videre ut til dybden ved startlinjas midtpunkt er over DEEP_MIN_M."""
    t = math.radians(theta_from)
    ux, uy = math.sin(t), math.cos(t)          # mot der bølgene kommer fra
    g = grids[0]
    R = R_MIN_M
    while True:
        px, py = ref_xy[0] + R * ux, ref_xy[1] + R * uy
        h = g.sample(np.array([px]), np.array([py]))[0]
        if not np.isfinite(h):
            return R - 5000.0, False         # traff kanten av domenet før dypt nok
        if h >= DEEP_MIN_M:
            return R, True
        R += 5000.0


def launch_line(theta_from, ref_xy, R, us):
    t = math.radians(theta_from)
    ux, uy = math.sin(t), math.cos(t)
    px, py = -uy, ux                           # langs startlinja
    phi = from_dir_to_prop_angle(theta_from)
    xs = ref_xy[0] + R * ux + us * px
    ys = ref_xy[1] + R * uy + us * py
    return xs, ys, np.full(len(us), phi)


def _intervals(us, mask, step, margin):
    """Sammenhengende intervaller av u der mask er sann, utvidet med margin."""
    sel = us[mask]
    if len(sel) == 0:
        return []
    iv = []
    start = prev = sel[0]
    for u in sel[1:]:
        if u - prev > 1.5 * step:
            iv.append([start - margin, prev + margin])
            start = u
        prev = u
    iv.append([start - margin, prev + margin])
    merged = []
    for a, b in sorted(iv):
        if merged and a <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], b)
        else:
            merged.append([a, b])
    return merged


def run_one(grids, spots, theta_from, T, b0_dense=3.0, max_rays=24000, keep_every=None, field=None):
    """Én retning og én periode for alle spotene. Returnerer resultat per mål."""
    field = field or Field(grids, T)
    ref = ll_to_xy(*REF_LL)
    R, deep_ok = launch_distance(grids, theta_from, ref)
    tgs = []
    for sp in spots:
        tgs += targets_for(sp, grids, theta_from)
    # trinn 1: grov vifte over hele bredden, finn korridorene. Ligger noen av korridorens startpunkt på
    # grunnere vann enn DEEP_MIN_M, flyttes startlinja 10 km lenger ut (så lenge den er inne i domenet).
    W = 260_000.0
    step1 = 250.0
    us1 = np.arange(-W / 2, W / 2 + 1, step1)
    for _ in range(12):
        xs, ys, ph = launch_line(theta_from, ref, R, us1)
        r1 = trace(field, xs, ys, ph, tgs, capture=True)
        cap = np.zeros(len(us1), bool)
        for tg in tgs:
            rad = 1500.0 if tg.L < 1000 else 3000.0
            cap |= r1["mind"][tg.name] < rad
        ivs = _intervals(us1, cap, step1, 2 * step1)
        if not ivs:
            break
        uu = np.concatenate([np.arange(a, b, step1) for a, b in ivs])
        hx, hy, _ = launch_line(theta_from, ref, R + 10_000.0, uu)
        hs_next = grids[0].sample(hx, hy)
        hx, hy, _ = launch_line(theta_from, ref, R, uu)
        hs_now = grids[0].sample(hx, hy)
        if np.nanmin(hs_now) >= DEEP_MIN_M or not np.all(np.isfinite(hs_next)):
            break
        R += 10_000.0
    width = sum(b - a for a, b in ivs) if ivs else 0
    b0 = max(b0_dense, width / max_rays) if width > 0 else b0_dense
    res = {"retning": theta_from, "periode": T, "R_m": R, "dypt_ved_start": deep_ok, "b0_m": b0,
           "korridor_m": width, "mal": {}}
    if width == 0:
        for tg in tgs:
            res["mal"][tg.name] = {"n": 0, "Kr": None, "Ks": None, "K": None, "andel": None, "h": None,
                                   "retning_ved_mal": None, "tom_korridor": True}
        return res
    us2 = np.concatenate([np.arange(a, b, b0) for a, b in ivs])
    xs, ys, ph = launch_line(theta_from, ref, R, us2)
    h_start = grids[0].sample(xs, ys)
    # kontrolløren 15.12: flagget settes ETTER at startlinja er flyttet ut, og gjelder hele den tette startlinja
    # (også punkt utenfor dybdedataene, nan)
    res["dypt_ved_start"] = bool(np.all(np.isfinite(h_start)) and np.min(h_start) >= DEEP_MIN_M)
    res["R_m"] = R
    keep = list(range(0, len(us2), keep_every)) if keep_every else None
    r2 = trace(field, xs, ys, ph, tgs, keep_paths=keep)
    for tg in tgs:
        hl = r2["hits"][tg.name]
        Kr = kr_from_hits(hl, b0, tg.L)
        hc = field.sample(np.array([tg.x]), np.array([tg.y]))[0, 3]
        Ks = float(shoaling(T, hc)) if np.isfinite(hc) and hc > 0 else None
        # andel: mot rette stråler uten land og bunn
        t = math.radians(theta_from)
        cos_inc = -(math.sin(t) * tg.inn[0] + math.cos(t) * tg.inn[1])   # svellets forplantning mot inn
        n_straight = tg.L * cos_inc / b0 if cos_inc > 0 else 0.0
        andel = (len(hl) / n_straight) if n_straight > 0 else None
        if hl:
            ph_hits = np.array([h[2] for h in hl])
            mdir = float(prop_angle_to_from_dir(math.atan2(np.sin(ph_hits).mean(), np.cos(ph_hits).mean())))
            shallow = float(np.mean(h_start[[h[0] for h in hl]] < DEEP_MIN_M))
        else:
            mdir, shallow = None, None
        if len(hl) < N_MIN_STRALER:
            # få stråler: tallet er tellestøy (kaustikk eller skygge). None, aldri 0 (kontrolløren 15.12, punkt 5)
            res["mal"][tg.name] = {"n": len(hl), "Kr": None, "Ks": None if Ks is None else round(Ks, 4), "K": None,
                                   "andel": None, "h": None if not np.isfinite(hc) else round(float(hc), 2),
                                   "retning_ved_mal": None, "faa_straler": True}
            continue
        res["mal"][tg.name] = {"n": len(hl), "Kr": round(Kr, 4), "Ks": None if Ks is None else round(Ks, 4),
                               "K": None if Ks is None else round(Ks * Kr, 4),
                               "andel": None if andel is None else round(float(andel), 4),
                               "h": None if not np.isfinite(hc) else round(float(hc), 2),
                               "retning_ved_mal": None if mdir is None else round(mdir, 1),
                               "andel_start_grunt": None if shallow is None else round(shallow, 4)}
    if keep_every:
        res["_baner"] = r2["paths"]
        res["_endcode"] = r2["endcode"]
        res["_us"] = us2
    return res


def _worker(job):
    T, dirs, spot_ids, bathy = job
    grids = load_bathy(bathy)
    spots = load_spots(spot_ids)
    field = Field(grids, T)
    out = []
    for d in dirs:
        t0 = time.time()
        r = run_one(grids, spots, d, T, field=field)
        r["sek"] = round(time.time() - t0, 1)
        out.append(r)
        print(f"T={T} s, {d} grader: korridor {r['korridor_m'] / 1000:.1f} km, b0 {r['b0_m']:.1f} m, {r['sek']} s",
              flush=True)
    return out


def kjor(args):
    from multiprocessing import Pool
    ids = args.spots.split(",") if args.spots else SPOT_IDS
    periods = [int(p) for p in args.perioder.split(",")] if args.perioder else PERIODER
    dirs = [int(d) for d in args.retninger.split(",")] if args.retninger else RETNINGER
    jobs = []
    chunk = max(1, len(dirs) // max(3, args.prosesser))      # flere, mindre jobber: jevnere last
    for T in periods:
        for i in range(0, len(dirs), chunk):
            jobs.append((T, dirs[i:i + chunk], ids, str(args.bathy or BATHY_NPZ)))
    t0 = time.time()
    with Pool(args.prosesser) as pool:
        parts = pool.map(_worker, jobs)
    runs = [r for p in parts for r in p]
    res = {"_om": "Strålefølging (fetcher/stralefolging.py), prototype uten virkning på ratingen. Kr = "
                  "refraksjonskoeffisient fra stråletetthet, Ks = grunnhetsfaktor, K = Ks*Kr = H/H0 (dypt vann). "
                  "andel = stråler som krysser målet / rette stråler uten land og bunn. Mål: <spot>:bw "
                  "(BarentsWatch-punktet), :skygge, :h4/:h10 (4 og 10 m dyp langs facing), :ww3 og :gfs (punktene "
                  "ute, 2 km segment). Dybde: Kartverket (CC BY 4.0) og EMODnet Bathymetry (CC BY 4.0).",
           "laget": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "spots": ids, "perioder": periods,
           "retninger": dirs, "sek_totalt": round(time.time() - t0), "bathy": Path(args.bathy or BATHY_NPZ).name,
           "n_min_straler": N_MIN_STRALER, "kjoringer": runs}
    ut = Path(args.ut) if args.ut else UT_JSON
    ut.parent.mkdir(parents=True, exist_ok=True)
    import gzip
    raw = json.dumps(res, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    ut.write_bytes(gzip.compress(raw, mtime=0) if ut.suffix == ".gz" else raw)
    print(f"skrev {ut} ({len(runs)} kjøringer, {time.time() - t0:.0f} s)")


def baner(args):
    """Strålebanene for én retning og periode (for figurer og GeoJSON)."""
    grids = load_bathy()
    spots = load_spots([args.spot])
    r = run_one(grids, spots, args.retning, args.periode, keep_every=args.hver)
    paths = r.pop("_baner")
    endc = r.pop("_endcode")
    r.pop("_us")
    feats = []
    for k, pts in paths.items():
        arr = np.array(pts)
        lon, lat = xy_to_ll(arr[:, 0], arr[:, 1])
        feats.append({"k": k, "slutt": int(endc[k]), "xy": [[round(a, 1), round(b, 1)] for a, b in arr[::2]],
                      "ll": [[round(a, 6), round(b, 6)] for a, b in zip(np.asarray(lon)[::2], np.asarray(lat)[::2])]})
    r["baner"] = feats
    Path(args.ut).write_text(json.dumps(r, ensure_ascii=False), encoding="utf-8")
    print(f"skrev {args.ut}: {len(feats)} baner")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    bg = sub.add_parser("bygg")
    bg.add_argument("--uten-punkter", action="store_true", help="uten sjøkartets dybdepunkter (-> bathy_uten_punkter.npz)")
    k = sub.add_parser("kjor")
    k.add_argument("--bathy", help="dybdefil (npz); standard bathy.npz")
    k.add_argument("--spots")
    k.add_argument("--perioder")
    k.add_argument("--retninger")
    k.add_argument("--prosesser", type=int, default=4)
    k.add_argument("--ut")
    b = sub.add_parser("baner")
    b.add_argument("--spot", default="unstad")
    b.add_argument("--retning", type=int, required=True)
    b.add_argument("--periode", type=int, required=True)
    b.add_argument("--hver", type=int, default=40)
    b.add_argument("--ut", required=True)
    a = ap.parse_args(argv)
    {"bygg": build, "kjor": kjor, "baner": baner}[a.cmd](a)


if __name__ == "__main__":
    main()
