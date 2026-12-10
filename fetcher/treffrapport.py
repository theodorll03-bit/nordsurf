"""Treffrapport: dagens app mot fasiten (svar.md 09.12.2026 kl. 21.30, oppgave 4; alle spots: R1 kl. 21.40).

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

Fasit-regler (R1, 10.12.2026): en fasit kan også ha "regler" (f.eks. Magnus sine for Farstadsanden og Nordneset). En
regel er ikke en enkelttime: den prøves på alle timene i <spot>_timer.json som er merket "regel" i "bruk", og timene der
betingelsen slår til, telles mot regelens stjerner. Betingelsen er {"alle": [...]} eller {"minst_en": [...]} med vilkår
{"felt", "op", "verdi"} på feltene i regel_felt(). Et vilkår med ukjent verdi er aldri oppfylt (mangler er aldri 0).
Timer merket "rekonstruert" (ikke et ekte varsel, f.eks. Grøtfjord 24.09 kl. 09Z fra Windy) rates og vises, men telles ikke.

Kjør:  python fetcher/treffrapport.py               (alle spots med fasit, skriver data/observasjoner/treff.md)
       python fetcher/treffrapport.py <spot> ...   (bare disse spotene, samme fil)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import backtest  # noqa: E402
import calibrate  # noqa: E402
import fetch  # noqa: E402
from rating import energy_kj, energy_period, rate, wind_type  # noqa: E402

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
            if rec is not None and "observasjon" not in rec.get("bruk", ["observasjon"]):
                rec = None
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
                       "eksakt": eks, "pm1": pm1, "hoyde_treff": ht, "hoyde_avvik": avvik,
                       "rekonstruert": bool(rec.get("rekonstruert"))})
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
        med = [h for h in rad["timer"] if not h["mangler"] and not h.get("rekonstruert")]
        n["mangler"] += sum(1 for h in rad["timer"] if h["mangler"])
        n["rekonstruert"] = n.get("rekonstruert", 0) + sum(1 for h in rad["timer"] if h.get("rekonstruert"))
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


def regel_felt(inn, spot):
    """Feltene en fasit-regel kan teste, regnet fra varseltimens inndata (ikke fra appens svar). None der verdien mangler."""
    tide = inn.get("tide") or {}
    sv, per = inn.get("swell_offshore"), inn.get("period")
    e_per = energy_period(per, inn.get("swell_peak_period"))[0] if per is not None else None
    return {"svellretning_ute": inn.get("dir_offshore"),
            "tidevann": tide.get("state"),
            "energi_svell_kj": round(energy_kj(sv, e_per)) if sv is not None and e_per is not None else None,
            "vindtype": wind_type(inn["wind_dir"], spot) if inn.get("wind_dir") is not None else None,
            "yr_hoyde_m": inn.get("height_spot_model")}


def _vilkar(v, felt):
    x = felt.get(v["felt"])
    if x is None:
        return False
    op, verdi = v["op"], v["verdi"]
    if op == "i":
        lo, hi = verdi
        return lo <= x <= hi if lo <= hi else (x >= lo or x <= hi)
    return {"==": x == verdi, "!=": x != verdi, "<": x < verdi, "<=": x <= verdi, ">": x > verdi, ">=": x >= verdi}[op]


def regel_slar_til(betingelse, felt):
    if "alle" in betingelse:
        return all(_vilkar(v, felt) for v in betingelse["alle"])
    return any(_vilkar(v, felt) for v in betingelse["minst_en"])


def vurder_regler(spot_id="unstad", obs_dir=None, spot=None):
    """Fasit-reglene: én rad per regel med timene der betingelsen slår til, ratet med dagens kode."""
    fasit, timer = les(spot_id, obs_dir)
    if not fasit.get("regler"):
        return []
    spot = spot or spot_oppsett(spot_id)
    # en time med en egen observasjon prøves ikke mot reglene: observasjonen slår regelen (sannhetshierarkiet i CLAUDE.md)
    obs_timer = {t for o in fasit["observasjoner"] for t in o["timer"]}
    rtimer = {t: rec for t, rec in timer.items() if rec and rec.get("inndata") is not None and "regel" in rec.get("bruk", [])
              and t not in obs_timer}
    rated = {t: rate(dict(rec["inndata"]), spot) for t, rec in rtimer.items()}
    ut = []
    for regel in fasit["regler"]:
        tt = []
        for t in sorted(rtimer):
            felt = regel_felt(rtimer[t]["inndata"], spot)
            if not regel_slar_til(regel["betingelse"], felt):
                continue
            r = rated[t]
            eks, pm1 = stjerner_treff(r["stars"], regel.get("stjerner"))
            den_gang = (rtimer[t].get("app_den_gang") or {}).get("stars")
            tt.append({"t": t, "stars": r["stars"], "surf_height": r.get("surf_height"), "low_reason": r.get("low_reason"),
                       "felt": felt, "eksakt": eks, "pm1": pm1, "den_gang": den_gang, "kjoring": rtimer[t].get("kjoring"),
                       "ledetid_t": rtimer[t].get("ledetid_t"),
                       "low_reason_treff": (r.get("low_reason") == regel["low_reason"]) if regel.get("low_reason") else None})
        ut.append({"regel": regel, "timer": tt, "provd": len(rtimer)})
    return ut


def oppsummer_regler(rregler):
    n = {"timer": 0, "eksakt": 0, "pm1": 0, "den_gang_timer": 0, "den_gang_eksakt": 0, "den_gang_pm1": 0}
    for rr in rregler:
        if not rr["regel"].get("fasit", True):
            continue
        for h in rr["timer"]:
            n["timer"] += 1
            n["eksakt"] += bool(h["eksakt"])
            n["pm1"] += bool(h["pm1"])
            if h["den_gang"] is not None:
                e, p = stjerner_treff(h["den_gang"], rr["regel"].get("stjerner"))
                n["den_gang_timer"] += 1
                n["den_gang_eksakt"] += e
                n["den_gang_pm1"] += p
    return n


def _pct(a, b):
    return f"{a} av {b} ({round(100 * a / b)} %)" if b else "–"


FORBEHOLD = {
    "unstad": ["27.09 («Offshore and big») har ingen stjerner og ingen meter, og teller ikke. 22.11 er bare «minst 1»: ±1 er da alltid et treff.",
               "Sept/okt-timene er fra git-historikken (inndata uten samlet sjø og vindsjø-del ute, så regelen for lang sjø kan ikke slå til der). "
               "21.-22.11 er fra varselet 21.11 kl. 11Z (22.11 med 25 t ledetid). 2.12 er fra inndata-arkivet kl. 02Z (7-9 t ledetid). "
               "3.-9.12 er fra «varsel»-artifacts med 0-2 t ledetid. 10.12 kl. 09Z er fra inndata-arkivet kl. 02Z (7 t ledetid, "
               "den siste lagrede kjøringen med inndata før timen). 10.12 har ingen høyde (None): storyen kan ikke måles."],
    "grotfjord": ["Klokkeslettene er ikke sagt; timene er de testene og kildesammenligningen i STATUS.md bruker. «Helt flatt» er 0 stjerner og 0 m.",
                  "24.09 kl. 09Z er testens rekonstruksjon fra Windy (første kjøring er kl. 11Z): vist, men ikke telt.",
                  "Timene er fra git-historikken (0-1 t ledetid). Kjøringer før 27.09 kl. 12Z har fått bw_dir + 180."],
    "lenangsoyra": ["Klokkeslettet er ikke sagt; timene er de STATUS.md bruker. «Ikke surfbart» er 0-1 stjerner. Timene er fra git-historikken."],
    "russelv": ["Observert kl. 09-10Z, men første lagrede kjøring er 16.11 kl. 11Z (publisert varsel). Kl. 11Z er med, som i test 31.",
                "Stjernene 1-2 er målet i svar.md. «Sett rundt 1 m» er målt mot surfehøyden (ca., ± toleransen)."],
    "breivikeidet": ["Timene er testenes (34, 36 og 46): publiserte varsler 16.11 kl. 18Z, 21.11 kl. 11Z og 25.11 kl. 23Z, med 9-23 t ledetid. "
                     "Ingen lagret kjøring er nærmere timen. Høydespennene er de som står i CLAUDE.md."],
    "farstadsanden": ["15.10 kl. 15Z (17:20-17:50 norsk tid) er fra kjøringen 15.10 kl. 15Z med det nye BarentsWatch-punktet (test 27).",
                      "Regeltimene: git-historikken 05.-14.10 (det gamle punktet i brytesonen), inndata-arkivet og «varsel»-artifacts 25.11-9.12. "
                      "Alle lyse timer med høyst 24 t ledetid. Magnus sine regler er lest som «bomtur» = 0-1 og «bra» = minst 3 stjerner."],
}


def rapport(rader, spot_id="unstad", commit=None, regler=None, niva=1):
    """Seksjonen for én spot (niva 1: egen fil med # overskrift; niva 2: del av den samlede rapporten)."""
    n = oppsummer(rader)
    h1, h2 = "#" * niva, "#" * (niva + 1)
    L = [f"{h1} Treffrapport {spot_id}: dagens app mot fasiten" if niva == 1 else f"{h1} {spot_id}", "",
         f"Fasiten: `data/observasjoner/{spot_id}.json`. Varseltimene: `data/observasjoner/{spot_id}_timer.json`.", "",
         f"{h2} Sammendrag", "",
         f"- Stjerner, eksakt (innenfor fasitens spenn): {_pct(n['eksakt'], n['timer_stjerner'])} timer.",
         f"- Stjerner, ±1: {_pct(n['pm1'], n['timer_stjerner'])} timer.",
         f"- Per observasjon (minst halvparten av timene treffer): eksakt {_pct(n['obs_eksakt'], n['obs_stjerner'])}, ±1 {_pct(n['obs_pm1'], n['obs_stjerner'])}.",
         f"- Høyde (der den er sagt): {_pct(n['hoyde'], n['timer_hoyde'])} timer innenfor spennet (± {_f(HOYDE_TOL_M, 1)} m for «ca.»).",
         f"- Appen den gang (samme timer, der det er lagret): eksakt {_pct(n['den_gang_eksakt'], n['den_gang_timer'])}, ±1 {_pct(n['den_gang_pm1'], n['den_gang_timer'])}.",
         f"- Timer uten lagret kjøring (mangler, ikke telt): {n['mangler']}." + (f" Rekonstruerte timer (vist, ikke telt): {n['rekonstruert']}." if n.get("rekonstruert") else ""), "",
         f"{h2} Per observasjon", "",
         "| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for rad in rader:
        o = rad["obs"]
        med = [h for h in rad["timer"] if not h["mangler"] and not h.get("rekonstruert")]
        timer = ", ".join(h["t"][11:13] for h in rad["timer"])
        ref = "" if o.get("fasit", True) else " (modell, aldri fasit)"
        cnt = lambda k: (f"{sum(1 for h in med if h[k])}/{sum(1 for h in med if h[k] is not None)}"
                         if any(h[k] is not None for h in med) else "–")
        vis = lambda h: "mangler" if h["mangler"] else _f(h.get("stars")) + ("r" if h.get("rekonstruert") else "")
        L.append(f"| {o['id']}{ref} | {o['sagt'][:70]} | {_spenn(o.get('stjerner'))} | {_hspenn(o.get('hoyde_m'))} | "
                 f"{o['dato'][8:10]}.{o['dato'][5:7]} {timer} | {' '.join(vis(h) for h in rad['timer'])} | "
                 f"{' '.join(_f(h.get('surf_height')) for h in rad['timer'] if not h['mangler']) or '–'} | {cnt('eksakt')} | {cnt('pm1')} | {cnt('hoyde_treff')} | "
                 f"{' '.join(_f(h.get('den_gang')) for h in med) or '–'} |")
    L += ["", f"{h2} Per time", "",
          "| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for rad in rader:
        for h in rad["timer"]:
            if h["mangler"]:
                L.append(f"| {h['t']} | {rad['obs']['id']} | mangler | – | – | – | – | – | – | – | – | – |")
                continue
            ht = "–" if h["hoyde_treff"] is None else f"{_f(h['hoyde_treff'])} ({_f(h['hoyde_avvik'])})"
            kj = "rekonstruert (ikke telt)" if h.get("rekonstruert") else h["kjoring"]
            L.append(f"| {h['t']} | {rad['obs']['id']} | {kj} | {_f(h['ledetid_t'], 0)} | {h['stars']} | {_f(h['surf_height'])} | "
                     f"{_f(h['low_reason'])} | {_f(h['uncertain'])} | {_f(h['eksakt'])} | {_f(h['pm1'])} | {ht} | {_f(h['den_gang'])} |")
    if regler:
        L += ["", f"{h2} Fasit-regler", "",
              "Hver regel er prøvd på alle regeltimene (lyse timer, høyst 24 t ledetid), unntatt timer som har en egen observasjon "
              "(observasjonen slår regelen). «Timer» er timene der betingelsen slår til.", "",
              "| regel | kilde | fasit ★ | prøvd | timer | eksakt | ±1 | app den gang eksakt | app nå ★ (antall) |",
              "|---|---|---|---|---|---|---|---|---|"]
        for rr in regler:
            g, tt = rr["regel"], rr["timer"]
            fordeling = " ".join(f"{k}:{sum(1 for h in tt if h['stars'] == k)}" for k in range(6) if any(h["stars"] == k for h in tt)) or "–"
            dg = [h for h in tt if h["den_gang"] is not None]
            dge = sum(1 for h in dg if stjerner_treff(h["den_gang"], g.get("stjerner"))[0])
            L.append(f"| {g['id']} | {g['kilde'][:50]} | {_spenn(g.get('stjerner'))} | {rr['provd']} | {len(tt)} | "
                     f"{_pct(sum(1 for h in tt if h['eksakt']), len(tt))} | {_pct(sum(1 for h in tt if h['pm1']), len(tt))} | "
                     f"{_pct(dge, len(dg))} | {fordeling} |")
            if g.get("low_reason") and tt:
                L.append(f"| ↳ grunn «{g['low_reason']}» | | | | | {_pct(sum(1 for h in tt if h['low_reason_treff']), len(tt))} | | | |")
        for rr in regler:
            bom = [h for h in rr["timer"] if not h["eksakt"]]
            if not bom:
                continue
            L += ["", f"Bom mot regelen «{rr['regel']['id']}» ({len(bom)} timer{', de 30 første' if len(bom) > 30 else ''}):", "",
                  "| time (UTC) | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | svell ute ° | tidevann | energi kJ | vind | yr m | ±1 | den gang ★ |",
                  "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
            for h in bom[:30]:
                f = h["felt"]
                L.append(f"| {h['t']} | {h['kjoring']} | {_f(h['ledetid_t'], 0)} | {h['stars']} | {_f(h['surf_height'])} | {_f(h['low_reason'])} | "
                         f"{_f(f['svellretning_ute'])} | {_f(f['tidevann'])} | {_f(f['energi_svell_kj'])} | {_f(f['vindtype'])} | {_f(f['yr_hoyde_m'], 1)} | "
                         f"{_f(h['pm1'])} | {_f(h['den_gang'])} |")
    L += ["", f"{h2} Forbehold", ""] + [f"- {x}" for x in FORBEHOLD.get(spot_id, [])] + [""]
    return "\n".join(L)


def fasit_spots(obs_dir=None):
    d = Path(obs_dir or OBS_DIR)
    return sorted(p.stem for p in d.glob("*.json") if not p.stem.endswith("_timer"))


def rapport_alle(resultater, commit=None):
    """Den samlede rapporten: totalen øverst, så én seksjon per spot. resultater: {spot: (rader, regler)}."""
    L = ["# Treffrapport: dagens app mot fasiten, alle spots", "",
         f"Laget av `fetcher/treffrapport.py`{' på commit ' + commit if commit else ''}. Fasiten: `data/observasjoner/<spot>.json`. "
         "Varseltimene: `data/observasjoner/<spot>_timer.json` (siste lagrede kjøring før timen), ratet med dagens kode "
         "(`rating.rate()` og `backtest.prepare_spot()`). Dette er en rapport, ikke en test.", "",
         "## Totalt", "",
         "| spot | obs. | timer | eksakt | ±1 | per obs. eksakt | per obs. ±1 | høyde | den gang eksakt | den gang ±1 | mangler | regeltreff (sum over regler) | regel eksakt | regel ±1 |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    tot, rtot = {}, {}
    for sid, (rader, regler) in resultater.items():
        n, nr = oppsummer(rader), oppsummer_regler(regler)
        for k, v in n.items():
            tot[k] = tot.get(k, 0) + v
        for k, v in nr.items():
            rtot[k] = rtot.get(k, 0) + v
        L.append(_totalrad(sid, n, nr))
    L.append(_totalrad("**alle**", tot, rtot))
    L += ["", "Prosentene står i seksjonene. «Per obs.»: en observasjon treffer når minst halvparten av timene treffer. "
          "Regeltimene (Farstadsanden) er Magnus sine regler og Nordneset, prøvd på alle lyse timer; de telles for seg, ikke i «timer».", ""]
    for sid, (rader, regler) in resultater.items():
        L.append(rapport(rader, sid, regler=regler, niva=2))
    L += ["## Felles forbehold", "",
          "- Høyden måles mot appens surfehøyde (Komar og Gaughan × surf_factor), ikke mot settene.",
          "- Loggene fra det private repoet er ikke med lokalt, så surf_factor er prior eller standard, som i testlaben.",
          "- En time uten lagret kjøring er «mangler» og telles verken som treff eller bom (aldri 0).", ""]
    return "\n".join(L)


def _totalrad(sid, n, nr):
    frac = lambda a, b: f"{a}/{b}" if b else "–"
    return (f"| {sid} | {n['obs_stjerner']} | {n['timer_stjerner']} | {frac(n['eksakt'], n['timer_stjerner'])} | {frac(n['pm1'], n['timer_stjerner'])} | "
            f"{frac(n['obs_eksakt'], n['obs_stjerner'])} | {frac(n['obs_pm1'], n['obs_stjerner'])} | {frac(n['hoyde'], n['timer_hoyde'])} | "
            f"{frac(n['den_gang_eksakt'], n['den_gang_timer'])} | {frac(n['den_gang_pm1'], n['den_gang_timer'])} | {n['mangler']} | "
            f"{nr['timer'] or '–'} | {frac(nr['eksakt'], nr['timer'])} | {frac(nr['pm1'], nr['timer'])} |")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    spots = argv or fasit_spots()
    # Unstad først (den største fasiten), så resten alfabetisk
    spots = sorted(spots, key=lambda s: (s != "unstad", s))
    resultater = {}
    for sid in spots:
        sp = spot_oppsett(sid)
        resultater[sid] = (vurder(sid, spot=sp), vurder_regler(sid, spot=sp))
        n, nr = oppsummer(resultater[sid][0]), oppsummer_regler(resultater[sid][1])
        print(f"{sid}: eksakt {n['eksakt']}/{n['timer_stjerner']}, ±1 {n['pm1']}/{n['timer_stjerner']}, høyde {n['hoyde']}/{n['timer_hoyde']}, "
              f"mangler {n['mangler']}" + (f"; regler: eksakt {nr['eksakt']}/{nr['timer']}, ±1 {nr['pm1']}/{nr['timer']}" if nr["timer"] else ""))
    ut = OBS_DIR / "treff.md"
    ut.write_text(rapport_alle(resultater), encoding="utf-8")
    print(f"skrevet til {ut.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
