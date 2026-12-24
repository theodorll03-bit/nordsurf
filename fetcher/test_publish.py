"""S2 (14.10.2026) og Tillegg 2 (15.10.2026): de delte datafilene.

oversikt-2: docs/data/oversikt.json har per spot bare meta (publish.META_FIELDS), «naa»
(nå-timen og de tre neste, kompakte) og «dager» (dagssammendrag for 7 døgn) - ingen timer.
Regelen for «beste time» (flest stjerner, ved likhet høyest surf_height, bare timer der lyset
ikke er «mørkt», ukjent lys teller ikke) ligger i publish.best_hour() og testes her, så appen
og forsiden alltid er enige (appen regner den ikke selv lenger for oversikten).
spots/<id>.json har spotens hele meta og alle timene unntatt DETAIL_EXCLUDE.

Mål: oversikt.json under 60 KiB gzip ved 100 spots (syntetiske, fetcher/synthetic_spots.py).
Kjør: python fetcher/test_publish.py (ingen nett, under 10 s)."""
import copy
import datetime as dt
import gzip
import json
import re
import sys
import tempfile
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
import publish  # noqa: E402
import synthetic_spots  # noqa: E402

FIXTURE = ROOT / "fetcher" / "fixtures" / "forecast.json"
OSLO = ZoneInfo("Europe/Oslo")


def t_of(h):
    return dt.datetime.fromisoformat(h["t"].replace("Z", "+00:00"))


