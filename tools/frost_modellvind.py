"""Modellvind for Frost-sammenligningen (oppgave 1 og R3): bygger <SP>/model_best.json = {spot: {t: [ledetid_t, middel, retning, kast, kilde]}}
med korteste ledetid >= 0 per gyldig time, fra varsel-artifacts i <SP>/varsel/*/forecast.json (gh run download --name varsel), data/backtest/inputs og docs/data/forecast.json i git.
Bruk: python3 tools/frost_modellvind.py <SP> <repo>"""
import json, gzip, os, glob, subprocess, datetime as dt, sys
SP = sys.argv[1]; REPO = sys.argv[2]
SPOTS = {"unstad", "farstadsanden", "grotfjord", "tromvik", "ersfjordstranda", "breivikeidet", "russelv", "lenangsoyra"}
best = {}
def pt(s): return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
def add(gen, sid, t, h, src):
    if sid not in SPOTS: return
    lead = (pt(t) - gen).total_seconds() / 3600
    if lead < 0: return
    ws, wd, g = h.get("wind_speed"), h.get("wind_dir"), h.get("gust")
    if ws is None: return
    cur = best.setdefault(sid, {}).get(t)
    if cur is None or lead < cur[0]:
        best[sid][t] = [lead, ws, wd, g, src]
def from_fc(d, src):
    gen = pt(d["generated"])
    for s in d["spots"]:
        for h in s.get("hours", []):
            add(gen, s["id"], h["t"], h, src)
n = 0
for f in glob.glob(f"{SP}/varsel/*/forecast.json"):
    try: from_fc(json.load(open(f)), "artifact"); n += 1
    except Exception as e: print("feil", f, e)
print("artifacts", n)
n = 0
for f in sorted(glob.glob(f"{REPO}/data/backtest/inputs/*.json*")):
    d = json.load((gzip.open if f.endswith("gz") else open)(f))
    gen = pt(d["generated"])
    for sid, hours in d["spots"].items():
        for t, h in hours.items(): add(gen, sid, t, h, "inputs")
    n += 1
print("inputs", n)
commits = subprocess.run(["git", "-C", REPO, "log", "--format=%H", "--since=2026-10-05", "origin/main", "--", "docs/data/forecast.json"], capture_output=True, text=True).stdout.split()
n = 0
for c in commits:
    r = subprocess.run(["git", "-C", REPO, "show", f"{c}:docs/data/forecast.json"], capture_output=True)
    try: from_fc(json.loads(r.stdout), "git"); n += 1
    except Exception: pass
print("git", n)
json.dump(best, open(f"{SP}/model_best.json", "w"))
for sid in sorted(best):
    ts = sorted(best[sid]); leads = [best[sid][t][0] for t in ts]
    print(sid, len(ts), ts[0], ts[-1], "median lead", sorted(leads)[len(leads)//2], "gust None", sum(best[sid][t][3] is None for t in ts))
