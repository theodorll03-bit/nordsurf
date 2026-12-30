"""Regresjonstester for fasiten (svar.md 23.12.2026 kl. 23.45, punkt S2).

Én låst time for hver time i fasiten (data/observasjoner/<spot>.json), alle spots, med de ekte inndataene fra
kjøringen som var FERDIG før timen startet (treffrapport.velg_post(..., "for_timen"), samme regel som
treffrapporten). Hver time er merket:
  - «treff»: appens stjerner ligger i fasitens spenn (og surfehøyden i fasitens høydespenn der høyden er sagt)
  - «kjent bom»: appen bommer i dag på stjernene eller høyden
  - «uten stjernefasit»: observasjonen har ingen stjerner (f.eks. bare et sitat); bare låst, ikke telt
  - «rekonstruert»: timen er ikke et ekte varsel (f.eks. Grøtfjord 24.09 kl. 09Z fra Windy); låst, ikke telt
Farstadsanden sine fasit-regler (Nordneset, Magnus) er med som egne timer (type «regel»): hver lyse time der
regelens betingelse slo til ved byggingen.

Testen låser dagens stjerner (eksakt) og surfehøyde (± max(HOYDE_TOL_M, HOYDE_TOL_REL × låst høyde); None skal
forbli None - manglende data er aldri 0). Feiler med én av to tydelige meldinger:
  - «TREFF ØDELAGT»: en time som traff fasiten, gjør det ikke lenger. Det er en regresjon.
  - «KJENT BOM RETTET»: en kjent bom treffer nå fasiten. Bra - men låsen må oppdateres (kjør --bygg) i samme PR.
  - «ENDRET»: stjerner, høyde eller low_reason endret uten at treff/bom endret seg (låsen må oppdateres hvis
    endringen er ment). low_reason låses eksakt (fysikk-kontrolløren 24.12.2026: Nordneset sin treffer_ikke).

Uten nett. Inndataene og kalibreringsdataene (eksponering del C, BarentsWatch-par, lært eksponering del B) er
frosset i fetcher/testdata/fasit_regresjon.json.gz, så henterens læringsdata (som endres hver kjøring) ikke
flytter testen. Det som IKKE er frosset, og derfor fanges: rating.py, fetch/backtest/calibrate sin spot-oppsett-kjede
og spots.json (en endret facing/vindu gir ny sjekksum, og den frosne eksponeringen faller da bort - testen feiler,
som den skal).

Grenser (bevisst): fordi kalibreringsdataene er frosset, fanger testen IKKE en ny exposure_baseline.json med
samme sjekksum (f.eks. en geometrirettelse), nye BarentsWatch-par eller ny lært eksponering. Slike endringer vurderes
med treffrapporten (fetcher/treffrapport.py) eller testlaben, og låsen bygges på nytt med --bygg når de er ment.
Høydetoleransen betyr også at 0 kan bli 0,14 m uten melding; stjernene og low_reason er låst eksakt.

Kjør:   python fetcher/test_fasit_regresjon.py            (testen, under 60 s, egen vaktpost GRENSE_S)
        python fetcher/test_fasit_regresjon.py --bygg     (bygger utdraget på nytt fra data/ - bare når fasiten
                                                           eller en ment endring skal låses; vis diffen i PR-en)"""
import copy
import datetime as dt
import gzip
import json
import os
import sys
import threading
import time
from pathlib import Path

GRENSE_S = 90   # egen hard grense (CLAUDE.md: ingen test uten tidsgrense). Målet er under 60 s.


def _vaktpost():
    print(f"test_fasit_regresjon: over {GRENSE_S} s - avbryter (heng er en feil)", flush=True)
    os._exit(2)


_t = threading.Timer(GRENSE_S, _vaktpost)
_t.daemon = True
_t.start()

sys.path.insert(0, str(Path(__file__).resolve().parent))
import warnings  # noqa: E402

