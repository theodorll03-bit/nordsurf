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

Før timen (S80 2 a, svar.md 10.12.2026 kl. 14.25 D): «før timen» betyr DA KJØRINGEN VAR FERDIG, ikke kjøringens
timemerke. En time rates bare med en kjøring som var ferdig (ferdig_utc i <spot>_timer.json) før timen startet. Var
kjøringen ikke ferdig, brukes for_timen (den siste lokale kjøringen som var ferdig før timen), eller timen er «mangler».
Felt i inndata som ble hentet etter timen (ettertid_felt, f.eks. Open-Meteo past_days 24.11) tas bort. Er ferdig-tiden
ukjent, kan det ikke vises at dataene fantes før timen, og timen er «mangler». Tallene med data hentet i ettertid
(timemerket <= timen og alle felt, slik rapporten var før 13.12) vises ved siden av: modus "ettertid".

Flatt eller surfbart per kilde (R2, S80 1 a): kilden sier flatt når Hs ved spoten fra kilden alene, regnet med appens
egen kjede, gir samme flat-sperre som rate(): Hs × flat_hs_factor() < FLAT_HS_THRESHOLD, på det uavrundede tallet.
BarentsWatch: timens inndata som de er. GFS: uten bw_*-feltene. WW3: som GFS, med svellpartisjonen fra WW3-arkivet.
WW3-fila for utstedelsen T regnes som ferdig T + WW3_FERDIG_T timer (se konstanten).

