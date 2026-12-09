"""Prototype (proto/unstad-ww3-hoyde, svar.md 09.12.2026 kl. 21.30 oppgave 6): WW3-høydemodellen for Unstad mot fasiten.

To deler:
  python3 fetcher/ww3_hoyde_rapport.py bygg     samler inndata for fasittimene i data/ww3/hoyde_proto/unstad_fasit_inndata.json
                                                (ekte varseltimer fra privat/kontor/observasjoner/unstad-lag-2026-12-09/,
                                                test 38 og 44 i test_rating.py, og data/backtest/inputs/ for 9.12 og 10.12)
  python3 fetcher/ww3_hoyde_rapport.py          kalibrerer k og skriver tabellen (main mot WW3-modellen) til stdout

WW3-tallene ligger i data/ww3/hoyde_proto/unstad_fasit.json (fetcher/ww3_hoyde_fasit.py). Ratingen på main røres ikke:
bryteren rating.WW3_HEIGHT_SPOTS står av, og settes bare inni denne fila.
"""
import ast
import gzip
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch  # noqa: E402
import rating  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PROTO = ROOT / "data" / "ww3" / "hoyde_proto"
INNDATA = PROTO / "unstad_fasit_inndata.json"
WW3 = PROTO / "unstad_fasit.json"
PRIVAT = Path("/Users/theodorlund/nordsurf/privat/kontor/observasjoner/unstad-lag-2026-12-09")

# Fasitpostene (svar.md 21.30 punkt 4). obs_m = surfehøyden som ble sagt (SIZE_M-skalaen i appen, samme som surf_height),
# None når ingen størrelse er sagt. kal = brukes i kalibreringen av k.
POSTER = [
    dict(id="26.09", timer=["2026-09-26T12", "2026-09-26T13"], obs="4★, over hodet til nesten dobbelt, tønner", stj=(4, 4), obs_m=2.4, spenn=(2.4, 3.6), kal=True),
    dict(id="27.09", timer=["2026-09-27T06", "2026-09-27T07", "2026-09-27T08"], obs="«Offshore and big» (minst 2★)", stj=(2, 5), obs_m=None, spenn=None, kal=False),
    dict(id="28.09 morgen", timer=["2026-09-28T05", "2026-09-28T06", "2026-09-28T07", "2026-09-28T08"], obs="«Decent morning», bryst til hode, ca. 3★ (usikker dato)", stj=(2, 4), obs_m=1.55, spenn=(1.3, 1.8), kal=True),
    dict(id="28.09 13-14Z", timer=["2026-09-28T13", "2026-09-28T14"], obs="SV 13-14 m/s, kast 23-24: skal IKKE løftes", stj=(0, 1), obs_m=None, spenn=None, kal=False),
    dict(id="03.10", timer=["2026-10-03T09", "2026-10-03T10", "2026-10-03T11", "2026-10-03T12"], obs="«Safe to say it's firing», 4-5★", stj=(3, 5), obs_m=None, spenn=None, kal=False),
    dict(id="05.10", timer=["2026-10-05T08", "2026-10-05T09"], obs="4-5★, over hodet (ca. 08:45Z)", stj=(4, 5), obs_m=2.4, spenn=(1.8, 3.6), kal=True),
    dict(id="21.11", timer=["2026-11-21T11", "2026-11-21T12", "2026-11-21T13"], obs="ca. 3★, litt under hodehøyt, rent", stj=(2, 4), obs_m=1.6, spenn=(1.3, 1.8), kal=False),  # nordsvell 359°: vinduet stenger ved 337° (oppgave 7), ikke med i k
    dict(id="22.11", timer=["2026-11-22T12"], obs="surfbart, linjer (minst 1★)", stj=(1, 5), obs_m=None, spenn=None, kal=False),
    dict(id="2.12", timer=["2026-12-02T09", "2026-12-02T10"], obs="3★ var riktig", stj=(3, 3), obs_m=None, spenn=None, kal=False),
    dict(id="3.12", timer=[f"2026-12-03T{h:02d}" for h in range(8, 14)], obs="blåst ut (0-1★)", stj=(0, 1), obs_m=None, spenn=None, kal=False),
    dict(id="5.12", timer=[f"2026-12-05T{h:02d}" for h in range(8, 14)], obs="blåst ut (0-1★)", stj=(0, 1), obs_m=None, spenn=None, kal=False),
    dict(id="6.12", timer=[f"2026-12-06T{h:02d}" for h in range(8, 14)], obs="blåst ut (0-1★)", stj=(0, 1), obs_m=None, spenn=None, kal=False),
    dict(id="7.12", timer=[f"2026-12-07T{h:02d}" for h in range(8, 14)], obs="blåst ut (0-1★)", stj=(0, 1), obs_m=None, spenn=None, kal=False),
    dict(id="9.12", timer=["2026-12-09T10", "2026-12-09T11", "2026-12-09T12"], obs="1★, ganske greit, lukker seg (Surfline 14Z: Poor, 1,2-1,8 m)", stj=(1, 1), obs_m=None, spenn=None, kal=False, surfline=(1.2, 1.8)),
    dict(id="9.12 14Z (Surfline)", timer=["2026-12-09T14"], obs="Surfline Poor 1,2-1,8 m (modell, aldri fasit)", stj=None, obs_m=None, spenn=None, kal=False, surfline=(1.2, 1.8)),
    dict(id="10.12 (varsel)", timer=[f"2026-12-10T{h:02d}" for h in range(8, 16)], obs="ingen fasit ennå (R6)", stj=None, obs_m=None, spenn=None, kal=False),
]


