"""Havbunnen i 3D-kartet (proto/3d-kart, 13.12.2026): dybdefliser, dybdekurver og BarentsWatch-punktene rundt én spot.

Bestilling: privat/kontor/svar.md 12.12.2026 kl. 11.55, del 2. Kilde: Kartverkets «Sjøkart - Dybdedata» (WFS, GML 3.2,
EPSG:25833), lisens CC BY 4.0, kreditering «Dybdedata © Kartverket (CC BY 4.0)». Dataene er hentet én gang og ligger
utenfor git (privat/dybde/<spot>/raa, med KILDER.md). Dette skriptet henter ingenting.

Rutenettet «Dybdedata - terrengmodeller 50 meters grid» er tomt i Unstadbukta og brukes ikke. Rutenettene på 5 m og
25 m er graderte og brukes aldri. Havbunnen bygges av:
  - dybdepunktene (loddskudd, ca. 50 m mellom), meter under sjøkartnull;
  - dybdekurvene 5, 10, 20, 30, 40 og 50 m (punktene langs kurvene, hver 20 m);
  - kysten som 0 m: hjørnene i dybdearealet 0,5-5 m som ligger mer enn 15 m fra en dybdekurve (kanten mot land og skjær).
Mellom dem: lineær interpolasjon i en Delaunay-triangulering (matplotlib.tri) på et 10 m-rutenett. Sjøen er
dybdearealene (polygonene mellom kurvene), alt annet er land.

Ut (docs/geo/terreng/<spot>/relieff/lys|mork/{z}/{x}/{y}.png): relieffskyggen fra tools/lag_terreng.py (skygge/, leses
og røres ikke) med havbunnen bakt inn under, én flis per tema. Kartet tegner dette i stedet for skygge/, så det får ingen
nye lag eller kilder (R4: hvert lag som tegnes inn i terrengteksturene koster GPU-tid hver gang de tegnes på nytt). Målt
med tools/maal_3d_hakk.py: GeoJSON-kurver i egne linjelag ga 0,7 s lengre lastetid og flere lange bilder, og et eget
rasterlag for havbunnen ga fortsatt flere bilder over 100 ms enn før. Det mørke temaet av relieffet bakes inn her
(det var raster-paint før). Utenfor området med dybdedata er lys/ en kopi av skygge/ (git lagrer like filer én gang).
Havbunnen i flisene:
  - rolig farge: --data (#B6DFED) med alfa i trinn etter dybden (0-2, 2-5, 5-10, 10-20 m), sterkest på grunt vann
    (som sjøkartet, der grunt vann er blått og dypt er hvitt). Toner ut mot kanten av området med data. Dempet i mørk.
  - kurvene 5, 10 og 20 m (Kartverkets egne linjer) som hel strek, og 2 m-kurven som prikker: den finnes ikke i
    datasettet og er regnet ut fra trianguleringen (anslag). Blekk i lys, papir i mørk.
Skriptet skriver også ut «terreng3d_js_dybde»: BarentsWatch-punktene i spots.json med avstand og dybde (invers avstandsvekting av loddskuddene innen 100 m, samme metode som analysen i
privat/kontor/observasjoner/dybde-unstad-punkt-2026-12-13.md) og hvor merkelappene «5 m», «10 m» og «20 m» står. Det
limes inn som `dybde` i TERRENG i docs/js/terreng3d.js (som bounds fra tools/lag_terreng.py). Utskriften har også
dybdene ved punktene (IDW og trianguleringen) og hvor kurvene krysser linja rett ut fra spoten, som kontroll mot analysen.

Kjør: python3 -I tools/lag_dybde.py unstad --raa /Users/theodorlund/nordsurf/privat/dybde/unstad/raa
(-I fordi rådataene er nedlastede filer. Skriptet finner repoet fra sin egen plassering.)
"""
import site
import sys

# -I (isolert, fordi rådataene er nedlastede filer) slår også av brukerpakkene der numpy, matplotlib og pyproj ligger
# på denne Macen. De legges til bakerst igjen; skriptmappa og arbeidsmappa er fortsatt ute av søkestien.
if sys.flags.no_user_site and site.getusersitepackages() not in sys.path:
    sys.path.append(site.getusersitepackages())

import argparse  # noqa: E402
import io
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import contourpy
import numpy as np
from matplotlib.path import Path as MPath
from matplotlib.tri import LinearTriInterpolator, Triangulation
from PIL import Image, ImageDraw
from pyproj import Transformer