Kjør:  python fetcher/treffrapport.py               (alle spots med fasit, skriver data/observasjoner/treff.md)
       python fetcher/treffrapport.py <spot> ...   (bare disse spotene, samme fil)"""
import datetime as dt
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import backtest  # noqa: E402
import calibrate  # noqa: E402
import fetch  # noqa: E402
import rating  # noqa: E402
from rating import energy_kj, energy_period, rate, wind_type  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OBS_DIR = ROOT / "data" / "observasjoner"
HOYDE_TOL_M = backtest.SURF_TOL_M   # «ca. 2,4 m»: ± så mye regnes som treff (samme som testlaben)
MODUS = ("for_timen", "ettertid")   # for_timen: bare data som fantes før timen (S80 2 a). ettertid: som før 13.12.
# WW3 (met.no 4 km): fila for utstedelsen T kom inn i data/ww3/runs tidligst T + 5 t 20 min (10.-13.12.2026, ti filer).
# Vi regner den som ferdig T + 6 t, både i data/ww3/runs og i data/ww3/archive. Arkivfilene er hentet i ettertid, men
# innholdet er varselet slik det ble utstedt.
WW3_FERDIG_T = 6
WW3_ARKIV = ROOT / "data" / "ww3" / "archive"


def _P(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def velg_post(rec, t, modus="for_timen"):
    """Posten timen skal rates med. modus "ettertid": hovedposten som den står (siste kjøring med timemerke <= timen, alle
    felt). modus "for_timen": hovedposten bare hvis kjøringen var ferdig før timen startet, ellers for_timen (eller None);
    felt hentet etter timen (ettertid_felt) tas bort. Ukjent ferdig-tid gir None (kan ikke vises at dataene fantes)."""
    if modus not in MODUS:
        raise ValueError(modus)
    if rec is None or modus == "ettertid" or rec.get("rekonstruert"):
        return rec
    fe = rec.get("ferdig_utc")
    if fe is not None and _P(fe) <= _P(t):
        valgt = rec
    elif "for_timen" in rec:
        valgt = rec["for_timen"]
        if valgt is None:
            return None
        assert valgt.get("ferdig_utc") and _P(valgt["ferdig_utc"]) <= _P(t), f"for_timen for {t} var ikke ferdig før timen"
        valgt = dict(valgt, erstattet=True)
    else:
        return None
    uten = set(valgt.get("ettertid_felt") or [])
    if uten and valgt.get("inndata") is not None:
        valgt = dict(valgt, inndata={k: v for k, v in valgt["inndata"].items() if k not in uten}, ettertid_tatt_bort=sorted(uten))
    return valgt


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


def vurder(spot_id="unstad", obs_dir=None, spot=None, modus="for_timen"):
    """Rater hver fasit-time med dagens kode. Gir en liste med én rad per observasjon og en rad per time under.
    modus: se velg_post(). En høyde merket fra_bilde (anslag fra et bilde, ikke sagt) telles for seg, ikke i «høyde»."""
    fasit, timer = les(spot_id, obs_dir)
    spot = spot or spot_oppsett(spot_id)
    rader = []
    for o in fasit["observasjoner"]:
        tt = []
        for t in o["timer"]:
            rec = timer.get(t)
            if rec is not None and "observasjon" not in rec.get("bruk", ["observasjon"]):
                rec = None
            rec = velg_post(rec, t, modus)
            if rec is None or rec.get("inndata") is None:
                tt.append({"t": t, "mangler": True})
                continue
            r = rate(dict(rec["inndata"]), spot)
            eks, pm1 = stjerner_treff(r["stars"], o.get("stjerner"))
            hm = o.get("hoyde_m")
            bilde = bool(hm and hm.get("fra_bilde"))
            ht, avvik = hoyde_treff(r.get("surf_height"), hm)
            den_gang = rec.get("app_den_gang") or {}
            tt.append({"t": t, "mangler": False, "stars": r["stars"], "surf_height": r.get("surf_height"),
                       "low_reason": r.get("low_reason"), "uncertain": r.get("uncertain"), "kjoring": rec.get("kjoring"),
                       "ledetid_t": rec.get("ledetid_t"), "kilde": rec.get("kilde"), "den_gang": den_gang.get("stars"),
                       "eksakt": eks, "pm1": pm1, "hoyde_treff": None if bilde else ht, "hoyde_avvik": avvik,
                       "hoyde_bilde_treff": ht if bilde else None,
                       "ferdig_utc": rec.get("ferdig_utc"), "erstattet": bool(rec.get("erstattet")),
                       "ettertid_tatt_bort": rec.get("ettertid_tatt_bort"), "inndata": rec["inndata"],
                       "rekonstruert": bool(rec.get("rekonstruert"))})
        rader.append({"obs": o, "timer": tt})
    return rader


def oppsummer(rader):
    """Tellinger over timene som har både fasit og data. Bare poster med fasit true."""
    n = {"timer_stjerner": 0, "eksakt": 0, "pm1": 0, "timer_hoyde": 0, "hoyde": 0, "mangler": 0,
         "obs_stjerner": 0, "obs_eksakt": 0, "obs_pm1": 0, "den_gang_timer": 0, "den_gang_eksakt": 0, "den_gang_pm1": 0,
         "timer_hoyde_bilde": 0, "hoyde_bilde": 0, "erstattet": 0, "rekonstruert": 0}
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
        hb = [h for h in med if h.get("hoyde_bilde_treff") is not None]
        n["timer_hoyde_bilde"] = n.get("timer_hoyde_bilde", 0) + len(hb)
        n["hoyde_bilde"] = n.get("hoyde_bilde", 0) + sum(1 for h in hb if h["hoyde_bilde_treff"])
        n["erstattet"] = n.get("erstattet", 0) + sum(1 for h in med if h.get("erstattet"))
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
            "vindtype": wind_type(inn["wind_dir"], spot, inn.get("wind_speed"), inn.get("gust")) if inn.get("wind_dir") is not None else None,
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


def vurder_regler(spot_id="unstad", obs_dir=None, spot=None, modus="for_timen"):
    """Fasit-reglene: én rad per regel med timene der betingelsen slår til, ratet med dagens kode. modus: se velg_post()."""
    fasit, timer = les(spot_id, obs_dir)
    if not fasit.get("regler"):
        return []
    spot = spot or spot_oppsett(spot_id)
    # en time med en egen observasjon prøves ikke mot reglene: observasjonen slår regelen (sannhetshierarkiet i CLAUDE.md)
    obs_timer = {t for o in fasit["observasjoner"] for t in o["timer"]}
    rtimer = {t: velg_post(rec, t, modus) for t, rec in timer.items() if rec and "regel" in rec.get("bruk", []) and t not in obs_timer}
    rtimer = {t: rec for t, rec in rtimer.items() if rec and rec.get("inndata") is not None}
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


R2_KILDER = ("BarentsWatch", "GFS", "WW3")


def ww3_arkiv(spot_id):
    """WW3 for spoten: [(utstedt, {t: felt})] fra data/ww3/archive (bare verifisert tidsakse) og lageret fra hver
    kjøring i data/ww3/runs (fra 10.12.2026). Samme utstedelse i begge: lageret vinner."""
    import ww3_archive
    ut = {}
    for f in sorted(glob.glob(str(WW3_ARKIV / "*.json"))):
        d = json.loads(Path(f).read_text(encoding="utf-8"))
        if d.get("time_axis_verified") and d["spots"].get(spot_id):
            ut[_P(d["issued"])] = d["spots"][spot_id]
    for f in sorted(glob.glob(str(ww3_archive.RUNS_DIR / "*.json.gz"))):
        iss = dt.datetime.strptime(Path(f).name[:13], "%Y-%m-%dT%H").replace(tzinfo=dt.timezone.utc)
        u = ww3_archive.load_run(iss).get(spot_id)
        if u:
            ut[iss] = u
    return sorted(ut.items(), key=lambda x: x[0])


def ww3_for(arkiv, t, modus="for_timen"):
    """Siste WW3-utstedelse som har timen. for_timen: ferdig (utstedt + WW3_FERDIG_T) før timen. ettertid: utstedt <= timen."""
    lag = dt.timedelta(hours=WW3_FERDIG_T if modus == "for_timen" else 0)
    best = None
    for iss, u in arkiv:
        if iss + lag <= _P(t) and u.get(t) is not None:
            best = (iss, u[t])
    return best


def hs_ved_spoten(h, spot):
    """Hs ved spoten slik rate() regner den, UAVRUNDET (flat-sperra i rate() ser på det uavrundede tallet). Har rate() brukt
    lang sjø, regnes høyden på den omregnede timen."""
    r = rate(dict(h), spot)
    hh = {**h, **rating.long_sea(h, spot)} if "long_sea" in r else h
    return rating.spot_height(hh, spot)[0]


def kilde_hs(inn, spot, w):
    """Hs ved spoten fra hver kilde alene (None = kilden mangler, aldri 0). w: (utstedt, WW3-felt) eller None."""
    uten_bw = {k: v for k, v in inn.items() if not k.startswith("bw_")}
    hs = {"BarentsWatch": hs_ved_spoten(inn, spot) if inn.get("bw_height") is not None else None,
          "GFS": hs_ved_spoten(uten_bw, spot) if inn.get("swell_offshore") is not None else None, "WW3": None}
    if w and all(w[1].get(k) is not None for k in ("phs1", "pdir1", "ptp1")):
        hw = dict(uten_bw, swell_offshore=w[1]["phs1"], dir_offshore=w[1]["pdir1"], period=w[1]["ptp1"],
                  height_offshore=w[1].get("hs"), swell_model="ww3")
        hs["WW3"] = hs_ved_spoten(hw, spot)
    return hs


def flatt_per_kilde(rader, spot_id, spot, modus="for_timen"):
    """R2 (S80 1 a): sier kilden flatt eller surfbart, mot fasiten? Fasit flatt: høyeste stjerne 0 eller «flatt» i det som
    ble sagt; ellers surfbart. Kilden sier flatt når Hs × flat_hs_factor() < FLAT_HS_THRESHOLD (samme uttrykk som low_hs i
    rate(), uavrundet). Bare poster med fasit og stjerner, og timer med data (mangler telles ikke)."""
    fhf = rating.flat_hs_factor(spot)
    arkiv = ww3_arkiv(spot_id)
    ut = {k: {"n": 0, "riktig": 0, "bom": []} for k in R2_KILDER}
    timer = []
    for rad in rader:
        o = rad["obs"]
        if not o.get("fasit", True) or o.get("stjerner") is None:
            continue
        fasit_flatt = o["stjerner"].get("max") == 0 or "flatt" in (o.get("sagt") or "").lower()
        for h in rad["timer"]:
            if h["mangler"] or h.get("rekonstruert"):
                continue
            w = ww3_for(arkiv, h["t"], modus)
            hs = kilde_hs(h["inndata"], spot, w)
            sier = {}
            for k in R2_KILDER:
                if hs[k] is None:
                    continue
                sier[k] = hs[k] * fhf < rating.FLAT_HS_THRESHOLD
                ut[k]["n"] += 1
                if sier[k] == fasit_flatt:
                    ut[k]["riktig"] += 1
                else:
                    ut[k]["bom"].append(h["t"])
            timer.append({"t": h["t"], "fasit_flatt": fasit_flatt, "hs": hs, "sier_flatt": sier,
                          "ww3_utstedt": w[0].strftime("%Y-%m-%dT%HZ") if w else None})
    return {"kilder": ut, "timer": timer, "flat_hs_factor": fhf, "grense_m": rating.FLAT_HS_THRESHOLD / fhf}


def _pct(a, b):
    return f"{a} av {b} ({round(100 * a / b)} %)" if b else "–"


FORBEHOLD = {
    "unstad": ["27.09 («Offshore and big») har ingen stjerner og ingen meter, og teller ikke. 22.11 er bare «minst 1»: ±1 er da alltid et treff.",
               "Sept/okt-timene er fra git-historikken (inndata uten samlet sjø og vindsjø-del ute, så regelen for lang sjø kan ikke slå til der). "
               "21.-22.11 er fra varselet 21.11 kl. 11Z (22.11 med 25 t ledetid). 2.12 er fra inndata-arkivet kl. 02Z (7-9 t ledetid). "
               "3.-9.12 er fra «varsel»-artifacts med 0-2 t ledetid. 10.-13.12 er fra inndata-arkivet kl. 02Z (5-7 t ledetid, "
               "den siste lokale kjøringen med inndata før timen; senere kjøringer finnes bare som artifacts). 10.12, 12.12 og 13.12 har "
               "ingen høyde (None): storyene kan ikke måles. 11.12 har 0,5-0,8 m fra bilde (telles for seg) og er merket nordsvell (S74).",
               "Før timen: 21.11 kl. 11Z er «mangler», fordi varselet kl. 11Z ble lagret kl. 11.08Z og ingen tidligere kjøring er lagret. "
               "21.-22.11 er regnet uten samlet sjø og vindsjø ute (hentet fra Open-Meteo 24.11). Sept/okt og 3.-9.12 med ledetid 0 "
               "bruker kjøringen før (ferdig før timen).",
               "Story 2 fra 10.12 («Wooops») har ukjent klokkeslett og ingen timer, så den teller ikke. Flatehøyden fra bildet "
               "(2,0-6,5 m, to målinger som er uenige) står i posten, men er ikke surfehøyde og telles aldri."],
    "grotfjord": ["Klokkeslettene er ikke sagt; timene er de testene og kildesammenligningen i STATUS.md bruker. «Helt flatt» er 0 stjerner og 0 m.",
                  "24.09 kl. 09Z er testens rekonstruksjon fra Windy (første kjøring er kl. 11Z): vist, men ikke telt.",
                  "Timene er fra git-historikken (0-1 t ledetid). Kjøringer før 27.09 kl. 12Z har fått bw_dir + 180.",
                  "Før timen: fem timer med ledetid 0 bruker kjøringen før (ferdig 35-61 min inn i timen). Stjernene er de samme."],
    "lenangsoyra": ["Klokkeslettet er ikke sagt; timene er de STATUS.md bruker. «Ikke surfbart» er 0-1 stjerner. Timene er fra git-historikken.",
                    "R2: «ikke surfbart» med 0-1 stjerner regnes som surfbart i R2-definisjonen (høyeste stjerne 0 eller «flatt»), "
                    "så alle kildene står med bom her. Det er definisjonen, ikke kildene.",
                    "Før timen: kjøringene kl. 10Z og 12Z ble ferdige 11.01Z og 12.41Z, så timene bruker kjøringene kl. 06Z og 10Z."],
    "russelv": ["Observert kl. 09-10Z, men første lagrede kjøring er 16.11 kl. 11Z (publisert varsel). Kl. 11Z er med, som i test 31.",
                "Stjernene 1-2 er målet i svar.md. «Sett rundt 1 m» er målt mot surfehøyden (ca., ± toleransen).",
                "Før timen: varselet kl. 11Z ble lagret 11.25Z, og ingen tidligere kjøring er lagret lokalt. Alle tre timene er da «mangler»."],
    "breivikeidet": ["Timene er testenes (34, 36 og 46): publiserte varsler 16.11 kl. 18Z, 21.11 kl. 11Z og 25.11 kl. 23Z, med 9-23 t ledetid. "
                     "Ingen lagret kjøring er nærmere timen. Høydespennene er de som står i CLAUDE.md."],
    "farstadsanden": ["15.10 kl. 15Z (17:20-17:50 norsk tid) er fra kjøringen 15.10 kl. 15Z med det nye BarentsWatch-punktet (test 27).",
                      "Regeltimene: git-historikken 05.-14.10 (det gamle punktet i brytesonen), inndata-arkivet og «varsel»-artifacts 25.11-9.12. "
                      "Alle lyse timer med høyst 24 t ledetid. Magnus sine regler er lest som «bomtur» = 0-1 og «bra» = minst 3 stjerner.",
                      "Før timen: kjøringen 15.10 kl. 15Z ble lagret 15.54Z, etter observasjonen (15.20-15.50Z). Siste kjøring ferdig før timen "
                      "er 14.10 kl. 19Z (git-historikken, det gamle BarentsWatch-punktet, 20 t ledetid), og den gir 3 stjerner mot 4-5. "
                      "Regeltimene med ledetid 0 bruker kjøringen før, innenfor 24 t."],
}


def rapport(rader, spot_id="unstad", commit=None, regler=None, niva=1, ettertid=None, r2=None):
    """Seksjonen for én spot (niva 1: egen fil med # overskrift; niva 2: del av den samlede rapporten).
    rader/regler/r2 er «før timen» (modus for_timen). ettertid: (rader, regler, r2) med data hentet i ettertid, vist ved siden av."""
    n = oppsummer(rader)
    ne = oppsummer(ettertid[0]) if ettertid else None
    et_stars = {(rad["obs"]["id"], h["t"]): h for rad in (ettertid[0] if ettertid else []) for h in rad["timer"]}
    h1, h2 = "#" * niva, "#" * (niva + 1)
    L = [f"{h1} Treffrapport {spot_id}: dagens app mot fasiten" if niva == 1 else f"{h1} {spot_id}", "",
         f"Fasiten: `data/observasjoner/{spot_id}.json`. Varseltimene: `data/observasjoner/{spot_id}_timer.json`.", "",
         f"{h2} Sammendrag", "",
         f"- Stjerner, eksakt (innenfor fasitens spenn): {_pct(n['eksakt'], n['timer_stjerner'])} timer.",
         f"- Stjerner, ±1: {_pct(n['pm1'], n['timer_stjerner'])} timer.",
         f"- Per observasjon (minst halvparten av timene treffer): eksakt {_pct(n['obs_eksakt'], n['obs_stjerner'])}, ±1 {_pct(n['obs_pm1'], n['obs_stjerner'])}.",
         f"- Høyde (der den er sagt): {_pct(n['hoyde'], n['timer_hoyde'])} timer innenfor spennet (± {_f(HOYDE_TOL_M, 1)} m for «ca.»)."
         + (f" Høyde fra bilde (anslag, telles for seg): {_pct(n['hoyde_bilde'], n['timer_hoyde_bilde'])}." if n["timer_hoyde_bilde"] else ""),
         f"- Appen den gang (samme timer, der det er lagret): eksakt {_pct(n['den_gang_eksakt'], n['den_gang_timer'])}, ±1 {_pct(n['den_gang_pm1'], n['den_gang_timer'])}.",
         f"- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): {n['mangler']}."
         + (f" Rekonstruerte timer (vist, ikke telt): {n['rekonstruert']}." if n.get("rekonstruert") else "")
         + (f" Timer der kjøringen med timemerket ikke var ferdig før timen, og en tidligere kjøring er brukt: {n['erstattet']}." if n["erstattet"] else ""),
         ] + ([f"- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt {_pct(ne['eksakt'], ne['timer_stjerner'])}, "
               f"±1 {_pct(ne['pm1'], ne['timer_stjerner'])}, høyde {_pct(ne['hoyde'], ne['timer_hoyde'])}, mangler {ne['mangler']}."] if ne else []) + ["",
         f"{h2} Per observasjon", "",
         "| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for rad in rader:
        o = rad["obs"]
        med = [h for h in rad["timer"] if not h["mangler"] and not h.get("rekonstruert")]
        timer = ", ".join(h["t"][11:13] for h in rad["timer"]) or "klokkeslett ukjent (ingen timer)"
        ref = "" if o.get("fasit", True) else " (modell, aldri fasit)"
        cnt = lambda k: (f"{sum(1 for h in med if h[k])}/{sum(1 for h in med if h[k] is not None)}"
                         if any(h[k] is not None for h in med) else "–")
        vis = lambda h: "mangler" if h["mangler"] else _f(h.get("stars")) + ("r" if h.get("rekonstruert") else "")
        L.append(f"| {o['id']}{ref} | {o['sagt'][:70]} | {_spenn(o.get('stjerner'))} | {_hspenn(o.get('hoyde_m'))} | "
                 f"{o['dato'][8:10]}.{o['dato'][5:7]} {timer} | {' '.join(vis(h) for h in rad['timer'])} | "
                 f"{' '.join(_f(h.get('surf_height')) for h in rad['timer'] if not h['mangler']) or '–'} | {cnt('eksakt')} | {cnt('pm1')} | {cnt('hoyde_treff')} | "
                 f"{' '.join(_f(h.get('den_gang')) for h in med) or '–'} |")
    L += ["", f"{h2} Per time", "",
          "Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid "
          "(kjøringen med timemerket, alle felt), der de er ulike.", "",
          "| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for rad in rader:
        for h in rad["timer"]:
            e = et_stars.get((rad["obs"]["id"], h["t"]))
            es = "–" if e is None else ("mangler" if e["mangler"] else str(e["stars"]))
            if h["mangler"]:
                L.append(f"| {h['t']} | {rad['obs']['id']} | mangler | – | – | – | – | – | – | – | – | – | – | {es} |")
                continue
            ht = "–" if h["hoyde_treff"] is None else f"{_f(h['hoyde_treff'])} ({_f(h['hoyde_avvik'])})"
            if h.get("hoyde_bilde_treff") is not None:
                ht = f"fra bilde: {_f(h['hoyde_bilde_treff'])} ({_f(h['hoyde_avvik'])})"
            kj = "rekonstruert (ikke telt)" if h.get("rekonstruert") else (h["kjoring"] or "–") + (" (tidligere kjøring)" if h.get("erstattet") else "")
            if h.get("ettertid_tatt_bort"):
                kj += " (uten felt hentet i ettertid)"
            fe = h["ferdig_utc"][5:16].replace("T", " ") if h.get("ferdig_utc") else "–"
            L.append(f"| {h['t']} | {rad['obs']['id']} | {kj} | {fe} | {_f(h['ledetid_t'], 0)} | {h['stars']} | {_f(h['surf_height'])} | "
                     f"{_f(h['low_reason'])} | {_f(h['uncertain'])} | {_f(h['eksakt'])} | {_f(h['pm1'])} | {ht} | {_f(h['den_gang'])} | "
                     f"{es if e is not None and (e['mangler'] or e['stars'] != h['stars']) else ''} |")
    if r2 and any(r2["kilder"][k]["n"] for k in R2_KILDER):
        r2e = ettertid[2] if ettertid else None
        L += ["", f"{h2} Flatt eller surfbart per kilde (R2)", "",
              f"Flat-sperra slik koden har den: Hs ved spoten × flat_hs_factor ({_f(r2['flat_hs_factor'], 3)}) under "
              f"{_f(rating.FLAT_HS_THRESHOLD)} m, altså {_f(r2['grense_m'], 3)} m ved spoten, uavrundet. Fasit flatt: høyeste stjerne 0 "
              f"eller «flatt» i det som ble sagt (0-1 og «ikke surfbart» regnes som surfbart). WW3 før timen: utstedt + {WW3_FERDIG_T} t før timen.", "",
              "| kilde | før timen | med data hentet i ettertid | bom før timen |", "|---|---|---|---|"]
        for k in R2_KILDER:
            a = r2["kilder"][k]
            b = r2e["kilder"][k] if r2e else None
            L.append(f"| {k} | {_pct(a['riktig'], a['n'])} | {_pct(b['riktig'], b['n']) if b else '–'} | "
                     f"{', '.join(t[5:13].replace('T', ' ') for t in a['bom']) or '–'} |")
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


def _totaltabell(resultater, modus, L):
    L += ["| spot | obs. | timer | eksakt | ±1 | per obs. eksakt | per obs. ±1 | høyde | den gang eksakt | den gang ±1 | mangler | regeltreff (sum over regler) | regel eksakt | regel ±1 |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    tot, rtot = {}, {}
    for sid, res in resultater.items():
        rader, regler = res[modus][0], res[modus][1]
        n, nr = oppsummer(rader), oppsummer_regler(regler)
        for k, v in n.items():
            tot[k] = tot.get(k, 0) + v
        for k, v in nr.items():
            rtot[k] = rtot.get(k, 0) + v
        L.append(_totalrad(sid, n, nr))
    L.append(_totalrad("**alle**", tot, rtot))
    return tot, rtot


def rapport_alle(resultater, commit=None):
    """Den samlede rapporten: totalen øverst, så én seksjon per spot.
    resultater: {spot: {"for_timen": (rader, regler, r2), "ettertid": (rader, regler, r2)}}."""
    L = ["# Treffrapport: dagens app mot fasiten, alle spots", "",
         f"Laget av `fetcher/treffrapport.py`{' på commit ' + commit if commit else ''}. Fasiten: `data/observasjoner/<spot>.json`. "
         "Varseltimene: `data/observasjoner/<spot>_timer.json`, ratet med dagens kode "
         "(`rating.rate()` og `backtest.prepare_spot()`). Dette er en rapport, ikke en test.", "",
         "**Før timen = da kjøringen var ferdig** (S80 2 a, 13.12.2026). Hovedtallene bruker bare data som fantes før timen startet: "
         "kjøringen må ha vært ferdig (`ferdig_utc`) før timen, og felt hentet senere (`ettertid_felt`) tas bort. "
         "Tallene med data hentet i ettertid (kjøringens timemerke <= timen og alle felt, slik rapporten var før 13.12) står under.", "",
         "## Totalt, før timen", ""]
    _totaltabell(resultater, "for_timen", L)
    L += ["", "## Totalt, med data hentet i ettertid", ""]
    _totaltabell(resultater, "ettertid", L)
    L += ["", "Prosentene står i seksjonene. «Per obs.»: en observasjon treffer når minst halvparten av timene treffer. "
          "Regeltimene (Farstadsanden) er Magnus sine regler og Nordneset, prøvd på alle lyse timer; de telles for seg, ikke i «timer».", ""]
    for sid, res in resultater.items():
        rader, regler, r2 = res["for_timen"]
        L.append(rapport(rader, sid, regler=regler, niva=2, ettertid=res["ettertid"], r2=r2))
    L += ["## Felles forbehold", "",
          "- Høyden måles mot appens surfehøyde (Komar og Gaughan × surf_factor), ikke mot settene.",
          "- Loggene fra det private repoet er ikke med lokalt, så surf_factor er prior eller standard, som i testlaben.",
          "- En time uten lagret kjøring som var ferdig før timen er «mangler» og telles verken som treff eller bom (aldri 0).",
          f"- WW3 (R2): fila for utstedelsen T regnes som ferdig T + {WW3_FERDIG_T} t. I `data/ww3/runs` kom den tidligst T + 5 t 20 min.",
          "- Ferdig-tidene er commit-tiden (git-historikken, inndata-arkivet, `data/forecast_archive`) eller tiden artifacten ble laget. "
          "Commit-tiden kan ligge litt etter at kjøringen var ferdig, så regelen er heller for streng enn for slapp.", ""]
    return "\n".join(L)


def _totalrad(sid, n, nr):
    frac = lambda a, b: f"{a}/{b}" if b else "–"
    return (f"| {sid} | {n['obs_stjerner']} | {n['timer_stjerner']} | {frac(n['eksakt'], n['timer_stjerner'])} | {frac(n['pm1'], n['timer_stjerner'])} | "
            f"{frac(n['obs_eksakt'], n['obs_stjerner'])} | {frac(n['obs_pm1'], n['obs_stjerner'])} | {frac(n['hoyde'], n['timer_hoyde'])} | "
            f"{frac(n['den_gang_eksakt'], n['den_gang_timer'])} | {frac(n['den_gang_pm1'], n['den_gang_timer'])} | {n['mangler']} | "
            f"{nr['timer'] or '–'} | {frac(nr['eksakt'], nr['timer'])} | {frac(nr['pm1'], nr['timer'])} |")


def vurder_alt(sid, spot=None):
    """Begge modusene for én spot: {"for_timen": (rader, regler, r2), "ettertid": (...)}."""
    sp = spot or spot_oppsett(sid)
    ut = {}
    for modus in MODUS:
        rader = vurder(sid, spot=sp, modus=modus)
        ut[modus] = (rader, vurder_regler(sid, spot=sp, modus=modus), flatt_per_kilde(rader, sid, sp, modus))
    return ut


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    spots = argv or fasit_spots()
    # Unstad først (den største fasiten), så resten alfabetisk
    spots = sorted(spots, key=lambda s: (s != "unstad", s))
    resultater = {}
    for sid in spots:
        resultater[sid] = vurder_alt(sid)
        for modus in MODUS:
            rader, regler, r2 = resultater[sid][modus]
            n, nr = oppsummer(rader), oppsummer_regler(regler)
            print(f"{sid} [{modus}]: eksakt {n['eksakt']}/{n['timer_stjerner']}, ±1 {n['pm1']}/{n['timer_stjerner']}, høyde {n['hoyde']}/{n['timer_hoyde']}, "
                  f"mangler {n['mangler']}" + (f"; regler: eksakt {nr['eksakt']}/{nr['timer']}, ±1 {nr['pm1']}/{nr['timer']}" if nr["timer"] else "")
                  + "; R2 " + ", ".join(f"{k} {r2['kilder'][k]['riktig']}/{r2['kilder'][k]['n']}" for k in R2_KILDER))
    ut = OBS_DIR / "treff.md"
    ut.write_text(rapport_alle(resultater), encoding="utf-8")
    print(f"skrevet til {ut.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
