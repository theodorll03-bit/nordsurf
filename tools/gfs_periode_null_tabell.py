"""S124 før/etter (STATUS.md 24.12.2026): bryteren GFS_PERIOD_ZERO_MISSING på, spilt mot inndata-arkivet.
Arkivet lagrer ikke standardmodellens svell, så «på» spilles som to grenser:
  TF  = total_fallback (det henteren gjør når standardmodellen OGSÅ mangler): swell = totalhøyde*andel, dir/periode = total
  NONE= svell ute mangler helt (dir/periode/svell None)
I tillegg: sekundærsvell med periode 0 fjernes (hele trippelen)."""
import sys, json
from pathlib import Path
ROOT = Path(sys.argv[1]); sys.path.insert(0, str(ROOT / "fetcher"))
only = sys.argv[2] if len(sys.argv) > 2 else None
import backtest_inputs, treffrapport, fetch
from rating import rate
spots = {}
rows = []; n_hours = 0; n_hit = 0
for stamp, paths in backtest_inputs.snapshot_files(ROOT / "data/backtest/inputs"):
    if only and stamp != only: continue
    d = backtest_inputs.read_snapshot(paths[0])
    for sid, hs in d["spots"].items():
        if sid not in spots:
            try: spots[sid] = treffrapport.spot_oppsett(sid)
            except Exception as e: spots[sid] = None; print("hopper over", sid, e)
        sp = spots[sid]
        if sp is None: continue
        for t in sorted(hs):
            h = dict(hs[t]); h["t"] = t; n_hours += 1
            prim = h.get("swell_model") == "gfs" and h.get("period") in (None, 0)
            sec = "secondary_swell_height" in h and h.get("secondary_swell_period") in (None, 0)
            if not (prim or sec): continue
            n_hit += 1
            b = rate(dict(h), sp)
            v = dict(h)
            if sec:
                for k in ("secondary_swell_height", "secondary_swell_dir", "secondary_swell_period"): v.pop(k, None)
            vtf, vnone = dict(v), dict(v)
            if prim:
                if h.get("total_height_offshore"):
                    vtf.update(swell_model="total_fallback", swell_offshore=h["total_height_offshore"] * fetch.SWELL_SHARE_FALLBACK_ESTIMATE,
                               dir_offshore=h.get("total_dir_offshore"), period=h.get("total_period_offshore"))
                else:
                    for k in ("swell_offshore", "dir_offshore", "period"): vtf.pop(k, None)
                    vtf["swell_model"] = None
                for k in ("swell_offshore", "dir_offshore", "period"): vnone.pop(k, None)
                vnone["swell_model"] = None
            a, c = rate(dict(vtf), sp), rate(dict(vnone), sp)
            rows.append((stamp, sid, t, "prim" if prim else "sek", h.get("swell_offshore"), h.get("period"), h.get("dir_offshore"),
                         b.get("stars"), b.get("surf_height"), a.get("stars"), a.get("surf_height"), c.get("stars"), c.get("surf_height")))
print(f"timer i arkivet: {n_hours}, berørt: {n_hit} (prim {sum(r[3]=='prim' for r in rows)}, bare sek {sum(r[3]=='sek' for r in rows)})")
ch = [r for r in rows if r[7] != r[9] or r[7] != r[11] or r[8] != r[10] or r[8] != r[12]]
print(f"timer der stjerner eller surfehøyde endres: {len(ch)}; stjerneendring: {sum(1 for r in rows if r[7]!=r[9] or r[7]!=r[11])}")
print("| kjøring | spot | time | felt | svell/periode/retning før | stjerner før | surf før | stjerner TF | surf TF | stjerner None | surf None |")
print("|---|---|---|---|---|---|---|---|---|---|---|")
for r in rows:
    if r[3] == "prim" or r in ch:
        print(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} | {r[4]} / {r[5]} / {r[6]} | {r[7]} | {r[8]} | {r[9]} | {r[10]} | {r[11]} | {r[12]} |")