ROOT = Path(__file__).resolve().parent.parent
APP = "{http://skjema.geonorge.no/SOSI/produktspesifikasjon/Dybdedata/20201001}"
GML = "{http://www.opengis.net/gml/3.2}"
# området dataene ble hentet for (WFS-bbox i KILDER.md, EPSG:25833): dybdepunktene finnes bare her
OMRAADE = {"unstad": (437000, 7571000, 444000, 7577500)}
# de andre Lofoten-spotene (S4, 24.12.2026): hentet ±OMRAADE_HALV m rundt spoten (privat/dybde/lofoten/KILDER.md)
OMRAADE_HALV = 3500
RES = 10            # rutenettet i meter
KURVE_STEG = 20     # punkter langs dybdekurvene
KYST_FRA_KURVE = 15  # en hjørne i 0,5-5 m-arealet lenger enn dette fra en kurve er kysten (0 m)
KURVER = (5.0, 10.0, 20.0)   # Kartverkets egne kurver som vises
ANSLAG = (2.0,)              # kurver som ikke finnes i datasettet og regnes ut her
MIN_KURVE_M = 150            # 2 m-kurven: små ringer (under 150 m lange) er støy fra enkeltpunkter og tas ikke med
FARGE = (0xB6, 0xDF, 0xED)   # --data
# alfa i trinn som sjøkartet, med samme grenser som kurvene: 0-2 m, 2-5 m, 5-10 m, 10-20 m, dypere enn 20 m er papir
TRINN_M = (2.0, 5.0, 10.0, 20.0)
TRINN_ALFA = (0.70, 0.50, 0.32, 0.16, 0.0)
TONE_UT_M = 400              # fargen toner ut over de siste 400 m mot kanten av området
# kurvene i flisene: hel linje 1,2 px (5, 10, 20 m), prikker med radius 0,8 px hver 4,5 px (2 m, anslag)
LINJE_B, PRIKK_R, PRIKK_AVSTAND, OVERS = 1.2, 0.8, 4.5, 4
# temaene: blekk og papir fra docs/css/ui.css (--ink i lys og mørk). I mørketid er fargen dempet som tidevannsbåndet
# Relieffet (skygge/ fra tools/lag_terreng.py) får det mørke temaet bakt inn slik kartet ga det før med raster-paint:
# raster-brightness-max 0,45 (rgb × 0,45) og raster-opacity 0,9 (alfa × 0,9).
TEMA = {"lys": {"linje": (0x00, 0x29, 0x41), "linje_alfa": 0.55, "prikk_alfa": 0.7, "fyll_alfa": 1.0, "relieff_lys": 1.0, "relieff_alfa": 1.0},
        "mork": {"linje": (0xF2, 0xEF, 0xE8), "linje_alfa": 0.6, "prikk_alfa": 0.75, "fyll_alfa": 0.4, "relieff_lys": 0.45, "relieff_alfa": 0.9}}
MERKE_DREI = 25              # merkelappene står langs facing - 25° (se main)
ZOOM = (10, 11, 12)
TILE = 256
TIL_UTM = Transformer.from_crs(4326, 25833, always_xy=True)
TIL_LL = Transformer.from_crs(25833, 4326, always_xy=True)


def poslist(el):
    v = np.array(el.text.split(), dtype=float)
    return v.reshape(-1, 2)


def les(raa):
    raa = Path(raa)
    pk, aar = [], []
    for f in raa.glob("*Dybdepunkt*.gml"):
        for a in ET.parse(f).getroot().iter(APP + "Dybdepunkt"):
            e, n = map(float, a.find(f".//{GML}pos").text.split())
            pk.append((e, n, float(a.find(APP + "dybde").text)))
            od = a.find(f".//{APP}oppdateringsdato")
            aar.append(int(od.text[:4]) if od is not None and od.text else None)
    kurver = []
    for f in raa.glob("*Dybdekurve*.gml"):
        for a in ET.parse(f).getroot().iter(APP + "Dybdekurve"):
            d = float(a.find(APP + "dybde").text)
            for p in a.iter(GML + "posList"):
                kurver.append((d, poslist(p)))
    arealer = []
    for f in raa.glob("*Dybdeareal*.gml"):
        for a in ET.parse(f).getroot().iter(APP + "Dybdeareal"):
            mn = a.find(APP + "minimumsdybde")
            ext = [poslist(p) for p in a.findall(f".//{GML}exterior//{GML}posList")]
            ints = [poslist(p) for p in a.findall(f".//{GML}interior//{GML}posList")]
            arealer.append((float(mn.text) if mn is not None else None, ext, ints))
    les.aar = aar   # oppdateringsåret per dybdepunkt, i samme rekkefølge som pk (None når det mangler)
    return np.array(pk), kurver, arealer