def _test_dict(src, name):
    """Et dict-literal på toppnivå i test_rating.py (H38, H44), uten å kjøre testfila."""
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise KeyError(name)


def bygg():
    timer = {}
    for f in ("ekte_sept.json", "ekte_okt.json"):
        for r in json.loads((PRIVAT / f).read_text(encoding="utf-8"))["timer"]:
            timer[r["t"][:13]] = {"kilde": f"{f} (kjøring {r['kjoring_generert'][:16]}, commit {r['commit']})", "hour": r["inndata"]}
    src = (ROOT / "fetcher" / "test_rating.py").read_text(encoding="utf-8")
    for k, h in _test_dict(src, "H38").items():
        timer[h["t"][:13]] = {"kilde": "test_rating.py H38 (varselet samme dag kl. 02Z)", "hour": {x: v for x, v in h.items() if x != "t"}}
    for k, h in _test_dict(src, "H44").items():
        timer[h["t"][:13]] = {"kilde": "test_rating.py H44 (varselet 21.11 kl. 11Z)", "hour": {x: v for x, v in h.items() if x != "t"}}
    for fil, dag in (("2026-12-09T02.json.gz", "2026-12-09"), ("2026-12-09T14.json.gz", "2026-12-10")):
        d = json.load(gzip.open(ROOT / "data" / "backtest" / "inputs" / fil))
        for t, h in d["spots"]["unstad"].items():
            if t.startswith(dag):
                timer[t[:13]] = {"kilde": f"data/backtest/inputs/{fil}", "hour": h}
    trengs = {t for p in POSTER for t in p["timer"]}
    ut = {t: timer[t] for t in sorted(trengs) if t in timer}
    mangler = sorted(trengs - set(ut))
    PROTO.mkdir(parents=True, exist_ok=True)
    INNDATA.write_text(json.dumps({"_kilde": __doc__.split("\n")[0], "mangler": mangler, "timer": ut}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"skrev {INNDATA} ({len(ut)} timer, mangler {mangler})")


def unstad_spot():
    """Unstad slik produksjonen setter den opp for en kjøring (som U44 i test_rating.py): eksponering fra
    data/exposure_baseline.json, transfer 0,6, surf_factor 1,45 (prior)."""
    cfg = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    spot = json.loads(json.dumps(next(s for s in cfg["spots"] if s["id"] == "unstad")))
    base = json.loads((ROOT / "data" / "exposure_baseline.json").read_text(encoding="utf-8"))
    spot["exposure_smoothed"], spot["exposure_raw"], _ = fetch.resolve_exposure(spot, base, "Unstad")
    spot["exposure_distance_km"], spot["exposure_width_km"] = fetch.resolve_obstacle_geometry(spot, base)
    spot["transfer"], spot["surf_factor"], spot["surf_factor_source"] = 0.6, 1.45, "prior"
    return spot


def ww3_felt(w):
    return {k: w.get(k) for k in ("phs0", "ptp0", "pdir0", "phs1", "ptp1", "pdir1")}


def last():
    inn = json.loads(INNDATA.read_text(encoding="utf-8"))["timer"]
    ww3 = json.loads(WW3.read_text(encoding="utf-8"))["hours"] if WW3.exists() else {}
    return inn, {k[:13]: v for k, v in ww3.items()}


def rate_begge(hour, w, spot, k=None):
    """(main, ww3-modellen) for én time. WW3-modellen bare når timen har WW3-tall."""
    gammel_spots, gammel_k = rating.WW3_HEIGHT_SPOTS, rating.WW3_HEIGHT_K
    main = rating.rate(dict(hour), spot)
    if w is None:
        return main, None
    try:
        rating.WW3_HEIGHT_SPOTS = frozenset({"unstad"})
        if k is not None:
            rating.WW3_HEIGHT_K = k
        ny = rating.rate(dict(hour, ww3=ww3_felt(w)), spot)
    finally:
        rating.WW3_HEIGHT_SPOTS, rating.WW3_HEIGHT_K = gammel_spots, gammel_k
    return main, ny


def hb_tot(w, spot, kombinasjon="energi"):
    """Samlet Hb (uten k) for én WW3-time. kombinasjon «energi» = √ΣHb_i² (modellen), «sum» = ΣHb_i,
    «felles» = KG på √Σ(e·H)² med energivektet T (alternativ, bare til sammenligning)."""
    systems = rating.ww3_systems({"ww3": ww3_felt(w)})
    for s in systems:
        s["e"] = rating.exposure(s["dir"], spot, s["t"])
        s["hb"] = rating.breaking_height(s["h"] * s["e"], s["t"]) or 0.0
    if not systems:
        return None
    if kombinasjon == "energi":
        return math.sqrt(sum(s["hb"] ** 2 for s in systems))
    if kombinasjon == "sum":
        return sum(s["hb"] for s in systems)
    e2 = [(s["h"] * s["e"]) ** 2 for s in systems]
    if sum(e2) <= 0:
        return 0.0
    t = sum(x * s["t"] for x, s in zip(e2, systems)) / sum(e2)
    return rating.breaking_height(math.sqrt(sum(e2)), t)


def kalibrer(inn, ww3, spot, kombinasjon="energi"):
    """k = exp(snittet av ln(obs / Hb)) over postene med sagt størrelse, ett tall per post (snitt over timene)."""
    ln, per_post = [], {}
    for p in POSTER:
        if not p["kal"]:
            continue
        hbs = [hb_tot(ww3[t], spot, kombinasjon) for t in p["timer"] if t in ww3]
        hbs = [x for x in hbs if x]
        if not hbs:
            continue
        hb = sum(hbs) / len(hbs)
        per_post[p["id"]] = (hb, p["obs_m"] / hb)
        ln.append(math.log(p["obs_m"] / hb))
    if not ln:
        return None, per_post, None
    k = math.exp(sum(ln) / len(ln))
    sd = math.sqrt(sum((x - math.log(k)) ** 2 for x in ln) / (len(ln) - 1)) if len(ln) > 1 else None
    return k, per_post, sd


def main():
    inn, ww3 = last()
    spot = unstad_spot()
    for komb in ("energi", "sum", "felles"):
        k, per, sd = kalibrer(inn, ww3, spot, komb)
        print(f"kombinasjon {komb}: k = {k and round(k, 3)}, spredning (sd ln) {sd and round(sd, 3)}; per post: "
              + ", ".join(f"{i} Hb {hb:.2f} k {kk:.2f}" for i, (hb, kk) in per.items()))
    k, per, sd = kalibrer(inn, ww3, spot)
    print(f"\nk brukt i tabellen: {rating.WW3_HEIGHT_K} (kalibrert {k and round(k, 3)})\n")
    print("| post | time | observert | main ★ / m | WW3 ★ / m | WW3 systemer (H/Tp/dir → e) |")
    print("|---|---|---|---|---|---|")
    for p in POSTER:
        for t in p["timer"]:
            if t not in inn:
                print(f"| {p['id']} | {t[5:]}Z | {p['obs']} | mangler inndata | | |")
                continue
            w = ww3.get(t)
            m, n = rate_begge(inn[t]["hour"], w, spot)
            sys_txt = _sys_txt(w, spot)
            ny = "–" if n is None else f"{n['stars']} / {n['surf_height']}"
            print(f"| {p['id']} | {t[5:]}Z | {p['obs']} | {m['stars']} / {m['surf_height']} ({m.get('low_reason')}) | {ny}{'' if n is None else ' (' + str(n.get('low_reason')) + ')'} | {sys_txt} |")


def _sys_txt(w, spot):
    if w is None:
        return "mangler WW3"
    out = []
    for s in rating.ww3_systems({"ww3": ww3_felt(w)}):
        e = rating.exposure(s["dir"], spot, s["t"])
        out.append(f"{'vs' if s['part'] == '0' else 'sv'} {s['h']:.2f}/{s['tp']:.1f}/{s['dir']:.0f}→{e:.2f}")
    return "; ".join(out)


if __name__ == "__main__":
    if sys.argv[1:] == ["bygg"]:
        bygg()
    else:
        main()
