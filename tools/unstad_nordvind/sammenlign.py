"""S97 b (svar.md 15.12.2026 kl. 07.40): før/etter for den myke kanten for vind fra N til ØNØ på Unstad.

Rapport: privat/kontor/observasjoner/unstad-nordvind-2026-12-15.md. Leser bare filer, ingen nett:
  - data/backtest/inputs/*.json.gz (inndata-bildene, alle kjøringer)
  - dagens varsel: artifacten «varsel» fra kjøringen 49469758289 (15.12 kl. 05Z), hentet med
    gh run download 49469758289 -n varsel -D privat/kontor/observasjoner/unstad-nordvind-data/varsel-2026-12-15T05
    (miljøvariabel UNSTAD_NORDVIND_VARSEL peker på forecast.json)
  - fasiten: fetcher/treffrapport.py med data/observasjoner (main), og grenen data/fasit-10-13 (worktree
    .worktrees/fasit-1013, miljøvariabel UNSTAD_NORDVIND_FASIT), som i analysen svell-sv
  - rating.py fra main (git show $UNSTAD_NORDVIND_MAIN:fetcher/rating.py, standard origin/main) for å vise at
    bryteren av gir main
16.12.2026 (S103 b): bryteren står PÅ i rating.py og kanten har grensa 10 m/s middelvind (glir ut til 12). «Av» i
tabellene er bryteren slått av i koden, og del 1 viser at det er main, felt for felt. Dagens varsel 16.12:
    gh run download 49783990854 -n varsel -D privat/kontor/observasjoner/unstad-nordvind-data/varsel-2026-12-16T11

Kjør fra roten av worktreet:  python3 tools/unstad_nordvind/sammenlign.py > ut.md"""
import datetime as dt
import importlib.util
import json
import os
import subprocess
import sys
import types
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fetcher"))
import warnings  # noqa: E402
warnings.filterwarnings("ignore")
import backtest  # noqa: E402
import backtest_inputs  # noqa: E402
import calibrate  # noqa: E402
import fetch  # noqa: E402
import rating  # noqa: E402
import treffrapport  # noqa: E402

NORDSURF = ROOT.parents[1] if ROOT.parent.name == ".worktrees" else ROOT
VARSEL = Path(os.environ.get("UNSTAD_NORDVIND_VARSEL",
                             NORDSURF / "privat/kontor/observasjoner/unstad-nordvind-data/varsel-2026-12-15T05/forecast.json"))
MAIN_REF = os.environ.get("UNSTAD_NORDVIND_MAIN", "origin/main")
FASIT_WT = Path(os.environ.get("UNSTAD_NORDVIND_FASIT", NORDSURF / ".worktrees/fasit-1013"))


def P(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def fmt(v, d=1):
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.{d}f}".replace(".", ",")
    return str(v)


def main_rating():
    src = subprocess.run(["git", "-C", str(ROOT), "show", f"{MAIN_REF}:fetcher/rating.py"], capture_output=True, text=True,
                         check=True, timeout=30).stdout
    mod = types.ModuleType("rating_main")
    mod.__file__ = f"{MAIN_REF}:fetcher/rating.py"
    exec(compile(src, f"{MAIN_REF}:fetcher/rating.py", "exec"), mod.__dict__)
    return mod


def load_runs():
    """[(nøkkel, generert, {spot: {t: time}})], eldst først, med dagens varsel sist."""
    out = []
    for stamp, files in backtest_inputs.snapshot_files(ROOT / "data" / "backtest" / "inputs"):
        d = backtest_inputs.read_snapshot(files[0])
        out.append((stamp, P(d["generated"]), d["spots"]))
    if VARSEL.exists():
        snap = backtest_inputs.snapshot(json.loads(VARSEL.read_text(encoding="utf-8")))
        out.append(("varsel " + snap["generated"][:13], P(snap["generated"]), snap["spots"]))
    return out


_SPOTS = {}