def tett(xy, steg):
    """punkter langs en linje, høyst steg meter mellom"""
    ut = [xy[0]]
    for a, b in zip(xy[:-1], xy[1:]):
        n = max(1, int(math.ceil(np.hypot(*(b - a)) / steg)))
        for i in range(1, n + 1):
            ut.append(a + (b - a) * i / n)
    return np.array(ut)


def i_ring(ring, px, py, shape):
    """bool-rutenett: rutenettpunktene innenfor ringen (bare punktene i ringens boks testes)"""
    ut = np.zeros(shape, bool)
    x0, y0 = ring.min(axis=0); x1, y1 = ring.max(axis=0)
    ix = np.where((px >= x0) & (px <= x1))[0]; iy = np.where((py >= y0) & (py <= y1))[0]
    if not len(ix) or not len(iy):
        return ut
    gx, gy = np.meshgrid(px[ix], py[iy])
    inne = MPath(ring).contains_points(np.column_stack([gx.ravel(), gy.ravel()])).reshape(gx.shape)
    ut[np.ix_(iy, ix)] = inne
    return ut


def idw(pk, e, n, radius=100.0, kmin=3):
    """samme som tools/dybde_unstad.py (analyse/dybde-unstad): vekt 1/d², loddskudd innen 100 m, minst 3"""
    d = np.hypot(pk[:, 0] - e, pk[:, 1] - n)
    sel = d <= radius
    if sel.sum() < kmin:
        return None
    w = 1.0 / np.maximum(d[sel], 1.0) ** 2
    return float(np.sum(w * pk[sel, 2]) / np.sum(w))


def rdp(xy, eps):
    """Douglas-Peucker"""
    if len(xy) < 3:
        return xy
    a, b = xy[0], xy[-1]
    ab = b - a
    L = np.hypot(*ab)
    if L == 0:
        dist = np.hypot(*(xy - a).T)
    else:
        dist = np.abs(ab[0] * (xy[:, 1] - a[1]) - ab[1] * (xy[:, 0] - a[0])) / L
    i = int(np.argmax(dist))
    if dist[i] <= eps:
        return np.array([a, b])
    return np.vstack([rdp(xy[:i + 1], eps)[:-1], rdp(xy[i:], eps)])


def klipp(xy, boks):
    """deler linja i biter innenfor boksen (hjørner utenfor faller bort)"""
    x0, y0, x1, y1 = boks
    inne = (xy[:, 0] >= x0) & (xy[:, 0] <= x1) & (xy[:, 1] >= y0) & (xy[:, 1] <= y1)
    biter, cur = [], []
    for p, ok in zip(xy, inne):
        if ok:
            cur.append(p)
        elif cur:
            biter.append(np.array(cur)); cur = []
    if cur:
        biter.append(np.array(cur))
    return [b for b in biter if len(b) >= 2]


def kryss(linjer, se, sn, b, L=3000.0):
    """avstand fra (se, sn) langs retningen b til første kryssing med en av linjene, None hvis ingen innen L"""
    a = math.radians(b)
    P = np.array([se, sn]); D = np.array([math.sin(a), math.cos(a)]) * L
    best = None
    for xy in linjer:
        q1, q2 = xy[:-1], xy[1:]
        r = q2 - q1
        den = D[0] * r[:, 1] - D[1] * r[:, 0]
        ok = np.abs(den) > 1e-9
        w = q1 - P
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (w[:, 0] * r[:, 1] - w[:, 1] * r[:, 0]) / den
            u = (w[:, 0] * D[1] - w[:, 1] * D[0]) / den
        hit = ok & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
        if hit.any():
            m = float(np.min(t[hit]) * L)
            best = m if best is None else min(best, m)
    return best


def lengde(xy):
    return float(np.sum(np.hypot(*np.diff(xy, axis=0).T)))


