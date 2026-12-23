"""Kystlinja til kartet øverst på mobil-Hjem (Theodor 02.12.2026 kl. 15.45 og 16.10, designfase 4): Kartverkets kyst,
forenklet til målestokken kartet faktisk vises i, som én statisk fil: docs/geo/hjemkart.json.

Kilde: Kartverkets topografiske kart («topo», WMTS på cache.kartverket.no - samme tjeneste appen allerede bruker på
Utforsk), CC BY 4.0. Bare oversiktsnivåene (zoom 7 til 10, N250/N500/N1000-kartene), aldri zoom 12 eller mer (Geovekst/
Norge i bilder skal ikke kopieres). Flisene lastes ned én gang og ligger i privat/geodata/kartverket_topo/ (aldri i git).
Ingen ny tjeneste. Kreditering i appen: «Kart: © Kartverket (bearbeidet)» - CC BY 4.0 krever at endringer opplyses:
havet er skilt fra landet etter fargen i flisene, gjort om til linjer og forenklet.

Hvordan: hver flis deles i sjø (Kartverkets havfarge, RGB 224/254/254, og gjennomsiktig utenfor kartet), land (lyse farger) og blekk (tekst, veier,
grenser, kystlinja selv). Blekket får fargen til flertallet av naboene (tekst ute på sjøen blir sjø, tekst på land blir
land). Maska glattes (to ganger 3 x 3 snitt, mot trappetrinn langs pikslene) og gjøres om til polygoner (contourpy), forenkles med en toleranse på en halv skjermpiksel i
utsnittet, og små øyer og vann under ca. to skjermpiksler tas bort. Innsjøer under ca. 10 km² fylles som land (de sier ingenting på Hjem og veier mest i fila).

Tre nivåer: et nærbilde på zoom 10 rundt hver spot (utsnittet for én spot), et oversiktslag (zoom 7, ca. 440 m per piksel i nord) over alle offentlige spots, og et detaljlag per region
(zoom 8-10 etter hvor stort utsnittet er) i rammen kartet på Hjem viser regionen i. Oversikten fyller bare utenfor
detaljrammene, så kysten aldri står dobbelt. Rammen per region regnes med samme regel som docs/js/hjemkart.js (utsnitt())
for telefonbreddene 320-430 px. Hemmelige spots er aldri med: verken som punkt eller som ramme.

Koordinater: Web Mercator i piksler på zoom 10 (256 px fliser), minus `origo`, heltall. Fila: {kilde, lisens, origo:[x,y],
z: 10, rammer: {region: [x0,y0,x1,y1]}, d: «SVG-sti for alt land»}.

Kjør: python3 tools/lag_hjemkart.py   (laster ned det som mangler, høyst noen hundre fliser, med frist på hvert kall)"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import contourpy
import numpy as np
import shapely
from PIL import Image
from shapely.geometry import Polygon, box

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "geo" / "hjemkart.json"
CACHE = ROOT.parent.parent / "privat" / "geodata" / "kartverket_topo" if (ROOT.parent.name == ".worktrees") else ROOT / "privat" / "geodata" / "kartverket_topo"
URL = "https://cache.kartverket.no/v1/wmts/1.0.0/topo/default/webmercator/{z}/{y}/{x}.png"
Z = 10                       # koordinatnivået i fila
OVERSIKT_Z = 7
HAV = np.array([224, 254, 254])
# speiler docs/js/hjemkart.js
MIN_KM, MARG_X, MARG_Y = 50, 70, 30
BREDDER, HOYDE = (320, 390, 430), (150, 200)   # telefonbredder; bredere skjermer (nettbrett) får oversiktslaget utenfor rammen


def merc(lat, lon, z=Z):
    n = 256 * 2 ** z
    return (lon + 180) / 360 * n, (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n


def m_per_px(lat, z=Z):
    return 40075016.686 * math.cos(math.radians(lat)) / (256 * 2 ** z)


def utsnitt(pts, W, H):
    """[x0, y0, bredde, høyde] i z10-piksler - samme regel som utsnitt() i docs/js/hjemkart.js"""
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    lat = sum(p[2] for p in pts) / len(pts)
    sx, sy = max(xs) - min(xs), max(ys) - min(ys)
    bw = max(MIN_KM * 1000 / m_per_px(lat), sx * W / (W - 2 * MARG_X), sy * H / (H - 2 * MARG_Y) * W / H)
    bh = bw * H / W
    return [(max(xs) + min(xs)) / 2 - bw / 2, (max(ys) + min(ys)) / 2 - bh / 2, bw, bh]


def flis(z, x, y):
    f = CACHE / str(z) / str(x) / f"{y}.png"
    if not f.exists():
        f.parent.mkdir(parents=True, exist_ok=True)
        for forsok in range(3):
            r = subprocess.run(["curl", "-sf", "-m", "20", "-A", "nordsurf-hjemkart (tools/lag_hjemkart.py)", "-o", str(f), URL.format(z=z, x=x, y=y)])
            if r.returncode == 0 and f.stat().st_size > 0:
                break
            time.sleep(1 + forsok)
        else:
            sys.exit(f"kunne ikke hente flis {z}/{x}/{y}")
        time.sleep(0.05)
    rgba = np.asarray(Image.open(f).convert("RGBA"), dtype=np.int16)
    rgb = rgba[:, :, :3].copy()
    rgb[rgba[:, :, 3] < 128] = HAV          # gjennomsiktig = utenfor Kartverkets kart, ute i havet
    return rgb


def maske(z, x0, y0, x1, y1):
    """land = 1, sjø = 0 for flisene x0..x1, y0..y1 (inklusive)"""
    rad = [np.concatenate([flis(z, x, y) for x in range(x0, x1 + 1)], axis=1) for y in range(y0, y1 + 1)]
    rgb = np.concatenate(rad, axis=0)
    hav = np.abs(rgb - HAV).sum(axis=2) <= 18
    lys = rgb.min(axis=2) >= 150
    land = lys & ~hav & (rgb[:, :, 2] <= rgb[:, :, 0] + 10)   # landfargene er gule, grønne, oransje og hvite; blått og lilla er blekk (grenser)
    ukjent = ~(hav | land)
    for _ in range(12):           # blekket får flertallets farge, utenfra og inn
        if not ukjent.any():
            break
        ph, pl = np.pad(hav, 1), np.pad(land, 1)
        nh = sum(ph[1 + dy:ph.shape[0] - 1 + dy, 1 + dx:ph.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        nl = sum(pl[1 + dy:pl.shape[0] - 1 + dy, 1 + dx:pl.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx)
        bli_hav = ukjent & (nh > nl) & (nh > 0)
        bli_land = ukjent & (nl >= nh) & (nl > 0)
        hav |= bli_hav; land |= bli_land; ukjent &= ~(bli_hav | bli_land)
    return (~hav).astype(np.float64)


def land_i(z, ramme, tol, min_areal):
    """land som shapely-geometri i z10-piksler innenfor ramme [x0, y0, x1, y1] (z10-piksler)"""
    f = 2 ** (Z - z)
    tx0, ty0 = int(ramme[0] / f // 256), int(ramme[1] / f // 256)
    tx1, ty1 = int(ramme[2] / f // 256), int(ramme[3] / f // 256)
    m = maske(z, tx0, ty0, tx1, ty1)
    # myk kant før linjene trekkes: ellers blir kysten trappetrinn langs pikslene
    for _ in range(2):
        p_ = np.pad(m, 1, mode="edge")
        m = sum(p_[1 + dy:p_.shape[0] - 1 + dy, 1 + dx:p_.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)) / 9
    m = np.pad(m, 1, mode="edge")
    gen = contourpy.contour_generator(z=m, fill_type=contourpy.FillType.OuterOffset)
    polys = []
    for pts_, offs in zip(*gen.filled(0.5, 1.5)):
        ringer = [pts_[offs[i]:offs[i + 1]] for i in range(len(offs) - 1)]
        def til(r):
            return [((tx0 * 256 + px - 1) * f, (ty0 * 256 + py - 1) * f) for px, py in r]   # pikselsentrum, padding 1
        p = Polygon(til(ringer[0]), [til(r) for r in ringer[1:] if abs(Polygon(til(r)).area) >= min_areal])
        if p.area >= min_areal:
            polys.append(p.buffer(0))
    g = shapely.union_all(polys)
    # tynne striper (stiplede grenser og leder ute på sjøen som ble land) under ca. én skjermpiksel tas bort
    g = g.buffer(-tol, join_style="mitre").buffer(tol, join_style="mitre")
    g = g.intersection(box(*ramme))
    return g.simplify(tol, preserve_topology=True)


def sti(g, origo):
    ox, oy = origo
    deler = []
    for p in getattr(g, "geoms", [g]):
        if p.is_empty or p.geom_type != "Polygon":
            continue
        for r in [p.exterior, *p.interiors]:
            c = [(round(x - ox), round(y - oy)) for x, y in r.coords[:-1]]
            c = [q for i, q in enumerate(c) if i == 0 or q != c[i - 1]]
            if len(c) >= 3:
                deler.append("M" + " ".join(f"{x} {y}" for x, y in c) + "Z")
    return "".join(deler)


def publisert(s):
    """Spots som kommer på kartet: ikke hemmelige og ikke slått av (enabled: false) - de publiseres ikke ellers heller,
    og et nærbilde rundt dem ville røpe omtrent hvor de er (feiljegeren 07.12.2026). test_display_only.py holder fila i takt.
    Bevisst `enabled` og IKKE fetch.aktiv() (vis_fra): test_docs_cache.py kjøres før hver «Hent varsel» og krever at fila følger
    spots.json. Med aktiv() ville den feilet første kjøring på vis_fra-datoen og stoppet henteren til noen kjørte dette
    skriptet. Kystlinja rundt spots med vis_fra ligger derfor klar i fila før datoen; spotene selv vises ikke før de er i varselet."""
    return bool(s.get("spot")) and s.get("status") != "hemmelig" and s.get("enabled", True) is not False


def main():
    d = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    spots = [s for s in d["spots"] if publisert(s)]
    per = {}
    for s in spots:
        x, y = merc(s["spot"]["lat"], s["spot"]["lon"])
        per.setdefault(s.get("region") or s.get("area"), []).append((x, y, s["spot"]["lat"]))
    rammer, detalj = {}, []
    for reg, pts in per.items():
        u = [utsnitt(pts, W, H) for W in BREDDER for H in HOYDE]
        x0, y0 = min(a[0] for a in u), min(a[1] for a in u)
        x1, y1 = max(a[0] + a[2] for a in u), max(a[1] + a[3] for a in u)
        mx, my = (x1 - x0) * 0.08, (y1 - y0) * 0.08
        r = [x0 - mx, y0 - my, x1 + mx, y1 + my]
        # skjermpikselen i det minste utsnittet (390 px bredt): detaljnivået og toleransen følger den
        lat = sum(p[2] for p in pts) / len(pts)
        skjerm_px = utsnitt(pts, 390, 200)[2] / 390          # z10-piksler per skjermpiksel
        z = max(8, min(Z, Z - int(math.floor(math.log2(max(1.0, skjerm_px / 1.5))))))
        print(f"{reg}: {len(pts)} spots, ramme {round((r[2]-r[0]) * m_per_px(lat) / 1000)} x {round((r[3]-r[1]) * m_per_px(lat) / 1000)} km, zoom {z}, "
              f"{round(skjerm_px * m_per_px(lat))} m per skjermpiksel", flush=True)
        g = land_i(z, r, tol=skjerm_px / 2, min_areal=(skjerm_px * 1.5) ** 2)
        rammer[reg] = [round(v) for v in r]
        detalj.append((box(*r), g))
    # nærbildet rundt hver spot (utsnittet for én spot, 50 km bredt: favoritter, eller spotene nær startstedet) på zoom 10,
    # så kysten ikke blir grovere enn målestokken når kartet viser få spots
    naer = []
    for pts in per.values():
        for p in pts:
            u = [utsnitt([p], W, H) for W in BREDDER for H in HOYDE]
            x0, y0 = min(a[0] for a in u), min(a[1] for a in u)
            x1, y1 = max(a[0] + a[2] for a in u), max(a[1] + a[3] for a in u)
            mx, my = (x1 - x0) * 0.1, (y1 - y0) * 0.1
            naer.append(box(x0 - mx, y0 - my, x1 + mx, y1 + my))
    naer_omr = shapely.union_all(naer)
    skjerm_n = utsnitt([next(iter(per.values()))[0]], 390, 200)[2] / 390
    print(f"nærbilder: {len(naer)} spots, zoom {Z}", flush=True)
    naer_land = shapely.union_all([land_i(Z, list(b.bounds), tol=skjerm_n / 2, min_areal=(skjerm_n * 1.5) ** 2) for b in naer]).intersection(naer_omr)
    detalj = [(b, g.difference(naer_omr)) for b, g in detalj] + [(naer_omr, naer_land)]
    # oversikten over alle spots (flere regioner i samme utsnitt, f.eks. favoritter i Troms og Lofoten)
    xs, ys = [p[0] for v in per.values() for p in v], [p[1] for v in per.values() for p in v]
    lat_n = 69.0
    km = 1000 / m_per_px(lat_n)
    ov = [min(xs) - 150 * km, min(ys) - 90 * km, max(xs) + 150 * km, max(ys) + 90 * km]
    ovpx = 2 ** (Z - OVERSIKT_Z)
    print(f"oversikt: zoom {OVERSIKT_Z}", flush=True)
    og = land_i(OVERSIKT_Z, ov, tol=ovpx * 0.9, min_areal=(ovpx * 2.5) ** 2)
    rammeunion = shapely.union_all([b for b, _ in detalj])
    alt = shapely.union_all([og.difference(rammeunion)] + [g for _, g in detalj])
    # innsjøer (vann helt omsluttet av land) under ca. 10 km² tas bort: de sier ingenting på Hjem og veier mest i fila
    sjo_min = 10e6 / m_per_px(lat_n) ** 2
    alt = shapely.union_all([Polygon(p.exterior, [r for r in p.interiors if Polygon(r).area >= sjo_min])
                             for p in getattr(alt, "geoms", [alt]) if p.geom_type == "Polygon"])
    origo = (math.floor(ov[0]), math.floor(ov[1]))
    out = {"kilde": "Kartverket, topografisk kart (WMTS topo, zoom 7-10), bearbeidet: hav og land skilt etter farge og forenklet",
           "lisens": "CC BY 4.0", "laget": time.strftime("%Y-%m-%d"), "z": Z,
           "spots": sorted(s["id"] for s in spots), "origo": list(origo),
           "ramme": [round(v - o) for v, o in zip(ov, (*origo, *origo))],
           "rammer": {k: [round(v - o) for v, o in zip(r, (*origo, *origo))] for k, r in rammer.items()}, "d": sti(alt, origo)}
    OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"skrev {OUT.relative_to(ROOT)}: {OUT.stat().st_size / 1024:.0f} KB, {out['d'].count('M')} ringer")


if __name__ == "__main__":
    main()
