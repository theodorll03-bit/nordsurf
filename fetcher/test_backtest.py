"""Tester for testlaben (fetcher/backtest.py). Kjør: python fetcher/test_backtest.py
Rask, uten nett: de faste sakene må holde i grunnlinja (samme sannhet som
test_rating.py), variantene må kjøre uten å krasje, og målene må regnes
riktig på et lite syntetisk sett."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import backtest  # noqa: E402

# 1: grunnlinja holder alle faste observasjoner (CLAUDE.md) - det er selve
# forutsetningen for å bruke testlaben som dommer.
cases, results, ctx = backtest.run(["grunnlinje", "energi_tp"], logs=[])
base = results["grunnlinje"]["summary"]
assert base["fixed_failed"] == [], base["fixed_failed"]
assert base["evaluated"] == len(cases) >= 15
print(f"1: grunnlinje holder {base['fixed_hold']} faste observasjoner, surfehøyde-feil {base['surf_mae']} m, treff ±1 {base['hit1']}")

# 2: energi_tp evaluerer alle saker med Tp = gjennomsnitt × 1,25 (GFS for
# alt, trenger ikke WW3) og holder de faste observasjonene (energifaktoren er
# allerede mettet ved Unstads lokale terskler - ingen endring).
etp = results["energi_tp"]["summary"]
assert etp["evaluated"] == len(cases) and etp["fixed_failed"] == [], etp
assert all(x["r"]["_energy_period_factor"] == backtest.TP_FROM_MEAN for x in results["energi_tp"]["rows"])
print("2: energi_tp kjører på alle saker med Tp = gjennomsnitt × 1,25 og holder de faste observasjonene")

# 2b: grunnlinja på SAMME saker er regnet for hver variant, og syntetiske saker
# hoppes over av alle varianter som henter eksterne data for klokkeslettet.
assert results["energi_tp"]["baseline_same"]["evaluated"] == etp["evaluated"]
synthetic = [c["id"] for c in cases if c.get("synthetic")]
assert "farstadsanden_338" in synthetic
_, res2b, _ = backtest.run(["ww3_svell", "ww3_begge", "energi_ww3", "vind_korr"], logs=[])
for name, res in res2b.items():
    assert not any(x["case"]["id"] in synthetic for x in res["rows"]), name
    assert res["baseline_same"]["evaluated"] == res["summary"]["evaluated"], name
print("2b: grunnlinje-på-samme-saker finnes for alle varianter, syntetiske saker hoppes over")

# 3: varianter som trenger WW3/vind hopper over saker uten data (ikke krasj,
# ikke falske treff) - uten arkiv er alt "ikke evaluert".
_, res3, _ = backtest.run(["ww3_svell", "ww3_begge", "energi_ww3", "vind_korr"], logs=[])
for name in ("ww3_svell", "ww3_begge", "energi_ww3", "vind_korr"):
    r = res3[name]
    if not ctx["ww3"] and name in ("ww3_svell", "ww3_begge", "energi_ww3"):
        assert r["summary"]["evaluated"] == 0 and r["skipped"] == len(cases), name
    if not ctx["wind"] and name == "vind_korr":
        assert r["summary"]["evaluated"] == 0 and r["skipped"] == len(cases), name
print("3: WW3-/vind-varianter hopper over saker uten data i stedet for å gjette")

# 3b: laert_eksponering (Theodor 14.10.2026, punkt 2) - del B koblet inn i
# varianten, skyggemodus i grunnlinja. Uten lærte bøtter er den identisk med
# grunnlinja; med syntetiske par (samme som test_pipeline 9) får Unstad del B
# sin transfer (0,6) og den lærte kurven - grunnlinja ikke.
import tempfile, os
import fetch  # noqa: E402
assert fetch.EXPOSURE_LEARNED_IN_RATING is False
_, res3b, ctx3b = backtest.run(["grunnlinje", "laert_eksponering"], logs=[])
same = res3b["laert_eksponering"]
assert same["summary"]["evaluated"] == len(cases) and same["summary"]["fixed_failed"] == []
base_rows = {x["case"]["id"]: x["r"] for x in res3b["grunnlinje"]["rows"]}
if not fetch.EXPOSURE_LEARNED.exists() or all(v["lang"] == 0 and v["kort"] == 0 for v in ctx3b["laert"].values()):
    assert all((x["r"]["stars"], x["r"]["surf_height"]) == (base_rows[x["case"]["id"]]["stars"], base_rows[x["case"]["id"]]["surf_height"]) for x in same["rows"]), "uten lærte bøtter skal varianten være lik grunnlinja"
spots3b = backtest.load_spots()
expo3b = json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8"))
def _pairs(bucket, ratio, n=6):
    return [{"t": f"2026-09-{20+i%3:02d}T{(bucket+i) % 24:02d}:00Z", "bucket": bucket, "period_group": "lang", "ratio": ratio} for i in range(n)]
fx3b = {"unstad": _pairs(26, 0.6) + _pairs(27, 0.6) + _pairs(28, 0.6) + _pairs(31, 0.3)}
sp_on = backtest.prepare_spot("unstad", spots3b, expo3b, {}, {}, exposure_learned=fx3b, learned_exposure_active=True)
sp_off = backtest.prepare_spot("unstad", spots3b, expo3b, {}, {}, exposure_learned=fx3b)   # None = som produksjonen (skygge)
assert sp_on["transfer_source"] == "eksponering" and sp_on["transfer"] == 0.6 and "exposure_smoothed_lang" in sp_on
assert sp_off["transfer_source"] != "eksponering" and "exposure_smoothed_lang" not in sp_off
assert sp_on["_learned_buckets"] == {"lang": 4, "kort": 0, "par": 24} == sp_off["_learned_buckets"]
# S27 (23.11.2026): en låst andel ("transfer_locked", bare Breivikeidet) går foran del B også i varianten
spots3b_las = json.loads(json.dumps(spots3b))
spots3b_las["unstad"].update(transfer=0.31, transfer_locked=True)
sp_las = backtest.prepare_spot("unstad", spots3b_las, expo3b, {}, {}, exposure_learned=fx3b, learned_exposure_active=True)
assert (sp_las["transfer"], sp_las["transfer_source"]) == (0.31, "spots.json") and "exposure_smoothed_lang" in sp_las
rep3b = backtest.report(cases, res3b, ctx3b)
assert "laert_eksponering: del B kjører i SKYGGEMODUS" in rep3b and "Lærte bøtter lang/kort (par) per spot: " in rep3b
print("3b: laert_eksponering = grunnlinja uten lærte bøtter; med syntetiske par kobles del B inn bare i varianten, rapporten sier hva som er lært")

# 4: judge() - stjernegrenser, surfehøyde-toleranse, ±1-treff og benchmark-avvik.
c = {"expect": {"stars_min": 3, "surf_m": 2.4, "size_m": 2.4, "stars_obs": 4}}
j = backtest.judge(c, {"stars": 3, "surf_height": 2.6})
assert j["holds"] is True and j["surf_err"] == 0.2 and j["hit1"] is True
j = backtest.judge(c, {"stars": 2, "surf_height": 2.4})
assert j["holds"] is False and j["hit1"] is False
j = backtest.judge({"expect": {"stars_max": 1, "low_reason": "treffer_ikke"}}, {"stars": 1, "surf_height": 0.9, "low_reason": "flat"})
assert j["holds"] is False
jb = backtest.judge({"expect": {"stars": 3, "surf_height_m": 1.0}, "benchmark": True}, {"stars": 4, "surf_height": 1.3})
assert jb["bench_dstars"] == 1 and jb["bench_dm"] == 0.3
# intervall '4-5 stjerner': 3 er én stjerne fra 4 (treff), 2 er to fra (bom), 5 er innenfor (avvik 0)
ji = backtest.judge({"expect": {"stars_min": 3, "stars_obs": [4, 5]}}, {"stars": 3, "surf_height": 1.2})
assert ji["hit1"] is True and ji["star_bias"] == -1
assert backtest.judge({"expect": {"stars_obs": [4, 5]}}, {"stars": 2, "surf_height": 1.0})["hit1"] is False
assert backtest.judge({"expect": {"stars_obs": [4, 5]}}, {"stars": 5, "surf_height": 1.0})["star_bias"] == 0
# manglende surfehøyde er None, ikke 0 (og ikke et "perfekt treff" mot flatt)
jn = backtest.judge({"expect": {"stars_max": 0, "size_m": 0.0}}, {"stars": 0, "surf_height": None})
assert jn["surf_err"] is None
s = backtest.summarize([{"case": {"id": "a"}, "j": {"holds": True, "surf_err": 0.1, "hit1": True}},
                        {"case": {"id": "b"}, "j": {"holds": False, "surf_err": 0.3, "hit1": False}}])
assert s["fixed_hold"] == "1/2" and s["fixed_failed"] == ["b"] and s["surf_mae"] == 0.2 and s["hit1"] == "1/2"
s2 = backtest.summarize([{"case": {"id": "a"}, "r": {}, "j": {"holds": True, "surf_err": None, "hit1": True, "star_bias": -1}},
                         {"case": {"id": "b"}, "r": {}, "j": {"holds": True, "surf_err": 0.3, "hit1": False, "star_bias": -2}}])
assert s2["surf_mae"] == 0.3 and s2["surf_n"] == 1 and s2["star_bias"] == -1.5
print("4: judge()/summarize() regner grenser, feil og treff riktig")

# 5: log_cases() bygger saker av loggenes egne lagrede inndata, og
# benchmark_cases() bruker inndata-arkivet.
logs = [{"id": "abc12345", "spot": "unstad", "t": "2026-09-26T12:45:00.000Z", "stars": 4, "size": "Over hodet", "type": "observed",
         "bwHeight": 0.9, "bwDir": 294.8, "bwPeriod": 15.0, "swellOffshore": 3.48, "dirOffshore": 300, "forecastPeriod": 15, "forecastStars": 4}]
lc = backtest.log_cases(logs)
assert len(lc) == 1 and lc[0]["t"] == "2026-09-26T12:00Z" and lc[0]["expect"] == {"stars_obs": 4, "size_m": 2.4} and lc[0]["hour"]["bw_height"] == 0.9
bc = backtest.benchmark_cases({"unstad": {"2026-10-07T12:00Z": {"bw_height": 1.0, "period": 10}}})
assert bc == [] or all(b.get("hour") is not None for b in bc)
print("5: log_cases()/benchmark_cases() OK")

# 6: rapporten er gyldig markdown med samlet tabell og én tabell per variant.
text = backtest.report(cases, results, ctx)
assert "## Forbehold" in text and "Uavhengige saker" in text and "Faste observasjoner (justeringsgrunnlag" in text and "## grunnlinje" in text and "## energi_tp" in text and "| grunnlinje |" in text and "SAMME saker" in text
assert results["grunnlinje"]["summary_fixed"]["evaluated"] == 15 and results["grunnlinje"]["summary_indep"]["evaluated"] == 0
print("6: rapport OK")

# 7: WW3-arkivets verdisperre: periode 0 (kildens "0 s"-mønster) og fyllverdier
# blir None, og en partisjon uten periode er fraværende - aldri "0 m svell".
import ww3_archive  # noqa: E402
assert ww3_archive.sane("ptp1", 0.0) is None and ww3_archive.sane("ptp1", 0.5) is None and ww3_archive.sane("ptp1", 11.2) == 11.2
assert ww3_archive.sane("phs1", 9.97e36) is None and ww3_archive.sane("pdir0", 361) is None and ww3_archive.sane("hs", float("nan")) is None
row = ww3_archive.drop_empty_partitions({"hs": 2.0, "dir": 250.0, "tp": 11.0, "phs0": 0.0, "pdir0": 180.0, "ptp0": None, "phs1": 2.0, "pdir1": 250.0, "ptp1": 11.0})
assert row["phs0"] is None and row["pdir0"] is None and row["phs1"] == 2.0
assert ww3_archive.index_of([__import__("datetime").datetime(2026, 10, 7, h, tzinfo=__import__("datetime").timezone.utc) for h in range(0, 12)],
                            __import__("datetime").datetime(2026, 10, 7, 6, tzinfo=__import__("datetime").timezone.utc)) == 6
print("7: WW3-verdisperre, tomme partisjoner og tidsakse-oppslag OK")

# 8: Unstads myke tidevannsregel (Lofoten Surfsenter, 09.11.2026 - Theodors ja 10.11.2026).
# Rettet 09.12.2026 (svar.md 09.12 kl. 14.45 og 21.30, oppgave 5): med de rettede datoene var bare 26.09 og 05.10
# gode økter på høyvann. 27.09, 28.09-morgen og 03.10 («firing», sto før som «28.09 ca. kl. 13» på høyvann) var på
# lavvann. Testen prøver likevel hver fast observasjon på alle tre vannstander: på høyvann koster regelen høyst én
# stjerne, lav og middels koster ingenting (samme tall som uten regelen), og en femte stjerne krever lav eller middels
# vannstand. Ingen fast observasjon kommer under kravet sitt selv om den hadde vært på høyvann. Det er 03.10 (krav 3)
# som viser at regelen må være myk: med fradrag 1,0 ville den falt til 2 - 26.09 holder 4 også da. Regelen selv er
# uendret (endres ikke uten Theodor); at grunnlaget nå er tynnere, står i CLAUDE.md under «Lokalkunnskap».
import rating  # noqa: E402
sp8 = backtest.prepare_spot("unstad", backtest.load_spots(), json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8")), {}, {})
assert sp8["local_rules"]["tide_prefer"] == ["lav", "middels"] and sp8["local_rules"]["tide_penalty_high"] == 0.5
uten8 = dict(sp8, local_rules={k: v for k, v in sp8["local_rules"].items() if not k.startswith("tide_")})
hard8 = dict(sp8, local_rules=dict(sp8["local_rules"], tide_penalty_high=1.0))
under_hard8 = []
for c8 in (c for c in backtest.fixed_cases() if c["spot"] == "unstad"):
    st8 = {s: rating.rate(dict(c8["hour"], tide={"state": s}), sp8)["stars"] for s in ("lav", "middels", "høy")}
    for8 = rating.rate(dict(c8["hour"], tide={"state": "høy"}), uten8)["stars"]
    assert st8["lav"] == st8["middels"] == for8 and for8 - 1 <= st8["høy"] <= st8["lav"] and st8["høy"] < 5, (c8["id"], st8, for8)
    assert st8["høy"] >= c8["expect"]["stars_min"], (c8["id"], st8)
    if c8["id"] == "unstad_2609":
        assert st8["høy"] >= 4 and rating.rate(dict(c8["hour"], tide={"state": "høy"}), hard8)["stars"] >= 4, st8
    if rating.rate(dict(c8["hour"], tide={"state": "høy"}), hard8)["stars"] < c8["expect"]["stars_min"]:
        under_hard8.append(c8["id"])
assert under_hard8 and all(i.startswith("unstad_0310") for i in under_hard8), under_hard8
print(f"8: Unstads tidevannsregel er myk - høyvann koster høyst én stjerne og ingen fast observasjon faller under kravet (med fradrag 1,0 ville {len(under_hard8)} timer 03.10 falt) OK")
# 9: S52 a (svar.md 27.11.2026 kl. 10.25) - nye inndata-bilder skrives komprimert, og testlaben leser begge slag.
# Vilkåret: en komprimert fil gir NØYAKTIG de samme dataene som den ukomprimerte. Samme bilde skrives på begge
# måter (den gamle skrivelinja og backtest_inputs.main()), begge leses med load_inputs_archive(), og hele strukturen
# sammenlignes som kanonisk JSON-tekst - da er 1 og 1.0, 0 og False, None og «mangler» og siste desimal ulike ting.
import contextlib, gzip, io, tempfile as _tmp9
import backtest_inputs  # noqa: E402


def _kanon9(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _les9(mappe):
    """(arkiv, logg) fra load_inputs_archive() med INPUTS_DIR pekt på mappa."""
    gml, logg = backtest.INPUTS_DIR, io.StringIO()
    backtest.INPUTS_DIR = Path(mappe)
    try:
        with contextlib.redirect_stdout(logg):
            ark = backtest.load_inputs_archive()
    finally:
        backtest.INPUTS_DIR = gml
    return ark, logg.getvalue()


_gammel9 = lambda bilde: json.dumps(bilde, ensure_ascii=False, separators=(",", ":"))   # skrivelinja fra før S52
with _tmp9.TemporaryDirectory() as _d9:
    _d9 = Path(_d9)
    # ekte varsel (fiksturen: 8 spots, 72 timer hver, tall som 0.7789999999999999) pluss en lagd spot med alt som kan
    # gå galt i en omvei: None inni en verdi, 0 og 0.0 og -0.0, False, heltall mot desimaltall, små og store tall, æøå
    fc9 = json.loads((Path(__file__).resolve().parent / "fixtures" / "forecast.json").read_text(encoding="utf-8"))
    vri9 = [{"t": "2026-10-14T19:00Z", "bw_height": 0.1 + 0.2, "bw_dir": 0, "bw_period": 0.0, "bw_height_max": -0.0, "bw_interpolated": False,
             "swell_offshore": 1e-07, "height_offshore": 12345678.900000001, "dir_offshore": 360, "period": 9.449999999999999,
             "swell_model": "gfs", "wind_speed": None, "wind_source": "målt på Fløya", "daylight": True, "light": "mørkt",
             "tide": {"level": None, "state": "høy", "rising": False},
             "swell_despiked": {"swell_height": 0.5, "dir": None, "period": 12.0}},
            {"t": "2026-10-14T20:00Z", "bw_height": 1, "bw_period": 1.0, "wind_speed": 0, "gust": 5e-324, "tide": {"level": 0, "state": None}}]
    fc9["spots"].append({"id": "vrien", "hours": vri9})
    (_d9 / "fc.json").write_text(json.dumps(fc9), encoding="utf-8")
    bilde9 = backtest_inputs.snapshot(fc9, backtest_inputs.shadow_points())   # main() lagrer skyggehøyden for spots med skyggepunkt (24.12.2026)
    stamp9 = fc9["generated"][:13]
    (_d9 / "ukomp").mkdir()
    (_d9 / "ukomp" / f"{stamp9}.json").write_text(_gammel9(bilde9), encoding="utf-8")
    sti9 = backtest_inputs.main([], _d9 / "fc.json", _d9 / "komp", deep_dir=_d9 / "ingen-dyp")
    assert sti9.name == f"{stamp9}.json.gz" and [f.name for f in (_d9 / "komp").iterdir()] == [sti9.name], "bare én fil, og den er komprimert"
    ark_u9, logg_u9 = _les9(_d9 / "ukomp")
    ark_k9, logg_k9 = _les9(_d9 / "komp")
    assert logg_u9 == "" and logg_k9 == "", (logg_u9, logg_k9)
    # selve vilkåret: hele strukturen er lik, også mot bildet slik det var i minnet før det ble skrevet
    assert _kanon9(ark_k9) == _kanon9(ark_u9) == _kanon9(bilde9["spots"]), "komprimert og ukomprimert fil skal gi nøyaktig de samme dataene"
    assert ark_k9 == ark_u9 and set(ark_k9) == {s["id"] for s in fc9["spots"]}
    n_timer9 = sum(len(h) for h in ark_k9.values())
    assert n_timer9 == 8 * 72 + 2, n_timer9
    # hele fila, ikke bare spots-delen: det som ligger inni gzip-fila er det samme bildet som i den ukomprimerte
    assert _kanon9(backtest_inputs.read_snapshot(sti9)) == _kanon9(backtest_inputs.read_snapshot(_d9 / "ukomp" / f"{stamp9}.json")) == _kanon9(bilde9)
    assert json.loads(gzip.decompress(sti9.read_bytes()).decode("utf-8")) == json.loads(_gammel9(bilde9))
    # det vriene kom gjennom som det var: None inni en verdi er None (ikke borte, ikke 0), 0 er 0 (ikke None), typene holder
    v9 = ark_k9["vrien"]["2026-10-14T19:00Z"]
    assert v9["tide"] == {"level": None, "state": "høy", "rising": False} and v9["tide"]["level"] is None and v9["swell_despiked"]["dir"] is None
    assert "wind_speed" not in v9, "en verdi som mangler lagres ikke - og dukker ikke opp som 0 etter omveien"
    assert v9["bw_height"] == 0.30000000000000004 and v9["period"] == 9.449999999999999 and v9["height_offshore"] == 12345678.900000001 and v9["swell_offshore"] == 1e-07
    assert v9["bw_dir"] == 0 and type(v9["bw_dir"]) is int and v9["bw_period"] == 0.0 and type(v9["bw_period"]) is float and v9["bw_interpolated"] is False
    assert str(v9["bw_height_max"]) == "-0.0" and v9["wind_source"] == "målt på Fløya" and v9["daylight"] is True
    w9 = ark_k9["vrien"]["2026-10-14T20:00Z"]
    assert type(w9["bw_height"]) is int and type(w9["bw_period"]) is float and w9["wind_speed"] == 0 and type(w9["wind_speed"]) is int
    assert w9["gust"] == 5e-324 and w9["tide"] == {"level": 0, "state": None}
    assert ark_k9["unstad"]["2026-10-15T00:00Z"]["bw_height_max"] == ark_u9["unstad"]["2026-10-15T00:00Z"]["bw_height_max"]

    # avspilling: rate() gir samme svar på hver eneste time fra den komprimerte og den ukomprimerte fila
    spots9 = backtest.load_spots()
    exp9 = json.loads(backtest.EXPOSURE_BASELINE.read_text(encoding="utf-8"))
    n_rate9 = 0
    for sid9 in sorted(set(ark_k9) & set(spots9)):
        sp9 = backtest.prepare_spot(sid9, spots9, exp9, {}, {})
        for t9 in ark_u9[sid9]:
            r_u9, r_k9 = backtest.rate(dict(ark_u9[sid9][t9]), sp9), backtest.rate(dict(ark_k9[sid9][t9]), sp9)
            assert _kanon9(r_u9) == _kanon9(r_k9), (sid9, t9)
            n_rate9 += 1
    assert n_rate9 == 8 * 72, n_rate9
    stj9 = {backtest.rate(dict(h), backtest.prepare_spot("unstad", spots9, exp9, {}, {}))["stars"] for h in ark_k9["unstad"].values()}
    assert len(stj9) > 1, "avspillingen skal faktisk gi ulike svar på ulike timer (ellers beviser likheten lite)"

    # samme bilde gir samme bytes: mtime 0 og ikke noe filnavn i gzip-hodet, og nøkkelrekkefølgen i minnet spiller ingen rolle
    raa9 = sti9.read_bytes()
    assert raa9[:2] == b"\x1f\x8b" and raa9[3] == 0 and raa9[4:8] == b"\x00\x00\x00\x00", raa9[:10]
    assert backtest_inputs.encode(bilde9) == raa9
    snudd9 = {"spots": {sid: dict(reversed(list(h.items()))) for sid, h in reversed(list(bilde9["spots"].items()))},
              "time_axis_verified": True, "generated": bilde9["generated"],
              **{k: bilde9[k] for k in ("punkter_bare_lagring",) if k in bilde9}}   # 24.12.2026: punktene med skygge-/dyp-høyde
    assert list(snudd9) != list(bilde9) and backtest_inputs.encode(snudd9) == raa9
    mtid9 = sti9.stat().st_mtime_ns
    assert backtest_inputs.main([], _d9 / "fc.json", _d9 / "komp", deep_dir=_d9 / "ingen-dyp") == sti9 and sti9.read_bytes() == raa9 and sti9.stat().st_mtime_ns == mtid9
    assert len(raa9) * 4 < len(_gammel9(bilde9).encode("utf-8")), "den komprimerte fila skal være klart mindre"

    # samme tidsstempel i begge slag: leses én gang, den komprimerte brukes, og loggen sier fra
    (_d9 / "begge").mkdir()
    (_d9 / "begge" / f"{stamp9}.json").write_text(_gammel9(bilde9), encoding="utf-8")
    (_d9 / "begge" / f"{stamp9}.json.gz").write_bytes(raa9)
    assert [(s, [f.name for f in fs]) for s, fs in backtest_inputs.snapshot_files(_d9 / "begge")] == [(stamp9, [f"{stamp9}.json.gz", f"{stamp9}.json"])]
    ark_b9, logg_b9 = _les9(_d9 / "begge")
    assert _kanon9(ark_b9) == _kanon9(ark_u9) and sum(len(h) for h in ark_b9.values()) == n_timer9
    assert logg_b9.count("\n") == 1 and "begge slag" in logg_b9 and "innholdet er likt" in logg_b9 and f"bruker {stamp9}.json.gz" in logg_b9, logg_b9
    # ulikt innhold i de to: fortsatt den komprimerte, og loggen sier at de er ulike
    annet9 = json.loads(_gammel9(bilde9))
    annet9["spots"]["unstad"]["2026-10-15T00:00Z"]["bw_height"] = 9.99
    (_d9 / "begge" / f"{stamp9}.json").write_text(_gammel9(annet9), encoding="utf-8")
    ark_b9, logg_b9 = _les9(_d9 / "begge")
    assert _kanon9(ark_b9) == _kanon9(ark_k9) and "INNHOLDET ER ULIKT" in logg_b9 and f"bruker {stamp9}.json.gz" in logg_b9, logg_b9
    # også når eneste forskjell er typen (0.41 er likt, men 294.0 mot 294 er ikke samme data)
    annet9 = json.loads(_gammel9(bilde9))
    assert type(annet9["spots"]["unstad"]["2026-10-15T00:00Z"]["bw_dir"]) is float
    annet9["spots"]["unstad"]["2026-10-15T00:00Z"]["bw_dir"] = int(annet9["spots"]["unstad"]["2026-10-15T00:00Z"]["bw_dir"])
    (_d9 / "begge" / f"{stamp9}.json").write_text(_gammel9(annet9), encoding="utf-8")
    assert "INNHOLDET ER ULIKT" in _les9(_d9 / "begge")[1]

    # ødelagt fil: avkuttet, én byte endret midt i, tom, og ikke gzip i det hele tatt. Alle gir feil i read_snapshot(),
    # og load_inputs_archive() hopper over fila med en advarsel - ingen time fra den kommer med, og resten av arkivet leses
    senere9 = json.loads(_gammel9(bilde9))
    senere9["spots"] = {"unstad": {"2026-10-20T00:00Z": {"bw_height": 0.7}}}
    odelagt9 = {"avkuttet": raa9[:len(raa9) // 2], "avkuttet_slutt": raa9[:-1], "tom": b"", "ikke_gzip": _gammel9(bilde9).encode("utf-8"),
                "byte_endret": raa9[:len(raa9) // 2] + bytes([raa9[len(raa9) // 2] ^ 0xFF]) + raa9[len(raa9) // 2 + 1:]}
    for navn9, b9 in odelagt9.items():
        m9 = _d9 / f"odelagt_{navn9}"
        m9.mkdir()
        (m9 / f"{stamp9}.json.gz").write_bytes(b9)
        (m9 / "2026-10-20T00.json.gz").write_bytes(backtest_inputs.encode(senere9))
        try:
            backtest_inputs.read_snapshot(m9 / f"{stamp9}.json.gz")
        except Exception:
            pass
        else:
            raise AssertionError(f"{navn9}: en ødelagt fil skal gi feil, ikke data")
        ark_o9, logg_o9 = _les9(m9)
        assert ark_o9 == {"unstad": {"2026-10-20T00:00Z": {"bw_height": 0.7}}}, (navn9, list(ark_o9))
        assert logg_o9.count("ADVARSEL") == 1 and f"{stamp9}.json.gz kan ikke leses" in logg_o9 and "hoppes over" in logg_o9, (navn9, logg_o9)
        # ligger den ukomprimerte ved siden av en ødelagt komprimert, brukes den - og loggen sier det
        (m9 / f"{stamp9}.json").write_text(_gammel9(bilde9), encoding="utf-8")
        ark_o9, logg_o9 = _les9(m9)
        assert _kanon9({k: v for k, v in ark_o9.items() if k != "unstad"}) == _kanon9({k: v for k, v in ark_u9.items() if k != "unstad"}), navn9
        assert ark_o9["unstad"] == dict(ark_u9["unstad"], **{"2026-10-20T00:00Z": {"bw_height": 0.7}})
        assert "ADVARSEL" in logg_o9 and f"bare {stamp9}.json kan leses" in logg_o9, (navn9, logg_o9)
    # en ødelagt ukomprimert fil hoppes også over med advarsel (før S52: stille)
    (_d9 / "odelagt_json").mkdir()
    (_d9 / "odelagt_json" / f"{stamp9}.json").write_text(_gammel9(bilde9)[:5000], encoding="utf-8")
    assert _les9(_d9 / "odelagt_json")[0] == {} and "ADVARSEL" in _les9(_d9 / "odelagt_json")[1]

    # tom mappe og mappe som ikke finnes: tomt arkiv, ingen feil. Andre filer i mappa (en .tmp) leses ikke.
    (_d9 / "tom").mkdir()
    assert _les9(_d9 / "tom") == ({}, "") and _les9(_d9 / "finnes_ikke") == ({}, "")
    (_d9 / "tom" / f"{stamp9}.json.gz.tmp").write_bytes(raa9)
    (_d9 / "tom" / "LESMEG.txt").write_text("ikke et bilde", encoding="utf-8")
    assert _les9(_d9 / "tom") == ({}, "") and backtest_inputs.snapshot_files(_d9 / "tom") == []

    # senere tidsstempel vinner for samme time, uansett hvilket slag de to filene er (rekkefølgen følger tidsstempelet)
    for tidlig9, sent9 in ((".json", ".json.gz"), (".json.gz", ".json")):
        m9 = _d9 / f"rekkefolge{tidlig9}{sent9}"
        m9.mkdir()
        for stamp, suff, hoyde in (("2026-10-14T03", tidlig9, 0.4), ("2026-10-15T03", sent9, 0.6)):
            b9 = {"generated": stamp, "time_axis_verified": True, "spots": {"unstad": {"2026-10-15T12:00Z": {"bw_height": hoyde}}}}
            (m9 / f"{stamp}{suff}").write_bytes(backtest_inputs.encode(b9) if suff.endswith(".gz") else _gammel9(b9).encode("utf-8"))
        assert _les9(m9)[0] == {"unstad": {"2026-10-15T12:00Z": {"bw_height": 0.6}}}, (tidlig9, sent9)

    # ingenting skrives om: ligger timen ukomprimert fra før, røres ikke den fila, og det kommer ingen .json.gz ved siden av.
    # Døgnregelen (--daglig) gjelder uansett hvilket slag døgnets bilde har.
    for flagg9 in ([], ["--daglig"]):
        m9 = _d9 / f"urort{len(flagg9)}"
        m9.mkdir()
        (m9 / f"{stamp9}.json").write_text("{\"gammel\": true}", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            assert backtest_inputs.main(flagg9, _d9 / "fc.json", m9, deep_dir=_d9 / "ingen-dyp") is None
        assert [f.name for f in m9.iterdir()] == [f"{stamp9}.json"] and (m9 / f"{stamp9}.json").read_text(encoding="utf-8") == "{\"gammel\": true}"
    assert backtest_inputs.has_day(_d9 / "ukomp", fc9["generated"]) and backtest_inputs.has_day(_d9 / "komp", fc9["generated"])
    assert not backtest_inputs.has_day(_d9 / "tom", fc9["generated"]) and not backtest_inputs.has_day(_d9 / "komp", "2026-10-15T03:00:00+00:00")
print(f"9: komprimert inndata-bilde gir nøyaktig de samme dataene som ukomprimert ({n_timer9} timer, hele strukturen) og samme rate()-svar "
      f"({n_rate9} timer); begge slag leses, dobbel fil telles én gang, ødelagt fil hoppes over med advarsel, tom mappe gir tomt arkiv OK")
# 10: treffrapporten (svar.md 09.12.2026 kl. 21.30, oppgave 4) - en rapport, ikke en test som kan feile på dårlige treff.
# Selvtesten her sjekker bare at skriptet virker: tellereglene på syntetiske tall, at en manglende time er «mangler»
# (aldri 0) og ikke telles, at en modellrad (fasit false) aldri telles, og at hele fasiten for Unstad lar seg rate.
import tempfile as _tf10  # noqa: E402
import treffrapport  # noqa: E402
assert treffrapport.stjerner_treff(3, {"min": 4, "max": 5}) == (False, True)
assert treffrapport.stjerner_treff(2, {"min": 4, "max": 5}) == (False, False)
assert treffrapport.stjerner_treff(0, {"min": 1, "max": None}) == (False, True) and treffrapport.stjerner_treff(5, {"min": 1, "max": None}) == (True, True)
assert treffrapport.stjerner_treff(None, {"min": 1, "max": 1}) == (None, None) and treffrapport.stjerner_treff(3, None) == (None, None)
assert treffrapport.hoyde_treff(2.2, {"min": 2.4, "max": 2.4, "ca": True}) == (True, -0.2)
assert treffrapport.hoyde_treff(1.2, {"min": 1.3, "max": 1.8, "ca": False}) == (False, -0.1)
assert treffrapport.hoyde_treff(1.5, None) == (None, None)
with _tf10.TemporaryDirectory() as _d10:
    _t10 = {"bw_height": 0.9, "bw_dir": 294.8, "bw_period": 12.0, "swell_offshore": 2.0, "height_offshore": 2.0, "dir_offshore": 290,
            "period": 12.0, "wind_speed": 3.0, "wind_dir": 120.0}
    (Path(_d10) / "unstad.json").write_text(json.dumps({"observasjoner": [
        {"id": "a", "dato": "2026-01-01", "sagt": "x", "timer": ["2026-01-01T10:00Z", "2026-01-01T11:00Z"], "stjerner": {"min": 0, "max": 5}, "hoyde_m": None, "fasit": True},
        {"id": "ref", "dato": "2026-01-01", "sagt": "modell", "timer": ["2026-01-01T10:00Z"], "stjerner": {"min": 0, "max": 5}, "hoyde_m": None, "fasit": False}]}))
    (Path(_d10) / "unstad_timer.json").write_text(json.dumps({"timer": {"2026-01-01T10:00Z": {"inndata": _t10, "app_den_gang": {"stars": 2}}, "2026-01-01T11:00Z": None}}))
    _r10 = treffrapport.vurder("unstad", obs_dir=_d10, spot=sp8)
    _n10 = treffrapport.oppsummer(_r10)
    assert _r10[0]["timer"][1]["mangler"] is True and _n10["mangler"] == 1
    assert _n10["timer_stjerner"] == 1 and _n10["eksakt"] == 1 and _n10["den_gang_timer"] == 1   # modellraden telles ikke
    assert "| ref (modell, aldri fasit) |" in treffrapport.rapport(_r10)
_rader10 = treffrapport.vurder("unstad")
_n10 = treffrapport.oppsummer(_rader10)
assert len(_rader10) == len(json.loads((backtest.ROOT / "data" / "observasjoner" / "unstad.json").read_text(encoding="utf-8"))["observasjoner"])
assert _n10["timer_stjerner"] > 0 and 0 <= _n10["eksakt"] <= _n10["pm1"] <= _n10["timer_stjerner"]
# 10.2 (R1, svar.md 09.12 kl. 21.40): fasit for alle spots med observasjoner og fasit-regler (Farstadsanden: Magnus og Nordneset).
# Vilkår med ukjent verdi er aldri oppfylt, «i» tåler sektorer over nord, og en time med egen observasjon prøves ikke mot reglene.
_felt10 = {"svellretning_ute": 340, "tidevann": None, "energi_svell_kj": 2500, "vindtype": "offshore", "yr_hoyde_m": None}
assert treffrapport.regel_slar_til({"alle": [{"felt": "svellretning_ute", "op": "i", "verdi": [330, 358]}]}, _felt10)
assert treffrapport.regel_slar_til({"alle": [{"felt": "svellretning_ute", "op": "i", "verdi": [350, 10]}]}, dict(_felt10, svellretning_ute=5))
assert not treffrapport.regel_slar_til({"minst_en": [{"felt": "tidevann", "op": "==", "verdi": "høy"}, {"felt": "yr_hoyde_m", "op": "<", "verdi": 3.0}]}, _felt10)
assert treffrapport.regel_slar_til({"minst_en": [{"felt": "tidevann", "op": "==", "verdi": "høy"}, {"felt": "energi_svell_kj", "op": "<", "verdi": 3000}]}, _felt10)
assert treffrapport.fasit_spots() == ["breivikeidet", "farstadsanden", "grotfjord", "lenangsoyra", "russelv", "unstad"]
_far10 = treffrapport.vurder_regler("farstadsanden")
assert [rr["regel"]["id"] for rr in _far10] == ["nordneset", "magnus-bomtur", "magnus-bra"] and all(rr["provd"] > 100 for rr in _far10)
assert not any(h["t"] == "2026-10-15T15:00Z" for rr in _far10 for h in rr["timer"])     # observasjonen 15.10 slår regelen
_alle10 = {sid: (treffrapport.vurder(sid), treffrapport.vurder_regler(sid)) for sid in ("grotfjord", "breivikeidet")}
assert "## grotfjord" in treffrapport.rapport_alle(_alle10) and "rekonstruert (ikke telt)" in treffrapport.rapport_alle(_alle10)
print(f"10: treffrapporten - telleregler, «mangler», modellrad og fasit-regler OK; Unstad i dag: eksakt {_n10['eksakt']}/{_n10['timer_stjerner']}, "
      f"±1 {_n10['pm1']}/{_n10['timer_stjerner']}, høyde {_n10['hoyde']}/{_n10['timer_hoyde']} (rapport, ikke krav)")
# ---------- 11: skyggepunktet og de dype punktene lagres i inndata-bildet (24.12.2026, S114/S129 a, S89 a ii) ----------
# Bare lagring: bw_height_shadow (spots med skyggepunkt i spots.json) og bw_*_deep_<punkt> (loggen fra samme kjøring,
# data/bw_deep_points/). Mangler = null, aldri 0; ikke logget = feltet finnes ikke (som i filene fra før). Gamle filer
# uten feltene og nye med dem leses om hverandre, og rate()/treffrapporten gir samme svar med og uten feltene.
with _tf10.TemporaryDirectory() as _d11:
    _d11 = Path(_d11)
    _t11 = ["2026-12-20T09:00Z", "2026-12-20T10:00Z", "2026-12-20T11:00Z", "2026-12-20T12:00Z"]
    _basis11 = {"bw_height": 0.9, "bw_dir": 294.8, "bw_period": 12.0, "swell_offshore": 2.0, "height_offshore": 2.0, "dir_offshore": 290,
                "period": 12.0, "wind_speed": 3.0, "wind_dir": 120.0, "daylight": True, "light": "lyst"}
    _sh11 = [1.8, 0.0, None, 2.1]   # 0.0 er en ekte verdi fra kilden og skal bli 0.0; None skal bli null
    _fc11 = {"generated": "2026-12-20T09:00:00+00:00", "spots": [
        {"id": "unstad", "hours": [{"t": t, **_basis11, "bw_height_shadow": v} for t, v in zip(_t11, _sh11)]},
        {"id": "grotfjord", "hours": [{"t": t, **_basis11, "bw_height_shadow": None} for t in _t11]},   # uten skyggepunkt her
        {"id": "hemmelig1", "status": "hemmelig", "hours": [{"t": _t11[0], **_basis11, "bw_height_shadow": 1.0}]}]}
    (_d11 / "fc.json").write_text(json.dumps(_fc11), encoding="utf-8")
    (_d11 / "spots.json").write_text(json.dumps({"spots": [
        {"id": "unstad", "barentswatch_point_shadow": {"lat": 68.271871, "lon": 13.565367}},
        {"id": "grotfjord"}, {"id": "hemmelig1", "status": "hemmelig", "barentswatch_point_shadow": {"lat": 1, "lon": 2}}]}), encoding="utf-8")
    _dyp11 = {"issued": "2026-12-20T09:00:00+00:00", "spots": {"unstad": {
        "felt": ["hoyde", "retning_fra", "periode_topp", "maks", "source", "file_source"],
        "punkter": {"i_bruk": {"lat": 68.27, "lon": 13.57}, "skygge": {"lat": 68.271871, "lon": 13.565367},
                    "15m": {"lat": 68.273009, "lon": 13.55876, "dybde_m": 15.0, "m_fra_spot": 1000},
                    "20m": {"lat": 68.274147, "lon": 13.552152, "dybde_m": 20.3, "m_fra_spot": 1300}},
        "timer": {"i_bruk": {_t11[0]: [0.8, 294.0, 9.5, 1.5, "norce", "x"]}, "skygge": {_t11[0]: [1.7, 273.0, 9.3, 3.2, "norce", "x"]},
                  "15m": {_t11[0]: [1.92, 266.0, 9.0, 3.6, "norce", "x"], _t11[3]: [None, 265.0, None, None, "norce", "x"]},
                  "20m": {}}}}}   # 20m: punktet svarte ikke i denne kjøringen
    (_d11 / "dyp").mkdir()
    (_d11 / "dyp" / "2026-12-20T09.json").write_text(json.dumps(_dyp11), encoding="utf-8")
    _p11 = backtest_inputs.main([], _d11 / "fc.json", _d11 / "inn", spots_path=_d11 / "spots.json", deep_dir=_d11 / "dyp")
    _b11 = backtest_inputs.read_snapshot(_p11)
    _u11 = _b11["spots"]["unstad"]
    assert [_u11[t]["bw_height_shadow"] for t in _t11] == [1.8, 0.0, None, 2.1] and type(_u11[_t11[1]]["bw_height_shadow"]) is float
    assert all("bw_height_shadow" in _u11[t] for t in _t11), "null lagres (ikke utelatt) for en spot med skyggepunkt"
    assert all("bw_height_shadow" not in h and not any("deep" in k for k in h) for h in _b11["spots"]["grotfjord"].values()), "spot uten punkt: ingen felt"
    assert "hemmelig1" not in _b11["spots"] and "hemmelig1" not in _b11["punkter_bare_lagring"]
    assert (_u11[_t11[0]]["bw_height_deep_15m"], _u11[_t11[0]]["bw_dir_deep_15m"], _u11[_t11[0]]["bw_period_deep_15m"]) == (1.92, 266.0, 9.0)
    assert all(_u11[t][f"bw_{f}_deep_15m"] is None for t in _t11[1:3] for f in ("height", "dir", "period")), "timer uten modelltime: null, aldri interpolert eller 0"
    assert _u11[_t11[3]]["bw_height_deep_15m"] is None and _u11[_t11[3]]["bw_dir_deep_15m"] == 265.0
    assert all(_u11[t][f"bw_{f}_deep_20m"] is None for t in _t11 for f in ("height", "dir", "period")), "punkt uten svar: null i alle timer"
    assert not any(k.startswith("bw_") and ("i_bruk" in k or "deep_skygge" in k) for h in _u11.values() for k in h)
    assert _b11["punkter_bare_lagring"]["unstad"]["20m"]["dybde_m"] == 20.3 and set(_b11["punkter_bare_lagring"]["unstad"]) == {"skygge", "15m", "20m"}
    # uten skygge og dyp logg er bildet nøyaktig som før endringen (samme INPUT_KEYS, ingen nye toppnøkler)
    _gml11 = backtest_inputs.snapshot(_fc11)
    assert set(_gml11) == {"generated", "time_axis_verified", "spots"} and not any("shadow" in k or "deep" in k for h in _gml11["spots"]["unstad"].values() for k in h)
    # en logg fra en annen kjøring, eller med andre kolonner, brukes ikke (feltene mangler da helt = ikke logget)
    (_d11 / "dyp2").mkdir()
    (_d11 / "dyp2" / "2026-12-20T09.json").write_text(json.dumps({**_dyp11, "issued": "2026-12-20T06:00:00+00:00"}), encoding="utf-8")
    assert backtest_inputs.read_deep_log("2026-12-20T09:00:00+00:00", _d11 / "dyp2") is None
    _feil11 = json.loads(json.dumps(_dyp11)); _feil11["spots"]["unstad"]["felt"] = ["retning_fra", "hoyde", "periode_topp"]
    (_d11 / "dyp2" / "2026-12-20T09.json").write_text(json.dumps(_feil11), encoding="utf-8")
    assert backtest_inputs.read_deep_log("2026-12-20T09:00:00+00:00", _d11 / "dyp2") is None
    assert backtest_inputs.read_deep_log("2026-12-20T09:00:00+00:00", _d11 / "finnes-ikke") is None
    # gammel fil (uten feltene, ukomprimert som før S52) og ny fil i samme mappe: begge leses, senere tidsstempel vinner per time
    _old11 = {"generated": "2026-12-19T09:00:00+00:00", "time_axis_verified": True,
              "spots": {"unstad": {"2026-12-19T09:00Z": dict(_basis11), _t11[0]: dict(_basis11)}}}
    (_d11 / "inn" / "2026-12-19T09.json").write_text(_gammel9(_old11), encoding="utf-8")
    _ark11, _logg11 = _les9(_d11 / "inn")
    assert _logg11 == "", _logg11
    assert "bw_height_shadow" not in _ark11["unstad"]["2026-12-19T09:00Z"] and _ark11["unstad"]["2026-12-19T09:00Z"].get("bw_height_shadow") is None
    assert _ark11["unstad"][_t11[0]]["bw_height_shadow"] == 1.8 and _ark11["unstad"][_t11[2]]["bw_height_shadow"] is None
    # ratingen leser ikke feltene: samme svar med og uten dem, i hver time (også testlabens og treffrapportens vei)
    for _t in _t11:
        _med11 = dict(_ark11["unstad"][_t])
        _uten11 = {k: v for k, v in _med11.items() if k != "bw_height_shadow" and "deep" not in k}
        assert _kanon9(backtest.rate(dict(_med11), sp8)) == _kanon9(backtest.rate(dict(_uten11), sp8)), _t
    (_d11 / "obs").mkdir()
    (_d11 / "obs" / "unstad.json").write_text(json.dumps({"observasjoner": [
        {"id": "a", "dato": "2026-12-20", "sagt": "x", "timer": _t11, "stjerner": {"min": 0, "max": 5}, "hoyde_m": None, "fasit": True}]}))

    def _tr11(inn):
        (_d11 / "obs" / "unstad_timer.json").write_text(json.dumps({"timer": {t: {"inndata": inn(t)} for t in _t11}}))
        return treffrapport.vurder("unstad", obs_dir=_d11 / "obs", spot=sp8)
    _a11 = _tr11(lambda t: _ark11["unstad"][t])
    _c11 = _tr11(lambda t: {k: v for k, v in _ark11["unstad"][t].items() if k != "bw_height_shadow" and "deep" not in k})
    assert _kanon9(_a11) == _kanon9(_c11) and all(not x["mangler"] for x in _a11[0]["timer"])
print("11: skyggehøyden og de dype punktene lagres i inndata-bildet (null når de mangler, aldri 0; ikke logget = uten felt), "
      "gamle og nye filer leses om hverandre, og rate()/treffrapporten er uendret med feltene OK")
print("Alle tester ok")