def spot_setup(sid):
    if sid not in _SPOTS:
        spots = backtest.load_spots()
        if sid not in spots:
            _SPOTS[sid] = None
        else:
            exposure = json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8")) if backtest.EXPOSURE_BASELINE.exists() else {}
            bw_calib = json.loads(backtest.BW_CALIB.read_text(encoding="utf-8")) if backtest.BW_CALIB.exists() else {}
            learned_exp = json.loads(fetch.EXPOSURE_LEARNED.read_text(encoding="utf-8")) if fetch.EXPOSURE_LEARNED.exists() else {}
            _SPOTS[sid] = backtest.prepare_spot(sid, spots, exposure, bw_calib, calibrate.learn(sid, []), exposure_learned=learned_exp)
    return _SPOTS[sid]


def rate_safe(mod, h, spot):
    try:
        return mod.rate(dict(h), spot)
    except Exception as e:  # noqa: BLE001 - en time som feiler, vises, skjules ikke
        return {"stars": None, "error": repr(e)}


def canon(r):
    return json.dumps(r, sort_keys=True, ensure_ascii=False, default=str)


class Switch:
    def __init__(self, on):
        self.on = on

    def __enter__(self):
        self.old = rating.NORTH_WIND_EDGE_ON
        rating.NORTH_WIND_EDGE_ON = self.on

    def __exit__(self, *a):
        rating.NORTH_WIND_EDGE_ON = self.old


def del_main(runs, rm):
    print("## 1. Bryteren av gir main (alle spots, alle kjøringer)\n")
    n = Counter()
    diff = []
    with Switch(False):
        for key, gen, spots in runs:
            for sid, hours in spots.items():
                spot = spot_setup(sid)
                if spot is None:
                    n["uten oppsett"] += len(hours)
                    continue
                for t, h in hours.items():
                    a, b = rate_safe(rating, h, spot), rate_safe(rm, h, spot)
                    n["timer"] += 1
                    n["feil"] += "error" in a
                    if canon(a) != canon(b):
                        diff.append((key, sid, t))
    print(f"- Kjøringer: {len(runs)} (inndata-bildene og dagens varsel). Spot-timer rated: {n['timer']}. "
          f"Timer som feilet i begge: {n['feil']}. Spots uten oppsett (finnes ikke i spots.json): {n['uten oppsett']} timer.")
    print(f"- Timer der hele svaret fra rate() (alle felt, ikke bare stjernene) skiller seg fra main: **{len(diff)}**.")
    for x in diff[:20]:
        print(f"  - {x}")
    print()


def changed_rows(runs, only_varsel_48=False):
    spot = spot_setup("unstad")
    rows, n = [], Counter()
    for key, gen, spots in runs:
        if only_varsel_48 and not key.startswith("varsel"):
            continue
        for t, h in sorted(spots.get("unstad", {}).items()):
            if only_varsel_48 and not (gen <= P(t) < gen + dt.timedelta(hours=48)):
                continue
            n["timer"] += 1
            wd = h.get("wind_dir")
            if wd is not None and 0 <= wd % 360 < 80:
                n["vind 0-80°"] += 1
            with Switch(False):
                a = rate_safe(rating, h, spot)
            with Switch(True):
                b = rate_safe(rating, h, spot)
            if a.get("stars") != b.get("stars") or a.get("wind_type") != b.get("wind_type") or a.get("surf_height") != b.get("surf_height"):
                rows.append((key, t, h, a, b))
            if a.get("stars") != b.get("stars"):
                n["stjerner endret"] += 1
                n["lyse, stjerner endret"] += bool(h.get("daylight"))
                n["2 eller mer"] += abs((b["stars"] or 0) - (a["stars"] or 0)) >= 2
                n["ned"] += (b["stars"] or 0) < (a["stars"] or 0)
            elif a.get("wind_type") != b.get("wind_type"):
                n["bare ordet endret"] += 1
    return rows, n


