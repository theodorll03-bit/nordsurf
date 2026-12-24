"""F3/F4/F5 før/etter (sources.ZERO_AS_MISSING, 24.12.2026): bryteren PÅ spilt mot inndata-bildene i
data/backtest/inputs/ (de 9 bildene 16.-23.12: 16.-23.12 kl. 02Z og 21.12 kl. 11Z). Bare lesing, skriver ingenting.

Bildene er timene slik fetch.py bygde dem (etter kildene), så bryteren spilles på timenivå:
  F3  svell ute (swell_model gfs/standard) med periode 0 eller None: arkivet har ikke standardmodellens svell, så to
      grenser - TF (total_fallback: totalhøyde × SWELL_SHARE_FALLBACK_ESTIMATE, retning/periode fra totalen) og
      NONE (svell ute mangler). Sekundærsvell med periode 0/None fjernes (hele trippelen).
  F4  en ekte BarentsWatch-modelltime (bw_interpolated False) med 0,0 m og periode høyst 1,2 s blir borte. Timene
      som er interpolert mot en slik modelltime mister også BarentsWatch (bw_interpolate fyller ikke over hullet).
  F5  en ekte modelltime med bw_period 0 får periode None; interpolerte nabotimer får periode None.
  bw_period_real_max_3h regnes på nytt fra modelltimene som står igjen. 150 m-punktet og skyggepunktet (bare visning)
  er ikke spilt.
Læringen: calibrate.bw_pairs_for_run() og exposure_learn.exposure_pairs_for_run() før og etter, per spot.

Bruk: python3 tools/null_som_mangler_tabell.py [ROT]   (ROT = repoet, standard: mappa over tools/)"""
import sys, json, gzip, copy, collections, datetime as dt
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
import backtest, rating, fetch, calibrate, exposure_learn  # noqa: E402

STAMPS = ["2026-12-16T02", "2026-12-17T02", "2026-12-18T02", "2026-12-19T02", "2026-12-20T02",
          "2026-12-21T02", "2026-12-21T11", "2026-12-22T02", "2026-12-23T02"]
BW_KEYS = ("bw_height", "bw_dir", "bw_period", "bw_height_max", "bw_interpolated", "bw_period_real_max_3h",
           "bw_source", "bw_file_source", "bw_dir_raw")
SEC = ("secondary_swell_height", "secondary_swell_dir", "secondary_swell_period")


def T(k):
    return dt.datetime.fromisoformat(k.replace("Z", "+00:00"))


def K(d):
    return d.strftime("%Y-%m-%dT%H:00Z")


def bw_on(hours):
    """F4/F5 på timenivå. Returnerer (nye timer, antall F4-modelltimer, F4-timer i alt, F5-timer)."""
    raw = {t: h for t, h in hours.items() if h.get("bw_height") is not None and h.get("bw_interpolated") is False}
    gone = {t for t, h in raw.items() if h["bw_height"] == 0 and h.get("bw_period") is not None and h["bw_period"] <= 1.2 + 1e-9}
    p0 = {t for t, h in raw.items() if t not in gone and h.get("bw_period") == 0}
    out = {t: dict(h) for t, h in hours.items()}
    n4 = n5 = 0
    for t, h in out.items():
        if h.get("bw_height") is None:
            continue
        if h.get("bw_interpolated") is False:
            nb = {t}
        else:  # nærmeste modelltimer før og etter (høyst 3 t)
            nb = set()
            for s in (1, 2):
                if K(T(t) - dt.timedelta(hours=s)) in raw: nb.add(K(T(t) - dt.timedelta(hours=s))); break
            for s in (1, 2):
                if K(T(t) + dt.timedelta(hours=s)) in raw: nb.add(K(T(t) + dt.timedelta(hours=s))); break
        if nb & gone:
            for k in BW_KEYS: h[k] = None
            n4 += 1
        elif nb & p0:
            h["bw_period"] = None; n5 += 1
    left = {t: out[t] for t in raw if t not in gone}
    for t, h in out.items():
        if h.get("bw_height") is None:
            continue
        ps = [left[K(T(t) + dt.timedelta(hours=s))]["bw_period"] for s in range(-3, 4)
              if K(T(t) + dt.timedelta(hours=s)) in left and left[K(T(t) + dt.timedelta(hours=s))].get("bw_period") not in (None, 0)]
        h["bw_period_real_max_3h"] = max(ps) if ps else None
    return out, len(gone), n4, n5