def main():
    fc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    before = copy.deepcopy(fc)
    overview, details = publish.split(fc)
    assert fc == before, "split() skal ikke endre varselet"
    now = t_of({"t": fc["generated"]})

    # 1. oversikten: meta, nå-timene og dagene - ingen timer
    assert overview["format"] == "oversikt-2" and [s["id"] for s in overview["spots"]] == [s["id"] for s in fc["spots"]]
    for o, s in zip(overview["spots"], fc["spots"]):
        assert "hours" not in o, f"{s['id']}: oversikten skal ikke ha timer"
        assert set(o) - {"naa", "dager"} <= set(publish.META_FIELDS), f"{s['id']}: ekstra meta i oversikten {set(o) - {'naa', 'dager'} - set(publish.META_FIELDS)}"
        if isinstance(s.get("calibration"), dict):
            assert "transfer_used" in o["calibration"] and "exposure_curve" not in o["calibration"], "kalibreringen uten kurven i oversikten"
        assert o.get("local_rules") == s.get("local_rules")
        assert o["region"] and o["spot"]["lat"] and o["name"] == s["name"]
        # nå-timen = den første timen som ikke er over ved «generated», og de tre neste (seks etter kveldens siste kjøring)
        want = [h for h in s["hours"] if t_of(h) + dt.timedelta(hours=1) > now][:publish.naa_hours(now)]
        assert [h["t"] for h in o["naa"]] == [h["t"] for h in want], f"{s['id']}: naa {[h['t'] for h in o['naa']]}"
        for oh, h in zip(o["naa"], want):
            assert set(oh) <= set(publish.NAA_FIELDS) | {"bw_height"}, f"{s['id']}: ekstra felt {set(oh) - set(publish.NAA_FIELDS)}"
            assert oh["stars"] == h["stars"] and oh.get("low_reason") == h.get("low_reason") and oh["light"] == h["light"]
            if h.get("surf_height") is not None:
                assert abs(oh["surf_height"] - h["surf_height"]) < 0.006, "surfehøyden avrundet til 2 desimaler, ikke endret"
            assert ("bw_height" in oh) == (h.get("low_reason") in publish.BW_WHEN and h.get("bw_height") is not None), "bw_height bare der regel (c) krever det"
            assert "daylight" not in oh or oh.get("light") is None
        assert all(("local_rules" in oh) == (h.get("local_rules") is not None) for oh, h in zip(o["naa"], want)), "local_rules følger nå-timen når den finnes (ordet ved 0 stjerner)"
        assert len(o["dager"]) == publish.SUMMARY_DAYS and o["dager"][0]["d"] == now.astimezone(OSLO).date().isoformat()
    print(f"1: oversikt-2 med {len(overview['spots'])} spots: meta ({len(publish.META_FIELDS)} felt), {publish.naa_hours(now)} nå-timer og {publish.SUMMARY_DAYS} dager per spot, ingen timer - OK")

    # 1c. bw_tillit og andel_forelopig (23.11.2026): følger spoten inn i oversikten når de er satt, og legges aldri til
    fc_f = copy.deepcopy(fc)
    fc_f["spots"][0].update(bw_tillit="fjord", andel_forelopig=True)
    ov_f, det_f = publish.split(fc_f)
    assert ov_f["spots"][0]["bw_tillit"] == "fjord" and ov_f["spots"][0]["andel_forelopig"] is True
    for o, s in zip(ov_f["spots"][1:], fc_f["spots"][1:]):
        assert ("bw_tillit" in o) == ("bw_tillit" in s) and ("andel_forelopig" in o) == ("andel_forelopig" in s), s["id"]
    assert all(("andel_forelopig" in o) == ("andel_forelopig" in s) for o, s in zip(overview["spots"], fc["spots"]))
    # 24.11.2026: det tegnede vinduet følger med i oversikten (appen viser det for fjord-spots, visVindu() i docs/js/app.js)
    assert "swell_window_tegnet" in publish.META_FIELDS
    fc_t = copy.deepcopy(fc)
    fc_t["spots"][0].update(bw_tillit="fjord", swell_window_tegnet=[345, 30])
    ov_t, det_t = publish.split(fc_t)
    assert ov_t["spots"][0]["swell_window_tegnet"] == [345, 30] and det_t[fc_t["spots"][0]["id"]]["swell_window_tegnet"] == [345, 30]
    assert all(("swell_window_tegnet" in o) == ("swell_window_tegnet" in s) for o, s in zip(ov_t["spots"][1:], fc_t["spots"][1:]))
    print("1c: bw_tillit, andel_forelopig og swell_window_tegnet står i oversikten bare når spoten har dem - OK")

    # 1b. fotavtrykk 10.11.2026: «Hent varsel» kl. 03:17-21:17 UTC hver 3. time, ikke kl. 00:17 - nå-timene dekker
    # alltid fram til og med timen den neste planlagte kjøringen starter i (klokkas time finnes også om natta)
    U = lambda time, dag=10: dt.datetime(2026, 11, dag, time, tzinfo=dt.timezone.utc)
    assert [publish.naa_hours(U(h)) for h in (3, 6, 9, 12, 15, 18)] == [4] * 6, "om dagen: nå-timen + de tre neste"
    assert publish.naa_hours(U(21)) == 7, "kveldens siste kjøring: 21, 22, 23, 00, 01, 02 og 03 UTC"
    assert [publish.naa_hours(U(h)) for h in (22, 23, 0, 1, 2)] == [6, 5, 4, 4, 4], "manuell kjøring om natta: fram til kl. 03, aldri færre enn 4"
    assert publish.naa_hours(dt.datetime(2026, 11, 10, 22, tzinfo=OSLO)) == 7, "regnes i UTC, ikke i lokal tid (22 norsk vintertid = 21 UTC)"
    natt = [{"t": (U(21) + dt.timedelta(hours=i)).isoformat(), "stars": 0, "surf_height": 0.5, "light": "mørkt"} for i in range(-2, 30)]
    naa_natt = publish.summarise(natt, U(21))["naa"]
    assert [h["t"] for h in naa_natt] == [(U(21) + dt.timedelta(hours=i)).isoformat() for i in range(7)]
    for klokka in (U(21) + dt.timedelta(minutes=30), U(0, 11), U(3, 11) + dt.timedelta(minutes=59)):
        assert any(t_of(h) <= klokka < t_of(h) + dt.timedelta(hours=1) for h in naa_natt), f"klokkas time mangler kl. {klokka:%H:%M} UTC"
    assert len(publish.summarise(natt, U(18))["naa"]) == 4
    print("1b: nå-timene dekker natthullet (7 timer etter kjøringen kl. 21 UTC, ellers 4) - OK")

    # 2. regelen for beste time (samme som appen brukte: flest stjerner, likt -> høyest surf, bare lys, ukjent lys teller ikke)
    H = lambda t, st, surf, light="dag", **k: dict({"t": t, "stars": st, "surf_height": surf, "light": light}, **k)
    b, st = publish.best_hour([H("a", 2, 1.0), H("b", 3, 0.8), H("c", 3, 1.2), H("d", 4, 2.0, light="mørkt")])
    assert b["t"] == "c" and st == "ok", (b, st)                       # 3 stjerner, høyest surf; 4 i mørket teller ikke
    b, st = publish.best_hour([H("a", 0, 0.0), H("b", 0, 0.2)])
    assert b["t"] == "b" and st == "ok", "alle 0: beste er den med høyest surf (ekte 0 = kjent)"
    b, st = publish.best_hour([H("a", 0, None), H("b", 1, 0.9, light="skumring")])
    assert b["t"] == "b", "skumring teller som lys; en lys time uten tall gjør ikke dagen «miss» når det finnes en time med stjerner"
    b, st = publish.best_hour([H("a", 0, None), H("b", 0, 0.1)])
    assert b is None and st == "miss", "lys time uten tall og ingen stjerner -> miss (aldri 0)"
    b, st = publish.best_hour([H("a", 3, 1.0, light=None), H("b", 0, 0.0)])
    assert b is None and st == "miss", "ukjent lys med stjerner -> miss, ikke dagslys"
    b, st = publish.best_hour([H("a", 3, 1.0, light="mørkt"), H("b", 2, 1.0, light="mørkt")])
    assert b is None and st == "dark"
    b, st = publish.best_hour([H("a", 0, 0.1, light=None), H("b", 0, 0.2, light=None)])
    assert b is None and st == "miss", "bare ukjent lys hele dagen er «mangler», ikke «mørkt»"
    # 2d. likt poeng og lik høyde (Theodor S26, 23.11.2026, etter feiljegeren 22.11: Horseid 22.11 kl. 12 «Blåst ut» og
    # kl. 13-14 «Flatt», alle 0 poeng og 0,0 m, og den første timen ga dagen ordet): en time der vinden får skylda i ordet
    # går foran en der den ikke gjør det, ellers den første. Samme regel som betterDayHour i docs/js/app.js.
    z0 = {"energy": 0, "wind": 0, "tide": 0, "local": 0, "cap": 0}
    BO = lambda t, ws, wt="onshore", surf=0.0, **k: H(t, 0, surf, **dict({"low_reason": "blown_out", "wind_speed": ws, "wind_type": wt, "zero_losses": z0}, **k))
    # vindordet: pålands og side fra 8 m/s med kast (rating.blown_out_wind_strong), fralands fra 12, ukjent retning fra 8
    assert not publish.wind_blamed(BO("x", 7.9)) and publish.wind_blamed(BO("x", 8.0)) and publish.wind_blamed(BO("x", 7.9, gust=12))
    assert not publish.wind_blamed(BO("x", 7.9, "side")) and publish.wind_blamed(BO("x", 7.9, "sideonshore", gust=12))
    assert not publish.wind_blamed(BO("x", 6.5, "side", gust=11.4)) and publish.wind_blamed(BO("x", 6.5, "side", gust=11.5))   # 7,97 og 8,0
    assert not publish.wind_blamed(BO("x", 11, "offshore", gust=14)) and publish.wind_blamed(BO("x", 11, "offshore", gust=14.4))   # 11,9 og 12,0
    assert not publish.wind_blamed(BO("x", 7.9, None)) and publish.wind_blamed(BO("x", 6, None, gust=14))
    # manglende vindstyrke eller surfehøyde er aldri 0: vinden får skylda som før, og fra 0,8 m og ved poengtap også
    assert publish.wind_blamed(BO("x", None)) and publish.wind_blamed(BO("x", 3, surf=None)) and publish.wind_blamed(BO("x", 3, surf=0.8))
    assert publish.wind_blamed(BO("x", 3, zero_losses=dict(z0, wind=1))) and publish.wind_blamed(BO("x", 3, faded_wind=1))
    assert not publish.wind_blamed(BO("x", 3, surf=0.79)) and not publish.wind_blamed(H("x", 0, 0.0)) and not publish.wind_blamed(H("x", 0, 0.0, low_reason="flat"))
    # spots med egen vindkurve har grensa si med i timen (wind_calm_ms, fysikk-kontrolløren og feiljegeren 23.11.2026): middelvinden
    # mot spotens grense, uansett kast. Unstad 22.11 kl. 11Z (8,2 m/s skrått pålands, kast 14) får ikke skylda; uten feltet gjør den det.
    assert not publish.wind_blamed(BO("x", 8.2, "sideonshore", gust=14, wind_calm_ms=14.0)) and publish.wind_blamed(BO("x", 8.2, "sideonshore", gust=14))
    assert not publish.wind_blamed(BO("x", 13.9, gust=22, wind_calm_ms=14.0)) and publish.wind_blamed(BO("x", 14.0, wind_calm_ms=14.0))
    assert not publish.wind_blamed(BO("x", 6.5, gust=11.5, wind_calm_ms=8.0)) and publish.wind_blamed(BO("x", 8.0, wind_calm_ms=8.0))   # Breivikeidet
    # S28 (fysikk-kontrolløren 24.11.2026): vind rett under spotens egen grense rundes ned i oversikten, så 7,995-7,999 m/s
    # ikke blir 8,00 (appen ville vist «8» der ratingen regnet under grensa). Alle andre tall rundes som før.
    naa_v = lambda v, **k: publish._naa_hour({"t": "2026-11-24T10:00Z", "stars": 2, "wind_speed": v, **k})["wind_speed"]
    assert [naa_v(v, wind_calm_ms=8.0) for v in (7.994, 7.995, 7.9999, 8.0, 8.004, 3.216666, 7.5)] == [7.99, 7.99, 7.99, 8.0, 8.0, 3.22, 7.5]
    assert [naa_v(v, wind_calm_ms=14.0) for v in (13.996, 13.99, 14.0, 7.996)] == [13.99, 13.99, 14.0, 8.0]
    assert [naa_v(v) for v in (7.996, 13.996, 3.216666)] == [8.0, 14.0, 3.22]   # uten egen grense: som før
    assert not publish.wind_blamed(BO("x", 11.9, "offshore", gust=20, wind_calm_ms=8.0)) and publish.wind_blamed(BO("x", 12.0, "offshore", wind_calm_ms=8.0))
    assert not publish.wind_blamed(BO("x", 13.9, "offshore", gust=20, wind_calm_ms=14.0)) and publish.wind_blamed(BO("x", 14.0, "offshore", wind_calm_ms=14.0))
    assert not publish.wind_blamed(BO("x", 13.9, None, wind_calm_ms=14.0)) and publish.wind_blamed(BO("x", None, wind_calm_ms=14.0))
    assert publish.wind_blamed(BO("x", 5, surf=0.8, wind_calm_ms=14.0)) and publish.wind_blamed(BO("x", 5, faded_wind=1, wind_calm_ms=14.0))
    assert publish._naa_hour(BO("x", 5, wind_calm_ms=14.0)).get("wind_calm_ms") == 14.0 and "wind_calm_ms" not in publish._naa_hour(BO("x", 5))
    # Horseid-typen: 8,2 m/s, så 7,9 og 7,4 uten kast. Dagens time er den blåste, uansett rekkefølge.
    for rekke in (["a", "b", "c"], ["c", "b", "a"], ["b", "a", "c"]):
        hs = {"a": BO("a", 8.2, "sideonshore"), "b": BO("b", 7.9, "sideonshore"), "c": BO("c", 7.4, "onshore")}
        b, st = publish.best_hour([hs[k] for k in rekke])
        assert b["t"] == "a" and st == "ok", (rekke, b["t"])
    # med S26 b teller kastene: 7,9 m/s med kast 12 er også blåst ut, og da er den første av de blåste dagens time
    b, _ = publish.best_hour([BO("a", 3), BO("b", 7.9, gust=12), BO("c", 8.5)])
    assert b["t"] == "b", b["t"]
    # ingen av de like timene er blåst ut av vinden: den første, som før
    b, _ = publish.best_hour([BO("a", 3), BO("b", 5, "side"), H("c", 0, 0.0)])
    assert b["t"] == "a", b["t"]
    # poeng og høyde går fortsatt foran: «Smått» på 0,5 m slår «Blåst ut» på 0,0 m, og 1 poeng slår begge
    b, _ = publish.best_hour([BO("a", 9), BO("b", 3, surf=0.5)])
    assert b["t"] == "b", b["t"]
    b, _ = publish.best_hour([BO("a", 9), H("b", 1, 0.3), BO("c", 3, surf=0.5)])
    assert b["t"] == "b", b["t"]
    # en mørk blåst time teller ikke
    b, _ = publish.best_hour([BO("a", 9, light="mørkt"), BO("b", 3)])
    assert b["t"] == "b", b["t"]
    print("2d: likt poeng og lik høyde - en time der vinden får skylda går foran (S26), ellers den første - OK")
    d2 = publish.day_summary([H("a", 3, 1.0), H("b", 3, 1.2), H("c", 3, 1.1), H("d", 2, 0.9)])
    assert d2["h"]["t"] == "b" and d2["start"] == "a" and d2["slutt"] == "c", "vinduet går både bakover og fremover fra beste time"
    d = publish.day_summary([H("a", 1, 0.0), H("b", 2, 1.0, surf_height_sets=1.3), H("c", 2, 0.9, surf_height_sets=1.1), H("d", 1, 1.4, surf_height_sets=1.8), H("e", 3, 0.5, light="mørkt")])
    assert d["status"] == "ok" and d["h"]["t"] == "b" and d["slutt"] == "c" and d["lo"] == 0.9 and d["hi"] == 1.8, d
    d0 = publish.day_summary([H("a", 0, 0.0), H("b", 0, 0.0)])
    assert d0["status"] == "ok" and "lo" not in d0 and "hi" not in d0, "alle timene 0: ingen spenn (aldri «0,0–x»)"
    # samme regel som dayBest i ui.js hadde: sjekk mot testfila for alle spots og dager
    for o, s in zip(overview["spots"], fc["spots"]):
        for day in o["dager"]:
            hs = [h for h in s["hours"] if t_of(h).astimezone(OSLO).date().isoformat() == day["d"] and t_of(h) + dt.timedelta(hours=1) > now]
            b, st = publish.best_hour(hs) if hs else (None, "miss")
            if day["status"] == "over":   # dagens lys er over (PR #12 punkt c): bare i dag, ingen lyse timer igjen, lys i morgen
                assert day["d"] == o["dager"][0]["d"] and st == "dark" and o["dager"][1]["status"] != "dark", (s["id"], day)
                continue
            assert day["status"] == st and (b is None or day["h"]["t"] == b["t"]), (s["id"], day["d"], st, b and b["t"])
    over = sum(1 for o in overview["spots"] if o["dager"][0]["status"] == "over")
    assert over == len(overview["spots"]), f"varselet starter kl. 21 norsk tid 14.10 - dagens lys er over for alle spots ({over})"
    # mørketid: ingen lys i dag eller i morgen → «dark», ikke «over»
    dark_fc = {**fc, "spots": [{**fc["spots"][0], "hours": [{**h, "light": "mørkt", "daylight": False} for h in fc["spots"][0]["hours"]]}]}
    d0dark = publish.summarise(dark_fc["spots"][0]["hours"], now)["dager"][0]
    assert d0dark["status"] == "dark", d0dark
    # hull eller ukjent lys resten av dagen er «miss», aldri «over» (grunnregelen)
    unk_hours = [{**h, "light": None, "daylight": None} if t_of(h).astimezone(OSLO).date() == now.astimezone(OSLO).date() else h for h in fc["spots"][0]["hours"]]
    assert publish.summarise(unk_hours, now)["dager"][0]["status"] == "miss"
    gap_hours = [h for h in fc["spots"][0]["hours"] if t_of(h).astimezone(OSLO).date() != now.astimezone(OSLO).date()]
    assert publish.summarise(gap_hours, now)["dager"][0]["status"] == "miss"
    # B4 steg 6: «timer» (kl. 06-18) for de første døgnene (TIMER_DAYS) - bare utvalg av stjernene, mangler er «x», aldri 0
    for o, s in zip(overview["spots"], fc["spots"]):
        for k, day in enumerate(o["dager"]):
            assert ("timer" in day) == (k < publish.TIMER_DAYS), (s["id"], day["d"])
            if "timer" not in day:
                continue
            assert len(day["timer"]) == len(publish.TIMER_KL) and set(day["timer"]) <= set("012345mx."), day["timer"]
            for kl, c in zip(publish.TIMER_KL, day["timer"]):
                hs = [h for h in s["hours"] if t_of(h).astimezone(OSLO).date().isoformat() == day["d"] and t_of(h).astimezone(OSLO).hour == kl]
                d_ = dt.date.fromisoformat(day["d"])
                if dt.datetime(d_.year, d_.month, d_.day, kl, tzinfo=OSLO) + dt.timedelta(hours=1) <= now:
                    assert c == ".", (s["id"], day["d"], kl, c)
                elif not hs:   # kommende time som ikke finnes i varselet: mangler, aldri «over» og aldri 0
                    assert c == "x", (s["id"], day["d"], kl, c)
                elif publish._light(hs[0]) == "mørkt":
                    assert c == "m", (s["id"], day["d"], kl, c)
                elif publish._light(hs[0]) is None or not publish.known(hs[0]):
                    assert c == "x", (s["id"], day["d"], kl, c)
                else:
                    assert c == str(hs[0].get("stars") or 0), (s["id"], day["d"], kl, c)
    syn = [{"t": "2026-10-15T05:00:00+00:00", "stars": 2, "light": "dag", "surf_height": 0.8},
           {"t": "2026-10-15T06:00:00+00:00", "stars": 0, "light": None},
           {"t": "2026-10-15T07:00:00+00:00", "stars": 0, "light": "dag"},
           {"t": "2026-10-15T08:00:00+00:00", "stars": 4, "light": "mørkt", "surf_height": 1.0}]
    tk = publish.timer_kode(syn, dt.datetime(2026, 10, 15, 0, tzinfo=dt.timezone.utc), dt.date(2026, 10, 15))
    assert tk == "x2xxmxxxxxxxx", f"kl. 06 mangler, 07 = 2, 08 ukjent lys, 09 uten tall, 10 mørk, 11-18 mangler: {tk}"
    tk = publish.timer_kode(syn, dt.datetime(2026, 10, 15, 6, 30, tzinfo=dt.timezone.utc), dt.date(2026, 10, 15))
    assert tk == "..xxmxxxxxxxx", f"kl. 08:30 i Oslo: 06 og 07 er over, 08 er i gang: {tk}"
    print(f"2c: «timer» kl. 06-18 for {publish.TIMER_DAYS} døgn: stjerner i lyse timer, «m» mørkt, «x» mangler eller hull i varselet (aldri 0), «.» over - OK")
    print("2b: dagens lys er over → «over» (alle spots kl. 21), mørketid → «dark» - OK")
    print("2: best_hour()/day_summary() - flest stjerner, likt -> høyest surf, bare lys, ukjent lys teller ikke, miss/dark, spenn bare fra timer over 0 - OK")

    # 3. detaljfilene: hele meta + alle timene
    for s in fc["spots"]:
        d = details[s["id"]]
        assert d["format"] == "spot-2" and d["generated"] == fc["generated"] and d["id"] == s["id"] and d["run"] == overview["run"]
        assert d["swell_window"] == s["swell_window"] and d.get("tide_events") == s.get("tide_events") and d["ideal_height"] == s["ideal_height"], "spotens meta ligger i detaljfila"
        assert len(d["hours"]) == len(s["hours"])
        for dh, h in zip(d["hours"], s["hours"]):
            # visningsreglene (vis_lang_sjo, forklar_flatt) er de eneste endringene i timene
            assert dh == {k: v for k, v in publish.forklar_flatt(publish.vis_lang_sjo(h)).items() if k not in publish.DETAIL_EXCLUDE}
    print(f"3: {len(details)} detaljfiler med hele meta og alle {len(fc['spots'][0]['hours'])} timer unntatt {len(publish.DETAIL_EXCLUDE)} utelatte - OK")

    # 4. et felt som mangler, mangler fortsatt (aldri 0/None lagt til)
    fc4 = copy.deepcopy(fc)
    h4 = fc4["spots"][0]["hours"]
    first_now = next(i for i, h in enumerate(h4) if t_of(h) + dt.timedelta(hours=1) > now)
    for k in ("surf_height", "energy_swell_kj", "wind_speed"):
        h4[first_now].pop(k, None)
    ov4, de4 = publish.split(fc4)
    for k in ("surf_height", "energy_swell_kj", "wind_speed"):
        assert k not in ov4["spots"][0]["naa"][0] and k not in de4[fc4["spots"][0]["id"]]["hours"][first_now], f"{k} mangler og skal mangle"
    print("4: felt som mangler i varselet, mangler i nå-timen og detaljfila (grunnregelen) - OK")

    # 5. docs/js leser ingen utelatte felt
    src = "\n".join(p.read_text(encoding="utf-8") for p in sorted((ROOT / "docs" / "js").glob("*.js")))
    read = [k for k in publish.DETAIL_EXCLUDE if re.search(r"(\.|\[\s*[\"'])" + re.escape(k) + r"\b", src) or re.search(r"[\"']" + re.escape(k) + r"[\"']", src)]
    assert not read, f"docs/js leser felt som ikke publiseres i detaljfila: {read}"
    print(f"5: docs/js leser ingen av de {len(publish.DETAIL_EXCLUDE)} utelatte feltene - OK")

    # 6. hemmelig publiseres aldri
    fc6 = copy.deepcopy(fc)
    secret = copy.deepcopy(fc6["spots"][1]); secret["id"] = "hemmelig_test"; secret["name"] = "Hemmelig"; secret["status"] = "hemmelig"
    fc6["spots"].append(secret)
    with tempfile.TemporaryDirectory() as tmp:
        ov6, de6 = publish.write(fc6, tmp)
        assert "hemmelig_test" not in [s["id"] for s in ov6["spots"]] and "hemmelig_test" not in de6
        assert not (Path(tmp) / "spots" / "hemmelig_test.json").exists()
        assert "Hemmelig" not in (Path(tmp) / "oversikt.json").read_text(encoding="utf-8")
        pub = json.loads((Path(tmp) / "forecast.json").read_text(encoding="utf-8"))
        assert "hemmelig_test" not in [s["id"] for s in pub["spots"]] and len(pub["spots"]) == len(fc["spots"])
    print("6: «hemmelig» står verken i oversikten, som detaljfil eller i forecast.json - OK")

    # 7. atomisk innbytting, gamle detaljfiler fjernes, forecast.json byte for byte
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "spots").mkdir()
        (tmp / "spots" / "gammel_spot.json").write_text("{}", encoding="utf-8")
        publish.write(fc, tmp)
        files = sorted(p.name for p in (tmp / "spots").iterdir())
        assert files == sorted(f"{s['id']}.json" for s in fc["spots"]), files
        assert not (tmp / ".publish-tmp").exists()
        ov = json.loads((tmp / "oversikt.json").read_text(encoding="utf-8"))
        assert ov == json.loads(json.dumps(overview))
        assert (tmp / "forecast.json").read_bytes() == FIXTURE.read_bytes()
        raw_ov, raw_fc = (tmp / "oversikt.json").read_bytes(), FIXTURE.read_bytes()
        gz_ov, gz_fc = len(gzip.compress(raw_ov)), len(gzip.compress(raw_fc))
        gz_det = [len(gzip.compress(p.read_bytes())) for p in (tmp / "spots").iterdir()]
    print(f"7: filene byttes inn atomisk; åpning laster {gz_ov / 1024:.1f} KiB gzip ({len(raw_ov) // 1024} KiB rå) i stedet for {gz_fc // 1024} KiB; en spot {sum(gz_det) // len(gz_det) // 1024} KiB gzip - OK")

    # 8. samme «run» i alle filene, og det følger innholdet
    ov_same, _ = publish.split(copy.deepcopy(fc))
    fc8 = copy.deepcopy(fc); fc8["spots"][0]["hours"][3]["stars"] = (fc8["spots"][0]["hours"][3].get("stars") or 0) + 1
    ov8, de8 = publish.split(fc8)
    assert ov_same["run"] == overview["run"] and ov8["run"] != overview["run"] and all(d["run"] == ov8["run"] for d in de8.values())
    print(f"8: «run» ({overview['run']}) er likt i alle filene og endres når varselet endres - OK")

    # 9. regioner: navn og rekkefølge fra spots.json, utsnitt rundt spotene med margin
    regs = [r["name"] for r in overview["regions"]]
    assert regs == ["Troms", "Lofoten", "Møre og Romsdal"], regs
    tr = next(r for r in overview["regions"] if r["name"] == "Troms")
    assert tr["n"] == 6 and tr["extent"][0] < 69.49 and tr["extent"][2] > 69.95 and tr["extent"][1] < 17.26 and tr["extent"][3] > 20.22, tr
    assert all(s["region"] in regs for s in overview["spots"]) and next(s for s in overview["spots"] if s["id"] == "unstad").get("aliases") == ["Unstadbukta"]
    print(f"9: {len(regs)} regioner i spots.json sin rekkefølge med utsnitt og antall; region/aliases hentet fra spots.json for varsel uten dem - OK")

    # 10. 100 syntetiske spots langs kysten: oversikten under 60 KiB gzip
    big, regs_cfg = synthetic_spots.make(fc, 100)
    ov100, de100 = publish.split(big, regions_cfg=regs_cfg)
    raw100 = json.dumps(ov100, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    gz100 = len(gzip.compress(raw100))
    assert len(ov100["spots"]) == 100 and len(de100) == 100 and len(ov100["regions"]) >= 8
    assert gz100 < 60 * 1024, f"oversikten med 100 spots er {gz100 / 1024:.1f} KiB gzip (grense 60)"
    print(f"10: 100 syntetiske spots i {len(ov100['regions'])} regioner: oversikt.json {gz100 / 1024:.1f} KiB gzip ({len(raw100) // 1024} KiB rå) - under 60 KiB - OK")

    # 11. tidevannskortets foretrukne vannstand (Theodor 16.10.2026): samme regel og terskler som ratingen
    import math
    import tide as tidemod
    assert details["farstadsanden"]["tide_regel"]["prefer"] == ["lav", "middels"] and details["unstad"]["tide_regel"] is None
    tr = publish.tide_terskler()
    t0 = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
    ev = [{"time": t0.isoformat(), "type": "fjære"}, {"time": (t0 + dt.timedelta(hours=6)).isoformat(), "type": "flo"}]
    for k in range(1, 360):   # hvert minutt fra fjære til flo: nivået mot tersklene gir samme ord som tide.state_at
        lv = (1 - math.cos(math.pi * k / 360)) / 2
        want = tidemod.state_at(ev, t0 + dt.timedelta(minutes=k))["state"]
        got = "lav" if lv < tr["lav_maks"] - 1e-4 else "høy" if lv > tr["hoy_min"] + 1e-4 else "middels" if tr["lav_maks"] + 1e-4 < lv < tr["hoy_min"] - 1e-4 else want
        assert got == want, (k, lv, got, want, tr)
    print(f"11: tide_regel i detaljfila (Farstadsanden lav+middels, Unstad ingen) med tersklene fra tide.state_at {tr} - OK")
    # ---------- 12: S40 (svar.md 24.11.2026) - timer regnet med lang sjø vises med den lange sjøen, ikke svell-delen ----------
    # Unstad 21.11.2026 kl. 11Z: GFS sin svell-del er 0,58 m fra 250° med 12 s, den lange sjøen ratingen brukte er 2,76 m fra 359°
    # med 10,15 s (feltet long_sea fra rating.rate()). Appens filer skal vise den siste. Varselet selv (forecast.json) røres ikke.
    ls = {"swell_offshore": 2.76, "period": 10.15, "dir_offshore": 359, "height_offshore": 2.76, "short_peak": False,
          "gfs_swell": {"swell_offshore": 0.58, "period": 12.0, "dir_offshore": 250}}
    fc12 = copy.deepcopy(fc)
    u12 = next(x for x in fc12["spots"] if x["id"] == "unstad")
    i12 = next(i for i, h in enumerate(u12["hours"]) if t_of(h) + dt.timedelta(hours=1) > now and h.get("light") != "mørkt" and h.get("swell_offshore") is not None)
    u12["hours"][i12] = dict(u12["hours"][i12], swell_offshore=0.58, period=12.0, dir_offshore=250, height_offshore=3.2, stars=3, uncertain=True, long_sea=ls)
    for h in u12["hours"][:i12]:
        h["stars"] = 0   # timen over skal være dagens beste, så den også står i oversikten
    for h in u12["hours"][i12 + 1:]:
        h["stars"] = min(h.get("stars") or 0, 2)
    før12 = copy.deepcopy(fc12)
    ov12, det12 = publish.split(fc12)
    assert fc12 == før12, "split() skal ikke endre varselet (forecast.json, inndata-arkivet og læringen har timen urørt)"
    d12 = det12["unstad"]["hours"][i12]
    assert (d12["swell_offshore"], d12["period"], d12["dir_offshore"], d12["height_offshore"]) == (2.76, 10.15, 359, 2.76), d12
    assert d12["long_sea"]["gfs_swell"] == {"swell_offshore": 0.58, "period": 12.0, "dir_offshore": 250} and d12["uncertain"] is True
    # alle andre timer og spots er byte-like det de var uten merket
    ov0, det0 = publish.split(fc)
    assert all(det12[k]["hours"] == det0[k]["hours"] for k in det0 if k != "unstad")
    o12 = next(x for x in ov12["spots"] if x["id"] == "unstad")
    b12 = [d["h"] for d in o12["dager"] if d.get("h") and d["h"]["t"] == d12["t"]]
    assert b12 and b12[0]["swell_offshore"] == 2.76 and b12[0]["dir_offshore"] == 359 and b12[0]["long_sea"] is True, b12
    # V1 (feiljegeren 25.11.2026): «usikkert» følger med til forsiden (bare når timen er usikker, ellers ikke noe felt)
    # F1 (etterkontrollen 25.11.2026): prøver det appen faktisk leser. Hjem og Utforsk leser nå-timene og dagens beste time
    # i oversikten (begge går gjennom _naa_hour() og NAA_FIELDS; der er long_sea bare et merke), spotsiden leser detaljfila
    # (der er long_sea hele oppføringen, sjekket over).
    assert b12[0]["uncertain"] is True and {"long_sea", "uncertain"} <= set(publish.NAA_FIELDS)
    n12 = publish._naa_hour(publish.vis_lang_sjo(u12["hours"][i12]))
    assert n12["long_sea"] is True and n12["uncertain"] is True and (n12["swell_offshore"], n12["dir_offshore"]) == (2.76, 359), n12
    for nh in o12["naa"]:
        if nh["t"] == d12["t"]:
            assert nh["long_sea"] is True and nh["uncertain"] is True and nh["dir_offshore"] == 359, nh
    assert all("long_sea" not in nh and "long_sea" not in (d.get("h") or {}) for o in ov0["spots"] for nh in o["naa"] for d in o["dager"]), "uten regelen: ikke noe merke i oversikten"
    js12 = {f: (ROOT / "docs" / "js" / f).read_text(encoding="utf-8") for f in ("ui.js", "spot.js")}
    assert "h.long_sea" in js12["ui.js"] and "h.long_sea" in js12["spot.js"] and "h.uncertain" in js12["spot.js"], "appen leser long_sea på Hjem og long_sea/uncertain på spotsiden"
    assert publish._naa_hour({"t": "x", "stars": 2, "uncertain": False}) == {"t": "x", "stars": 2}
    # K2: merket for «regelen traff, men vanlig regning vant» er bare til læringen og går ikke ut i detaljfila
    u12["hours"][i12 + 1]["long_sea_seen"] = True
    assert "long_sea_seen" not in publish.split(fc12)[1]["unstad"]["hours"][i12 + 1]
    del u12["hours"][i12 + 1]["long_sea_seen"]
    assert publish.vis_lang_sjo(u12["hours"][i12 + 1]) is u12["hours"][i12 + 1], "en time uten long_sea returneres urørt"
    # mangler et tall i long_sea, byttes det ikke (aldri None eller 0 inn over et tall som finnes)
    h12 = publish.vis_lang_sjo(dict(u12["hours"][i12], long_sea=dict(ls, period=None, height_offshore=None)))
    assert (h12["swell_offshore"], h12["period"], h12["height_offshore"]) == (2.76, 12.0, 3.2)
    print("12: timer regnet med lang sjø (S40) vises med den lange sjøen i oversikten og detaljfila, svell-delen ligger i long_sea.gfs_swell, varselet selv er urørt - OK")
    # 13: usikkerheten langt fram (svar.md 27.11.2026 kl. 08.40). Bare visning: oversikten får feltet «langt_fram», og
    # ingenting annet i oversikten eller detaljfilene endres av det. Dag 1-3 har ikke noe spenn, dag 4-16 har nedre
    # faktor 0 til 1 og et tillegg i meter som aldri er under 0 og aldri krymper. Push-teksten følger samme regel.
    import longrange
    import notify
    lf = overview["langt_fram"]
    assert lf == longrange.langt_fram() and set(lf) == {"spenn", "kurve", "forelopig", "flat_m", "linje_fra_dag", "treff_av_10"}, lf
    assert lf["kurve"] == longrange.HOYDESPENN_KURVE == "A" and lf["forelopig"] is True, "kurve A (S54 a, svar.md 28.11.2026 kl. 12.55), foreløpig til arkivet har et par måneder"
    assert sorted(map(int, lf["spenn"])) == list(range(4, 17)), "dag 1-3 skal ikke ha noe spenn (Theodor: «Dag 1–3 som i dag»)"
    assert all(longrange.hoydespenn(d, k) is None for d in (None, 0, 1, 2, 3, 17, 40) for k in longrange.HOYDESPENN_KURVER)
    for k in longrange.HOYDESPENN_KURVER:   # alle tre: nedre faktor 0 til 1 som aldri øker, tillegg som aldri er under 0
        sp = [longrange.hoydespenn(d, k) for d in range(4, 17)]
        assert all(0 <= n <= 1 and o >= 0 for n, o in sp) and [n for n, _ in sp] == sorted((n for n, _ in sp), reverse=True), (k, sp)
        assert k == "B7A8" or [o for _, o in sp] == sorted(o for _, o in sp), (k, sp)
    assert [longrange.hoydespenn(d, "A") for d in (4, 8, 14)] == [(0.0, 0.64), (0.0, 0.84), (0.0, 1.14)]
    assert [longrange.hoydespenn(d, "B") for d in (4, 5, 6, 7, 8, 9, 10, 14, 16)] == [(0.75, 0.38), (0.6, 0.44), (0.45, 0.51), (0.3, 0.57), (0.15, 0.64), (0.0, 0.7), (0.0, 0.76), (0.0, 1.02), (0.0, 1.14)]
    assert [longrange.hoydespenn(d, "B7A8") for d in (4, 7, 8, 14)] == [(0.75, 0.38), (0.3, 0.57), (0.0, 0.84), (0.0, 1.14)], "B7A8: B til og med dag 7, A fra dag 8"
    assert [longrange.hoydespenn(d) for d in range(4, 17)] == [longrange.hoydespenn(d, "A") for d in range(4, 17)] and all(longrange.hoydespenn(d)[0] == 0 for d in range(4, 17)), "S54 a: «kan bli flatt til …» fra dag 4"
    assert lf["linje_fra_dag"] == 8 and lf["flat_m"] == 0.3
    assert lf["treff_av_10"] is None, "den målte linja publiseres ikke før målet er valgt (STATUS.md 27.11.2026)"
    assert all("langt_fram" not in d for d in details.values()), "feltet står bare øverst i oversikten"
    for s in fc["spots"]:   # timene i detaljfila har samme poeng, høyde og low_reason som varselet
        for h, hd in zip(s["hours"], details[s["id"]]["hours"]):
            assert all(h.get(k) == hd.get(k) for k in ("stars", "surf_height", "surf_height_sets")) or h.get("long_sea"), (s["id"], h["t"])
            assert publish.forklar_flatt(h).get("low_reason") == hd.get("low_reason") or h.get("long_sea"), (s["id"], h["t"])   # F3: «flat» der grunnen manglet
    tx = longrange.hoydespenn_tekst
    assert [tx(1.5, 1.91, d) for d in (1, 2, 3, 17)] == [None] * 4 and tx(None, None, 9) is None
    assert tx(1.5, 1.91, 14) == "flatt til 3,1" and tx(0.31, 0.39, 9) == "flatt til 1,3" and tx(4.84, 6.15, 11) == "flatt til 7,1"
    assert tx(1.66, 2.11, 4) == "flatt til 2,8" and tx(3.46, 4.39, 6) == "flatt til 5,1" and tx(1.66, 2.11, 4, "B") == "1,2–2,5" and tx(3.46, 4.39, 6, "B") == "1,6–4,9" and tx(1.5, 1.91, 14, "B") == "flatt til 2,9"
    assert tx(0.39, 0.5, 4) == "flatt til 1,1" and tx(0.39, 0.5, 4, "B") == "flatt til 0,9" and tx(0.4, 0.51, 4, "B") == "0,3–0,9", "«flatt til» bare når nedre grense etter kurven er under 0,3 m"
    for k in longrange.HOYDESPENN_KURVER:
        for d in range(4, 17):
            for a in (0.05, 0.3, 1.0, 5.0):
                txt = tx(a, round(a * 1.27, 2), d, k)
                tall = [float(x.replace(",", ".")) for x in re.findall(r"\d+,\d", txt)]
                assert "-" not in txt and min(tall) >= 0.3 and tall[-1] > a * 1.27 and txt.startswith("flatt til ") == (a * longrange.hoydespenn(d, k)[0] < 0.3), (k, a, d, txt)
    w13 = lambda h: {"start": dt.datetime(2026, 11, 28, 11, tzinfo=dt.timezone.utc), "end": dt.datetime(2026, 11, 28, 13, tzinfo=dt.timezone.utc), "best": 3, "hours": [h]}
    t13 = {"stars": 3, "surf_height": 1.5, "surf_height_sets": 1.91, "period": 12.0, "wind_type": "offshore"}
    n13 = dt.datetime(2026, 11, 26, 20, tzinfo=dt.timezone.utc)   # 21.00 norsk tid 26.11: dag 1 er 26.11, dag 4 er 29.11
    for tt in (None, "2026-11-26T22:00Z", "2026-11-26T23:00Z", "2026-11-28T12:00Z", "2026-11-28T22:59Z"):   # dag 1-3, og timen uten «t»
        assert notify.describe({"name": "X"}, w13(dict(t13, day=9, **({"t": tt} if tt else {}))), n13)[1] == "1,5 m (sett 1,9 m), 12 s, fralands", tt
    # dagen telles i kalenderdager i norsk tid (ikke timens «day»): 28.11 kl. 23Z er 29.11 kl. 00 i Norge, altså dag 4
    assert notify.describe({"name": "X"}, w13(dict(t13, day=1, t="2026-11-28T23:00Z")), n13)[1] == "1,5 m (sett 1,9 m), kan bli flatt til 2,6 m, 12 s, fralands", "modellens høyde står som før, spennet er et tillegg"
    assert notify.describe({"name": "X"}, w13(dict(t13, day=1, t="2026-12-01T12:00Z")), n13)[1] == "1,5 m (sett 1,9 m), kan bli flatt til 2,7 m, 12 s, fralands"
    assert notify.describe({"name": "X"}, w13(dict(t13, day=1, t="2026-12-04T12:00Z")), n13)[1] == "1,5 m (sett 1,9 m), kan bli flatt til 2,8 m, 12 s, fralands"
    U = dt.timezone.utc
    assert [longrange.dag_fram(dt.datetime(2026, 11, 27, 10, tzinfo=U), dt.datetime(2026, 11, 30, k, tzinfo=U)) for k in (0, 8, 10, 13, 22)] == [4] * 5, "hele mandag 30.11 er dag 4 i varselet 27.11 kl. 10Z"
    assert longrange.dag_fram(dt.datetime(2026, 11, 27, 10, tzinfo=U), dt.datetime(2026, 11, 30, 23, tzinfo=U)) == 5 and longrange.dag_fram(dt.datetime(2026, 11, 27, 23, tzinfo=U), dt.datetime(2026, 11, 27, 23, tzinfo=U)) == 1
    assert longrange.dag_fram(dt.datetime(2026, 11, 27, 22, 59, tzinfo=U), dt.datetime(2026, 11, 27, 23, tzinfo=U)) == 2 and longrange.dag_fram(dt.datetime(2026, 11, 27, 10, tzinfo=U), dt.datetime(2026, 11, 26, 10, tzinfo=U)) is None
    assert longrange._f1(2.84 + 0.51) == "3,4" and longrange._f1(1.91 + 1.14) == "3,1" and longrange._f1(0.3) == "0,3" and longrange._f1(0.249) == "0,2" and longrange._f1(1.66 * 0.75) == "1,2" and longrange._f1(0.25) == "0,3"
    print("13: «langt_fram» øverst i oversikten (kurvene A, B og B7A8, A valgt og foreløpig), timene urørt, push har modellens høyde med spennet som tillegg - OK")

    # 14. R3 funn 2 (svar.md 10.12.2026 kl. 14.25, F1): «Best»-vinduet klippes til lyset. Skagsanden 10.12: lys 08:20-13:40Z,
    # vinduet timene 11-13Z (til 14:00Z) → «til» 13:40Z. Starten klippes likt. Timene, dagens time og tallet er de samme.
    lys14 = {"start": "2026-12-10T08:20:00+00:00", "end": "2026-12-10T13:40:00+00:00", "sun": False}
    assert publish.lys_klipp("2026-12-10T11:00Z", "2026-12-10T13:00Z", lys14) == {"til": "2026-12-10T13:40Z"}
    assert publish.lys_klipp("2026-12-10T08:00Z", "2026-12-10T10:00Z", lys14) == {"fra": "2026-12-10T08:20Z"}
    assert publish.lys_klipp("2026-12-10T08:00Z", "2026-12-10T13:00Z", lys14) == {"fra": "2026-12-10T08:20Z", "til": "2026-12-10T13:40Z"}
    assert publish.lys_klipp("2026-12-10T09:00Z", "2026-12-10T11:00Z", lys14) == {}, "vinduet inne i lyset: ingenting klippes"
    assert publish.lys_klipp("2026-12-10T09:00Z", "2026-12-10T11:00Z", None) == {} and publish.lys_klipp("2026-12-10T09:00Z", "2026-12-10T11:00Z", {"start": None, "end": None}) == {}, "mangler lyset: ingenting klippes"
    hs14 = [dict(H(f"2026-12-10T{k:02d}:00Z", 2 if k >= 11 else 1, 1.0), light="skumring") for k in range(8, 14)]
    d14, d14u = publish.day_summary(hs14, lys14), publish.day_summary(hs14)
    assert d14["til"] == "2026-12-10T13:40Z" and "fra" not in d14 and {k: v for k, v in d14.items() if k != "til"} == d14u, d14
    fc14 = json.loads(FIXTURE.read_text(encoding="utf-8"))
    ov14, _ = publish.split(fc14)
    n14 = 0
    for s_ov, s_fc in zip(ov14["spots"], [s for s in fc14["spots"] if s.get("status") != "hemmelig"]):
        for d in s_ov["dager"]:
            L = (s_fc.get("light_days") or {}).get(d["d"])
            if not d.get("slutt") or not L or not L.get("end"):
                continue
            slutt = dt.datetime.fromisoformat((d.get("til") or d["slutt"]).replace("Z", "+00:00")) + (dt.timedelta(0) if d.get("til") else dt.timedelta(hours=1))
            assert slutt <= dt.datetime.fromisoformat(L["end"]), f"«Best» går forbi lyset: {s_ov['id']} {d['d']} {d}"
            n14 += 1
    assert n14 > 0, "testfila skal ha dagvinduer med lys"
    print(f"14: «Best»-vinduet går ikke forbi lyset (lys_klipp, «fra»/«til»), {n14} dagvinduer i testfila sjekket - OK")

    # 15. R3 funn 3 (E1, F3): 0 poeng og surfehøyde 0 uten grunn får low_reason «flat» i appens filer, bare visning
    h15 = {"t": "2026-12-11T08:00Z", "stars": 0, "surf_height": 0.0, "low_reason": None, "bw_height": 0.53, "light": "skumring"}
    assert publish.forklar_flatt(h15)["low_reason"] == "flat" and h15["low_reason"] is None, "timen i varselet skal være urørt"
    for urort in (dict(h15, surf_height=None), dict(h15, surf_height=0.4), dict(h15, stars=1), dict(h15, low_reason="stormsjo"), dict(h15, low_reason="flat")):
        assert publish.forklar_flatt(urort) is urort, urort
    fc15 = json.loads(FIXTURE.read_text(encoding="utf-8"))
    sid15 = next(s["id"] for s in fc15["spots"] if s.get("status") != "hemmelig")
    s15 = next(s for s in fc15["spots"] if s["id"] == sid15)
    s15["hours"][0].update(stars=0, surf_height=0.0, low_reason=None)
    ov15, det15 = publish.split(fc15)
    assert det15[sid15]["hours"][0]["low_reason"] == "flat" and s15["hours"][0]["low_reason"] is None
    print("15: flat time uten grunn får low_reason «flat» i oversikten og detaljfila, varselet er urørt (R3 funn 3) - OK")

    # 16. Mutasjonstesten 24.12.2026 (P3, P4, P8): kantene i known(), timer_kode() og lys_klipp() låses.
    # 16a known() (samme regel som ui.js known()): 0 poeng MED en grunn er et kjent 0, også uten surfehøyde. Bare 0 poeng
    # uten grunn og uten surfehøyde er «mangler» (grunnregelen: manglende data er aldri 0).
    ui16 = (ROOT / "docs" / "js" / "ui.js").read_text(encoding="utf-8")
    # Synkvakt: eksakt tekst fra ui.js. Knekker også ved ren omformatering der - da skal begge sjekkes og strengen oppdateres.
    assert "const known = (h)=> !!h && !(!h.stars && !h.low_reason && h.surf_height==null);" in ui16, "appens known() har endret seg"
    for h16, want in (({"stars": 0, "low_reason": "blown_out", "surf_height": None}, True),
                      ({"stars": 0, "low_reason": "treffer_ikke"}, True),
                      ({"stars": 0, "low_reason": None, "surf_height": 0.0}, True),
                      ({"stars": 2, "surf_height": None}, True),
                      ({"stars": 0, "low_reason": None, "surf_height": None}, False),
                      ({"stars": None}, False), ({}, False), (None, False)):
        assert publish.known(h16) is want, (h16, want)
    syn16 = [{"t": "2026-10-15T04:00:00+00:00", "stars": 0, "light": "dag", "low_reason": "blown_out", "surf_height": None},
             {"t": "2026-10-15T05:00:00+00:00", "stars": 5, "light": "dag", "surf_height": 2.4},
             {"t": "2026-10-15T06:00:00+00:00", "stars": 7, "light": "dag", "surf_height": 3.0},
             {"t": "2026-10-15T07:00:00+00:00", "stars": 4, "light": "dag", "surf_height": 1.5},
             {"t": "2026-10-15T08:00:00+00:00", "stars": 0, "light": "dag", "low_reason": None, "surf_height": None}]
    # 16b timer_kode(): 0 poeng med grunn er «0», ikke «x»; 5 poeng er «5» (kappes på 5, ikke 4); 4 er «4»; uten tall «x»
    tk16 = publish.timer_kode(syn16, dt.datetime(2026, 10, 15, 0, tzinfo=dt.timezone.utc), dt.date(2026, 10, 15))
    assert tk16 == "0554xxxxxxxxx", tk16   # kl. 06-10 i Oslo (UTC+2): 0 med grunn, 5, 7 kappet til 5, 4, uten tall
    # 16c lys_klipp(): vinduet er start til og med slutt, altså til slutt + 1 time. Slutter lyset NØYAKTIG der
    # vinduet slutter (eller begynner nøyaktig der det begynner), går vinduet ikke forbi lyset: ingenting klippes.
    lys16 = {"start": "2026-12-10T08:00:00+00:00", "end": "2026-12-10T14:00:00+00:00"}
    assert publish.lys_klipp("2026-12-10T11:00Z", "2026-12-10T13:00Z", lys16) == {}, "lyset slutter 14:00 = vinduets slutt"
    assert publish.lys_klipp("2026-12-10T08:00Z", "2026-12-10T10:00Z", lys16) == {}, "lyset begynner 08:00 = vinduets start"
    assert publish.lys_klipp("2026-12-10T11:00Z", "2026-12-10T14:00Z", lys16) == {"til": "2026-12-10T14:00Z"}
    assert publish.lys_klipp("2026-12-10T07:00Z", "2026-12-10T10:00Z", lys16) == {"fra": "2026-12-10T08:00Z"}
    print("16: known() med grunn er kjent 0, timer_kode viser 5 (og 0 med grunn), lys_klipp klipper ikke når lyset "
          "slutter nøyaktig ved vinduets kant - OK")
    print("Alle tester ok")


if __name__ == "__main__":
    main()
