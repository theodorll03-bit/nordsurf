"""S112 a (svar.md 18.12.2026 kl. 18.57): før/etter for å slå på rating.BW_PERIOD_MISSING_UNCERTAIN (S111 a),
regnet med den EKTE S107-koden (PR 82): periode 0 fra BarentsWatch blir None i lesingen, og sources.bw_interpolate()
og sources.bw_real_period_max() kjøres på nytt (tools/bw_periode_null_tabell.rebuild(), fix=True).

«Før» = S107 med bryteren av (det main blir når PR 82 er flettet). «Etter» = S107 med bryteren på. Samme kode,
spots og oppsett ellers (backtest.prepare_spot() med transfer og surf_factor fra varselet).

Vilkår fra S112: går noen time OPP, eller 2 stjerner eller mer NED, skal bryteren ikke slås på (skriptet avslutter
med kode 1 og skriver timene).

Kjør fra roten av worktreet:
  python3 tools/s112_tabell.py <forecast.json> [<inndata-bilde.json.gz> ...]
Dagens varsel: de neste 48 timene fra «generated». Inndata-bildene (arkivet): alle timer."""
import datetime as dt
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("bwnull", ROOT / "tools" / "bw_periode_null_tabell.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
rating, sources, backtest, backtest_inputs = B.rating, B.sources, B.backtest, B.backtest_inputs


def P(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def rate_sw(inp, spot, on):
    old = rating.BW_PERIOD_MISSING_UNCERTAIN
    rating.BW_PERIOD_MISSING_UNCERTAIN = on
    try:
        return rating.rate(inp, spot)
    finally:
        rating.BW_PERIOD_MISSING_UNCERTAIN = old


def run(label, spots_hours, fc_spots, ctx, window=None):
    per = defaultdict(Counter)
    changed = []
    for sid, hours in spots_hours.items():
        spot = B.spot_setup(sid, fc_spots.get(sid, {}), ctx)
        _, new = B.rebuild(hours, fix=True)
        for t in sorted(hours):
            if window and not (window[0] <= P(t) < window[1]):
                continue
            h = hours[t]
            inp = {k: h.get(k) for k in B.PRE_RATE_KEYS if k in h}
            if t in new:  # S107: perioden og maks ±3 t fra den ekte koden
                inp["bw_period"] = new[t].get("period")
                inp["bw_period_real_max_3h"] = sources.bw_real_period_max(new, t)
            a = rate_sw(inp, spot, False)
            b = rate_sw(inp, spot, True)
            c = per[sid]
            c["timer"] += 1
            if inp.get("bw_height") is not None:
                c["BW-høyde"] += 1
            if b.get("bw_period_missing"):
                c["treff"] += 1
            d = (b.get("stars") or 0) - (a.get("stars") or 0)
            c[f"d{d:+d}"] += 1
            if d != 0 or b.get("bw_period_missing"):
                changed.append((sid, t, h.get("light"), inp.get("bw_height"), inp.get("bw_period"),
                                a.get("stars"), b.get("stars"), a.get("uncertain"), b.get("uncertain"),
                                bool(b.get("bw_period_missing"))))
    out = [f"### {label}", ""]
    out.append("| spot | timer | med BW-høyde | regelen treffer | uendret | ned 1 | ned 2+ | opp |")
    out.append("|---|---|---|---|---|---|---|---|")
    tot = Counter()
    for sid in sorted(per):
        c = per[sid]
        n2 = sum(v for k, v in c.items() if k.startswith("d-") and k not in ("d-1",))
        up = sum(v for k, v in c.items() if k.startswith("d+") and k != "d+0")
        row = (c["timer"], c["BW-høyde"], c["treff"], c["d+0"], c["d-1"], n2, up)
        for k, v in zip(("timer", "bw", "treff", "u", "n1", "n2", "opp"), row):
            tot[k] += v
        out.append(f"| {sid} | " + " | ".join(str(v) for v in row) + " |")
    out.append("| **sum** | " + " | ".join(str(tot[k]) for k in ("timer", "bw", "treff", "u", "n1", "n2", "opp")) + " |")
    out.append("")
    if changed:
        out.append("Timer regelen treffer (eller som endres):")
        out.append("")
        out.append("| spot | time (UTC) | lys | bw_height | bw_period | ★ av | ★ på | usikker av | på |")
        out.append("|---|---|---|---|---|---|---|---|---|")
        for r in changed:
            out.append(f"| {r[0]} | {r[1]} | {r[2]} | {B.fm(r[3])} | {B.fm(r[4])} | {r[5]} | {r[6]} | {r[7]} | {r[8]} |")
        out.append("")
    return "\n".join(out), tot, changed


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    assert rating.BW_PERIOD_MISSING_UNCERTAIN in (False, True)
    spots_cfg = backtest.load_spots()
    exposure = json.loads((ROOT / "data" / "exposure_baseline.json").read_text(encoding="utf-8"))
    calib_p = ROOT / "data" / "bw_calibration.json"
    calib = json.loads(calib_p.read_text(encoding="utf-8")) if calib_p.exists() else {}
    ctx = (spots_cfg, exposure, calib)
    fc = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    fc_spots = {s["id"]: s for s in fc["spots"]}
    g = P(fc["generated"])
    parts, bad = [], []
    txt, tot, ch = run(f"Dagens varsel {fc['generated']}, de neste 48 timene", {
        s["id"]: {h["t"]: h for h in s["hours"]} for s in fc["spots"] if s["id"] in spots_cfg},
        fc_spots, ctx, (g, g + dt.timedelta(hours=48)))
    parts.append(txt)
    bad += [r for r in ch if (r[6] or 0) > (r[5] or 0) or (r[5] or 0) - (r[6] or 0) >= 2]
    sums = Counter(tot)
    for f in argv[1:]:
        snap = backtest_inputs.read_snapshot(f)
        txt, tot, ch = run(f"Inndata-bilde {snap['generated']} ({Path(f).name})",
                           {sid: hrs for sid, hrs in snap["spots"].items() if sid in spots_cfg}, fc_spots, ctx)
        if tot["treff"] or tot["opp"] or tot["n1"] or tot["n2"]:
            parts.append(txt)
        bad += [(Path(f).name,) + r for r in ch if (r[6] or 0) > (r[5] or 0) or (r[5] or 0) - (r[6] or 0) >= 2]
        sums.update({"arkiv_" + k: v for k, v in tot.items()})
    print("# S112: BW_PERIOD_MISSING_UNCERTAIN av → på, med S107 (PR 82)\n")
    print("\n\n".join(parts))
    print(f"\nArkivet ({len(argv) - 1} inndata-bilder): timer {sums['arkiv_timer']}, med BW-høyde {sums['arkiv_bw']}, "
          f"treff {sums['arkiv_treff']}, ned 1: {sums['arkiv_n1']}, ned 2+: {sums['arkiv_n2']}, opp: {sums['arkiv_opp']}.")
    print(f"Brudd på vilkåret (opp, eller 2+ ned): {len(bad)}")
    for r in bad:
        print("  ", r)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