def til_ll(xy):
    lo, la = TIL_LL.transform(xy[:, 0], xy[:, 1])
    return [[round(float(a), 5), round(float(b), 5)] for a, b in zip(lo, la)]


def tiles_for(z, w, s, e, n):
    def tx(lon): return int((lon + 180) / 360 * 2 ** z)
    def ty(lat): return int((1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * 2 ** z)
    return [(x, y) for x in range(tx(w), tx(e) + 1) for y in range(ty(n), ty(s) + 1)]


def tile_lonlat(z, x, y):
    n = 2 ** z
    px = (np.arange(TILE) + 0.5) / TILE
    lon = (x + px) / n * 360 - 180
    lat = np.degrees(np.arctan(np.sinh(math.pi * (1 - 2 * (y + px) / n))))
    return np.meshgrid(lon, lat)


def bilin(a, x0, y1, x, y):
    """bilineær prøve i rutenettet a (rad 0 = nord, pikselsentre), NaN utenfor"""
    fx = (x - x0) / RES - 0.5
    fy = (y1 - y) / RES - 0.5
    h, w = a.shape
    inne = (fx >= 0) & (fy >= 0) & (fx <= w - 1) & (fy <= h - 1)
    fx = np.clip(fx, 0, w - 1.001); fy = np.clip(fy, 0, h - 1.001)
    i0 = fx.astype(int); j0 = fy.astype(int); dx = fx - i0; dy = fy - j0
    v = (a[j0, i0] * (1 - dx) * (1 - dy) + a[j0, i0 + 1] * dx * (1 - dy) + a[j0 + 1, i0] * (1 - dx) * dy + a[j0 + 1, i0 + 1] * dx * dy)
    return np.where(inne, v, np.nan)


def kurvemasker(linjer_ll, z, x, y):
    """kurvene som dekningsmasker (0-1) for flisa: hele linjer (5, 10, 20 m) og prikker (2 m, anslag). Tegnes 4x større
    og skaleres ned, så kantene glattes."""
    n = TILE * OVERS
    hel = Image.new("L", (n, n), 0); prikk = Image.new("L", (n, n), 0)
    dh, dp = ImageDraw.Draw(hel), ImageDraw.Draw(prikk)
    skala = 2 ** z * TILE * OVERS
    for d, ls in linjer_ll.items():
        for ll in ls:
            X = (ll[:, 0] + 180) / 360 * skala - x * n
            Y = (1 - np.arcsinh(np.tan(np.radians(ll[:, 1]))) / math.pi) / 2 * skala - y * n
            if X.max() < -10 or Y.max() < -10 or X.min() > n + 10 or Y.min() > n + 10:
                continue
            pts = np.column_stack([X, Y])
            if d in ANSLAG:
                # prikker med fast avstand langs linja (i flispiksler), så de ikke klumper seg i tette hjørner
                r = PRIKK_R * OVERS
                for q in tett(pts, PRIKK_AVSTAND * OVERS)[::1]:
                    dp.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=255)
            else:
                dh.line([tuple(q) for q in pts], fill=255, width=int(round(LINJE_B * OVERS)), joint="curve")
    ned = lambda im: np.asarray(im.resize((TILE, TILE), Image.BOX), dtype=np.float32) / 255
    return ned(hel), ned(prikk)


def over(topp, bunn):
    """«over»-blanding med rett alfa (begge RGBA 0-255, float)"""
    ta, ba = topp[..., 3:] / 255, bunn[..., 3:].astype(np.float32) / 255
    ua = ta + ba * (1 - ta)
    with np.errstate(invalid="ignore", divide="ignore"):
        rgb = np.where(ua > 0, (topp[..., :3] * ta + bunn[..., :3] * ba * (1 - ta)) / ua, 0)
    return np.concatenate([rgb, ua * 255], axis=-1)


