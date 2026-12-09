"""Treffrapport: dagens app mot fasiten (svar.md 09.12.2026 kl. 21.30, oppgave 4).

Leser fasiten i data/observasjoner/<spot>.json (observasjonene som data: tidsvindu i UTC, kilde, hva som ble sagt,
størrelse der den er sagt, stjerner som spenn) og varseltimene i data/observasjoner/<spot>_timer.json (inndataene
fra siste lagrede kjøring før hver time). Hver time rates med DAGENS kode (rating.rate() og samme spot-oppsett som
testlaben, backtest.prepare_spot()), og rapporten teller:
  - stjerner eksakt: appens stjerner ligger i fasitens spenn {min, max}
  - stjerner ±1: appens stjerner ligger høyst ett poeng utenfor spennet
  - høyde: surfehøyden ligger i fasitens spenn (± HOYDE_TOL_M når størrelsen er en «ca.»-verdi), bare der den er sagt

Det er en RAPPORT, ikke en test: den kan ikke feile på et dårlig treff. Selvtesten ligger i fetcher/test_backtest.py
(punkt 10), så skriptet ikke råtner. Poster med "fasit": false (f.eks. Surfline) vises bare til sammenligning og
telles aldri. En time uten lagret kjøring er «mangler» og telles verken som treff eller bom (aldri 0).

Kjør:  python fetcher/treffrapport.py            (Unstad, skriver data/observasjoner/treff_unstad.md)
       python fetcher/treffrapport.py <spot>     (annen spot med fasit)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import backtest  # noqa: E402
import calibrate  # noqa: E402
import fetch  # noqa: E402
from rating import rate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OBS_DIR = ROOT / "data" / "observasjoner"
HOYDE_TOL_M = backtest.SURF_TOL_M   # «ca. 2,4 m»: ± så mye regnes som treff (samme som testlaben)


def les(spot_id, obs_dir=None):
    d = Path(obs_dir or OBS_DIR)
    fasit = json.loads((d / f"{spot_id}.json").read_text(encoding="utf-8"))
    timer_fil = d / f"{spot_id}_timer.json"
    timer = json.loads(timer_fil.read_text(encoding="utf-8"))["timer"] if timer_fil.exists() else {}
    return fasit, timer


def spot_oppsett(spot_id):
    """Spoten slik henteren setter den opp (samme kjede som testlabens grunnlinje). Uten loggene (de ligger i det
    private repoet), så surf_factor er prior eller standard, som i testlaben lokalt."""
    spots = backtest.load_spots()
    exposure = json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8")) if backtest.EXPOSURE_BASELINE.exists() else {}
    bw_calib = json.loads(backtest.BW_CALIB.read_text(encoding="utf-8")) if backtest.BW_CALIB.exists() else {}
    learned_exp = json.loads(fetch.EXPOSURE_LEARNED.read_text(encoding="utf-8")) if fetch.EXPOSURE_LEARNED.exists() else {}
    return backtest.prepare_spot(spot_id, spots, exposure, bw_calib, calibrate.learn(spot_id, []), exposure_learned=learned_exp)


def stjerner_treff(stars, spenn):
    """(eksakt, pluss_minus_1) for appens stjerner mot fasitens spenn {min, max}; max None = «minst min»."""
    if stars is None or spenn is None:
        return None, None
    lo = spenn.get("min")
    hi = spenn.get("max")
    lo = 0 if lo is None else lo
    hi = 5 if hi is None else hi
    return lo <= stars <= hi, lo - 1 <= stars <= hi + 1


def hoyde_treff(surf, hoyde):
    """(treff, avvik_m) for surfehøyden mot fasitens spenn. avvik er 0 innenfor spennet, ellers avstanden til nærmeste
    kant (negativ = appen for lav). Toleransen HOYDE_TOL_M gjelder bare «ca.»-verdier."""
    if surf is None or hoyde is None:
        return None, None
    tol = HOYDE_TOL_M if hoyde.get("ca") else 0.0
    lo, hi = hoyde["min"], hoyde["max"]
    avvik = 0.0 if lo <= surf <= hi else (surf - lo if surf < lo else surf - hi)
    return lo - tol <= surf <= hi + tol, round(avvik, 2)


def vurder(spot_id="unstad", obs_dir=None, spot=None):
    """Rater hver fasit-time med dagens kode. Gir en liste med én rad per observasjon og en rad per time under."""
    fasit, timer = les(spot_id, obs_dir)
    spot = spot or spot_oppsett(spot_id)
    rader = []
    for o in fasit["observasjoner"]:
        tt = []
        for t in o["timer"]:
            rec = timer.get(t)
            if rec is None or rec.get("inndata") is None:
                tt.append({"t": t, "mangler": True})
                continue
            r = rate(dict(rec["inndata"]), spot)
            eks, pm1 = stjerner_treff(r["stars"], o.get("stjerner"))
            ht, avvik = hoyde_treff(r.get("surf_height"), o.get("hoyde_m"))
            den_gang = rec.get("app_den_gang") or {}
            tt.append({"t": t, "mangler": False, "stars": r["stars"], "surf_height": r.get("surf_height"),
                       "low_reason": r.get("low_reason"), "uncertain": r.get("uncertain"), "kjoring": rec.get("kjoring"),
                       "ledetid_t": rec.get("ledetid_t"), "kilde": rec.get("kilde"), "den_gang": den_gang.get("stars"),
                       "eksakt": eks, "pm1": pm1, "hoyde_treff": ht, "hoyde_avvik": avvik})
        rader.append({"obs": o, "timer": tt})
    return rader


def oppsummer(rader):
    """Tellinger over timene som har både fasit og data. Bare poster med fasit true."""
    n = {"timer_stjerner": 0, "eksakt": 0, "pm1": 0, "timer_hoyde": 0, "hoyde": 0, "mangler": 0,
         "obs_stjerner": 0, "obs_eksakt": 0, "obs_pm1": 0, "den_gang_timer": 0, "den_gang_eksakt": 0, "den_gang_pm1": 0}
    for rad in rader:
        o = rad["obs"]
        if not o.get("fasit", True):
            continue
        med = [h for h in rad["timer"] if not h["mangler"]]
        n["mangler"] += sum(1 for h in rad["timer"] if h["mangler"])
        st = [h for h in med if h["eksakt"] is not None]
        n["timer_stjerner"] += len(st)
        n["eksakt"] += sum(1 for h in st if h["eksakt"])
        n["pm1"] += sum(1 for h in st if h["pm1"])
        ho = [h for h in med if h["hoyde_treff"] is not None]
        n["timer_hoyde"] += len(ho)
        n["hoyde"] += sum(1 for h in ho if h["hoyde_treff"])
        if st:
            # en observasjon er et treff når minst halvparten av timene i vinduet treffer
            n["obs_stjerner"] += 1
            n["obs_eksakt"] += 2 * sum(1 for h in st if h["eksakt"]) >= len(st)
            n["obs_pm1"] += 2 * sum(1 for h in st if h["pm1"]) >= len(st)
        for h in st:
            if h["den_gang"] is not None:
                e, p = stjerner_treff(h["den_gang"], o.get("stjerner"))
                n["den_gang_timer"] += 1
                n["den_gang_eksakt"] += e
                n["den_gang_pm1"] += p
    return n


def _f(v, d=2):
    if v is None:
        return "–"
    if isinstance(v, bool):
        return "ja" if v else "nei"
    if isinstance(v, float):
        return f"{v:.{d}f}".replace(".", ",")
    return str(v)


def _spenn(s):
    if s is None:
        return "–"
    lo, hi = s.get("min"), s.get("max")
    if hi is None:
        return f"minst {lo}"
    return str(lo) if lo == hi else f"{lo}-{hi}"


def _hspenn(h):
    if h is None:
        return "–"
    s = _f(h["min"], 1) if h["min"] == h["max"] else f"{_f(h['min'], 1)}-{_f(h['max'], 1)}"
    return ("ca. " if h.get("ca") else "") + s + " m"


def rapport(rader, spot_id="unstad", commit=None):
    n = oppsummer(rader)
    pct = lambda a, b: f"{a} av {b} ({round(100 * a / b)} %)" if b else "–"
    L = [f"# Treffrapport {spot_id}: dagens app mot fasiten", "",
         f"Laget av `fetcher/treffrapport.py`{' på commit ' + commit if commit else ''}. Fasiten: `data/observasjoner/{spot_id}.json`. "
         f"Varseltimene: `data/observasjoner/{spot_id}_timer.json` (siste lagrede kjøring før timen), ratet med dagens kode. "
         "Dette er en rapport, ikke en test.", "",
         "## Sammendrag", "",
         f"- Stjerner, eksakt (innenfor fasitens spenn): {pct(n['eksakt'], n['timer_stjerner'])} timer.",
         f"- Stjerner, ±1: {pct(n['pm1'], n['timer_stjerner'])} timer.",
         f"- Per observasjon (minst halvparten av timene treffer): eksakt {pct(n['obs_eksakt'], n['obs_stjerner'])}, ±1 {pct(n['obs_pm1'], n['obs_stjerner'])}.",
         f"- Høyde (der den er sagt): {pct(n['hoyde'], n['timer_hoyde'])} timer innenfor spennet (± {_f(HOYDE_TOL_M, 1)} m for «ca.»).",
         f"- Appen den gang (samme timer, der det er lagret): eksakt {pct(n['den_gang_eksakt'], n['den_gang_timer'])}, ±1 {pct(n['den_gang_pm1'], n['den_gang_timer'])}.",
         f"- Timer uten lagret kjøring (mangler, ikke telt): {n['mangler']}.", "",
         "## Per observasjon", "",
         "| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for rad in rader:
        o = rad["obs"]
        med = [h for h in rad["timer"] if not h["mangler"]]
        timer = ", ".join(h["t"][11:13] for h in rad["timer"])
        ref = "" if o.get("fasit", True) else " (modell, aldri fasit)"
        cnt = lambda k: (f"{sum(1 for h in med if h[k])}/{sum(1 for h in med if h[k] is not None)}"
                         if any(h[k] is not None for h in med) else "–")
        L.append(f"| {o['id']}{ref} | {o['sagt'][:70]} | {_spenn(o.get('stjerner'))} | {_hspenn(o.get('hoyde_m'))} | "
                 f"{o['dato'][8:10]}.{o['dato'][5:7]} {timer} | {' '.join(_f(h.get('stars')) if not h['mangler'] else 'mangler' for h in rad['timer'])} | "
                 f"{' '.join(_f(h.get('surf_height')) for h in med) or '–'} | {cnt('eksakt')} | {cnt('pm1')} | {cnt('hoyde_treff')} | "
                 f"{' '.join(_f(h.get('den_gang')) for h in med) or '–'} |")
    L += ["", "## Per time", "",
          "| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for rad in rader:
        for h in rad["timer"]:
            if h["mangler"]:
                L.append(f"| {h['t']} | {rad['obs']['id']} | mangler | – | – | – | – | – | – | – | – | – |")
                continue
            ht = "–" if h["hoyde_treff"] is None else f"{_f(h['hoyde_treff'])} ({_f(h['hoyde_avvik'])})"
            L.append(f"| {h['t']} | {rad['obs']['id']} | {h['kjoring']} | {_f(h['ledetid_t'], 0)} | {h['stars']} | {_f(h['surf_height'])} | "
                     f"{_f(h['low_reason'])} | {_f(h['uncertain'])} | {_f(h['eksakt'])} | {_f(h['pm1'])} | {ht} | {_f(h['den_gang'])} |")
    L += ["", "## Forbehold", "",
          "- Stjerner telles bare der fasiten har et spenn. 27.09 («Offshore and big») har ingen stjerner og ingen meter, og teller ikke.",
          "- 22.11 er bare «minst 1»: ±1 er da alltid et treff.",
          "- Høyden måles mot appens surfehøyde (Komar og Gaughan × surf_factor), ikke mot settene.",
          "- Loggene fra det private repoet er ikke med lokalt, så surf_factor er prior eller standard, som i testlaben.",
          "- Sept/okt-timene er fra git-historikken (inndata uten samlet sjø og vindsjø-del ute, så regelen for lang sjø kan ikke slå til der). "
          "21.-22.11 er fra varselet 21.11 kl. 11Z (22.11 med 25 t ledetid). 2.12 er fra inndata-arkivet kl. 02Z (7-9 t ledetid). "
          "3.-9.12 er fra «varsel»-artifacts med 0-2 t ledetid.", ""]
    return "\n".join(L)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    spot_id = argv[0] if argv else "unstad"
    rader = vurder(spot_id)
    tekst = rapport(rader, spot_id)
    ut = OBS_DIR / f"treff_{spot_id}.md"
    ut.write_text(tekst, encoding="utf-8")
    n = oppsummer(rader)
    print(f"{spot_id}: eksakt {n['eksakt']}/{n['timer_stjerner']}, ±1 {n['pm1']}/{n['timer_stjerner']}, "
          f"høyde {n['hoyde']}/{n['timer_hoyde']}, mangler {n['mangler']} - skrevet til {ut.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