def print_rows(rows):
    if not rows:
        print("Ingen timer endres.\n")
        return
    print("| kjøring | UTC | lys | vind m/s, fra, kast | svell ute | ★ av | ★ på | ord av | ord på |")
    print("|---|---|---|---|---|---|---|---|---|")
    for key, t, h, a, b in rows:
        print(f"| {key} | {t[:13]} | {'ja' if h.get('daylight') else 'nei'} | {fmt(h.get('wind_speed'))}, {fmt(h.get('wind_dir'), 0)}°, "
              f"{fmt(h.get('gust'))} | {fmt(h.get('swell_offshore'), 2)} m {fmt(h.get('dir_offshore'), 0)}° {fmt(h.get('period'))} s | "
              f"{a.get('stars')} | {b.get('stars')} | {rating.WIND_TYPE_WORD.get(a.get('wind_type'), a.get('wind_type'))} | "
              f"{rating.WIND_TYPE_WORD.get(b.get('wind_type'), b.get('wind_type'))} |")
    print()


def del_arkiv(runs):
    print("## 2. Arkivet: alle kjøringer, bare Unstad (bryteren på mot av)\n")
    rows, n = changed_rows([r for r in runs if not r[0].startswith("varsel")])
    print(f"- Timer: {n['timer']}, med vind fra 0-80°: {n['vind 0-80°']}. Stjerner endret: **{n['stjerner endret']}** "
          f"(lyse {n['lyse, stjerner endret']}, 2 eller mer: {n['2 eller mer']}, ned: {n['ned']}). Bare ordet endret: {n['bare ordet endret']}.\n")
    print_rows(rows)


def del_varsel(runs):
    print("## 4. Dagens varsel, de neste 48 timene (Unstad)\n")
    v = [r for r in runs if r[0].startswith("varsel")]
    if not v:
        print(f"Mangler: fant ikke {VARSEL}.\n")
        return
    rows, n = changed_rows(v, only_varsel_48=True)
    print(f"- Kjøring {v[0][0]} (generert {v[0][1]:%Y-%m-%d %H:%M}Z). Timer: {n['timer']}, med vind fra 0-80°: {n['vind 0-80°']}. "
          f"Stjerner endret: **{n['stjerner endret']}** (2 eller mer: {n['2 eller mer']}, ned: {n['ned']}). Bare ordet endret: {n['bare ordet endret']}.\n")
    print_rows(rows)
    spot = spot_setup("unstad")
    print("Vinden i de 48 timene (for å se hvor nær kanten den er):\n")
    hrs = sorted(v[0][2].get("unstad", {}).items())
    sel = [(t, h) for t, h in hrs if v[0][1] <= P(t) < v[0][1] + dt.timedelta(hours=48)]
    dirs = [h.get("wind_dir") for t, h in sel if h.get("wind_dir") is not None]
    print(f"- vindretning min {fmt(min(dirs), 0)}°, maks {fmt(max(dirs), 0)}°; timer i 0-80°: "
          f"{sum(1 for d in dirs if 0 <= d % 360 < 80)}\n")
    del spot


def fasit_rader(mod, obs_dir, spot, **kw):
    with Switch(False):
        a = mod.vurder("unstad", obs_dir=obs_dir, spot=spot, **kw)
    with Switch(True):
        b = mod.vurder("unstad", obs_dir=obs_dir, spot=spot, **kw)
    return a, b


def del_fasit():
    print("## 3. Fasiten (fetcher/treffrapport.py)\n")
    spot = spot_setup("unstad")
    kilder = [("main, data/observasjoner", treffrapport, treffrapport.OBS_DIR, {})]
    if (FASIT_WT / "fetcher" / "treffrapport.py").exists():
        spec = importlib.util.spec_from_file_location("treffrapport_1013", FASIT_WT / "fetcher" / "treffrapport.py")
        mod = importlib.util.module_from_spec(spec)
        saved = list(sys.path)
        spec.loader.exec_module(mod)
        sys.path[:] = saved
        kilder.append(("grenen data/fasit-10-13, modus «før timen»", mod, FASIT_WT / "data" / "observasjoner", {"modus": "for_timen"}))
    for navn, mod, obs_dir, kw in kilder:
        a, b = fasit_rader(mod, obs_dir, spot, **kw)
        tot, endret = Counter(), []
        for ra, rb in zip(a, b):
            o = ra["obs"]
            for ta, tb in zip(ra["timer"], rb["timer"]):
                if ta.get("mangler"):
                    continue
                tot["timer"] += 1
                if o.get("fasit") is not False:
                    tot["fasit"] += 1
                    tot["eks av"] += bool(ta["eksakt"])
                    tot["eks på"] += bool(tb["eksakt"])
                    tot["pm1 av"] += bool(ta["pm1"])
                    tot["pm1 på"] += bool(tb["pm1"])
                if ta["stars"] != tb["stars"]:
                    endret.append((o["id"], ta["t"], ta["stars"], tb["stars"], o.get("stjerner")))
        print(f"- {navn}: {tot['timer']} timer med data, {tot['fasit']} telt som fasit. Eksakt: {tot['eks av']} av, {tot['eks på']} på. "
              f"±1: {tot['pm1 av']} av, {tot['pm1 på']} på. Timer med endrede stjerner: **{len(endret)}**.")
        for e in endret:
            print(f"  - {e}")
    print()