warnings.filterwarnings("ignore")
import backtest  # noqa: E402
import calibrate  # noqa: E402
import fetch  # noqa: E402
import treffrapport as tr  # noqa: E402
from rating import rate  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UTDRAG = Path(__file__).resolve().parent / "testdata" / "fasit_regresjon.json.gz"
HOYDE_TOL_M = 0.15
HOYDE_TOL_REL = 0.10


def spot_fra_frosset(spot_id, frosset, spots):
    """Spot-oppsettet som treffrapport.spot_oppsett(), men med de frosne kalibreringsdataene."""
    return backtest.prepare_spot(spot_id, spots,
                                 {spot_id: frosset["exposure_baseline"]} if frosset["exposure_baseline"] else {},
                                 {spot_id: frosset["bw_calibration"]} if frosset["bw_calibration"] is not None else {},
                                 calibrate.learn(spot_id, []),
                                 exposure_learned={spot_id: frosset["exposure_learned"]} if frosset["exposure_learned"] is not None else {})


def _r(x):
    return None if x is None else round(x, 3)


def klassifiser(stars, surf, stjerner, hoyde_m, rekonstruert):
    """(status, stjerne_treff, hoyde_treff). hoyde_treff None der høyden ikke er sagt, eller er et anslag fra bilde."""
    if rekonstruert:
        return "rekonstruert", None, None
    eks, _ = tr.stjerner_treff(stars, stjerner)
    ht = None
    if hoyde_m and not hoyde_m.get("fra_bilde"):
        ht, _ = tr.hoyde_treff(surf, hoyde_m)
    if eks is None:
        return "uten stjernefasit", None, ht
    return ("treff" if eks and ht is not False else "kjent bom"), eks, ht


# ---------------------------------------------------------------------------
# Bygging (--bygg)
# ---------------------------------------------------------------------------