def f3_on(h, bound):
    v = dict(h)
    if "secondary_swell_height" in v and v.get("secondary_swell_period") in (None, 0) and v.get("secondary_swell_height") not in (None, 0):
        for k in SEC: v[k] = None
    if v.get("swell_model") in ("gfs", "standard") and v.get("period") in (None, 0):
        if bound == "TF" and v.get("total_height_offshore") and v.get("total_period_offshore"):
            v.update(swell_model="total_fallback", swell_offshore=v["total_height_offshore"] * fetch.SWELL_SHARE_FALLBACK_ESTIMATE,
                     dir_offshore=v.get("total_dir_offshore"), period=v.get("total_period_offshore"), peak_period=None)
        else:
            v.update(swell_model=None, swell_offshore=None, dir_offshore=None, period=None, peak_period=None)
    return v


def f3_hit(h):
    return ((h.get("swell_model") in ("gfs", "standard") and h.get("period") in (None, 0))
            or (h.get("secondary_swell_height") not in (None, 0) and h.get("secondary_swell_period") in (None, 0)))


def main():
    spots = backtest.load_spots()
    exp = json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8"))
    bwc = json.loads(backtest.BW_CALIB.read_text(encoding="utf-8"))
    el = json.loads(fetch.EXPOSURE_LEARNED.read_text(encoding="utf-8")) if fetch.EXPOSURE_LEARNED.exists() else {}
    prep = {}
    stars = collections.defaultdict(collections.Counter)
    tot = collections.Counter()
    pairs = collections.defaultdict(collections.Counter)
    rows = []
    for stamp in STAMPS:
        path = ROOT / "data" / "backtest" / "inputs" / f"{stamp}.json.gz"
        d = json.load(gzip.open(path))
        for sid, hours in d["spots"].items():
            if sid not in spots:
                continue
            if sid not in prep:
                prep[sid] = backtest.prepare_spot(sid, spots, exp, bwc, exposure_learned=el)
            sp = prep[sid]
            hours = {t: {**h, "t": t} for t, h in hours.items()}
            new, g4, n4, n5 = bw_on(hours)
            tot["F4_modelltimer"] += g4; tot["F4_timer"] += n4; tot["F5_timer"] += n5
            before, after = [], {"TF": [], "NONE": []}
            for t in sorted(hours):
                h0 = hours[t]
                r0 = rating.rate(copy.deepcopy(h0), sp)
                before.append({**h0, **r0})
                hit3 = f3_hit(h0)
                tot["F3_timer"] += hit3
                touched = hit3 or new[t] != h0
                for b in ("TF", "NONE"):
                    v = f3_on(new[t], b)
                    r1 = rating.rate(copy.deepcopy(v), sp) if touched else r0
                    after[b].append({**v, **r1})
                    if r1["stars"] != r0["stars"]:
                        dlt = r1["stars"] - r0["stars"]
                        stars[(sid, b)][f"{dlt:+d}"] += 1
                        if h0.get("daylight"): stars[(sid, b)]["dagslys"] += 1
                        rows.append((b, stamp, sid, t, "F3" if hit3 else "F4/F5", r0["stars"], r1["stars"],
                                     r0.get("height_source"), r1.get("height_source"), r0.get("surf_height"), r1.get("surf_height"),
                                     h0.get("daylight")))
            for lab, hs in (("før", before), ("etter", after["TF"])):
                bp = calibrate.bw_pairs_for_run(hs, stamp, sp)
                ep = exposure_learn.exposure_pairs_for_run(hs, stamp, sp)
                pairs[sid][f"bw_{lab}"] += len(bp); pairs[sid][f"bw0_{lab}"] += sum(p["ratio"] == 0 for p in bp)
                pairs[sid][f"exp_{lab}"] += len(ep); pairs[sid][f"exp0_{lab}"] += sum(p["ratio"] == 0 for p in ep)
    print("Berørte timer:", dict(tot))
    print("\nStjerneendringer per spot (grense TF / NONE for F3; F4/F5 er like i begge):")
    for (sid, b), c in sorted(stars.items()):
        print(f"  {sid:22s} {b:4s} {dict(c)}")
    if not stars:
        print("  ingen")
    print("\nTimer med endrede stjerner:")
    for r in rows:
        print("  ", r)
    print("\nLæringspar (sum over de 9 bildene, uten dedup; 0 = par med forhold 0,0):")
    print("  spot                    bw før/etter (0-par)       eksponering før/etter (0-par)")
    for sid, c in sorted(pairs.items()):
        if c["bw_før"] != c["bw_etter"] or c["exp_før"] != c["exp_etter"] or c["bw0_før"] or c["exp0_før"]:
            print(f"  {sid:22s} {c['bw_før']:3d}/{c['bw_etter']:3d} ({c['bw0_før']}/{c['bw0_etter']})"
                  f"            {c['exp_før']:3d}/{c['exp_etter']:3d} ({c['exp0_før']}/{c['exp0_etter']})")


if __name__ == "__main__":
    main()