def del_syntetisk():
    print("## 5. Regnet: én fasit-time med bare vinden byttet\n")
    a, _ = fasit_rader(treffrapport, treffrapport.OBS_DIR, spot_setup("unstad"))
    base_h = None
    rows = []
    if (FASIT_WT / "data/observasjoner/unstad_timer.json").exists():
        tim = json.loads((FASIT_WT / "data/observasjoner/unstad_timer.json").read_text(encoding="utf-8"))["timer"]
        rec = tim.get("2026-12-12T08:00Z")
        base_h = rec and rec.get("inndata")
    if base_h is None:
        print("Mangler fasit-timen 12.12 kl. 08Z.\n")
        return
    del a, rows
    spot = spot_setup("unstad")
    print("Fasit-timen 12.12 kl. 08Z (grenen data/fasit-10-13), svellet holdt likt. Stjerner av / på, og ordet med bryteren på.\n")
    print("| vind fra | 8/12 m/s | 10/14 m/s | 11/16 m/s | 14/20 m/s | 17/24 m/s |")
    print("|---|---|---|---|---|---|")
    for wd in (350, 0, 10, 20, 35, 45, 50, 60, 69, 70, 75, 80):
        cells = []
        for ws, g in ((8, 12), (10, 14), (11, 16), (14, 20), (17, 24)):
            h = dict(base_h, wind_dir=float(wd), wind_speed=float(ws), gust=float(g))
            with Switch(False):
                x = rate_safe(rating, h, spot)
            with Switch(True):
                y = rate_safe(rating, h, spot)
            mark = "**" if x["stars"] != y["stars"] else ""
            cells.append(f"{mark}{x['stars']} / {y['stars']}{mark} ({rating.WIND_TYPE_WORD.get(y.get('wind_type'), '–')})")
        print(f"| {wd}° | " + " | ".join(cells) + " |")
    print()
    print("Straffen alene (rating.wind_penalty, 3000 kJ), av / på:\n")
    print("| vind fra | 10/14 m/s | 11/16 m/s | 14/20 m/s | 17/24 m/s |")
    print("|---|---|---|---|---|")
    for wd in (359.9, 0, 10, 20, 35, 49.9, 50, 60, 69.9, 70, 75, 79.9, 80):
        cells = []
        for ws, g in ((10, 14), (11, 16), (14, 20), (17, 24)):
            with Switch(False):
                x = rating.wind_penalty(ws, wd, spot, g, 3000.0)
            with Switch(True):
                y = rating.wind_penalty(ws, wd, spot, g, 3000.0)
            cells.append(f"{fmt(x, 2)} / {fmt(y, 2)}")
        print(f"| {fmt(float(wd))}° | " + " | ".join(cells) + " |")
    print()


def main():
    print(f"<!-- generert av tools/unstad_nordvind/sammenlign.py, rating.NORTH_WIND_EDGE_ON i fila: {rating.NORTH_WIND_EDGE_ON}, "
          f"main = {MAIN_REF} ({subprocess.run(['git', '-C', str(ROOT), 'rev-parse', '--short', MAIN_REF], capture_output=True, text=True, timeout=30).stdout.strip()}), "
          f"varsel = {VARSEL} -->\n")
    runs = load_runs()
    del_main(runs, main_rating())
    del_arkiv(runs)
    del_fasit()
    del_varsel(runs)
    del_syntetisk()


if __name__ == "__main__":
    main()