def bygg():
    spots_alle = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"]
    status = {s["id"]: s.get("status") for s in spots_alle}
    spots = backtest.load_spots()
    exp_base = json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8")) if backtest.EXPOSURE_BASELINE.exists() else {}
    bw_cal = json.loads(backtest.BW_CALIB.read_text(encoding="utf-8")) if backtest.BW_CALIB.exists() else {}
    exp_l = json.loads(fetch.EXPOSURE_LEARNED.read_text(encoding="utf-8")) if fetch.EXPOSURE_LEARNED.exists() else {}
    spot_ids = sorted(p.stem for p in tr.OBS_DIR.glob("*.json") if not p.stem.endswith("_timer"))
    ut = {"bygget": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
          "kilde": "data/observasjoner/<spot>.json og <spot>_timer.json (treffrapport.velg_post, modus for_timen)",
          "toleranse": {"hoyde_m": HOYDE_TOL_M, "hoyde_rel": HOYDE_TOL_REL},
          "spots": {}, "inndata": {}, "timer": [], "mangler": []}
    for sid in spot_ids:
        assert status.get(sid) != "hemmelig", f"{sid} har status hemmelig - skal aldri i git"
        assert sid in spots, f"{sid} har fasit, men er ikke en aktiv spot i spots.json"
        frosset = {"exposure_baseline": exp_base.get(sid), "bw_calibration": bw_cal.get(sid), "exposure_learned": exp_l.get(sid)}
        ut["spots"][sid] = frosset
        spot = spot_fra_frosset(sid, frosset, spots)
        assert spot == tr.spot_oppsett(sid), f"{sid}: frosset oppsett avviker fra treffrapportens"
        fasit, timer = tr.les(sid)

        def lås(t, rec, art, ref, stjerner, hoyde_m, sagt):
            key = f"{sid}|{t}"
            ut["inndata"].setdefault(key, rec["inndata"])
            assert ut["inndata"][key] == rec["inndata"], key
            r = rate(copy.deepcopy(rec["inndata"]), spot)
            stt, eks, ht = klassifiser(r["stars"], r.get("surf_height"), stjerner, hoyde_m, rec.get("rekonstruert"))
            ut["timer"].append({"spot": sid, "t": t, "type": art, "ref": ref, "sagt": (sagt or "")[:90],
                                "fasit_stjerner": stjerner, "fasit_hoyde_m": hoyde_m,
                                "kjoring": rec.get("kjoring"), "ferdig_utc": rec.get("ferdig_utc"),
                                "ledetid_t": rec.get("ledetid_t"), "erstattet": bool(rec.get("erstattet")),
                                "stars": r["stars"], "surf_height": _r(r.get("surf_height")),
                                "low_reason": r.get("low_reason"), "status": stt, "stjerne_treff": eks, "hoyde_treff": ht})

        obs_timer = set()
        for o in fasit["observasjoner"]:
            obs_timer |= set(o["timer"])
            if not o.get("fasit", True):
                continue   # f.eks. Surfline: modell, aldri fasit
            for t in o["timer"]:
                rec0 = timer.get(t)
                if rec0 is not None and "observasjon" not in rec0.get("bruk", ["observasjon"]):
                    rec0 = None
                rec = tr.velg_post(rec0, t, "for_timen")
                if rec is None or rec.get("inndata") is None:
                    if rec0 is None:
                        grunn = "ingen lagret varseltime"
                    elif rec0.get("ferdig_utc") is None:
                        grunn = "ferdig-tiden til kjøringen er ukjent"
                    else:
                        grunn = (f"kjøringen {rec0.get('kjoring')} ble ferdig {rec0.get('ferdig_utc')}, etter timen, "
                                 "og ingen tidligere kjøring er lagret")
                    ut["mangler"].append({"spot": sid, "t": t, "ref": o["id"], "grunn": grunn})
                    continue
                lås(t, rec, "observasjon", o["id"], o.get("stjerner"), o.get("hoyde_m"), o.get("sagt"))
        for regel in fasit.get("regler") or []:
            if not regel.get("fasit", True):
                continue
            for t in sorted(timer):
                rec0 = timer[t]
                if not rec0 or "regel" not in rec0.get("bruk", []) or t in obs_timer:
                    continue
                rec = tr.velg_post(rec0, t, "for_timen")
                if rec is None or rec.get("inndata") is None:
                    continue   # regeltimer uten data før timen prøves ikke (som treffrapporten)
                if not tr.regel_slar_til(regel["betingelse"], tr.regel_felt(rec["inndata"], spot)):
                    continue
                lås(t, rec, "regel", regel["id"], regel.get("stjerner"), None, regel.get("sagt"))
    UTDRAG.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(ut, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    UTDRAG.write_bytes(gzip.compress(raw, mtime=0))
    print(f"skrevet {UTDRAG.relative_to(ROOT)}: {len(ut['timer'])} timer, {len(ut['mangler'])} mangler, "
          f"{UTDRAG.stat().st_size // 1024} KB")
    return ut


# ---------------------------------------------------------------------------
# Testen
# ---------------------------------------------------------------------------

def test():
    start = time.monotonic()
    d = json.loads(gzip.decompress(UTDRAG.read_bytes()).decode("utf-8"))
    spots_alle = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))["spots"]
    status = {s["id"]: s.get("status") for s in spots_alle}
    for sid in d["spots"]:
        assert status.get(sid) != "hemmelig", f"utdraget har spoten {sid} med status hemmelig - skal aldri i git"
    spots = backtest.load_spots()
    oppsett = {sid: spot_fra_frosset(sid, d["spots"][sid], spots) for sid in d["spots"]}
    tol_m, tol_rel = d["toleranse"]["hoyde_m"], d["toleranse"]["hoyde_rel"]
    feil = {"TREFF ØDELAGT": [], "KJENT BOM RETTET": [], "ENDRET": []}
    teller = {}
    for h in d["timer"]:
        sid = h["spot"]
        r = rate(copy.deepcopy(d["inndata"][f"{sid}|{h['t']}"]), oppsett[sid])
        stars, surf = r["stars"], _r(r.get("surf_height"))
        stt, _, _ = klassifiser(stars, surf, h["fasit_stjerner"], h["fasit_hoyde_m"], h["status"] == "rekonstruert")
        k = teller.setdefault((sid, h["type"]), {})
        k[h["status"]] = k.get(h["status"], 0) + 1
        if h["surf_height"] is None or surf is None:
            hoyde_ok = h["surf_height"] is None and surf is None
        else:
            hoyde_ok = abs(surf - h["surf_height"]) <= max(tol_m, tol_rel * h["surf_height"]) + 1e-9
        grunn_ok = r.get("low_reason") == h["low_reason"]   # f.eks. Nordneset: treffer_ikke skal ikke bli en annen grunn i det stille
        if stars == h["stars"] and hoyde_ok and grunn_ok and stt == h["status"]:
            continue
        linje = (f"{sid} {h['t']} ({h['type']} {h['ref']}, fasit {tr._spenn(h['fasit_stjerner'])} ★"
                 f"{', ' + tr._hspenn(h['fasit_hoyde_m']) if h['fasit_hoyde_m'] else ''}): låst {h['stars']} ★ / "
                 f"{tr._f(h['surf_height'])} m, grunn {h['low_reason']} ({h['status']}), nå {stars} ★ / {tr._f(surf)} m, "
                 f"grunn {r.get('low_reason')} ({stt})")
        if h["status"] == "treff" and stt != "treff":
            feil["TREFF ØDELAGT"].append(linje)
        elif h["status"] == "kjent bom" and stt == "treff":
            feil["KJENT BOM RETTET"].append(linje)
        else:
            feil["ENDRET"].append(linje)
    for (sid, art), k in sorted(teller.items()):
        print(f"  {sid:14s} {art:11s} " + ", ".join(f"{n} {s}" for s, n in sorted(k.items())))
    for m in d["mangler"]:
        print(f"  mangler inndata: {m['spot']} {m['t']} ({m['ref']}): {m['grunn']}")
    if any(feil.values()):
        tekst = []
        if feil["TREFF ØDELAGT"]:
            tekst.append(f"TREFF ØDELAGT ({len(feil['TREFF ØDELAGT'])}): timer som traff fasiten, gjør det ikke lenger. "
                         "Det er en regresjon - rett koden, eller vis hvorfor fasiten er feil:")
            tekst += ["  " + x for x in feil["TREFF ØDELAGT"]]
        if feil["KJENT BOM RETTET"]:
            tekst.append(f"KJENT BOM RETTET ({len(feil['KJENT BOM RETTET'])}): kjente bom treffer nå fasiten. Bra! "
                         "Lås det nye resultatet: python fetcher/test_fasit_regresjon.py --bygg, og ta med "
                         "fetcher/testdata/fasit_regresjon.json.gz i samme PR:")
            tekst += ["  " + x for x in feil["KJENT BOM RETTET"]]
        if feil["ENDRET"]:
            tekst.append(f"ENDRET ({len(feil['ENDRET'])}): stjerner, høyde eller grunn (low_reason) utenfor låsen (høyde ± max({tol_m} m, "
                         f"{round(tol_rel * 100)} %)) uten at treff/bom endret seg. Er endringen ment, lås den med --bygg:")
            tekst += ["  " + x for x in feil["ENDRET"]]
        raise AssertionError("\n".join(tekst))
    n = len(d["timer"])
    print(f"test_fasit_regresjon: {n} låste timer uendret, {len(d['mangler'])} uten inndata før timen "
          f"(utdraget bygget {d['bygget']}), {time.monotonic() - start:.1f} s - OK")


if __name__ == "__main__":
    if "--bygg" in sys.argv[1:]:
        bygg()
    test()