def tegn_flis(a, hel, prikk, tm):
    """fargen (alfa a, --data) med kurvene oppå (blekk i lys, papir i mørk), «over»-blanding med rett alfa"""
    fa = a * tm["fyll_alfa"]
    la = np.maximum(hel * tm["linje_alfa"], prikk * tm["prikk_alfa"])
    ut_a = la + fa * (1 - la)
    rgb = np.zeros((TILE, TILE, 3), np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        for k in range(3):
            c = (tm["linje"][k] * la + FARGE[k] * fa * (1 - la)) / ut_a
            rgb[..., k] = np.where(ut_a > 0, c, FARGE[k])
    q = np.round(ut_a * 63) / 63   # 64 nivåer: små PNG-er
    rgba = np.zeros((TILE, TILE, 4), np.uint8)
    rgba[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[..., 3] = (q * 255).astype(np.uint8)
    return rgba


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spot")
    ap.add_argument("--raa", required=True)
    # spots som deler en annen spots fliser (Unstad Left/Right og Søppelplassen ligger i Unstads fliser): bare konfigurasjonen
    ap.add_argument("--mappe", help="flismappa i docs/geo/terreng (standard: spoten selv)")
    ap.add_argument("--bare-konfig", action="store_true", help="skriv ingen fliser, bare BarentsWatch-punktene og merkelappene")
    o = ap.parse_args()
    spots0 = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    spots0 = spots0 if isinstance(spots0, list) else spots0["spots"]
    if (o.mappe or o.spot) in OMRAADE:
        x0, y0, x1, y1 = OMRAADE[o.mappe or o.spot]
    else:
        s0 = next(x for x in spots0 if x["id"] == (o.mappe or o.spot))
        ce, cn = (round(v) for v in TIL_UTM.transform(s0["spot"]["lon"], s0["spot"]["lat"]))
        x0, y0, x1, y1 = ce - OMRAADE_HALV, cn - OMRAADE_HALV, ce + OMRAADE_HALV, cn + OMRAADE_HALV
    pk, kurver, arealer = les(o.raa)
    # «målt …» i tegnforklaringen (S4, 24.12.2026): oppdateringsåret (app:oppdateringsdato) på dybdepunktene i området,
    # som spenn fra eldste til nyeste år. Det er Kartverkets oppdateringsdato, ikke nødvendigvis året det ble loddet.
    inne = (pk[:, 0] >= x0) & (pk[:, 0] <= x1) & (pk[:, 1] >= y0) & (pk[:, 1] <= y1)
    aar_inne = [a for a, i in zip(les.aar, inne) if i and a is not None]
    aar_telt = {str(a): aar_inne.count(a) for a in sorted(set(aar_inne))}
    maalt = None if not aar_inne else {"fra": min(aar_inne), "til": max(aar_inne)}
    px = np.arange(x0 + RES / 2, x1, RES)
    py = np.arange(y1 - RES / 2, y0, -RES)   # rad 0 = nord
    shape = (len(py), len(px))

    # sjøen: dybdearealene (ytre ring minus hull; hull som er land, dekkes ikke av noe annet areal)
    sjo = np.zeros(shape, bool)
    for _, ext, ints in arealer:
        inne = np.zeros(shape, bool)
        for r in ext:
            inne |= i_ring(r, px, py, shape)
        for r in ints:
            inne &= ~i_ring(r, px, py, shape)
        sjo |= inne

    # støttepunkter: loddskudd, kurvene (hver 20 m), kysten 0 m
    marg = 500
    def nær(xy): return (xy[:, 0] > x0 - marg) & (xy[:, 0] < x1 + marg) & (xy[:, 1] > y0 - marg) & (xy[:, 1] < y1 + marg)
    kv = [np.column_stack([tett(xy, KURVE_STEG), np.full(len(tett(xy, KURVE_STEG)), d)]) for d, xy in kurver]
    kv = np.vstack(kv); kv = kv[nær(kv)]
    kyst = []
    for mn, ext, ints in arealer:
        if mn is None or mn > 0.5:
            continue
        for r in ext + ints:
            r = tett(r, KURVE_STEG); r = r[nær(r)]
            if len(r):
                kyst.append(r)
    kyst = np.vstack(kyst)
    # avstand til nærmeste kurvepunkt, i biter (minnet)
    dmin = np.full(len(kyst), np.inf)
    for i in range(0, len(kv), 4000):
        b = kv[i:i + 4000, :2]
        dmin = np.minimum(dmin, np.min(np.hypot(kyst[:, None, 0] - b[None, :, 0], kyst[:, None, 1] - b[None, :, 1]), axis=1))
    kyst = kyst[dmin > KYST_FRA_KURVE]
    stotte = np.vstack([pk, kv, np.column_stack([kyst, np.zeros(len(kyst))])])
    # like punkter gir en ugyldig triangulering
    alle = stotte
    gx, gy = np.meshgrid(px, py)
    # punkter på rett linje (langs kurver og kysten) kan gi en ugyldig triangulering (Ramberg, 24.12.2026). Da flyttes
    # støttepunktene høyst 5 cm, tilfeldig men fast (frø 0), og trianguleringen gjøres på nytt. Bare der det trengs,
    # så Unstad og de andre er uendret; 5 cm er langt under rutenettet på 10 m.
    _, u = np.unique(np.round(alle[:, :2], 1), axis=0, return_index=True)
    stotte = alle[np.sort(u)]
    forskjovet = False
    try:
        tri = Triangulation(stotte[:, 0], stotte[:, 1])
        dyp = np.asarray(LinearTriInterpolator(tri, stotte[:, 2])(gx, gy).filled(np.nan))
    except RuntimeError:
        forskjovet = True
        rng = np.random.default_rng(0)
        xy = stotte[:, :2] + rng.uniform(-0.05, 0.05, size=(len(stotte), 2))
        tri = Triangulation(xy[:, 0], xy[:, 1])
        dyp = np.asarray(LinearTriInterpolator(tri, stotte[:, 2])(gx, gy).filled(np.nan))
    dyp = np.where(sjo, np.maximum(dyp, 0.0), np.nan)
    hull = int(np.sum(sjo & np.isnan(np.where(sjo, dyp, 0))))

    # 2 m-kurven (anslag) fra trianguleringen på rutenettet; land settes til 0 m så kurven ikke følger kysten
    z = np.where(sjo, np.nan_to_num(dyp, nan=0.0), 0.0)
    gen = contourpy.contour_generator(px, py, z)
    tall = {}
    biter = {}   # dybde -> linjebiter i UTM
    for d in ANSLAG:
        for ln in gen.lines(d):
            for b in klipp(np.asarray(ln), (x0, y0, x1, y1)):
                if lengde(b) < MIN_KURVE_M:
                    continue
                biter.setdefault(d, []).append(rdp(b, 4.0))
                tall[d] = tall.get(d, 0) + 1
    for d, xy in kurver:
        if d not in KURVER:
            continue
        for b in klipp(xy, (x0, y0, x1, y1)):
            biter.setdefault(d, []).append(rdp(b, 4.0))
            tall[d] = tall.get(d, 0) + 1

    # BarentsWatch-punktene fra spots.json, dybden som i analysen
    spots = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    spots = spots if isinstance(spots, list) else spots["spots"]
    s = next(x for x in spots if x["id"] == o.spot)
    se, sn = TIL_UTM.transform(s["spot"]["lon"], s["spot"]["lat"])
    punkter, bw = {}, []
    for felt, t in (("barentswatch_point", "idag"), ("barentswatch_point_shadow", "mulig")):
        p = s.get(felt)
        if not p:
            continue
        e, n = TIL_UTM.transform(p["lon"], p["lat"])
        d = idw(pk, e, n)
        m = float(np.hypot(e - se, n - sn))
        punkter[t] = {"felt": felt, "lat": p["lat"], "lon": p["lon"], "dybde_idw_m": None if d is None else round(d, 2),
                      "dybde_tin_m": round(float(bilin(np.nan_to_num(dyp, nan=0.0), x0, y1, np.array([e]), np.array([n]))[0]), 2),
                      "m_fra_spot": round(m)}
        # vises som «250 m ut, ca. 4 m dypt»: avstanden til nærmeste 10 m, dybden til hel meter (dataene er grove)
        bw.append({"t": t, "ll": [p["lon"], p["lat"]], "m": int(round(m, -1)), "d": None if d is None else int(round(d))})

    # merkelappene «5 m», «10 m», «20 m»: der kurvene først krysses av en linje fra spoten MERKE_DREI grader sør for
    # facing (ikke rett ut, der BarentsWatch-punktene står). Kryssingene rett ut langs facing skrives ut som kontroll
    # mot analysen (5 m ved 436 m, 10 m ved 680 m, 20 m ved 1260 m).
    langs, merker = {}, []
    for navn, b in (("facing", s["facing"]), ("merker", s["facing"] - MERKE_DREI)):
        langs[navn] = {}
        for d in ANSLAG + KURVER:
            m = kryss(biter.get(d, []), se, sn, b)
            langs[navn][str(d)] = None if m is None else round(m)
            if navn == "merker" and m is not None and d in KURVER:
                e, n = se + m * math.sin(math.radians(b)), sn + m * math.cos(math.radians(b))
                merker.append({"d": int(d), "ll": til_ll(np.array([[e, n]]))[0]})

    # kurvene i lengde/bredde én gang (tegnes inn i flisene under)
    linjer_ll = {d: [np.column_stack(TIL_LL.transform(b[:, 0], b[:, 1])) for b in bs] for d, bs in biter.items()}

    # flisene: farge og kurver bakt inn under relieffskyggen, én flis per tema (ett rasterlag i kartet, som før; se toppen)
    kant = np.minimum.reduce([gx - x0, x1 - gx, gy - y0, y1 - gy])
    tone = np.clip(kant / TONE_UT_M, 0, 1)
    trinn = np.array(TRINN_ALFA)[np.digitize(np.nan_to_num(dyp, nan=0.0), TRINN_M)]
    alfa = np.where(sjo & np.isfinite(dyp), trinn * tone, 0.0)
    lo0, la0 = TIL_LL.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    bounds = [min(lo0), min(la0), max(lo0), max(la0)]
    dybde_fliser = {(zz, x, y) for zz in ZOOM for x, y in tiles_for(zz, *bounds)}
    rot = ROOT / "docs" / "geo" / "terreng" / (o.mappe or o.spot)
    if o.bare_konfig:
        dybde_fliser = set()
    relieff = {tuple(int(v) for v in (f.parent.parent.name, f.parent.name, f.stem)): f for f in (rot / "skygge").glob("*/*/*.png")}
    mangler = sorted(dybde_fliser - set(relieff))
    kb, n_med = {}, 0
    for (zz, x, y) in ([] if o.bare_konfig else sorted(set(relieff) | dybde_fliser)):
        r = np.asarray(Image.open(relieff[(zz, x, y)]).convert("RGBA"), dtype=np.float32) if (zz, x, y) in relieff else np.zeros((TILE, TILE, 4), np.float32)
        if (zz, x, y) in dybde_fliser:
            lo, la = tile_lonlat(zz, x, y)
            ux, uy = TIL_UTM.transform(lo, la)
            a = np.nan_to_num(bilin(alfa, x0, y1, ux, uy), nan=0.0)
            hel, prikk = kurvemasker(linjer_ll, zz, x, y)
            n_med += 1
        for tema, tm in TEMA.items():
            topp = r.copy()
            topp[..., :3] *= tm["relieff_lys"]; topp[..., 3] *= tm["relieff_alfa"]
            p = rot / "relieff" / tema / str(zz) / str(x) / f"{y}.png"
            p.parent.mkdir(parents=True, exist_ok=True)
            if tema == "lys" and (zz, x, y) not in dybde_fliser:
                data = relieff[(zz, x, y)].read_bytes()   # samme bytes som skygge/: git lagrer fila én gang
            else:
                ut_rgba = over(topp, tegn_flis(a, hel, prikk, tm)) if (zz, x, y) in dybde_fliser else topp
                buf = io.BytesIO()
                Image.fromarray(np.clip(np.round(ut_rgba), 0, 255).astype(np.uint8)).save(buf, "PNG", optimize=True)
                data = buf.getvalue()
            p.write_bytes(data)
            kb[tema] = kb.get(tema, 0) + len(data)

    konfig = {"bw": bw, "merker": merker, "maalt": maalt}
    print(json.dumps({"spot": o.spot, "loddskudd": int(len(pk)), "kurvepunkter": int(len(kv)), "kystpunkter_0m": int(len(kyst)),
                      "stottepunkter": int(len(stotte)), "forskjovet": forskjovet, "oppdateringsaar": aar_telt, "sjo_celler": int(sjo.sum()), "sjo_uten_dybde": hull,
                      "dybde_maks_m": round(float(np.nanmax(dyp)), 1), "kurvebiter": {str(k): v for k, v in sorted(tall.items())},
                      "relieff_fliser_per_tema": len(set(relieff) | dybde_fliser), "med_dybde": n_med, "uten_relieff_fra_for": len(mangler),
                      "kB": {k: round(v / 1024) for k, v in kb.items()}, "dybdeomraade": [round(v, 4) for v in bounds], "punkter": punkter, "kryssinger_m": langs,
                      "terreng3d_js_dybde": konfig}, ensure_ascii=False))


if __name__ == "__main__":
    main()
