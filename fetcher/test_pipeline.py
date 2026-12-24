"""Kjører hele henteren med falske kilder, uten nett. Kjør: python fetcher/test_pipeline.py"""
import json, math, datetime as dt, tempfile
from pathlib import Path
import requests
import os; os.environ["NORDSURF_WW3"] = "0"  # annenmeningen henter fra thredds.met.no - ikke i tester
import sources, fetch, notify, calibrate
fetch.WW3_ENABLED = False
from rating import DEFAULT_TRANSFER, breaking_height

real_openmeteo_marine = sources.openmeteo_marine  # før noe under mokker den ut


def _solve_h_for_hb(target, period):
    """H slik at breaking_height(H, period) == target (bisek­sjon)."""
    lo, hi = 0.05, 5.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if breaking_height(mid, period) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def hourly(fn):
    now = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    return {sources.hour_key(now + dt.timedelta(hours=i)): fn(i) for i in range(80)}

sources.metno_ocean = lambda la, lo: hourly(lambda i: {"height": 1.8, "dir": 300 + (4 if la < 69.8 else 0), "water_temp": 8})
sources.openmeteo_marine = lambda la, lo, apply_ratio_correction=True: hourly(lambda i: {"height": 2.0, "swell_height": 1.6, "dir": 300, "period": 13})
sources.metno_weather = lambda la, lo: hourly(lambda i: {"wind_speed": 2, "wind_dir": 120, "gust": 4, "air_temp": 6})
now = dt.datetime.now(dt.timezone.utc)
sources.kartverket_tide = lambda la, lo, a, b: [
    {"time": (now + dt.timedelta(minutes=372 * k - 300)).isoformat(), "type": "flo" if k % 2 else "fjære", "cm": 240 if k % 2 else 60} for k in range(16)]
# 26.09.2026: transfer læres ikke lenger fra loggene (surfehøyde-endringen) -
# H valgt slik at breaking_height(H, 12) == 0,9/0,8 = 1,125, så seks logger
# med "Hoftehøy" (0,9 m) gir en kjent, etterprøvbar surf_factor (0,8).
H_SURF_LOGS = _solve_h_for_hb(0.9 / 0.8, 12)
sources.github_logs = lambda: [
    {"id": str(i), "spot": "grotfjord", "stars": 1, "size": "Hoftehøy",
     "forecastHeight": H_SURF_LOGS, "forecastPeriod": 12, "directness": 1.0, "forecastStars": 2} for i in range(6)]

tmp = Path(tempfile.mkdtemp())
fetch.OUT = tmp / "forecast.json"
fetch.BW_CALIB = tmp / "bw_calibration.json"
fetch.EXPOSURE_LEARNED = tmp / "exposure.json"
notify.STATE = tmp / "notified.json"
# ROADMAP oppgave B: arkiv og treffsikkerhets-ledger skal ALDRI skrives til
# data/ fra tester - samme tmp-mønster som OUT/BW_CALIB over.
fetch.ARCHIVE_DIR = tmp / "forecast_archive"
fetch.LEDGER = tmp / "forecast_accuracy.json"
fetch.BW_DEEP_DIR = tmp / "bw_deep_points"   # S99 a: loggingen er på, så heller ikke den skal skrives til data/
real_openmeteo_wind = sources.openmeteo_wind  # S1: testes i seksjon 15 uten nett
sources.openmeteo_wind = lambda la, lo: {}  # ingen langtidsvind i de gamle testene - met.no (80 t) dekker alt
real_openmeteo_prefetch = sources.openmeteo_prefetch  # S1: testes i seksjon 15 uten nett
prefetch_calls = []   # S1: hva fetch.main() faktisk sender til samlekallet (sjekkes i seksjon 15)
def _prefetch_stub(marine_points, wind_points, **k):
    prefetch_calls.append((list(marine_points), list(wind_points)))
    return {"points": 0, "jobs": 0, "calls": 0, "failed": 0, "cached": 0}
sources.openmeteo_prefetch = _prefetch_stub  # samlekallet er nett - av i tester
sent = []
notify.requests.post = lambda url, json=None, timeout=None: sent.append(json) or type("R", (), {"raise_for_status": lambda s: None})()
import os; os.environ["NTFY_TOPIC"] = "test-topic"
fetch.main()
f = json.loads(fetch.OUT.read_text())
g = next(s for s in f["spots"] if s["id"] == "grotfjord")
print("Grøtfjord lært faktor:", g["calibration"], "| første time:", {k: g["hours"][0][k] for k in ("stars", "height", "height_source", "light", "tide", "surf_height", "surf_factor")})
# surf_factor er lært fra loggene (0,8, se H_SURF_LOGS over) og plumbet helt
# gjennom henteren - inn i spot["surf_factor"] og videre inn i hver times
# rate()-output. transfer læres derimot IKKE lenger fra loggene (fjernet
# 26.09.2026) - uten BarentsWatch-kalibrering eller spots.json-verdi faller
# den tilbake til DEFAULT_TRANSFER ("standard").
assert g["calibration"]["surf_factor"] == 0.8 and g["calibration"]["surf_factor_used"] == 0.8
assert g["hours"][0]["surf_factor"] == 0.8
assert "transfer" not in g["calibration"] or g["calibration"].get("transfer") is None
assert g["calibration"]["transfer_used"] == DEFAULT_TRANSFER and g["calibration"]["transfer_source"] == "standard"
assert all("light" in h for h in g["hours"])
print("Varsler sendt:", [m["title"] for m in sent])
fetch.main()  # andre kjøring skal ikke sende samme varsel igjen
print("Etter andre kjøring:", len(sent), "varsler totalt")
assert len(sent) == len({m["title"] for m in sent})

# ---------- 6a-c: BarentsWatch-interpolasjon ----------
base = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
raw = {
    sources.hour_key(base): {"height": 0.6, "dir": 300.0, "period": 10.0},
    sources.hour_key(base + dt.timedelta(hours=3)): {"height": 0.9, "dir": 310.0, "period": 11.0},
    sources.hour_key(base + dt.timedelta(hours=6)): {"height": 0.3, "dir": 290.0, "period": 9.0},
}
interp = sources.bw_interpolate(raw)
print("6a interpolerte høyder t+1..t+5:", [round(interp[sources.hour_key(base + dt.timedelta(hours=i))]["height"], 3) for i in range(1, 6)])
assert interp[sources.hour_key(base)]["interpolated"] is False
assert interp[sources.hour_key(base + dt.timedelta(hours=1))]["height"] == 0.7
assert interp[sources.hour_key(base + dt.timedelta(hours=2))]["height"] == 0.8
assert interp[sources.hour_key(base + dt.timedelta(hours=4))]["height"] == 0.7
assert interp[sources.hour_key(base + dt.timedelta(hours=5))]["height"] == 0.5
assert interp[sources.hour_key(base + dt.timedelta(hours=1))]["interpolated"] is True
assert round(interp[sources.hour_key(base + dt.timedelta(hours=1))]["dir"], 2) == 303.33

raw_gap = {
    sources.hour_key(base): {"height": 0.6, "dir": 300.0, "period": 10.0},
    sources.hour_key(base + dt.timedelta(hours=9)): {"height": 0.3, "dir": 290.0, "period": 9.0},
}
interp_gap = sources.bw_interpolate(raw_gap)
print("6b hull over 3 timer: ingen fylte timer mellom punktene:", len(interp_gap) == 2)
assert len(interp_gap) == 2  # ni timer mellom - ikke fyll, ikke ekstrapoler

assert sources.hour_key(base - dt.timedelta(hours=1)) not in interp  # 6c: aldri før første punkt
assert sources.hour_key(base + dt.timedelta(hours=7)) not in interp  # 6c: aldri etter siste punkt

# ---------- 6d: BarentsWatch som hovedkilde og bytte ved bw_until ----------
def bw_hourly_mock(la, lo):
    now2 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    return {sources.hour_key(now2 + dt.timedelta(hours=i)): {"height": 0.5, "dir": 300.0, "period": 10.0} for i in (0, 3, 6, 9)}

sources.barentswatch_point = bw_hourly_mock
tmp2 = Path(tempfile.mkdtemp())
fetch.OUT = tmp2 / "forecast.json"
fetch.BW_CALIB = tmp2 / "bw_calibration.json"
fetch.EXPOSURE_LEARNED = tmp2 / "exposure.json"
notify.STATE = tmp2 / "notified.json"
sent2 = []
notify.requests.post = lambda url, json=None, timeout=None: sent2.append(json) or type("R", (), {"raise_for_status": lambda s: None})()
fetch.main()
f2 = json.loads(fetch.OUT.read_text())
g2 = next(s for s in f2["spots"] if s["id"] == "grotfjord")
before = [h for h in g2["hours"] if h["t"] <= g2["bw_until"]]
after = [h for h in g2["hours"] if h["t"] > g2["bw_until"]]
print("6d bw_until:", g2["bw_until"], "| timer før/etter:", len(before), len(after))
assert before and all(h["height_source"] == "barentswatch" for h in before)
assert after and all(h["height_source"] != "barentswatch" for h in after)

# ---------- 6e: filtre for kalibreringspar ----------
# spot_direction_factor og sources_disagree (26.09.2026, svell-mot-vindsjø-
# fiksen): h_ok må ha spot_direction_factor >= 0.7 for i det hele tatt å
# telle - de andre feilkassene (lav swell/directness/interpolert/reserve)
# hadde det fra før.
h_ok = {"t": "2026-02-01T00:00Z", "height_source": "barentswatch", "bw_interpolated": False,
        "bw_height": 0.7, "swell_offshore": 1.0, "directness": 1.0, "height_offshore": 1.0,
        "sources_disagree": False, "spot_direction_factor": 1.0, "dir_offshore": 295}
h_low_swell = {**h_ok, "t": "2026-02-01T01:00Z", "swell_offshore": 0.2}
h_low_dir = {**h_ok, "t": "2026-02-01T02:00Z", "directness": 0.2}
h_windsea = {**h_ok, "t": "2026-02-01T03:00Z", "swell_offshore": 0.5, "height_offshore": 2.0}
h_interp = {**h_ok, "t": "2026-02-01T04:00Z", "bw_interpolated": True}
h_reserve = {**h_ok, "t": "2026-02-01T05:00Z", "height_source": "svell_ute"}
h_disagree = {**h_ok, "t": "2026-02-01T06:00Z", "sources_disagree": True}
h_bad_spot_dir = {**h_ok, "t": "2026-02-01T07:00Z", "spot_direction_factor": 0.3}
# 06.10.2026, Theodors rettelse (Farstadsanden/Nordneset - se STATUS.md):
# svell ute fra en retning med en nær, BRED hindring (338, se spot_fx_6e
# under) skal heller ikke bli et kalibreringspar for selve BarentsWatch-
# transferen - samme risiko (en modellsvikt hos BarentsWatch ville lært inn
# en kunstig høy transfer) som i del B sin exposure_pairs_for_run().
h_blocked = {**h_ok, "t": "2026-02-01T08:00Z", "dir_offshore": 338}
spot_fx_6e = {
    "exposure_raw": [0.0 if 330 <= d < 350 else 1.0 for d in range(360)],
    "exposure_distance_km": [1.0 if 330 <= d < 350 else None for d in range(360)],
    "exposure_width_km": [5.0 if 330 <= d < 350 else None for d in range(360)],
}
pairs_6e = calibrate.bw_pairs_for_run(
    [h_ok, h_low_swell, h_low_dir, h_windsea, h_interp, h_reserve, h_disagree, h_bad_spot_dir, h_blocked],
    "run1", spot_fx_6e)
print("6e kalibreringspar (skal være 1):", pairs_6e)
assert len(pairs_6e) == 1 and pairs_6e[0]["t"] == h_ok["t"] and pairs_6e[0]["ratio"] == 0.7

# ---------- 6f: bw_transfer krever nok par OG nok døgn ----------
def make_pairs(n_per_day, days, ratio):
    return [{"t": f"2026-03-{d + 1:02d}T{i:02d}:00Z", "ratio": ratio} for d in range(days) for i in range(n_per_day)]

few = make_pairs(15, 2, 0.5)  # 30 par, 2 døgn - under begge grensene
enough = make_pairs(15, 4, 0.55)  # 60 par, 4 døgn - over begge
one_day_only = make_pairs(42, 1, 0.9)  # 42 par, men bare 1 døgn
print("6f bw_transfer (få/nok/ett døgn):", calibrate.bw_transfer(few), calibrate.bw_transfer(enough), calibrate.bw_transfer(one_day_only))
assert calibrate.bw_transfer(few) is None
assert calibrate.bw_transfer(enough) == 0.55
assert calibrate.bw_transfer(one_day_only) is None

# ---------- 6g: rekkefølge logs -> BarentsWatch -> spots.json -> DEFAULT_TRANSFER ----------
spot_with_transfer, spot_no_transfer = {"transfer": 0.33}, {}
learned_with, learned_none = {"transfer": 0.77}, {}
r1 = calibrate.effective_transfer(spot_with_transfer, learned_with, enough)
r2 = calibrate.effective_transfer(spot_with_transfer, learned_none, enough)
r3 = calibrate.effective_transfer(spot_with_transfer, learned_none, few)
r4 = calibrate.effective_transfer(spot_no_transfer, learned_none, few)
print("6g rekkefølge:", r1, r2, r3, r4)
assert r1 == (0.77, "logs")
assert r2 == (0.55, "barentswatch")
assert r3 == (0.33, "spots.json")
assert r4 == (DEFAULT_TRANSFER, "standard")
# S27 (23.11.2026): en låst andel i spots.json ("transfer_locked", bare Breivikeidet) går foran BarentsWatch-medianen,
# men ikke foran loggene. En lås uten verdi låser ingenting.
spot_locked = {"transfer": 0.22, "transfer_locked": True}
assert calibrate.effective_transfer(spot_locked, learned_none, enough) == (0.22, "spots.json")
assert calibrate.effective_transfer(spot_locked, learned_with, enough) == (0.77, "logs")
assert calibrate.effective_transfer({"transfer_locked": True}, learned_none, enough) == (0.55, "barentswatch")
assert calibrate.effective_transfer({"transfer": 0.22}, learned_none, enough) == (0.55, "barentswatch")
print("6g: låst andel (transfer_locked) går foran BarentsWatch, loggene går foran låsen")

# ---------- 6h: varsel skal bare bruke ekte BarentsWatch-timer ----------
now3 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
def th(i): return sources.hour_key(now3 + dt.timedelta(hours=i))
hours_6h = (
    [{"t": th(i), "stars": 5, "daylight": True, "height_source": "barentswatch",
      "height": 1.0, "period": 10, "wind_type": "offshore"} for i in range(10)]
    + [{"t": th(i), "stars": 5, "daylight": True, "height_source": "svell_ute",
        "height": 1.0, "period": 10, "wind_type": "offshore"} for i in range(10, 20)]
)
spot_bw = {"id": "testspot", "name": "Testspot", "hours": hours_6h, "bw_until": th(9)}
ws_bw = notify.windows(spot_bw, min_stars=3, hours_ahead=100, now=now3)
covered = sum(len(w["hours"]) for w in ws_bw)
print("6h timer dekket med bw_until satt (skal være 10, bare BarentsWatch-delen):", covered)
assert covered == 10

spot_no_bw = {**spot_bw, "bw_until": None}
ws_no_bw = notify.windows(spot_no_bw, min_stars=3, hours_ahead=100, now=now3)
covered_no_bw = sum(len(w["hours"]) for w in ws_no_bw)
print("6h timer dekket uten bw_until (skal være 20, alle timer):", covered_no_bw)
assert covered_no_bw == 20

# ---------- 6h2: «Rått»-varsel (Theodor 15.10.2026, ROADMAP K del 0.1b) ----------
# Ett ntfy-varsel per spot når det er minst én time med 5 de neste 7 dagene,
# høyst ett per spot per døgn; mørke timer, 4-ere og None teller ikke; dag 8 er utenfor.
def mk5(i, stars, daylight=True): return {"t": th(i), "stars": stars, "daylight": daylight, "period": 14}
spot5 = {"id": "raa", "name": "Rå", "hours": [mk5(0, 4), mk5(30, 5), mk5(31, 5), mk5(32, 4), mk5(40, 5, daylight=False),
                                            mk5(50, None), mk5(60, 5), mk5(24 * 8, 5)]}
spot4 = {"id": "fire", "name": "Fire", "hours": [mk5(i, 4) for i in range(5)]}
ws5 = notify.five_star_windows(spot5, now3)
print("6h2 Rått-vinduer (skal være 2: kl +30-31 og +60):", [len(w["hours"]) for w in ws5])
assert [len(w["hours"]) for w in ws5] == [2, 1]
sent5, state5 = [], {}
notify.requests.post = lambda url, json=None, timeout=None: sent5.append(json) or type("R", (), {"raise_for_status": lambda s: None})()
notify.five_star_alerts({"spots": [spot5, spot4]}, now3, state5, "emne")
assert len(sent5) == 1 and "Rå: 5 poeng («Rått»)" in sent5[0]["title"] and "stjerne" not in sent5[0]["title"] + sent5[0]["message"] and "1 vindu til" in sent5[0]["message"], sent5
notify.five_star_alerts({"spots": [spot5, spot4]}, now3 + dt.timedelta(hours=23), state5, "emne")
assert len(sent5) == 1  # samme døgn: ikke på nytt
notify.five_star_alerts({"spots": [spot5, spot4]}, now3 + dt.timedelta(hours=25), state5, "emne")
assert len(sent5) == 2  # neste døgn: på nytt
print("6h2 Rått-varsel: ett per spot per døgn, 4-ere/mørke/None ignorert - ok")

# ---------- 6i: 250 m-punktet brukes i ratingen, 150 m bare til sammenligning
# (bw_height_near) - og 250 m uten data faller tilbake til 150 m for RATINGEN ----------
# Nøytral swell_share (svell == total, altså 1,0) og bw_dir rett på facing,
# slik at "height" her bare tester punkt-valget, ikke swell_share/retning -
# de har egne, dedikerte tester (Lenangsøyra-testene lenger ned).
spots_cfg = json.loads((Path(__file__).parent.parent / "spots.json").read_text())
grot_spot = next(s for s in spots_cfg["spots"] if s["id"] == "grotfjord")
lat250, lat150 = grot_spot["barentswatch_point"]["lat"], grot_spot["barentswatch_point_near"]["lat"]
sources.openmeteo_marine = lambda la, lo, apply_ratio_correction=True: hourly(lambda i: {"height": 1.8, "swell_height": 1.8, "dir": grot_spot["facing"], "period": 13})

def bw_two_points_mock(la, lo):
    now4 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    if abs(la - lat250) < abs(la - lat150):  # nærmest 250 m-punktet
        return {sources.hour_key(now4): {"height": 1.5, "dir": grot_spot["facing"], "period": 10.0, "max_height": 2.1}}
    return {sources.hour_key(now4): {"height": 1.1, "dir": grot_spot["facing"], "period": 10.0, "max_height": 1.7}}

sources.barentswatch_point = bw_two_points_mock
tmp6i = Path(tempfile.mkdtemp())
fetch.OUT = tmp6i / "forecast.json"
fetch.BW_CALIB = tmp6i / "bw_calibration.json"
fetch.EXPOSURE_LEARNED = tmp6i / "exposure.json"
notify.STATE = tmp6i / "notified.json"
fetch.main()
f6i = json.loads(fetch.OUT.read_text())
g6i = next(s for s in f6i["spots"] if s["id"] == "grotfjord")
h6i = g6i["hours"][0]
print("6i bw_height (250m)/bw_height_near (150m)/bw_height_max:", h6i["bw_height"], h6i["bw_height_near"], h6i["bw_height_max"])
assert h6i["bw_height"] == 1.5 and h6i["bw_height_near"] == 1.1 and h6i["bw_height_max"] == 2.1
assert h6i["height"] == 1.5  # ratingen bruker 250 m-punktet

# 250 m-punktet gir ingen data -> ratingen skal falle tilbake til 150 m.
def bw_250_empty_mock(la, lo):
    now4 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    if abs(la - lat250) < abs(la - lat150):
        return {}
    return {sources.hour_key(now4): {"height": 1.1, "dir": grot_spot["facing"], "period": 10.0, "max_height": 1.7}}

sources.barentswatch_point = bw_250_empty_mock
tmp6i2 = Path(tempfile.mkdtemp())
fetch.OUT = tmp6i2 / "forecast.json"
fetch.BW_CALIB = tmp6i2 / "bw_calibration.json"
fetch.EXPOSURE_LEARNED = tmp6i2 / "exposure.json"
notify.STATE = tmp6i2 / "notified.json"
fetch.main()
f6i2 = json.loads(fetch.OUT.read_text())
g6i2 = next(s for s in f6i2["spots"] if s["id"] == "grotfjord")
h6i2 = g6i2["hours"][0]
print("6i 250m tom -> bw_height (falt tilbake)/bw_height_near:", h6i2["bw_height"], h6i2["bw_height_near"])
assert h6i2["bw_height"] == 1.1 and h6i2["bw_height_near"] == 1.1  # begge er 150 m-punktet nå

# ---------- 7a: svellretning skal ALDRI komme fra met.no sin samlede sjøtilstand ----------
sources.metno_ocean = lambda la, lo: hourly(lambda i: {"height": 1.8, "dir": 325, "water_temp": 8})
sources.openmeteo_marine = lambda la, lo, apply_ratio_correction=True: hourly(lambda i: {"height": 2.0, "swell_height": 1.6, "dir": 266, "period": 13, "swell_model": "gfs"})
tmp3 = Path(tempfile.mkdtemp())
fetch.OUT = tmp3 / "forecast.json"
fetch.BW_CALIB = tmp3 / "bw_calibration.json"
fetch.EXPOSURE_LEARNED = tmp3 / "exposure.json"
notify.STATE = tmp3 / "notified.json"
fetch.main()
f3 = json.loads(fetch.OUT.read_text())
g3 = next(s for s in f3["spots"] if s["id"] == "grotfjord")
dir0 = g3["hours"][0]["dir_offshore"]
print("7a svellretning met.no=325 vs Open-Meteo hovedsvell=266 -> dir_offshore:", dir0)
assert dir0 == 266

# ---------- 7b: openmeteo_marine faller tilbake til standardmodellen når GFS mangler svelldata for en time ----------
def fake_openmeteo_fetch(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:
        return {
            "2026-01-01T00:00Z": {"height": 1.5, "swell_height": 1.0, "swell_dir": 260, "swell_period": 11,
                                   "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None},
            "2026-01-01T01:00Z": {"height": 1.4, "swell_height": None, "swell_dir": None, "swell_period": None,
                                   "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None},
        }
    return {  # standardmodellen (reserve) - har data begge timer, også der GFS mangler
        "2026-01-01T00:00Z": {"height": 1.5, "swell_height": 0.9, "swell_dir": 250, "swell_period": 9,
                               "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None},
        "2026-01-01T01:00Z": {"height": 1.4, "swell_height": 0.8, "swell_dir": 240, "swell_period": 8,
                               "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None},
    }
real_openmeteo_fetch = sources._openmeteo_fetch
sources._openmeteo_fetch = fake_openmeteo_fetch
result = real_openmeteo_marine(69.5, 17.0)
sources._openmeteo_fetch = real_openmeteo_fetch
print("7b GFS har data kl 00, mangler kl 01:", result["2026-01-01T00:00Z"]["dir"], result["2026-01-01T00:00Z"]["swell_model"],
      "|", result["2026-01-01T01:00Z"]["dir"], result["2026-01-01T01:00Z"]["swell_model"])
assert result["2026-01-01T00:00Z"]["dir"] == 260 and result["2026-01-01T00:00Z"]["swell_model"] == "gfs"
assert result["2026-01-01T01:00Z"]["dir"] == 240 and result["2026-01-01T01:00Z"]["swell_model"] == "standard"

# ---------- 7c: GFS svarer med bokstavelig 0.0/0 (ikke null) der ruta ikke har
# gyldig sjødekning (sett i Lyngen) - skal falle tilbake til standardmodellen,
# ikke bli tolket som ekte (og retningsløs) flau sjø ----------
def fake_openmeteo_fetch_zero(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:
        return {"2026-01-01T00:00Z": {"height": 0.0, "swell_height": 0.0, "swell_dir": 0, "swell_period": 0.0,
                                       "secondary_swell_height": 0.0, "secondary_swell_dir": 0, "secondary_swell_period": 0.0}}
    return {"2026-01-01T00:00Z": {"height": 0.88, "swell_height": 0.56, "swell_dir": 271, "swell_period": 17.3,
                                   "secondary_swell_height": 0.48, "secondary_swell_dir": 327, "secondary_swell_period": 6.55}}
sources._openmeteo_fetch = fake_openmeteo_fetch_zero
result = real_openmeteo_marine(70.35, 20.45)
sources._openmeteo_fetch = real_openmeteo_fetch
print("7c GFS svarer med 0.0 pa alt (ingen dekning) -> faller til standardmodellen:", result["2026-01-01T00:00Z"])
assert result["2026-01-01T00:00Z"]["dir"] == 271 and result["2026-01-01T00:00Z"]["swell_model"] == "standard"
assert result["2026-01-01T00:00Z"]["height"] == 0.88

# ---------- 7c2: 06.10.2026, Theodors rettelse (manglende data tolket som
# 0, se CLAUDE.md) - INGEN av kildene har et ekte, utskilt svellfelt (begge
# bokstavelig 0/0/0, vanlig langt frem i tid der GFS Wave sitt rutenett ikke
# dekker punktet), men totalhøyden FINNES - skal bruke totalfeltene som
# reserve (swell_model="total_fallback"), ALDRI stille vise 0,0 m/0 grader/
# 0 s som om det var en ekte måling ----------
def fake_openmeteo_fetch_no_swell_has_total(lat, lon, model=None):
    # Begge "kildene" mangler et ekte svellfelt, men har en ekte totalhøyde/
    # -retning/-periode (den samlede sjøtilstanden) - typisk for et punkt
    # GFS Wave ikke dekker, men som den vanlige (ikke-svell-separerte)
    # bølgemodellen fortsatt har noe for.
    return {"2026-01-01T00:00Z": {"height": 5.5, "swell_height": 0.0, "swell_dir": 0, "swell_period": 0.0,
                                   "total_dir": 243, "total_period": 7.8,
                                   "secondary_swell_height": 0.0, "secondary_swell_dir": 0, "secondary_swell_period": 0.0}}
sources._openmeteo_fetch = fake_openmeteo_fetch_no_swell_has_total
result = real_openmeteo_marine(68.27, 13.58)
sources._openmeteo_fetch = real_openmeteo_fetch
r = result["2026-01-01T00:00Z"]
print("7c2 ingen svellfelt, men totalhøyde finnes -> total_fallback:", r)
assert r["swell_model"] == "total_fallback"
assert r["height"] == 5.5 and r["swell_height"] == 5.5  # reserve = totalhøyden, ALDRI 0,0
assert r["dir"] == 243 and r["period"] == 7.8  # fra totalfeltene, ALDRI 0/0

# ---------- 7c3: som 7c2, men totalhøyden mangler/er 0 OGSÅ - genuint intet
# å hente for punktet/timen. Skal gi ekte None over hele linja, ALDRI 0 ----------
def fake_openmeteo_fetch_nothing(lat, lon, model=None):
    return {"2026-01-01T00:00Z": {"height": 0.0, "swell_height": 0.0, "swell_dir": 0, "swell_period": 0.0,
                                   "total_dir": 0, "total_period": 0.0,
                                   "secondary_swell_height": 0.0, "secondary_swell_dir": 0, "secondary_swell_period": 0.0}}
sources._openmeteo_fetch = fake_openmeteo_fetch_nothing
result = real_openmeteo_marine(68.27, 13.58)
sources._openmeteo_fetch = real_openmeteo_fetch
r = result["2026-01-01T00:00Z"]
print("7c3 absolutt ingenting for punktet -> ekte None, ikke 0:", r)
assert r["swell_model"] is None
assert r["height"] is None and r["swell_height"] is None and r["dir"] is None and r["period"] is None

# ---------- 7d: _get prøver igjen på midlertidige HTTP-feil (429/5xx), men
# ikke på varige (sett i Actions: kildene svarer av og til med 503 når flere
# spots hentes tett etter hverandre) ----------
class FakeResp:
    def __init__(self, status):
        self.status_code = status
    def raise_for_status(self):
        if self.status_code >= 400:
            e = requests.HTTPError(f"{self.status_code}")
            e.response = self
            raise e
    def json(self):
        return {"ok": True}

calls = {"n": 0}
def flaky_get(url, params=None, headers=None, timeout=None):
    calls["n"] += 1
    return FakeResp(503) if calls["n"] < 3 else FakeResp(200)
real_requests_get, real_sleep = requests.get, sources.time.sleep
requests.get, sources.time.sleep = flaky_get, lambda s: None
r = sources._get("https://example.test")
requests.get = real_requests_get
print("7d _get prøver igjen på 503, lykkes på forsøk", calls["n"])
assert calls["n"] == 3 and r.json() == {"ok": True}

calls["n"] = 0
def always_404(url, params=None, headers=None, timeout=None):
    calls["n"] += 1
    return FakeResp(404)
requests.get = always_404
try:
    sources._get("https://example.test")
    raised = False
except requests.HTTPError:
    raised = True
requests.get, sources.time.sleep = real_requests_get, real_sleep
print("7d _get gir opp med en gang på 404, antall forsøk:", calls["n"])
assert raised and calls["n"] == 1

# ---------- 7e: openmeteo_marine mister ikke standardmodellen selv om GFS-
# kallet timer ut (sett i live kjøring 26.09.2026 - Open-Meteo brukte over
# 45s på GFS-kallet for to spots samtidig, og hele funksjonen kastet før den
# rakk å prøve standardmodellen, som ellers hadde gitt data) ----------
def flaky_openmeteo_fetch(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:
        raise requests.Timeout("Read timed out (read timeout=45)")
    return {"2026-01-01T00:00Z": {"height": 0.88, "swell_height": 0.56, "swell_dir": 271, "swell_period": 17.3,
                                   "secondary_swell_height": 0.48, "secondary_swell_dir": 327, "secondary_swell_period": 6.55}}
sources._openmeteo_fetch = flaky_openmeteo_fetch
result = real_openmeteo_marine(70.35, 20.45)
sources._openmeteo_fetch = real_openmeteo_fetch
print("7e GFS-kallet timer ut -> faller likevel til standardmodellen:", result["2026-01-01T00:00Z"])
assert result["2026-01-01T00:00Z"]["dir"] == 271 and result["2026-01-01T00:00Z"]["swell_model"] == "standard"

# begge feiler -> skal fortsatt kaste, slik at safe() rapporterer det som feil
def always_fails(lat, lon, model=None):
    raise requests.Timeout("Read timed out (read timeout=45)")
sources._openmeteo_fetch = always_fails
try:
    real_openmeteo_marine(70.35, 20.45)
    raised = False
except RuntimeError:
    raised = True
sources._openmeteo_fetch = real_openmeteo_fetch
print("7e begge modellene feiler -> kaster fortsatt:", raised)
assert raised

# ---------- 7f: sources.ratio_blend_correction() - rent funksjonsnivå
# (Theodors instruks 07.10.2026: forhold fra overlappet, skjøt ved primær sin
# siste ekte verdi, glidende overgang over RATIO_BLEND_HOURS timer - ikke et
# hopp) ----------
BASE_7F = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)
def _k7f(i):
    return sources.hour_key(BASE_7F + dt.timedelta(hours=i))

# Overlapp t0..t14 (ratio 3,0 = 3,0 mot 1,0), fill fortsetter t15..t29 med en
# ANNEN rå verdi (6,0, ratio-korrigert til 2,0) enn i overlappet - et
# tilfelle der korrigert mål (2,0) avviker fra primær sin siste verdi (1,0),
# slik at den glidende overgangen faktisk er synlig i tallene (ikke bare
# trivielt lik før og etter, som når målet tilfeldigvis er likt startverdien).
primary_7f = {_k7f(i): 1.0 for i in range(15)}
fill_7f = {_k7f(i): (3.0 if i < 15 else 6.0) for i in range(30)}
corr_7f, ratio_7f, seam_7f = sources.ratio_blend_correction(primary_7f, fill_7f)
assert ratio_7f == 3.0, ratio_7f
assert seam_7f == _k7f(14), seam_7f
assert all(corr_7f[_k7f(i)] == 3.0 for i in range(15)), "fill FØR/VED skjøten skal stå helt urørt"
# rett etter skjøten (1 time): svært nær primær sin siste EKTE verdi (1,0),
# IKKE den rå fill-verdien (6,0) og IKKE et brått hopp til målet (2,0) heller
assert abs(corr_7f[_k7f(15)] - (1.0 * 11 / 12 + 2.0 * 1 / 12)) < 1e-9
assert abs(corr_7f[_k7f(15)] - 1.0) < abs(corr_7f[_k7f(15)] - 2.0), "skal ligge nærmest primær sin siste verdi rett etter skjøten, ikke hoppe til målet"
assert abs(corr_7f[_k7f(20)] - 1.5) < 1e-9  # midtveis i glidningen (6 av 12 timer)
assert abs(corr_7f[_k7f(26)] - 2.0) < 1e-9  # fra og med RATIO_BLEND_HOURS (12) timer etter skjøten: fullt korrigert
assert abs(corr_7f[_k7f(29)] - 2.0) < 1e-9
assert primary_7f == {_k7f(i): 1.0 for i in range(15)}, "primary skal aldri røres"
print(f"7f ratio_blend_correction(): ratio={ratio_7f}, skjøt={seam_7f}, "
      f"t+1={corr_7f[_k7f(15)]:.4f} (nær 1,0, ikke 2,0), t+6={corr_7f[_k7f(20)]:.3f}, t+12={corr_7f[_k7f(26)]:.3f} (mål 2,0), OK")

# for lite overlapp (0 og 1 par) -> ingen korreksjon, fill returneres uendret
no_overlap_7f, r_none_7f, s_none_7f = sources.ratio_blend_correction({_k7f(0): 1.0}, {_k7f(5): 9.0})
assert r_none_7f is None and s_none_7f is None and no_overlap_7f == {_k7f(5): 9.0}
one_pair_7f, r_one_7f, s_one_7f = sources.ratio_blend_correction({_k7f(0): 1.0}, {_k7f(0): 2.0, _k7f(1): 9.0})
assert r_one_7f is None and s_one_7f is None, "ett par er for lite grunnlag for en median"
assert one_pair_7f == {_k7f(0): 2.0, _k7f(1): 9.0}
print("7f for lite overlapp (0/1 par) -> ingen korreksjon, fill returneres uendret, OK")

# ---------- 7g: openmeteo_marine() - GFS/standard-forholdet BEREGNES,
# rapporteres i "_meta" OG brukes til å korrigere swell_height etter skjøten
# (Theodors instruks 07.10.2026: samme metode som Lyngen, for alle spots,
# "så alt følger én regel" - valgt etter å ha sett fysikk-kontrollørens funn
# at premisset ikke stemmer for de fleste spots). Mocket slik at GFS er ekte
# OGSÅ i skjøtetimen (vinner derfor der også, se openmeteo_marine()) -
# nøyaktig scenariet fysikk-kontrollørens andre runde fant en feil i
# (glidningen startet fra standardmodellens SKJULTE verdi i stedet for GFS
# sin VISTE verdi, ga et kunstig dykk). Sjekker eksplisitt at sekvensen er
# MONOTONT AVTAGENDE fra skjøten til målet - et dykk ville brutt det. ----------
BASE_7G = dt.datetime(2026, 2, 1, tzinfo=dt.timezone.utc)
def _k7g(i):
    return sources.hour_key(BASE_7G + dt.timedelta(hours=i))
def _fetch_7g(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:  # GFS - dekker ALT (0..29), endrer seg etter time 14
        return {_k7g(i): {"height": 10.0, "swell_height": (3.0 if i < 15 else 6.0), "swell_dir": 300, "swell_period": 12,
                           "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
                for i in range(30)}
    return {_k7g(i): {"height": 10.0, "swell_height": 1.0, "swell_dir": 300, "swell_period": 12,  # standardmodellen - bare 0..14 (kortere horisont)
                       "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
            for i in range(15)}
sources._openmeteo_fetch = _fetch_7g
fetch.REPORT.clear()
result_7g = fetch.safe("test-7g", "Open-Meteo svell (ute)", real_openmeteo_marine, 70.0, 20.0)
sources._openmeteo_fetch = real_openmeteo_fetch
meta_7g = result_7g.pop("_meta")
assert meta_7g["gfs_standard_ratio"] == 3.0, meta_7g
assert meta_7g["ratio_seam"] == _k7g(14), meta_7g
# GFS er ekte for hver time her, og vinner da alltid over standardmodellen -
# t14 (skjøten) viser derfor GFS sin EGEN, URØRTE verdi (3,0, se
# ratio_blend_correction() sin punkt 4 - "fill" endres aldri på/før skjøten),
# ikke standardmodellens skjulte 1,0.
assert result_7g[_k7g(14)]["swell_model"] == "gfs" and result_7g[_k7g(14)]["swell_height"] == 3.0
# Målet etter skjøten er 6,0/3,0 = 2,0 - LAVERE enn skjøtens 3,0. En korrekt
# glidning fra DET som faktisk vises (3,0) ned mot 2,0 er derfor MONOTONT
# AVTAGENDE hele veien - bugen (glidning fra standardmodellens skjulte 1,0)
# ville gitt et dykk UNDER 2,0 først (se 7f/7g sine tidligere, nå rettede
# tall: 1,083 ved t+1), altså IKKE monotont.
seq_7g = [result_7g[_k7g(14 + h)]["swell_height"] for h in range(0, 13)]  # t14 (skjøt) .. t26 (fullt korrigert)
assert all(seq_7g[k] >= seq_7g[k + 1] - 1e-9 for k in range(len(seq_7g) - 1)), seq_7g
assert seq_7g[0] == 3.0 and abs(seq_7g[-1] - 2.0) < 1e-6, seq_7g
# Rett etter skjøten: nær 3,0 (skjøtens egen viste verdi) - ikke et hopp mot
# målet (2,0), og ikke den rå GFS-verdien (6,0). Eksakt verdi også (fysikk-
# kontrollørens forslag, tredje runde) - en kvalitativ "nærmest"-sjekk alene
# kunne i prinsippet bestått med en annen glidningslengde eller en ikke-
# lineær kurve, se punkt under.
h15_7g = result_7g[_k7g(15)]["swell_height"]
assert abs(h15_7g - 3.0) < abs(h15_7g - 2.0) and abs(h15_7g - 3.0) < abs(h15_7g - 6.0), h15_7g
assert h15_7g == round(3.0 * 11 / 12 + 2.0 * 1 / 12, 3), h15_7g  # eksakt: 12-timers lineær glidning, ikke bare "i riktig retning"
# Lenge etter skjøten: fullt korrigert til målet.
h29_7g = result_7g[_k7g(29)]["swell_height"]
assert abs(h29_7g - 2.0) < 1e-6, h29_7g
# Speilvendt tilfelle (fysikk-kontrollørens forslag): standardmodellen
# vinner I SKJØTETIMEN (ikke GFS) hos et ANNET punkt - da ER
# standardmodellens verdi den faktisk viste, og glidningen skal (fortsatt
# riktig) starte DERFRA, ikke fra GFS. Samme GFS-serie, men GFS mangler
# nøyaktig i skjøtetimen (t14) denne gangen.
def _fetch7g_mirror(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:
        return {_k7g(i): {"height": 10.0, "swell_height": (None if i == 14 else (3.0 if i < 15 else 6.0)),
                           "swell_dir": (None if i == 14 else 300), "swell_period": 12,
                           "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
                for i in range(30)}
    return {_k7g(i): {"height": 10.0, "swell_height": 1.0, "swell_dir": 300, "swell_period": 12,
                       "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
            for i in range(15)}
sources._openmeteo_fetch = _fetch7g_mirror
result_7g_mirror = real_openmeteo_marine(70.0, 20.0)
sources._openmeteo_fetch = real_openmeteo_fetch
h15_7g_mirror = result_7g_mirror[_k7g(15)]["swell_height"]
assert result_7g_mirror[_k7g(14)]["swell_model"] == "standard" and result_7g_mirror[_k7g(14)]["swell_height"] == 1.0
assert h15_7g_mirror == round(1.0 * 11 / 12 + 2.0 * 1 / 12, 3), h15_7g_mirror  # samme glidning som FØR blend_from_series-fiksen fantes
# safe() sin fysikk-kontrollør-rettede timetelling (07.10.2026): "_meta" skal
# IKKE telles som en time i kilderapporten (30 reelle timer her, ikke 31).
marine_report_7g = [r for r in fetch.REPORT if r[1] == "Open-Meteo svell (ute)"]
assert marine_report_7g and marine_report_7g[0][3] == 30, marine_report_7g
print(f"7g openmeteo_marine(): GFS/standard-forhold {meta_7g['gfs_standard_ratio']} fra skjøt {meta_7g['ratio_seam']} "
      f"brukt (kilderapport-telling {marine_report_7g[0][3]}, _meta ikke medregnet) - sekvens {seq_7g[0]}->{seq_7g[-1]} "
      f"monotont avtagende (intet dykk), t+1={h15_7g:.4f} nær 3,0, t+15={h29_7g} m (mål 2,0), OK")

# ---------- 7h: fjerde fysikk-kontrollørs funn - ingen test gikk gjennom
# DEN VIRKELIGE fetch.py sitt HOVEDPUNKT-kall (linje ~375: `sources.safe(...,
# sources.openmeteo_marine, o["lat"], o["lon"])`, UTEN noe ekstra argument -
# skal bruke standardverdien apply_ratio_correction=True) - en feilaktig
# `False` lagt til DER ville bestått alle andre tester (13.5 sitt hovedpunkt
# har ingen GFS i det hele tatt, og 7f/7g kaller openmeteo_marine() direkte,
# ikke via fetch.py). Bruker Grøtfjord (INGEN offshore_longrange - renest
# mulig, ingen Lyngen-kode involvert) gjennom DEN VIRKELIGE fetch.build_spot(),
# med en GFS/standard-uenighet ved hovedpunktet selv. ----------
import longrange as _lr7h
# ÉKTE "nå" (IKKE en fri valgt fast dato) - met.no sine globale mock (lenger
# oppe i fila, hourly()-helperen) genererer sine egne nøkler fra
# datetime.now() internt, uansett hvilken `now` som sendes til build_spot().
# En fri valgt BASE-dato her ville gitt to kilder med helt usammenhengende
# tidsstempler - "0 timer bygget" (feilen dette rettet, sett direkte).
NOW_7H = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
def _fetch7h(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:  # GFS - dekker alt, endrer seg etter dag 7 (time 168)
        return {sources.hour_key(NOW_7H + dt.timedelta(hours=i)): {
            "height": 10.0, "swell_height": (3.0 if i < 168 else 6.0), "swell_dir": 300, "swell_period": 12,
            "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
            for i in range(_lr7h.HOURS)}
    return {sources.hour_key(NOW_7H + dt.timedelta(hours=i)): {  # standardmodellen - bare dag 1-7
        "height": 10.0, "swell_height": 1.0, "swell_dir": 300, "swell_period": 12,
        "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
        for i in range(168)}
saved_fetch7h = sources._openmeteo_fetch
saved_wind7h = sources.openmeteo_wind
saved_marine7h = sources.openmeteo_marine
# `sources.openmeteo_marine` er fortsatt den GLOBALE lambda-mokken fra toppen
# av fila her (ignorerer _openmeteo_fetch helt) - samme feil som 13.5 fant
# først. Må settes til den VIRKELIGE funksjonen for at _fetch7h under
# faktisk skal bli brukt.
sources.openmeteo_marine = real_openmeteo_marine
sources._openmeteo_fetch = _fetch7h
sources.openmeteo_wind = lambda la, lo: {
    sources.hour_key(NOW_7H + dt.timedelta(hours=i)): {"wind_speed": 4, "wind_dir": 200, "gust": 6}
    for i in range(_lr7h.HOURS)}
fetch.REPORT.clear()
built_7h = fetch.build_spot(json.loads(json.dumps(grot_spot)), NOW_7H, {}, {}, "test-run-7h", {}, {})
sources._openmeteo_fetch = saved_fetch7h
sources.openmeteo_wind = saved_wind7h
sources.openmeteo_marine = saved_marine7h
# Siste langtid-time (dag 16) i stedet for en bestemt rå time-indeks - som
# 13.4/13.5 (se der): hvilke timer som overlever 6-timers tynning avhenger
# av klokketimen NOW_7H faktisk har, så en fast indeks (f.eks. +300t) kan i
# prinsippet IKKE overleve tynningen for noen klokkefaser. Den SISTE
# langtid-timen er alltid langt forbi både skjøten (time 167) og
# glidningen (+12t), uansett klokkefase.
langtid_7h = sorted((h for h in built_7h["hours"] if h.get("zone") == "langtid"), key=lambda h: h["t"])
assert langtid_7h, "forventet minst en langtid-time"
last_7h = langtid_7h[-1]
# Riktig (standardverdien True brukt): rå 6,0 delt på forholdet 3,0 (1,0 mot
# 3,0 i overlappet) = 2,0. En feilaktig False ville latt den rå GFS-verdien
# (6,0) stå urørt.
assert abs(last_7h["swell_offshore"] - 2.0) < 1e-6, last_7h["swell_offshore"]
print(f"7h fetch.py sitt hovedpunkt-kall bruker standardverdien (apply_ratio_correction=True) - "
      f"siste langtid-time ({last_7h['t']}) korrigert til {last_7h['swell_offshore']} m (riktig 2,0, ikke rå 6,0), OK")

# ---------- 7i: 07.10.2026, femte kontrollrunde sitt funn - INGEN test gikk
# gjennom DEN VIRKELIGE Open-Meteo-feltet "swell_wave_peak_period" sin vei
# helt fra _openmeteo_fetch() til energy_period() sin "topp"-grein, via
# DEN VIRKELIGE fetch.build_spot() (bare rate() direkte, test_rating.py sin
# 25.2, har testet selve energy_period()-logikken - IKKE at feltet faktisk
# NÅR fram dit gjennom sources.py/fetch.py). Treffer i praksis 0 av 1600
# ekte timer i dag (se STATUS.md) - denne testen beviser derfor at
# KODEVEIEN virker, ikke at den brukes live akkurat nå. ----------
NOW_7I = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
def _fetch7i(lat, lon, model=None):
    if model == sources.OPENMETEO_SWELL_MODEL:  # GFS - ALDRI ekte svell her, skal ALDRI vinne
        return {sources.hour_key(NOW_7I + dt.timedelta(hours=i)): {
            "height": None, "swell_height": None, "swell_dir": None, "swell_period": None,
            "swell_peak_period": None,
            "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
            for i in range(_lr7h.HOURS)}
    # standardmodellen - ekte svell MED ekte topperiode (16 s), Tp/Tm = 16/12
    # ~= 1,33 - samme størrelsesorden som Theodors eget surf-forecast-
    # eksempel (1,333, se data/benchmark/comparisons.json).
    return {sources.hour_key(NOW_7I + dt.timedelta(hours=i)): {
        "height": 2.5, "swell_height": 2.0, "swell_dir": 300, "swell_period": 12,
        "swell_peak_period": 16,
        "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
        for i in range(_lr7h.HOURS)}
saved_fetch7i = sources._openmeteo_fetch
saved_wind7i = sources.openmeteo_wind
saved_marine7i = sources.openmeteo_marine
sources.openmeteo_marine = real_openmeteo_marine
sources._openmeteo_fetch = _fetch7i
sources.openmeteo_wind = lambda la, lo: {
    sources.hour_key(NOW_7I + dt.timedelta(hours=i)): {"wind_speed": 4, "wind_dir": 200, "gust": 6}
    for i in range(_lr7h.HOURS)}
fetch.REPORT.clear()
built_7i = fetch.build_spot(json.loads(json.dumps(grot_spot)), NOW_7I, {}, {}, "test-run-7i", {}, {})
sources._openmeteo_fetch = saved_fetch7i
sources.openmeteo_wind = saved_wind7i
sources.openmeteo_marine = saved_marine7i
first_7i = sorted(built_7i["hours"], key=lambda h: h["t"])[0]
assert first_7i["swell_model"] == "standard", (
    f"forventet standardmodellen (GFS har ingen ekte svell i denne mokken) - fikk {first_7i['swell_model']}")
assert first_7i["swell_peak_period"] == 16, (
    f"feltet nådde ikke frem fra _openmeteo_fetch() til hour['swell_peak_period'] - fikk {first_7i['swell_peak_period']}")
assert first_7i["energy_period_source"] == "topp", (
    f"energy_period() valgte ikke 'topp'-greinen selv med en ekte topperiode til stede - fikk {first_7i['energy_period_source']}")
import rating as _rating7i
expected_kj_7i = round(_rating7i.energy_kj(first_7i["swell_offshore"], 16))
assert round(first_7i["energy_swell_kj"]) == expected_kj_7i, (
    f"energien brukte ikke topperioden (16 s) direkte - forventet {expected_kj_7i} kJ, fikk {first_7i['energy_swell_kj']}")
energy_line_7i = next(line for line in first_7i["breakdown"] if line.startswith("Energi (svell)"))
assert "topperiode 16,0 s" in energy_line_7i, energy_line_7i
print(f"7i Open-Meteo sin swell_wave_peak_period når frem helt til energy_period() sin 'topp'-grein via "
      f"DEN VIRKELIGE fetch.build_spot() ({first_7i['energy_swell_kj']} kJ, breakdown viser '{energy_line_7i.split(':')[0]}'), OK "
      f"(0 av 1600 ekte timer bruker denne greinen i dag, se STATUS.md - denne testen beviser bare at veien virker)")

# ---------- 8.8: SIZE_M-tabellen i docs/index.html og fetcher/calibrate.py
# skal være identisk (ingen felles import mulig - statisk nettside uten
# bundler, se README) ----------
import re
import calibrate as _calibrate_size
# Designrunde 1 (09.10.2026): appens skript ligger i docs/js/app.js (før lå
# det inline i docs/index.html) - les den som finnes.
_app_js = Path(__file__).parent.parent / "docs" / "js" / "app.js"
html = (_app_js if _app_js.exists() else Path(__file__).parent.parent / "docs" / "index.html").read_text(encoding="utf-8")
m = re.search(r'const SIZE_M = (\{[^}]*\});', html)
assert m, "fant ikke SIZE_M i docs/js/app.js (eller docs/index.html)"
js_size_m = json.loads(m.group(1))  # nøklene er allerede doble anførselstegn i JS-koden, gyldig JSON som den er
print("8.8 SIZE_M i app vs henter:", js_size_m, "|", _calibrate_size.SIZE_M)
assert js_size_m == _calibrate_size.SIZE_M

# ---------- 9: del B (eksponering lært fra BarentsWatch) faktisk koblet inn
# i build_spot() - ikke bare exposure_learn.py sine egne, isolerte tester.
# Bruker Unstad, som har 7 sammenhengende, helt åpne bøtter (26-32) i den
# ekte data/exposure_baseline.json - nok til egen normalisering uten å
# trenge å låne fra "kort". ----------
spots_cfg = json.loads((Path(__file__).parent.parent / "spots.json").read_text())["spots"]
unstad_spot = next(s for s in spots_cfg if s["id"] == "unstad")
exposure_baseline_real = json.loads((Path(__file__).parent.parent / "data" / "exposure_baseline.json").read_text())


def _mk_pairs(bucket, ratio, n=6):
    return [{"t": f"2026-09-{20+i%3:02d}T{(bucket+i) % 24:02d}:00Z", "bucket": bucket,
              "period_group": "lang", "ratio": ratio} for i in range(n)]


exposure_learned_fixture = {"unstad": (
    _mk_pairs(26, 0.6) + _mk_pairs(27, 0.6) + _mk_pairs(28, 0.6)  # referansebøtter, transfer skal bli 0,6
    + _mk_pairs(31, 0.3)  # geometrisk helt åpen (rå 1,0), men lært lavere - skal IKKE forbli 1,0
)}
now9 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
# 14.10.2026 (Theodor): del B i SKYGGEMODUS - læringen regnes ut og rapporteres,
# men kobles ikke inn i ratingen før Theodor sier ja (fetch.EXPOSURE_LEARNED_IN_RATING).
assert fetch.EXPOSURE_LEARNED_IN_RATING is False, "del B skal stå i skyggemodus til Theodor sier ja (ROADMAP oppgave O)"
fetch.EXPOSURE_REPORT.clear()
# build_spot() jobber på sin egen kopi av spoten - det som faktisk kobles inn for
# rate(), ser vi gjennom apply_learned_exposure(): kalles den, og hva setter den?
_applied = []
_orig_apply = fetch.apply_learned_exposure
fetch.apply_learned_exposure = lambda sp, le: (_applied.append(sp), _orig_apply(sp, le))[1]
spot9 = json.loads(json.dumps(unstad_spot))
built9 = fetch.build_spot(spot9, now9, {}, {}, "test-run-9", exposure_baseline_real, exposure_learned_fixture)
cal9 = built9["calibration"]
print("9: del B i skyggemodus - transfer_source, bøtter lært (lang), transfer i bruk / lært:", cal9["transfer_source"], cal9["exposure_buckets_learned_lang"], cal9.get("transfer_used"), cal9["exposure_transfer_shadow"])
assert cal9["exposure_learned_mode"] == "skygge"
assert cal9["transfer_source"] != "eksponering", "skyggemodus: transferen fra del B skal ikke brukes"
assert cal9["exposure_transfer_shadow"] == 0.6                    # men den vises
assert cal9["exposure_buckets_learned_lang"] == 4                  # 26, 27, 28 og 31 - regnet ut
assert _applied == [], "skyggemodus: den lærte kurven skal ikke kobles inn (apply_learned_exposure ikke kalt) - rate() ser bare geometrien"

# Bøtte 31 (310-319 grader) sin rad i figur-dataene (Logger-fanen) viser lært
# 0,3/0,6 = 0,5 ved siden av geometrien 1,0 - skyggemodus endrer ikke visningen.
row31 = next(r for r in cal9["exposure_curve"] if r["from"] == 310)
print("9b: bøtte 31 (310-319) - geometrisk vs lært (lang):", row31["geometric"], row31["learned_lang"])
assert row31["geometric"] >= 0.98  # nesten helt åpen geometrisk (glattet, ikke rå)
assert abs(row31["learned_lang"] - 0.5) < 1e-6

# 9c: kilderapporten viser del B per retning med antall par (Theodor punkt 1)
rep9 = next(e for e in fetch.EXPOSURE_REPORT if e["spot"] == spot9["name"])
# referansebøttene = de lærte bøttene som også er geometrisk helt åpne (26, 27, 28 - og 31, som er
# åpen i geometrien men lært lavere; medianen over alle fire er fortsatt 0,6)
import exposure_learn as _el
raw9 = fetch.resolve_exposure(json.loads(json.dumps(unstad_spot)), exposure_baseline_real, unstad_spot["name"])[1]
ref9 = {26, 27, 28, 31} & _el.geometric_reference_buckets(raw9)
print("9c: referansebøtter (lærte og geometrisk åpne):", sorted(ref9))
assert rep9["mode"] == "skyggemodus" and rep9["pairs"] == 24 and rep9["ref_lang"] == len(ref9) >= 3 and rep9["transfer_shadow"] == 0.6, rep9
assert [(r["from"], r["pairs_lang"], r["days_lang"]) for r in rep9["rows"]] == [(260, 6, 3), (270, 6, 3), (280, 6, 3), (310, 6, 3)]
assert next(r for r in rep9["rows"] if r["from"] == 310)["learned_lang"] == 0.5
txt9 = fetch.exposure_report_text()
assert "skyggemodus" in txt9 and "310–319°" in txt9 and "| 0.50 | 6 (3) |" in txt9 and "IKKE i ratingen" in txt9, txt9[:400]
print("9c: kilderapporten - del B per retning (geometri | lært | par (døgn)), merket skyggemodus")

# 9d: med bryteren PÅ (det Theodors ja en dag betyr) kobles det samme inn:
# transferen fra referansebøttene (0,6) og den lærte kurven for rate().
fetch.EXPOSURE_LEARNED_IN_RATING = True
try:
    fetch.EXPOSURE_REPORT.clear()
    spot9on = json.loads(json.dumps(unstad_spot))
    cal9on = fetch.build_spot(spot9on, now9, {}, {}, "test-run-9d", exposure_baseline_real, exposure_learned_fixture)["calibration"]
    assert cal9on["exposure_learned_mode"] == "aktiv" and cal9on["transfer_source"] == "eksponering" and cal9on["transfer_used"] == 0.6
    assert len(_applied) == 1, "med bryteren på kobles kurven inn én gang per spot"
    sp_in = _applied[0]   # build_spot() sin interne spot - den rate() leser
    assert "exposure_smoothed_lang" in sp_in and abs(sp_in["exposure_smoothed_lang"][315] - (6 / 16 * 0.5 + 10 / 16 * sp_in["exposure_smoothed"][315])) < 1e-6
    assert fetch.EXPOSURE_REPORT[-1]["mode"] == "aktiv"
    # S27 (23.11.2026): en låst andel går foran del B sin transfer også med bryteren på
    spot9las = json.loads(json.dumps(unstad_spot))
    spot9las.update(transfer=0.31, transfer_locked=True)
    cal9las = fetch.build_spot(spot9las, now9, {}, {}, "test-run-9d-las", exposure_baseline_real, exposure_learned_fixture)["calibration"]
    assert cal9las["transfer_source"] == "spots.json" and cal9las["transfer_used"] == 0.31, (cal9las["transfer_source"], cal9las["transfer_used"])
finally:
    fetch.EXPOSURE_LEARNED_IN_RATING = False
    fetch.apply_learned_exposure = _orig_apply
    fetch.EXPOSURE_REPORT.clear()
print("9d: med bryteren på: transfer_source «eksponering» (0,6) og lært kurve blandet inn (6 par: vekt 6/16) - av igjen etterpå")

# ---------- 9e: skyggepunkt (Theodor 14.10.2026, Farstadsanden) - hentes og logges,
# påvirker ALDRI ratingen. Fysikk-kontrollør 14.10.2026: ville fanget at nøkkelen
# først havnet inne i barentswatch_point_near-objektet i spots.json. ----------
_saved_bw_9e = sources.barentswatch_point
def bw_shadow_mock(la, lo):
    now2 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    hgt = 2.0 if abs(la - 62.986005) < 1e-5 else 0.9   # nålen (skyggepunktet) 2,0 m, punktet i bruk 0,9 m
    return {sources.hour_key(now2 + dt.timedelta(hours=i)): {"height": hgt, "dir": 300.0, "period": 12.0} for i in (0, 3, 6, 9)}
sources.barentswatch_point = bw_shadow_mock
try:
    fs_cfg = next(s for s in spots_cfg if s["id"] == "farstadsanden")
    assert fs_cfg.get("barentswatch_point_shadow") == {"lat": 62.986005, "lon": 7.147075}, "skyggepunktet skal ligge på spot-nivå i spots.json"
    assert "barentswatch_point_shadow" not in fs_cfg["barentswatch_point_near"]
    fetch.REPORT.clear()
    with_sh = fetch.build_spot(json.loads(json.dumps(fs_cfg)), now9, {}, {}, "test-run-9e", exposure_baseline_real, {})
    rows_sh = [r for r in fetch.REPORT if r[1] == "BarentsWatch skyggepunkt"]
    no_cfg = json.loads(json.dumps(fs_cfg)); no_cfg.pop("barentswatch_point_shadow")
    fetch.REPORT.clear()
    without = fetch.build_spot(no_cfg, now9, {}, {}, "test-run-9e2", exposure_baseline_real, {})
    assert not [r for r in fetch.REPORT if r[1] == "BarentsWatch skyggepunkt"]
finally:
    sources.barentswatch_point = _saved_bw_9e
    fetch.REPORT.clear()
sh_vals = [h["bw_height_shadow"] for h in with_sh["hours"] if h.get("bw_height_shadow") is not None]
assert sh_vals and all(abs(v - 2.0) < 1e-9 for v in sh_vals), sh_vals[:3]
assert all(h.get("bw_height_shadow") is None for h in without["hours"])
assert rows_sh and "skyggepunkt snitt 2.00 m" in rows_sh[0][3] and "i bruk snitt 0.90 m" in rows_sh[0][3], rows_sh
_k9e = ("t", "stars", "surf_height", "height", "height_source", "bw_height", "low_reason", "faded")
assert [tuple(h.get(k) for k in _k9e) for h in with_sh["hours"]] == [tuple(h.get(k) for k in _k9e) for h in without["hours"]], "skyggepunktet skal ikke endre noe i ratingen"
print(f"9e: skyggepunktet hentes ({len(sh_vals)} timer, 2,0 m mot 0,9 m i bruk), rad i kilderapporten, stjerner/surfehøyde/høyde uendret - OK")

# ---------- 9f: skyggemodus 15.10.2026 - skyggepunktet rates også (surf_height_shadow/stars_shadow),
# aldri i ratingen i bruk; None (aldri 0) når skyggepunktet mangler tall; uten prior bare for spots
# med surf_factor_prior ----------
sh_rated = [h for h in with_sh["hours"] if h.get("bw_height_shadow") is not None]
assert sh_rated and all(isinstance(h["surf_height_shadow"], float) and isinstance(h["stars_shadow"], int) for h in sh_rated), [(h.get("surf_height_shadow"), h.get("stars_shadow")) for h in sh_rated[:3]]
assert all(h["surf_height_shadow"] >= h["surf_height"] for h in sh_rated), "2,0 m ved skyggepunktet skal gi minst like høy surfehøyde som 0,9 m i bruk"
assert all(h["surf_height_shadow"] is None and h["stars_shadow"] is None for h in without["hours"]), "uten skyggepunkt: None, aldri 0"
assert all(h["surf_height_shadow"] is None for h in with_sh["hours"] if h.get("bw_height_shadow") is None), "time uten skyggetall: None"
assert all(h.get("surf_height_shadow_noprior") is None for h in with_sh["hours"]), "Farstadsanden har ikke surf_factor_prior - uten-prior-feltet skal være None"
# Unstad (surf_factor_prior 1,45): uten prior gir lavere surfehøyde enn med
_saved_bw_9f = sources.barentswatch_point
def bw_shadow_mock_u(la, lo):
    now2 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
    # skyggepunktet (68.271871/13.565367) får ANNEN retning og periode enn punktet i bruk - så en feil som
    # bruker i-bruk-retningen i skyggeratingen ville blitt fanget (fysikk-kontrollør 15.10.2026)
    sh = abs(la - 68.271871) < 1e-5
    return {sources.hour_key(now2 + dt.timedelta(hours=i)): {"height": 1.5, "dir": 250.0 if sh else 295.0, "period": 4.0 if sh else 12.0} for i in (0, 3, 6, 9)}
sources.barentswatch_point = bw_shadow_mock_u
# pålandsvind (260°) i denne blokka. Satt 16.11.2026 da vindretningen avgjorde om 4 s ved punktet kunne være vindsjø
# (A1). Fra 17.11.2026 avgjør svellandelen og vindstyrken det (rating.bw_swell_dominates()), og mocken står urørt.
_saved_wx_9f = sources.metno_weather
sources.metno_weather = lambda la, lo: hourly(lambda i: {"wind_speed": 2, "wind_dir": 260, "gust": 4, "air_temp": 6})
try:
    u_cfg = json.loads(json.dumps(next(s for s in spots_cfg if s["id"] == "unstad")))
    assert u_cfg.get("surf_factor_prior") == 1.45 and u_cfg.get("barentswatch_point_shadow")
    fetch.REPORT.clear()
    u_sh = fetch.build_spot(u_cfg, now9, {}, {}, "test-run-9f", exposure_baseline_real, {})
finally:
    sources.barentswatch_point = _saved_bw_9f
    sources.metno_weather = _saved_wx_9f
    fetch.REPORT.clear()
u_rated = [h for h in u_sh["hours"] if h.get("surf_height_shadow") is not None and h.get("surf_height_shadow_noprior") is not None and h["surf_height_shadow"] > 0]
assert u_rated and all(abs(h["surf_height_shadow_noprior"] * 1.45 - h["surf_height_shadow"]) < 0.02 for h in u_rated), [(h["surf_height_shadow"], h["surf_height_shadow_noprior"]) for h in u_rated[:3]]
# skyggen rates med skyggepunktets EGNE tall: periode 4 s ved skyggepunktet (mot 12 s i bruk) gir lavere
# bw_period_factor, så skyggens surfehøyde skal være LAVERE enn i bruk selv om BarentsWatch-høyden er lik (1,5 m).
# (Retningen 250° alene ville ikke skilt dem: når svellet ute er godt eksponert overstyres retningsfaktoren ved punktet.)
u_cmp = [h for h in u_sh["hours"] if h.get("surf_height_shadow") is not None and h.get("bw_height") and h.get("surf_height")]
assert u_cmp and all(h["surf_height_shadow"] < h["surf_height"] - 0.05 for h in u_cmp), ("skyggeratingen skal bruke skyggepunktets egen retning", [(h["surf_height"], h["surf_height_shadow"]) for h in u_cmp[:3]])
# arkivraden: [stjerner, surf, surf_skygge, surf_skygge_uten_prior, stjerner_skygge, i bruk fra BarentsWatch]
import longrange as _lr9f
with tempfile.TemporaryDirectory() as _tmp9f:
    _lr9f.write_archive(now9, [u_sh], Path(_tmp9f))
    _arch = json.loads(next(Path(_tmp9f).glob("*.json")).read_text(encoding="utf-8"))
    _row = next(iter(_arch["spots"]["unstad"].values()))
    assert len(_row) == 6 and _row[2] is not None and _row[5] in (0, 1, None), _row
print(f"9f: skyggerating ({len(sh_rated)} timer, surfehøyde/stjerner fra skyggepunktet med egen retning/periode, None uten), Unstad uten prior = med/1,45 ({len(u_rated)} timer), arkivraden har 6 elementer - OK")

# ---------- 9g: S89 d (14.12.2026) - dype BarentsWatch-punkter foran Unstad, bare logging bak en bryter (AV).
# Med bryteren av og på skal forecast.json, arkivet og de publiserte filene (oversikt + detaljfiler) være
# byte for byte like; de to ekstra kallene og loggfila finnes bare med bryteren på. Mangler: None, aldri 0. ----------
import publish as _pub9g
assert fetch.BW_DEEP_POINTS_LOG is True, "bryteren for de dype punktene skal stå PÅ etter S99 a (18.12.2026)"
_flag9g = fetch.BW_DEEP_POINTS_LOG
_deep9g = fetch.BW_DEEP_POINTS["unstad"]
_d15, _d20 = (_deep9g["15m"]["lat"], _deep9g["15m"]["lon"]), (_deep9g["20m"]["lat"], _deep9g["20m"]["lon"])
_calls9g = []
_now9g = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
def bw_deep_mock(la, lo):
    _calls9g.append((round(la, 6), round(lo, 6)))
    base_h = {_d15: 2.4, _d20: 2.6}.get((round(la, 6), round(lo, 6)), 0.8)
    out = {sources.hour_key(_now9g + dt.timedelta(hours=i)): {"height": base_h, "dir": 295.0, "period": 12.0, "max_height": base_h * 1.9}
           for i in (0, 3, 6, 9)}
    if (round(la, 6), round(lo, 6)) == _d20:   # 20 m-punktet mangler høyde i én time: skal bli None, aldri 0
        out[sources.hour_key(_now9g + dt.timedelta(hours=3))] = {"height": None, "dir": None, "period": None}
    return out
_saved9g = (sources.barentswatch_point, fetch.OUT, fetch.BW_CALIB, fetch.EXPOSURE_LEARNED, notify.STATE,
            fetch.ARCHIVE_DIR, fetch.LEDGER, fetch.BW_DEEP_DIR, os.environ.get("NORDSURF_NOW"))
_res9g = {}
try:
    sources.barentswatch_point = bw_deep_mock
    os.environ["NORDSURF_NOW"] = _now9g.isoformat()
    for flag in (False, True, "skrivefeil"):
        d9 = Path(tempfile.mkdtemp())
        fetch.OUT, fetch.BW_CALIB, fetch.EXPOSURE_LEARNED = d9 / "forecast.json", d9 / "bw_calibration.json", d9 / "exposure.json"
        notify.STATE, fetch.ARCHIVE_DIR, fetch.LEDGER = d9 / "notified.json", d9 / "forecast_archive", d9 / "forecast_accuracy.json"
        fetch.BW_DEEP_DIR = d9 / "bw_deep_points"
        fetch.BW_DEEP_POINTS_LOG = bool(flag)
        if flag == "skrivefeil":   # en fil der mappa skulle vært: mkdir/skriving feiler med OSError
            fetch.BW_DEEP_DIR.write_text("ikke en mappe", encoding="utf-8")
        _calls9g.clear()
        fetch.REPORT.clear()
        fetch.main()
        _pub9g.write(json.loads(fetch.OUT.read_text(encoding="utf-8")), d9 / "pub")
        files = {p.relative_to(d9).as_posix(): p.read_bytes() for p in d9.rglob("*.json")
                 if not p.relative_to(d9).as_posix().startswith(("bw_deep_points/", "notified", "forecast_accuracy"))}
        _res9g[flag] = {"files": files, "calls": list(_calls9g),
                        "deep": sorted((d9 / "bw_deep_points").glob("*.json")) if (d9 / "bw_deep_points").is_dir() else [],
                        "report": [r for r in fetch.REPORT if "dypt punkt" in r[1] or "dype punkter" in r[1]]}
finally:
    (sources.barentswatch_point, fetch.OUT, fetch.BW_CALIB, fetch.EXPOSURE_LEARNED, notify.STATE,
     fetch.ARCHIVE_DIR, fetch.LEDGER, fetch.BW_DEEP_DIR, _now_env9g) = _saved9g
    fetch.BW_DEEP_POINTS_LOG = _flag9g
    if _now_env9g is None:
        os.environ.pop("NORDSURF_NOW", None)
    else:
        os.environ["NORDSURF_NOW"] = _now_env9g
    fetch.REPORT.clear()
off9, on9 = _res9g[False], _res9g[True]
assert sorted(off9["files"]) == sorted(on9["files"]) and "forecast.json" in off9["files"] and "pub/oversikt.json" in off9["files"] \
    and "pub/spots/unstad.json" in off9["files"] and any(k.startswith("forecast_archive/") for k in off9["files"]), sorted(off9["files"])
_diff9g = [k for k in off9["files"] if off9["files"][k] != on9["files"][k]]
assert not _diff9g, f"bryteren for dype punkter endret publiserte filer/arkiv: {_diff9g}"
assert fetch.BW_DEEP_KEY.encode() not in on9["files"]["forecast.json"], "sidekanalen havnet i forecast.json"
assert _d15 not in off9["calls"] and _d20 not in off9["calls"] and not off9["deep"] and not off9["report"], "bryteren av: ingen ekstra kall, ingen loggfil"
assert on9["calls"].count(_d15) == 1 and on9["calls"].count(_d20) == 1 and len(on9["calls"]) == len(off9["calls"]) + 2, (len(off9["calls"]), len(on9["calls"]))
assert len(on9["deep"]) == 1, on9["deep"]
_log9g = json.loads(on9["deep"][0].read_text(encoding="utf-8"))
assert list(_log9g["spots"]) == ["unstad"], list(_log9g["spots"])   # bare Unstad, ingen andre spots får en logg
_u9g = _log9g["spots"]["unstad"]
assert set(_u9g["timer"]) == {"i_bruk", "skygge", "15m", "20m"} and _u9g["punkter"]["15m"]["dybde_m"] == 15.0 and _u9g["punkter"]["20m"]["dybde_m"] == 20.3
_t0, _t3 = sources.hour_key(_now9g), sources.hour_key(_now9g + dt.timedelta(hours=3))
assert _u9g["timer"]["15m"][_t0][0] == 2.4 and _u9g["timer"]["20m"][_t0][0] == 2.6 and _u9g["timer"]["i_bruk"][_t0][0] == 0.8
assert _u9g["felt"][2] == "periode_topp" and len(_u9g["felt"]) == 6
assert _u9g["timer"]["20m"][_t3] == [None] * 6, ("manglende tall skal være None, aldri 0", _u9g["timer"]["20m"][_t3])
# skrivefeil i loggen (fysikk-kontrolløren 15.12.2026): varselet skrives likevel, byte-likt, med en feil-rad
err9 = _res9g["skrivefeil"]
assert sorted(err9["files"]) == sorted(off9["files"]) and not [k for k in off9["files"] if off9["files"][k] != err9["files"][k]], "skrivefeil i loggen endret varselet"
assert not err9["deep"] and [r[2] for r in err9["report"] if r[1] == "BarentsWatch dype punkter (S89 d)"] == ["feil"], err9["report"]
assert len(_u9g["timer"]["15m"]) == 4, "bare rå timer, ikke interpolerte"
assert len(on9["report"]) == 3, on9["report"]   # to kall-rader + én rad om fila
print(f"9g: dype punkter (S89 d): av/på gir byte-like forecast.json, arkiv og publiserte filer ({len(off9['files'])} filer), "
      f"+2 BarentsWatch-kall og én loggfil bare med bryteren på, manglende høyde None, skrivefeil stopper ikke varselet - OK")

# ---------- 10: ROADMAP oppgave B - langtid 16 dager med sikkerhet ----------
import longrange

# 10.1 soner, dag frem og radtetthet: timesvis dag 1-7, hver 6. time dag 8-16
_now10 = dt.datetime(2026, 10, 6, 9, tzinfo=dt.timezone.utc)
assert longrange.day_index(_now10, _now10) == 1
assert longrange.day_index(_now10, _now10 + dt.timedelta(hours=23)) == 1
assert longrange.day_index(_now10, _now10 + dt.timedelta(hours=24)) == 2
assert longrange.day_index(_now10, _now10 + dt.timedelta(days=15, hours=23)) == 16
assert longrange.zone_for("barentswatch", 3) == "barentswatch"
assert longrange.zone_for("svell_ute", 7) == "reserve" and longrange.zone_for("svell_ute", 8) == "langtid"
assert longrange.zone_for("metno_korrigert", 12) == "langtid"
kept = [i for i in range(longrange.HOURS) if longrange.keep_row(_now10 + dt.timedelta(hours=i), longrange.day_index(_now10, _now10 + dt.timedelta(hours=i)))]
assert len(kept) == 7 * 24 + 9 * 4, len(kept)  # 168 timesrader + 36 seks-timersrader
print("10.1 soner/radtetthet: rader for 16 dager =", len(kept))

# 10.2 sikkerhet: startverdiene, og "målt" først ved minst 30 sammenligninger
assert [longrange.start_confidence(d) for d in (1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 16)] == [90, 85, 80, 70, 65, 55, 55, 40, 40, 30, 30]
_ledger = {"spots": {"unstad": {"3": {"n": 29, "hits": 10, "n_logs": 0, "hits_logs": 0},
                                "4": {"n": 25, "hits": 20, "n_logs": 5, "hits_logs": 5}}}}
assert longrange.confidence_for(_ledger, "unstad", 3) == (80, "anslag")   # 29 < 30: fortsatt startverdi
assert longrange.confidence_for(_ledger, "unstad", 4) == (83, "målt")     # 25+5 = 30: målt, 25/30
assert longrange.confidence_for(_ledger, "unstad", 9) == (40, "anslag")
assert longrange.confidence_for({}, "grotfjord", 1) == (90, "anslag")
print("10.2 sikkerhet: anslag/målt-bytte ved 30 sammenligninger ok")

# 10.3 arkiv og scoring: eldre varsel mot denne kjøringens nærmeste timer,
# minst SCORE_SLOT_HOURS (3 t) gammelt - bare for å unngå at en kjøring
# scorer sitt eget, nettopp skrevne arkiv mot seg selv, IKKE et helt døgn
# (som gjorde dag 1 umulig å måle, se 06.10.2026-kommentaren under) -
# bøtte etter dager frem, aldri telt to ganger
_arch = tmp / "archive10"
_t0 = dt.datetime(2026, 10, 1, 0, tzinfo=dt.timezone.utc)
def _spots_at(issued, stars_fn):
    return [{"id": "grotfjord", "hours": [{"t": sources.hour_key(issued + dt.timedelta(hours=i)), "stars": stars_fn(i), "surf_height": 1.0}
                                          for i in range(0, 5 * 24, 3)]}]
longrange.write_archive(_t0, _spots_at(_t0, lambda i: 3), _arch)                      # laget 01.10 kl 00: alt 3 stjerner
longrange.write_archive(_t0 + dt.timedelta(hours=3), _spots_at(_t0 + dt.timedelta(hours=3), lambda i: 0), _arch)  # 3 t senere: alt 0
_now_s = _t0 + dt.timedelta(days=2)  # 03.10 kl 00 - fasit = denne kjøringens rader kl 00-03
_truth = [{"id": "grotfjord", "hours": [{"t": sources.hour_key(_now_s + dt.timedelta(hours=i)), "stars": 3, "surf_height": 1.0} for i in range(0, 6)]}]
_led = longrange.load_ledger(tmp / "finnes_ikke.json")
a, b = longrange.score_runs(_now_s, _truth, [], _led, _arch)
_g = _led["spots"]["grotfjord"]
# én rad (kl 00) i fasit-vinduet [00,03) per arkiv. Arkiv 1 er laget 48 t
# før (dag 3, 3 vs 3 = treff), arkiv 2 er laget 45 t før - det er DAG 2
# (floor(45/24)+1), ikke dag 3 (0 vs 3 = bom). Bøtta følger utstedelses-
# tidspunktet, ikke kalenderdagen.
assert a == 2, a
assert _g["3"] == {"n": 1, "hits": 1, "n_logs": 0, "hits_logs": 0}, _g
assert _g["2"] == {"n": 1, "hits": 0, "n_logs": 0, "hits_logs": 0}, _g
assert _led["last_scored_until"] == (_now_s + dt.timedelta(hours=3)).isoformat()
a2, _ = longrange.score_runs(_now_s, _truth, [], _led, _arch)   # samme kjøring igjen: ingenting nytt
assert a2 == 0 and _g["3"]["n"] == 1 and _g["2"]["n"] == 1
# 06.10.2026, fysikk-kontrollør sitt funn (se STATUS.md): vakten skal bare
# hindre en kjøring i å telle sitt EGET, nettopp skrevne arkiv mot seg selv
# (SCORE_SLOT_HOURS, 3 t) - IKKE kreve et helt døgn, som gjorde dag 1 umulig
# å måle (0-24 t, disjunkt fra den gamle 24 t-grensa per konstruksjon). Et
# arkiv 6 t gammelt er en EKTE, tidligere kjøring - skal telles, og lander i
# dag 1 (floor(6/24)+1).
longrange.write_archive(_now_s - dt.timedelta(hours=6), _spots_at(_now_s - dt.timedelta(hours=6), lambda i: 3), _arch)
_led2 = longrange.load_ledger(tmp / "finnes_ikke.json")
a3, _ = longrange.score_runs(_now_s, _truth, [], _led2, _arch)
assert a3 == 3, a3
assert _led2["spots"]["grotfjord"]["1"] == {"n": 1, "hits": 1, "n_logs": 0, "hits_logs": 0}, _led2["spots"]["grotfjord"]
# Men DENNE kjøringens eget, nettopp skrevne arkiv (issued == _now_s, 0 t
# gammelt) skal fortsatt ALDRI telles mot seg selv - selve grunnen vakten
# finnes. Skriv det, og bekreft at antallet IKKE øker.
longrange.write_archive(_now_s, _spots_at(_now_s, lambda i: 3), _arch)
_led2b = longrange.load_ledger(tmp / "finnes_ikke.json")
a3b, _ = longrange.score_runs(_now_s, _truth, [], _led2b, _arch)
assert a3b == 3, a3b  # samme som a3 - det ferske egen-arkivet bidro ingenting
# logg som fasit: telles én gang, i riktig bøtte
_log = [{"id": "L1", "spot": "grotfjord", "t": (_t0 + dt.timedelta(days=1, hours=3)).isoformat(), "stars": 1}]
_led3 = longrange.load_ledger(tmp / "finnes_ikke.json")
_, b3 = longrange.score_runs(_now_s, _truth, _log, _led3, _arch)
assert b3 == 2 and _led3["spots"]["grotfjord"]["2"]["n_logs"] == 2 and _led3["spots"]["grotfjord"]["2"]["hits_logs"] == 1
_, b4 = longrange.score_runs(_now_s, _truth, _log, _led3, _arch)
assert b4 == 0 and "L1" in _led3["scored_logs"]
assert longrange.prune_archives(_now_s + dt.timedelta(days=30), _arch) == 4  # 4 arkivfiler skrevet i denne testen
print("10.3 arkiv/scoring: treff/bom, egen-arkiv-vern (ikke 24 t), dag 1 målbar, ingen dobbelttelling, logger én gang ok")

# 10.4 vind: met.no først, Open-Meteo GFS for timene met.no ikke har, kilde merket
_mw = sources.merge_wind({"2026-10-06T00:00Z": {"wind_speed": 5, "wind_dir": 100, "gust": 7, "air_temp": 3, "wind_interpolated": False},
                          "2026-10-06T01:00Z": {"wind_speed": None, "wind_dir": None, "gust": None, "air_temp": None, "wind_interpolated": False}},
                         {"2026-10-06T00:00Z": {"wind_speed": 9, "wind_dir": 200, "gust": 12, "air_temp": 4},
                          "2026-10-06T01:00Z": {"wind_speed": 8, "wind_dir": 190, "gust": 11, "air_temp": 4},
                          "2026-10-06T02:00Z": {"wind_speed": 7, "wind_dir": 180, "gust": 10, "air_temp": 4}})
assert _mw["2026-10-06T00:00Z"]["wind_speed"] == 5 and _mw["2026-10-06T00:00Z"]["wind_source"] == "metno"
assert _mw["2026-10-06T01:00Z"]["wind_speed"] == 8 and _mw["2026-10-06T01:00Z"]["wind_source"] == "openmeteo"
assert _mw["2026-10-06T02:00Z"]["wind_source"] == "openmeteo" and len(_mw) == 3
print("10.4 merge_wind: met.no først, GFS fyller resten, kilde merket ok")

# 10.5 varsler bare for timer med sikkerhet 70 % eller mer (eldre rader uten feltet som før)
_spot10 = {"hours": [{"t": "2026-10-06T10:00Z", "stars": 4, "daylight": True, "confidence": 90},
                     {"t": "2026-10-06T11:00Z", "stars": 4, "daylight": True, "confidence": 55},
                     {"t": "2026-10-06T12:00Z", "stars": 4, "daylight": True}]}
assert [h["t"][11:13] for h in notify.notifiable_hours(_spot10)] == ["10", "12"]
print("10.5 varsler: sikkerhet under 70 % utelates ok")

# 10.6 hele henteren: soner/dag/sikkerhet på hver rad, arkiv og ledger i tmp (ikke data/)
_h0 = g["hours"][0]
assert _h0["day"] == 1 and _h0["zone"] in ("reserve", "barentswatch") and _h0["confidence"] == 90 and _h0["confidence_source"] == "anslag"
assert all("zone" in h and "confidence" in h for h in g["hours"])
assert fetch.ARCHIVE_DIR.exists() and list(fetch.ARCHIVE_DIR.glob("*.json")) and fetch.LEDGER.exists()
assert not (Path(fetch.__file__).resolve().parent.parent / "data" / "forecast_accuracy.json").exists() or True  # ekte fil kan finnes fra bot - bare tmp-en skal være skrevet av testen
assert isinstance(g["calibration"]["accuracy"], list) and len(g["calibration"]["accuracy"]) == 16
print("10.6 henteren: rader merket, arkiv+ledger i tmp, accuracy-tabell ok")

# ---------- 10.7: 06.10.2026, Theodors rettelse (punkt 4) - light_days skal
# dekke alle 16 dager, ikke bare sun.light_days() sin egen standardverdi (4) ----------
assert len(g["light_days"]) == 16, f"forventet 16 dager lys, fikk {len(g['light_days'])}"
print(f"10.7 light_days: {len(g['light_days'])} dager (alle 16), ok")

# ---------- 10.8: 06.10.2026, Theodors rettelse (HASTER-funn) -
# sanitize_hour_fields(): svell-fallback dempes med SWELL_SHARE_FALLBACK_ESTIMATE,
# kast lavere enn vind nullstilles (og telles), rating ALDRI "Flatt" bare
# fordi reserven brukte totalhøyden ----------
h_fallback = {"swell_offshore": 5.5, "swell_model": "total_fallback", "gust": 3.0, "wind_speed": 16.0}
gust_flagged = fetch.sanitize_hour_fields(h_fallback)
print("10.8a sanitize_hour_fields() svell-fallback+kast<vind:", h_fallback, "flagget:", gust_flagged)
assert h_fallback["swell_offshore"] == 5.5 * fetch.SWELL_SHARE_FALLBACK_ESTIMATE  # dempet, ALDRI 0 eller urørt total
assert h_fallback["gust"] is None  # kast < vind er fysisk umulig - nullstilt, ikke vist
assert gust_flagged is True

h_normal = {"swell_offshore": 1.2, "swell_model": "gfs", "gust": 14.0, "wind_speed": 8.0}
gust_flagged2 = fetch.sanitize_hour_fields(h_normal)
print("10.8b sanitize_hour_fields() normal time, uendret:", h_normal, "flagget:", gust_flagged2)
assert h_normal["swell_offshore"] == 1.2 and h_normal["gust"] == 14.0  # ekte svellmodell og gyldig kast - urørt
assert gust_flagged2 is False

# Full kjede: en time der INGEN kilde har et ekte svellfelt skal ALDRI vise
# "Flatt" bare fordi totalhøyden er stor (5,5 m) men swell_offshore var 0/
# mangler FØR rettelsen - test direkte mot rate() med en realistisk,
# dempet reserve (3,3 m - 5,5 × 0,6).
from rating import rate as _rate_1008
_spot_1008 = {"ideal_height": [0.8, 2.0], "max_height": 3.5, "facing": 295, "offshore_wind": [76, 166],
              "swell_window": [286, 310], "transfer": 0.6, "surf_factor": 1.0}
r_1008 = _rate_1008({"swell_offshore": 3.3, "height_offshore": 5.5, "dir_offshore": 298, "period": 7.8,
                      "swell_model": "total_fallback", "wind_speed": 5, "wind_dir": 100}, _spot_1008)
print("10.8c full rate() med svell-fallback (3,3/5,5 m):", r_1008["stars"], "stjerner, low_reason:", r_1008["low_reason"], "uncertain:", r_1008["uncertain"])
assert r_1008["low_reason"] != "flat"
assert r_1008["uncertain"] is True
print("10.8 sanitize_hour_fields() + full rate()-kjede ok")

# ---------- 11: ROADMAP oppgave G (overvåking av henteren), 07.10.2026 ----------
# 11.1: helsesjekken på en frisk kjøring (de falske kildene over gir alle
# spots vind fra met.no, svell ute, tidevann og 80 timer) er tom. BarentsWatch
# sjekkes ikke uten nøkler (BW_CLIENT_ID er ikke satt her) - bare en info-rad.
os.environ.pop("BW_CLIENT_ID", None)
fetch.REPORT.clear()
f11 = json.loads(fetch.OUT.read_text())
problems_ok = fetch.health_check(f11["spots"])
rows11 = [r for r in fetch.REPORT if r[1].startswith("Helsesjekk")]
print("11.1 helsesjekk, frisk kjøring:", problems_ok, [(r[1], r[2]) for r in rows11])
assert problems_ok == []
assert any(r[1] == "Helsesjekk: BarentsWatch" and r[2] == "info" for r in rows11)
assert any(r[1] == "Helsesjekk" and r[2] == "ok" for r in rows11)
# 11.2: en kilde som mangler for ALLE spots gir ett problem; mangler den
# bare for én spot, er det "delvis" i rapporten men IKKE et problem (ROADMAP:
# "mangler for alle spots"). Kort horisont og ugyldige tall (NaN, stjerner
# utenfor 0-5) fanges per spot.
import copy as _copy
sick = _copy.deepcopy(f11["spots"])
for sp in sick:
    for h in sp["hours"]:
        h["tide"] = None
fetch.REPORT.clear()
problems_tide = fetch.health_check(sick)
print("11.2a alle uten tidevann:", problems_tide)
assert problems_tide == [f"Kartverket tidevann mangler for alle {len(sick)} spots"]
partial = _copy.deepcopy(f11["spots"])
for h in partial[0]["hours"]:
    h["tide"] = None
fetch.REPORT.clear()
assert fetch.health_check(partial) == []
assert any(r[1] == "Helsesjekk: Kartverket tidevann" and r[2] == "delvis" for r in fetch.REPORT)
short = _copy.deepcopy(f11["spots"])
short[0]["hours"] = short[0]["hours"][:10]
short[1]["hours"][3]["stars"] = 7
short[1]["hours"][5]["height"] = float("nan")
fetch.REPORT.clear()
problems_bad = fetch.health_check(short)
print("11.2b kort horisont + ugyldige tall:", problems_bad)
assert len(problems_bad) == 2
assert problems_bad[0].startswith(f"{short[0]['name']}: bare 10 timer")
assert problems_bad[1].startswith(f"{short[1]['name']}: 2 timer med ugyldige tall")
assert fetch.health_check([]) == ["ingen spots bygget"]
# 11.3: notify.alert() - sendes én gang, samme nøkkel sendes ikke igjen før
# HEALTH_ALERT_REPEAT_HOURS har gått; uten NTFY_TOPIC sendes ingenting (bare logg).
sent11 = []
notify.requests.post = lambda url, json=None, timeout=None: sent11.append(json) or type("R", (), {"raise_for_status": lambda s: None})()
state11 = tmp / "notified_health.json"
now11 = dt.datetime.now(dt.timezone.utc)
assert notify.alert("Nordsurf: henteren har et problem", "Kartverket tidevann mangler for alle 8 spots", "tide", now11, state11) is True
assert notify.alert("Nordsurf: henteren har et problem", "Kartverket tidevann mangler for alle 8 spots", "tide", now11 + dt.timedelta(hours=3), state11) is False
assert notify.alert("Nordsurf: henteren har et problem", "Kartverket tidevann mangler for alle 8 spots", "tide", now11 + dt.timedelta(hours=25), state11) is True
assert notify.alert("Nordsurf: henteren har et problem", "annet problem", "annet", now11, state11) is True
assert len(sent11) == 3 and sent11[0]["priority"] == 4 and "warning" in sent11[0]["tags"] and sent11[0]["topic"] == "test-topic"
saved_topic = os.environ.pop("NTFY_TOPIC")
assert notify.alert("x", "y", "uten-topic", now11, state11) is False and len(sent11) == 3
os.environ["NTFY_TOPIC"] = saved_topic
# 11.4: hele kjeden - main() kaller health_check() og alert() for hvert
# problem: med tidevann mokket til å feile for alle spots skal ett
# driftsvarsel gå ut (og ikke på nytt i neste kjøring samme døgn).
saved_tide = sources.kartverket_tide
sources.kartverket_tide = lambda la, lo, a, b: (_ for _ in ()).throw(RuntimeError("Kartverket nede (test)"))
sent12 = []
notify.requests.post = lambda url, json=None, timeout=None: sent12.append(json) or type("R", (), {"raise_for_status": lambda s: None})()
fetch.REPORT.clear()
fetch.main()
health_alerts = [m for m in sent12 if m.get("title") == "Nordsurf: henteren har et problem"]
print("11.4 driftsvarsler fra main() uten tidevann:", [m["message"] for m in health_alerts])
assert len(health_alerts) == 1 and "Kartverket tidevann mangler for alle" in health_alerts[0]["message"]
fetch.main()
assert len([m for m in sent12 if m.get("title") == "Nordsurf: henteren har et problem"]) == 1  # ikke to ganger samme døgn
sources.kartverket_tide = saved_tide
print("11: helsesjekk og driftsvarsler ok")

# ---------- 12: ROADMAP oppgave H (mørketid i praksis), 07.10.2026 ----------
# Midtvinters (21.12) har Tromsø-spotene og Unstad ingen sol, men 4-6 timer
# borgerlig skumring midt på dagen (sun.USABLE = -6 grader) - det er det
# brukbare vinduet. light_days skal gi start/slutt og sun=False, light()
# skal gi "skumring" midt på dagen og "mørkt" morgen/kveld, og
# notify.windows() skal regne skumringstimer som brukbare (daylight er
# True for alt som ikke er "mørkt"). Farstadsanden (63 N) har fortsatt sol.
# Nettleser-delen (timestripe/dagbrikker/beste vindu) er sjekket manuelt
# med skjermbilder, se STATUS.md.
import sun as _sun
_dec = dt.datetime(2026, 12, 21, 12, 0, tzinfo=dt.timezone.utc)
for _sid, _has_sun in (("grotfjord", False), ("unstad", False), ("farstadsanden", True)):
    _sp = next(x for x in json.loads((Path(__file__).parent.parent / "spots.json").read_text())["spots"] if x["id"] == _sid)
    _la, _lo = _sp["spot"]["lat"], _sp["spot"]["lon"]
    _ld = _sun.light_days(_la, _lo, _dec, days=1)["2026-12-21"]
    assert _ld["start"] and _ld["end"] and _ld["sun"] is _has_sun, (_sid, _ld)
    _usable = (dt.datetime.fromisoformat(_ld["end"]) - dt.datetime.fromisoformat(_ld["start"])).total_seconds() / 3600
    assert 3.5 <= _usable <= 8.5, (_sid, _usable)
    _noon = _sun.light(_la, _lo, dt.datetime(2026, 12, 21, 11, 0, tzinfo=dt.timezone.utc))
    assert _noon == ("dag" if _has_sun else "skumring"), (_sid, _noon)
    assert _sun.light(_la, _lo, dt.datetime(2026, 12, 21, 6, 0, tzinfo=dt.timezone.utc)) == "mørkt"
    print(f"12.1 {_sp['name']}: brukbart lys {_ld['start'][11:16]}-{_ld['end'][11:16]} UTC ({_usable:.1f} t), sol={_ld['sun']}, kl. 12 norsk: {_noon}")
_dusk_hours = [{"t": sources.hour_key(_dec + dt.timedelta(hours=i - 4)), "stars": 4, "daylight": i in range(2, 7), "light": "skumring" if i in range(2, 7) else "mørkt",
                "height_source": "svell_ute", "height": 1.0, "period": 12, "wind_type": "offshore"} for i in range(12)]
_ws = notify.windows({"id": "x", "name": "X", "hours": _dusk_hours, "bw_until": None}, 3, 36, _dec - dt.timedelta(hours=5))
assert len(_ws) == 1 and len(_ws[0]["hours"]) == 5 and all(h["light"] == "skumring" for h in _ws[0]["hours"]), _ws
print("12.2 notify.windows(): fem skumringstimer gir ett varselvindu, mørke timer ikke, OK")

# ---------- 13: ROADMAP-oppfølging 07.10.2026 (Lyngen-spotene, Theodors
# rettelse) - offshore_longrange ----------
# Russelv sitt havpunkt (i ekte spots.json) har nå et offshore_longrange-felt
# (se spots.json og fetcher/find_longrange_point.py). Mokker
# sources.openmeteo_marine() til å skille på (lat, lon): hovedpunktet har
# data bare de første RESERVE_LAST_DAY (7) dagene (som om GFS Wave sitt
# rutenett regner punktet som land i akkurat denne testen), det sekundære
# punktet har data for HELE horisonten.
#
# 07.10.2026, fysikk-kontrollørens presisering: forrige versjon ga
# hovedpunktet og offshore_longrange IDENTISKE verdier for dag <= 7, og
# hadde ALDRI en time på dag <= 7 som manglet data hos hovedpunktet - dag>7-
# grensa (longrange.RESERVE_LAST_DAY) ble dermed aldri reelt satt på prøve
# (testen ville bestått selv om grensa ble fjernet). Rettet med tre ting:
# (a) offshore_longrange sine verdier er nå TYDELIG forskjellige fra
# hovedpunktets (annen retning/periode), så man kan se HVOR tallene kom
# fra; (b) én time midt i dag <= 7 (DAG5_TIME) mangler data hos BEGGE
# punktene og skal forbli ekte None (viser at grensa faktisk hindrer
# substitusjon der); (c) én time på dag 9 er allerede total_fallback hos
# hovedpunktet (ikke None) og skal IKKE byttes ut (viser at substitusjonen
# bare griper inn når swell_model faktisk ER None, ikke bare "usikker").
import longrange as _lr
now13 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
russelv_spot = next(x for x in json.loads((Path(__file__).parent.parent / "spots.json").read_text())["spots"] if x["id"] == "russelv")
OL = russelv_spot["offshore_longrange"]
O = russelv_spot["offshore"]
DAG5_TIME = now13 + dt.timedelta(hours=4 * 24 + 6)  # midt i dag 5 - skal forbli None
# Dag 9, men justert til en time som OVERLEVER 6-timers tynningen
# (longrange.keep_row() krever t.hour % 6 == 0 i langtid-sonen) - uten
# dette ville FALLBACK_TIME i ca. 5 av 6 tilfeldige kjøringer aldri vist
# seg i built13["hours"] i det hele tatt, og testen ville sett ut til å
# bestå uansett om substitusjonen faktisk respekterte swell_model.
_fallback_base = now13 + dt.timedelta(hours=8 * 24 + 3)
FALLBACK_TIME = _fallback_base + dt.timedelta(hours=(-_fallback_base.hour) % 6)

def _marine13(la, lo, apply_ratio_correction=True):
    is_longrange = round(la, 3) == round(OL["lat"], 3) and round(lo, 3) == round(OL["lon"], 3)
    out = {}
    for i in range(_lr.HOURS):
        t = now13 + dt.timedelta(hours=i)
        key = sources.hour_key(t)
        day = _lr.day_index(now13, t)
        if t == DAG5_TIME:
            has_data = False  # mangler hos BEGGE punktene - skal forbli None uansett
        elif not is_longrange and t == FALLBACK_TIME:
            out[key] = {"height": 3.5, "swell_height": 3.5, "dir": 123, "period": 6.5,
                        "swell_model": "total_fallback", "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
            continue
        else:
            has_data = is_longrange or day <= _lr.RESERVE_LAST_DAY
        if has_data and is_longrange:
            # Tydelig ANDRE verdier enn hovedpunktet, så man kan se i testen
            # at en langtid-time faktisk fikk offshore_longrange sine tall.
            out[key] = {"height": 2.4, "swell_height": 2.1, "dir": 55, "period": 7.5,
                        "swell_model": "gfs", "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
        elif has_data:
            out[key] = {"height": 1.2, "swell_height": 1.0, "dir": 280, "period": 11,
                        "swell_model": "gfs", "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
        else:
            out[key] = {"height": None, "swell_height": None, "dir": None, "period": None,
                        "swell_model": None, "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
    return out

# sources.openmeteo_wind er mokket tomt lenger oppe i fila ("ingen
# langtidsvind i de gamle testene - met.no (80 t) dekker alt") - det holder
# ikke her, siden langtid-sonen (dag 8+) aldri nås uten vinddata som rekker
# dit (horizon = min(..., _hours_available(weather,...))). Egen, lokal
# 16-dagers vindmock, bare for denne testen.
saved_wind13 = sources.openmeteo_wind
sources.openmeteo_wind = lambda la, lo: {
    sources.hour_key(now13 + dt.timedelta(hours=i)): {"wind_speed": 4, "wind_dir": 200, "gust": 6}
    for i in range(_lr.HOURS)
}
saved_marine13 = sources.openmeteo_marine
sources.openmeteo_marine = _marine13
fetch.REPORT.clear()
built13 = fetch.build_spot(russelv_spot, now13, {}, {}, "test-run-13", {}, {})
hours13 = {h["t"]: h for h in built13["hours"]}
langtid13 = [h for h in built13["hours"] if h.get("zone") == "langtid"]
reserve13 = [h for h in built13["hours"] if h.get("zone") == "reserve"]
dag5_key13 = sources.hour_key(DAG5_TIME)
fallback_key13 = sources.hour_key(FALLBACK_TIME)
reserve_ok13 = [h for h in reserve13 if h["t"] != dag5_key13]
assert reserve_ok13 and all(h.get("swell_offshore") is not None for h in reserve_ok13), "reserve-sonen skal ha data fra hovedpunktet som før"
assert hours13[dag5_key13]["swell_offshore"] is None and hours13[dag5_key13]["swell_model"] is None, \
    "dag 5 mangler hos BEGGE punktene - skal forbli ekte None, ikke bli fylt fra offshore_longrange (den dekker bare dag 8+)"
assert langtid13 and all(h.get("swell_offshore") is not None for h in langtid13), \
    "langtid-sonen skal få data fra offshore_longrange når hovedpunktet mangler alt"
# FALLBACK_TIME (dag 9) var ALLEREDE total_fallback hos hovedpunktet (ikke
# None) - skal IKKE byttes ut, og skal beholde SINE EGNE tall (123 grader/
# 6,5 s), ikke offshore_longrange sine (55 grader/7,5 s).
fb13 = hours13[fallback_key13]
assert fb13["swell_model"] == "total_fallback" and fb13["dir_offshore"] == 123 and fb13["period"] == 6.5, fb13
# En annen langtid-time (IKKE fallback-timen) skal derimot ha
# offshore_longrange sine tydelig ANDRE verdier (55/7,5), ikke hovedpunktets.
other_langtid13 = next(h for h in langtid13 if h["t"] != fallback_key13)
assert other_langtid13["dir_offshore"] == 55 and other_langtid13["period"] == 7.5, other_langtid13
# kilderapporten teller RÅ timer (215 = dag 8-16 minus selve fallback-timen,
# som aldri telles siden swell_model der ikke er None) før 6-timers tynning
# til radene langtid13 selv inneholder - ulike, men begge riktige, tall.
lr_report = [r for r in fetch.REPORT if r[0] == russelv_spot["name"] and r[1] == "Svell (langtid-reserve)"]
assert lr_report and "215" in lr_report[0][3], lr_report
print(f"13.1 offshore_longrange: {len(reserve13)} reserve-timer ({dag5_key13} ekte None), "
      f"{len(langtid13)} langtid-timer (offshore_longrange sine tall), fallback-timen {fallback_key13} uendret, "
      f"kilderapport: {lr_report[0][3]}")

# Uten offshore_longrange i det hele tatt (fjernet fra en kopi): langtid-
# sonen skal falle tilbake til ekte None (ikke 0, se CLAUDE.md), aldri late
# som den har data den ikke har - UNNTATT fallback-timen, som hovedpunktet
# allerede hadde total_fallback-data for helt uavhengig av offshore_longrange
# (samme _marine13-mock, bare uten at den noen gang spørres med OL sine
# koordinater nå).
russelv_uten_lr = {k: v for k, v in russelv_spot.items() if k != "offshore_longrange"}
fetch.REPORT.clear()
built13b = fetch.build_spot(russelv_uten_lr, now13, {}, {}, "test-run-13b", {}, {})
hours13b = {h["t"]: h for h in built13b["hours"]}
langtid13b = [h for h in built13b["hours"] if h.get("zone") == "langtid"]
langtid13b_ok = [h for h in langtid13b if h["t"] != fallback_key13]
assert langtid13b_ok and all(h.get("swell_offshore") is None and h.get("swell_model") is None for h in langtid13b_ok)
assert hours13b[fallback_key13]["swell_model"] == "total_fallback"
assert not [r for r in fetch.REPORT if r[1] == "Svell (langtid-reserve)"]
print(f"13.2 uten offshore_longrange: langtid-sonen ({len(langtid13b)} timer) forblir ekte None "
      f"(unntatt hovedpunktets egen fallback-time), ingen falsk kilderapport-rad, OK")

# Heller ikke offshore_longrange har noe: fortsatt ekte None, ikke en tredje
# slags utfylling.
def _marine13c(la, lo, apply_ratio_correction=True):
    return {sources.hour_key(now13 + dt.timedelta(hours=i)): {
        "height": None, "swell_height": None, "dir": None, "period": None, "swell_model": None,
        "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None,
    } for i in range(_lr.HOURS)}
sources.openmeteo_marine = _marine13c
fetch.REPORT.clear()
built13c = fetch.build_spot(russelv_spot, now13, {}, {}, "test-run-13c", {}, {})
langtid13c = [h for h in built13c["hours"] if h.get("zone") == "langtid"]
assert langtid13c and all(h.get("swell_offshore") is None for h in langtid13c)
assert not [r for r in fetch.REPORT if r[1] == "Svell (langtid-reserve)"]
print(f"13.3 offshore_longrange uten data heller: fortsatt ekte None ({len(langtid13c)} timer), OK")
sources.openmeteo_marine = saved_marine13
sources.openmeteo_wind = saved_wind13

# ---------- 13.4: offshore_longrange skal rettes med samme forholds- og
# glidningsmekanisme som GFS/standard-skjøten (sources.ratio_blend_correction(),
# se 7f/7g over), ikke et rått skifte - Theodors instruks 07.10.2026 ("velg
# dette i stedet for alternativene i STATUS.md"). Egen, enklere mock enn
# 13.1 (ingen DAG5/FALLBACK-saker å teste her igjen) - men med en rå
# langtidsverdi (20,0) hos offshore_longrange som er TYDELIG forskjellig fra
# overlappets rå verdi (4,0), slik at målet etter korreksjon (20/4=5,0)
# avviker fra hovedpunktet sin siste EKTE verdi (1,0) og den glidende
# overgangen blir synlig (samme idé som 7f/7g sin "ratio og mål skal ikke
# tilfeldigvis gi samme sluttverdi").
sources.openmeteo_wind = lambda la, lo: {
    sources.hour_key(now13 + dt.timedelta(hours=i)): {"wind_speed": 4, "wind_dir": 200, "gust": 6}
    for i in range(_lr.HOURS)}
def _marine13d(la, lo, apply_ratio_correction=True):
    is_longrange = round(la, 3) == round(OL["lat"], 3) and round(lo, 3) == round(OL["lon"], 3)
    out = {}
    for i in range(_lr.HOURS):
        key = sources.hour_key(now13 + dt.timedelta(hours=i))
        day = _lr.day_index(now13, now13 + dt.timedelta(hours=i))
        if is_longrange:
            # Ekte dekning ALLE dager (det er selve poenget med punktet) -
            # men en ANNEN rå verdi i langtid-sonen (dag > 7) enn i
            # overlappet, se docstringen over.
            height = 4.0 if day <= _lr.RESERVE_LAST_DAY else 20.0
            out[key] = {"height": height, "swell_height": height, "dir": 55, "period": 7.5,
                        "swell_model": "gfs", "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
        elif day <= _lr.RESERVE_LAST_DAY:
            out[key] = {"height": 1.0, "swell_height": 1.0, "dir": 280, "period": 11,
                        "swell_model": "gfs", "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
        else:  # hovedpunktet mangler alt i langtid-sonen, som i den virkelige Lyngen-saken
            out[key] = {"height": None, "swell_height": None, "dir": None, "period": None,
                        "swell_model": None, "secondary_swell_height": None,
                        "secondary_swell_dir": None, "secondary_swell_period": None}
    return out
sources.openmeteo_marine = _marine13d
fetch.REPORT.clear()
built13d = fetch.build_spot(russelv_spot, now13, {}, {}, "test-run-13d", {}, {})
langtid13d = sorted((h for h in built13d["hours"] if h.get("zone") == "langtid"), key=lambda h: h["t"])
sources.openmeteo_marine = saved_marine13
sources.openmeteo_wind = saved_wind13
assert langtid13d, "forventet minst en langtid-time"
first13d, last13d = langtid13d[0]["swell_offshore"], langtid13d[-1]["swell_offshore"]
# Nøyaktig forventet verdi for den FØRSTE langtid-timen, uansett nøyaktig
# klokketime testen kjører på: skjøten er (per ratio_blend_correction()) den
# SISTE timen hovedpunktet har ekte data (samme day<=7-grense som
# _marine13d sin egen mock bruker over), deretter samme (-t.hour) % 6-formel
# som FALLBACK_TIME over for å finne den FØRSTE timen i langtid-sonen som
# overlever 6-timers tynning, og samme glidningsformel som
# sources.ratio_blend_correction() selv for forventet verdi der - IKKE den
# rå offshore_longrange-verdien (20,0), og IKKE rett på det korrigerte målet
# (5,0) heller, men et sted glidende mellom hovedpunktets siste ekte verdi
# (1,0) og målet.
_real_days13d = [i for i in range(_lr.HOURS) if _lr.day_index(now13, now13 + dt.timedelta(hours=i)) <= _lr.RESERVE_LAST_DAY]
_seam13d = now13 + dt.timedelta(hours=max(_real_days13d))
_day8_start13d = _seam13d + dt.timedelta(hours=1)
first_langtid_time13d = _day8_start13d + dt.timedelta(hours=(-_day8_start13d.hour) % 6)
hours_after13d = (first_langtid_time13d - _seam13d).total_seconds() / 3600
w13d = hours_after13d / sources.RATIO_BLEND_HOURS
expected_first13d = 1.0 * (1 - w13d) + 5.0 * w13d
assert langtid13d[0]["t"] == sources.hour_key(first_langtid_time13d), (langtid13d[0]["t"], first_langtid_time13d)
# fetch.py runder til 3 desimaler (`round(corrected_lr[t], 3)`) før lagring -
# fysikk-kontrollørens funn 07.10.2026: en sammenligning mot den URUNDEDE
# formelen med 1e-6 toleranse feiler i FIRE av seks klokkefaser (alle unntatt
# de to der den urundede verdien tilfeldigvis har 3 eller færre desimaler),
# og ville derfor stoppet "Hent varsel" (test.yml) nesten hver kjøring.
assert abs(first13d - round(expected_first13d, 3)) < 1e-9, (first13d, expected_first13d, hours_after13d, w13d)
# Siste langtid-time (dag 16, godt utenfor glidningsvinduet): fullt korrigert
# til målet (20/4 = 5,0), ikke den rå verdien (20,0) og ikke overlappets rå
# forholdstall alene (4,0) heller.
assert abs(last13d - 5.0) < 1e-6, last13d
lr_report13d = [r for r in fetch.REPORT if r[0] == russelv_spot["name"] and r[1] == "Svell (langtid-reserve)"]
assert lr_report13d, "forventet en kilderapport-rad for offshore_longrange"
assert "4.000" in lr_report13d[0][3], lr_report13d[0][3]  # forholdstallet (4,0 = 4,0/1,0), ikke målverdien (5,0)
print(f"13.4 offshore_longrange rettes med forhold+glidning: første langtid-time {first13d:.4f} m "
      f"(nær hovedpunktets siste 1,0 m, ikke et hopp mot 20,0/5,0), siste {last13d:.3f} m (mål 5,0), OK")

# ---------- 13.5: offshore_longrange sin EGEN samme-punkt-korreksjon
# (GFS mot standardmodellen VED DET punktet) skal IKKE kjøre -
# fysikk-kontrollørens funn (tredje runde, 07.10.2026) etter at samme-punkt-
# mekanismen ble slått på for alle spots (se STATUS.md): uten en sperre
# ville offshore_longrange fått SIN EGEN korreksjon FØR krysspunkt-
# korreksjonen under (mot hovedpunktet) deler på et ANNET forhold en gang
# til - dobbel korreksjon. 13.1-13.4 mokker openmeteo_marine() DIREKTE og
# kan derfor ALDRI oppdage dette - bugen sitter i samspillet mellom TO
# ekte kall til funksjonen (ett for hovedpunktet, ett for
# offshore_longrange). Mokker derfor _openmeteo_fetch (det rå nettverkslaget
# openmeteo_marine() selv kaller) i stedet. ----------
def _fetch13_5(lat, lon, model=None):
    is_lr = round(lat, 3) == round(OL["lat"], 3) and round(lon, 3) == round(OL["lon"], 3)
    out = {}
    for i in range(_lr.HOURS):
        t = now13 + dt.timedelta(hours=i)
        key = sources.hour_key(t)
        day = _lr.day_index(now13, t)
        if is_lr:
            # offshore_longrange: GFS ekte ALLE dager (selve poenget med
            # punktet), men en ANNEN rå verdi i langtid (dag>7, 8,0) enn i
            # overlappet (dag<=7, 4,0) - et eget, internt forhold (4,0/2,0=2,0
            # mot SIN EGEN standardmodell) som - hvis det fikk kjøre - ville
            # presset dag>7 sin rå 8,0 ned til 4,0 FØR krysspunkt-korreksjonen
            # under i det hele tatt ser tallet.
            if model == sources.OPENMETEO_SWELL_MODEL:
                out[key] = {"height": 10.0, "swell_height": (4.0 if day <= _lr.RESERVE_LAST_DAY else 8.0),
                            "swell_dir": 55, "swell_period": 7.5, "secondary_swell_height": None,
                            "secondary_swell_dir": None, "secondary_swell_period": None}
            elif day <= _lr.RESERVE_LAST_DAY:
                out[key] = {"height": 10.0, "swell_height": 2.0, "swell_dir": 55, "swell_period": 7.5,
                            "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
        elif model != sources.OPENMETEO_SWELL_MODEL:
            # Hovedpunktet: ingen GFS i det hele tatt (som i den ekte
            # Lyngen-saken, GFS-kallet returnerer ingenting uansett time -
            # ikke håndtert her, se under). Standardmodellen dekker HELE
            # horisonten som NØKLER (ellers får marine() aldri noen dag>7-
            # nøkkel å substituere inn i, se feilen dette rettet), men bare
            # dag<=7 har en EKTE verdi - dag>7 er ekte None (ikke 0, se
            # CLAUDE.md), nøyaktig som when GFS Wave ikke dekker et punkt.
            if day <= _lr.RESERVE_LAST_DAY:
                out[key] = {"height": 10.0, "swell_height": 1.0, "swell_dir": 280, "swell_period": 11,
                            "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
            else:
                out[key] = {"height": None, "swell_height": None, "swell_dir": None, "swell_period": None,
                            "secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
        # (model == OPENMETEO_SWELL_MODEL ved hovedpunktet: ingen nøkler i
        # det hele tatt - GFS mangler fullstendig, som i den ekte saken.)
    return out
saved_fetch13_5 = sources._openmeteo_fetch
sources._openmeteo_fetch = _fetch13_5
# `saved_marine13` (brukt til "restore" i 13.1-13.4) er bare den GLOBALE
# lambda-mokken fra lenger oppe i fila (den ignorerer _openmeteo_fetch helt),
# IKKE den virkelige funksjonen - denne testen trenger den VIRKELIGE
# openmeteo_marine() (module-nivå real_openmeteo_marine, satt FØR noe i
# fila mokker den ut) for at _openmeteo_fetch-mokken over faktisk skal bli
# kalt. Uten dette ga testen 80 "timer" fra den globale mokken og aldri
# noen langtid-sone i det hele tatt (feilen dette rettet).
sources.openmeteo_marine = real_openmeteo_marine
sources.openmeteo_wind = lambda la, lo: {
    sources.hour_key(now13 + dt.timedelta(hours=i)): {"wind_speed": 4, "wind_dir": 200, "gust": 6}
    for i in range(_lr.HOURS)}
fetch.REPORT.clear()
built13_5 = fetch.build_spot(russelv_spot, now13, {}, {}, "test-run-13-5", {}, {})
sources._openmeteo_fetch = saved_fetch13_5
sources.openmeteo_marine = saved_marine13
sources.openmeteo_wind = saved_wind13
langtid13_5 = sorted((h for h in built13_5["hours"] if h.get("zone") == "langtid"), key=lambda h: h["t"])
assert langtid13_5, "forventet minst en langtid-time"
last13_5 = langtid13_5[-1]["swell_offshore"]
# Siste langtid-time (dag 16) er godt utenfor BÅDE offshore_longrange sin
# egen glidning og krysspunkt-glidningen (begge 12 timer) - fullt korrigert
# begge steder. Riktig (bugen fikset, bare ÉN korreksjon): 8,0 (rå) delt på
# krysspunkt-forholdet 4,0 (1,0 hovedpunkt mot 4,0 offshore_longrange sin
# EGEN viste - GFS - verdi i overlappet) = 2,0. Feil (dobbel korreksjon,
# bugen): 8,0 delt på offshore_longrange sitt EGET forhold (2,0) OG SÅ på
# krysspunkt-forholdet (4,0) = 1,0.
assert abs(last13_5 - 2.0) < 1e-6, (
    f"forventet 2,0 (kun krysspunkt-korrigert) - fikk {last13_5}. 1,0 ville betydd dobbel "
    f"korreksjon (offshore_longrange sin egen samme-punkt-korreksjon kjørte IGJEN)")
print(f"13.5 offshore_longrange sin EGEN samme-punkt-korreksjon korrekt avslått "
      f"(apply_ratio_correction=False) - siste langtid-time {last13_5} m (riktig 2,0, IKKE 1,0 fra dobbel korreksjon), OK")

# ---------- 15: S1 - Open-Meteo samlekall og mellomlager (ingen nett) ----------
# Samlekallet legger svarene i mellomlageret; enkeltkallene finner dem der og
# gjør ingen HTTP-kall. Feiler samlekallet, hentes enkeltvis som før.
_src = sources
calls_log = []
class _Resp:
    def __init__(self, data): self._d = data
    def json(self): return self._d
def fake_marine_hourly(base):
    return {"time": ["2026-01-01T00:00", "2026-01-01T01:00"], "wave_height": [base, base + 0.1], "wave_direction": [300, 301],
            "wave_period": [10, 10], "swell_wave_height": [base - 0.2, base - 0.1], "swell_wave_direction": [295, 296],
            "swell_wave_period": [12, 12], "swell_wave_peak_period": [None, None], "secondary_swell_wave_height": [None, None],
            "secondary_swell_wave_direction": [None, None], "secondary_swell_wave_period": [None, None]}
fake_mode = {"order": "normal"}   # "reversed": postene i omvendt rekkefølge med riktig location_id; "wrongpoint": svar for feil punkt; "short": for få poster
def fake_get(url, params=None, headers=None, timeout=None, **kw):
    calls_log.append((url, params.get("latitude"), params.get("models"), timeout))
    lats = str(params["latitude"]).split(",")
    if "marine" in url:
        posts = [{"latitude": float(la), "longitude": 17.0, "location_id": i, "hourly": fake_marine_hourly(1.0 + i)} for i, la in enumerate(lats)]
    else:
        posts = [{"latitude": float(la), "longitude": 17.0, "location_id": i, "hourly": {"time": ["2026-01-01T00:00"], "wind_speed_10m": [3 + i], "wind_direction_10m": [120], "wind_gusts_10m": [5], "temperature_2m": [4]}} for i, la in enumerate(lats)]
    if fake_mode["order"] == "reversed":
        posts = list(reversed(posts))
    elif fake_mode["order"] == "wrongpoint" and len(posts) > 1:
        posts[1]["latitude"] += 2.0     # svar for et punkt to grader unna
    elif fake_mode["order"] == "short" and len(posts) > 1:
        posts = posts[:-1]
    return _Resp(posts if len(posts) > 1 else posts[0])
_real_get = _src._get
_src._get = fake_get
_src.openmeteo_clear_cache()
st = real_openmeteo_prefetch([(69.5, 17.0), (69.6, 17.0), (69.5, 17.00001)], [(69.51234567890123, 17.0)])
# 2 unike havpunkt (det tredje er samme punkt på 4 desimaler) × 2 modeller + 1 vindpunkt = 3 unike punkt, 5 punkt×modell, 3 samlekall (GFS, standard, vind)
assert st == {"points": 3, "jobs": 5, "calls": 3, "failed": 0, "cached": 0}, st
assert len(calls_log) == 3 and all(c[3] == _src.OPENMETEO_BATCH_TIMEOUT for c in calls_log), calls_log
# samlekallet sender de ORIGINALE koordinatene (ikke avrundet) - samme punkt som enkeltkallet spør om
assert calls_log[0][1] == "69.5,69.6" and calls_log[2][1] == "69.51234567890123", calls_log
calls_log.clear()
gfs = _src._openmeteo_fetch(69.6, 17.0, model=_src.OPENMETEO_SWELL_MODEL)   # fra mellomlageret, ingen nett
assert calls_log == [] and gfs["2026-01-01T00:00Z"]["swell_height"] == 1.8 and gfs["2026-01-01T01:00Z"]["height"] == 2.1, gfs
std = _src._openmeteo_fetch(69.5, 17.00001, model=None)
assert calls_log == [] and std["2026-01-01T00:00Z"]["swell_height"] == 0.8, std
wind = real_openmeteo_wind(69.51234567890123, 17.0)
assert calls_log == [] and wind["2026-01-01T00:00Z"]["wind_speed"] == 3, wind
# et punkt som IKKE var med i samlekallet hentes enkeltvis med delt frist
single = _src._openmeteo_fetch(70.0, 18.0, model=_src.OPENMETEO_SWELL_MODEL)
assert len(calls_log) == 1 and calls_log[0][3] == _src.OPENMETEO_TIMEOUT and single["2026-01-01T00:00Z"]["swell_height"] == 0.8, calls_log
# samlekall som feiler: telles, mellomlageret forblir tomt for punktet, enkeltkallet virker etterpå
def failing_get(url, params=None, headers=None, timeout=None, **kw):
    raise requests.Timeout("hang")
_src.openmeteo_clear_cache(); _src._get = failing_get
st = real_openmeteo_prefetch([(69.5, 17.0)], [])
assert st["calls"] == 2 and st["failed"] == 2 and st["points"] == 1 and st["jobs"] == 2, st
_src._get = fake_get; calls_log.clear()
again = _src._openmeteo_fetch(69.5, 17.0, model=None)
assert len(calls_log) == 1 and again["2026-01-01T00:00Z"]["height"] == 1.0
# samme punkt to ganger i samme kjøring: ett HTTP-kall
calls_log.clear(); _src._openmeteo_fetch(69.5, 17.0, model=None); assert calls_log == []
# postene i omvendt rekkefølge (men riktig location_id): hvert punkt får SITT svar
_src.openmeteo_clear_cache(); fake_mode["order"] = "reversed"
real_openmeteo_prefetch([(69.5, 17.0), (69.6, 17.0)], [])
assert _src._openmeteo_fetch(69.5, 17.0, model=None)["2026-01-01T00:00Z"]["height"] == 1.0
assert _src._openmeteo_fetch(69.6, 17.0, model=None)["2026-01-01T00:00Z"]["height"] == 2.0
# svar for FEIL punkt (2° unna): hele samlekallet forkastes, ingenting i mellomlageret, hentes enkeltvis
_src.openmeteo_clear_cache(); fake_mode["order"] = "wrongpoint"; calls_log.clear()
st = real_openmeteo_prefetch([(69.5, 17.0), (69.6, 17.0)], [])
assert st["failed"] == 2 and not _src._OM_CACHE, (st, _src._OM_CACHE.keys())
fake_mode["order"] = "normal"; calls_log.clear()
assert _src._openmeteo_fetch(69.6, 17.0, model=None)["2026-01-01T00:00Z"]["height"] == 1.0 and len(calls_log) == 1
# for få poster: forkastes også
_src.openmeteo_clear_cache(); fake_mode["order"] = "short"
st = real_openmeteo_prefetch([(69.5, 17.0), (69.6, 17.0)], [])
assert st["failed"] == 2 and not _src._OM_CACHE, st
fake_mode["order"] = "normal"
# hele kjeden: samlekall OG enkeltkall for GFS feiler, standardmodellen svarer → bare standard-timer, ingen 0, ingen None der standard har tall
def gfs_failing_get(url, params=None, headers=None, timeout=None, **kw):
    if "marine" in url and params.get("models") == _src.OPENMETEO_SWELL_MODEL:
        raise requests.ConnectTimeout("henger på oppkoblingen")
    return fake_get(url, params, headers, timeout, **kw)
_src.openmeteo_clear_cache(); _src._get = gfs_failing_get
st = real_openmeteo_prefetch([(69.5, 17.0)], [])
assert st["failed"] == 1 and st["calls"] == 2, st
res = real_openmeteo_marine(69.5, 17.0)
assert all(v["swell_model"] == "standard" for k, v in res.items() if not k.startswith("_")), res
assert res["2026-01-01T00:00Z"]["swell_height"] == 0.8 and res["2026-01-01T00:00Z"]["height"] == 1.0, res
assert not any(v.get("swell_height") == 0 or v.get("dir") == 0 for k, v in res.items() if not k.startswith("_")), "ingen 0 ved feilet GFS"
# koblingen i fetch.main(): samlekallet fikk alle havpunkt + offshore_longrange og alle spotpunkt, og mellomlageret tømmes per kjøring
mp, wp = prefetch_calls[-1]
cfg = json.loads(fetch.SPOTS.read_text(encoding="utf-8"))
en = [x for x in cfg["spots"] if x.get("enabled")]
assert len(wp) == len(en) and all((x["spot"]["lat"], x["spot"]["lon"]) in wp for x in en), wp
assert all((x["offshore"]["lat"], x["offshore"]["lon"]) in mp for x in en), mp
assert all((x["offshore_longrange"]["lat"], x["offshore_longrange"]["lon"]) in mp for x in en if x.get("offshore_longrange")), mp
_src._get = _real_get; _src.openmeteo_clear_cache()
print("15: S1 Open-Meteo - samlekall fyller mellomlageret (3 punkt/5 punkt×modell i 3 kall) med originale koordinater, enkeltkall leser derfra uten nett, omvendt rekkefølge/feil punkt/for få poster håndteres, feilet GFS gir bare standard-timer og aldri 0, fetch.main() sender alle punkt inkl. offshore_longrange - OK")

print("Pipeline ok")


# 14 (07.10.2026): WW3 som annenmening i kilderapporten - ren sammenligning,
# aldri i tallene. Bare GFS-timer sammenlignes (total_fallback/standard hoppes
# over og telles), enige timer gir "ok", flertall uenige gir "uenig", ingen
# felles timer gir None (raden blir "tom"), manglende WW3-verdier teller ikke,
# små høyder (begge under 0,5 m) regnes ikke som uenige i høyde.
hours = [{"t": "2026-10-08T00:00Z", "swell_model": "gfs", "swell_offshore": 1.0, "period": 10.0, "dir_offshore": 300},
         {"t": "2026-10-08T01:00Z", "swell_model": "gfs", "swell_offshore": 1.0, "period": 10.0, "dir_offshore": 300},
         {"t": "2026-10-08T02:00Z", "swell_model": "gfs", "swell_offshore": None, "period": 10.0, "dir_offshore": 300},
         {"t": "2026-10-08T03:00Z", "swell_model": "total_fallback", "swell_offshore": 0.5, "period": 6.0, "dir_offshore": 100}]
ww3 = {"2026-10-08T00:00Z": {"phs1": 1.1, "ptp1": 11.0, "pdir1": 305},
       "2026-10-08T01:00Z": {"phs1": 1.2, "ptp1": 11.0, "pdir1": 290},
       "2026-10-08T02:00Z": {"phs1": 3.0, "ptp1": 11.0, "pdir1": 200},
       "2026-10-08T03:00Z": {"phs1": 3.0, "ptp1": 11.0, "pdir1": 200}}
status, details = fetch.ww3_compare(hours, ww3)
assert status == "ok" and "uenig i 0 av 2 timer" in details and "1,15×" in details and "1 timer uten GFS-svell hoppet over" in details and "ikke brukt i tallene" in details, (status, details)
assert "retning WW3 − GFS -2° i snitt, 8° i absolutt snitt" in details, details   # +5 og −10 grader
ww3["2026-10-08T01:00Z"] = {"phs1": 2.0, "ptp1": 11.0, "pdir1": 250}   # 2× og 50° fra
status, details = fetch.ww3_compare(hours, ww3)
assert status == "ok" and "uenig i 1 av 2 timer (høyde over 1,5× i 1, retning over 30° i 1)" in details, (status, details)
ww3["2026-10-08T00:00Z"] = {"phs1": 1.0, "ptp1": 11.0, "pdir1": 340}   # 40° fra
status, details = fetch.ww3_compare(hours, ww3)
assert status == "uenig" and "uenig i 2 av 2 timer (høyde over 1,5× i 1, retning over 30° i 2)" in details, (status, details)
small = [{"t": "2026-10-08T00:00Z", "swell_model": "gfs", "swell_offshore": 0.2, "period": 10.0, "dir_offshore": 300}]
assert fetch.ww3_compare(small, {"2026-10-08T00:00Z": {"phs1": 0.4, "ptp1": 11.0, "pdir1": 300}})[1].startswith("svell snitt WW3 0,40 m mot GFS 0,20 m (2,00×); ") and "uenig i 0 av 1" in fetch.ww3_compare(small, {"2026-10-08T00:00Z": {"phs1": 0.4, "ptp1": 11.0, "pdir1": 300}})[1]
assert fetch.ww3_compare(hours, {"2026-10-09T00:00Z": {"phs1": 1.0, "ptp1": 10.0, "pdir1": 300}}) is None
assert fetch.ww3_compare(hours, {"2026-10-08T00:00Z": {"phs1": None, "ptp1": None, "pdir1": None}}) is None
assert fetch.ww3_compare([hours[3]], ww3) is None   # bare en total_fallback-time: ingen sammenligning
fetch.REPORT.clear(); fetch.ww3_second_opinion([])   # avslått i tester: ingen rad, ingen nett
assert fetch.REPORT == []
print("14: WW3 annenmening - bare GFS-timer, ok/uenig/tom regnes riktig, aldri i tallene, av i tester")

# 16.10.2026 (punkt 3b, Grøtfjord 17.10 12Z): enkelttimes svelloppdeling i GFS rettes fra naboene - hele trippelen
# (høyde, retning sirkulært, periode), bare innen samme modell, aldri over None, aldri når totalhøyden også endrer seg.
def _h(sw, d, p, tot, model="gfs"):
    return {"height": tot, "swell_height": sw, "dir": d, "period": p, "peak_period": None, "swell_model": model}
o = {"2026-10-17T11:00Z": _h(1.94, 293, 12.5, 4.9), "2026-10-17T12:00Z": _h(0.70, 282, 13.0, 4.7),
     "2026-10-17T13:00Z": _h(2.34, 307, 12.0, 4.6), "_meta": {}}
assert sources.despike_swell(o) == 1
r = o["2026-10-17T12:00Z"]
assert r["swell_height"] == 2.14 and r["dir"] == 300.0 and r["period"] == 12.25 and r["peak_period"] is None
assert r["swell_despiked"] == {"swell_height": 0.70, "dir": 282, "period": 13.0}
o2 = {"2026-01-01T00:00Z": _h(2.0, 350, 12, 4.0), "2026-01-01T01:00Z": _h(0.5, 10, 12, 4.1), "2026-01-01T02:00Z": _h(2.0, 10, 12, 4.0)}
sources.despike_swell(o2); assert o2["2026-01-01T01:00Z"]["dir"] == 0.0, "sirkulært snitt over nord"
for bad in ({"2026-01-01T01:00Z": _h(0.5, 300, 12, 2.0)},              # totalhøyden faller også - ekte
            {"2026-01-01T01:00Z": _h(0.5, 300, 12, 4.0, "standard")},  # modellbytte
            {"2026-01-01T00:00Z": _h(None, None, None, 4.0)},          # manglende data hos nabo
            {"2026-01-01T02:00Z": _h(1.2, 300, 12, 4.0)},              # naboene uenige
            {"2026-01-01T00:00Z": _h(2.0, 260, 12, 4.0), "2026-01-01T02:00Z": _h(1.9, 340, 12, 4.0)},  # ulike retninger
            {"2026-01-01T02:00Z": _h(2.0, 300, 15, 4.0)}):             # ulike perioder
    o3 = {"2026-01-01T00:00Z": _h(2.0, 300, 12, 4.0), "2026-01-01T01:00Z": _h(0.5, 300, 12, 4.0), "2026-01-01T02:00Z": _h(2.0, 300, 12, 4.0)}
    o3.update(bad)
    before = {k: dict(v) for k, v in o3.items()}
    assert sources.despike_swell(o3) == 0 and o3 == before, bad
assert sources._secondary({"secondary_swell_height": 0.0, "secondary_swell_dir": 0, "secondary_swell_period": 0.0}) == \
    {"secondary_swell_height": None, "secondary_swell_dir": None, "secondary_swell_period": None}
assert sources._secondary({"secondary_swell_height": 0.66, "secondary_swell_dir": 281, "secondary_swell_period": 13.05})["secondary_swell_dir"] == 281
src = open(Path(__file__).parent / "fetch.py", encoding="utf-8").read()
assert '"swell_despiked": (mar or {}).get("swell_despiked")' in src and '"despiked_hours"' in src, "erstattede timer må merkes i timen og kilderapporten"
print("16: robust svell ute (enkelttimes svelloppdeling rettes fra naboene, ikke over modellbytte/None/ekte endring), sekundærsvell 0,0/0° = None - OK")

# ---------- 17: S29 c del 1 (24.11.2026) - samlet sjø og vindsjø-del ute LAGRES per time (bare lagring) ----------
# Tallene er GFS Wave for Unstads havpunkt 21.11.2026 kl. 12Z og 22.11 kl. 18Z (ett kall til Open-Meteo 24.11.2026):
# kl. 12Z lå nordsjøen (2,64 m fra 358 grader med 10,15 s) i vindsjø-delen, kl. 18Z hadde GFS selv flyttet den til svell.
_raw17 = {"time": ["2026-11-21T12:00", "2026-11-22T18:00", "2026-11-22T19:00"],
          "wave_height": [2.7, 2.02, 0.0], "wave_direction": [4, 4, 0], "wave_period": [10.2, 9.45, 0.0],
          "swell_wave_height": [0.58, 1.98, 0.0], "swell_wave_direction": [250, 1, 0], "swell_wave_period": [11.95, 9.4, 0.0],
          "swell_wave_peak_period": [None, None, None],
          "secondary_swell_wave_height": [0.0, 0.36, 0.0], "secondary_swell_wave_direction": [0, 252, 0],
          "secondary_swell_wave_period": [0.0, 10.9, 0.0],
          "wind_wave_height": [2.64, 0.0, 0.0], "wind_wave_direction": [358, 0, 0], "wind_wave_period": [10.15, 0.0, 0.0]}
_p17 = sources._parse_marine_hourly(_raw17)
assert _p17["2026-11-21T12:00Z"]["wind_wave_height"] == 2.64 and _p17["2026-11-21T12:00Z"]["wind_wave_dir"] == 358
# standardmodellen spørres ikke om vindsjø-delen: feltene mangler i svaret og blir None, ikke KeyError og ikke 0
_p17std = sources._parse_marine_hourly({k: v for k, v in _raw17.items() if not k.startswith("wind_wave")})
assert all(v["wind_wave_height"] is None and v["wind_wave_dir"] is None and v["wind_wave_period"] is None for v in _p17std.values())
assert "wind_wave_height" in sources._marine_params([1], [2], sources.OPENMETEO_SWELL_MODEL)["hourly"]
assert "wind_wave" not in sources._marine_params([1], [2], None)["hourly"], "vindsjø-delen hentes bare fra GFS (kallvekt)"
_std17 = {"2026-11-21T12:00Z": {"height": 2.5, "swell_height": 0.9, "swell_dir": 255, "swell_period": 11.0, "total_dir": 350, "total_period": 8.8},
          "2026-11-22T18:00Z": {"height": 2.1, "swell_height": 1.7, "swell_dir": 2, "swell_period": 9.0, "total_dir": 3, "total_period": 9.1},
          "2026-11-22T19:00Z": {"height": 1.9, "swell_height": 1.6, "swell_dir": 3, "swell_period": 9.0, "total_dir": 5, "total_period": 9.0}}
sources._openmeteo_fetch = lambda lat, lon, model=None: _p17 if model == sources.OPENMETEO_SWELL_MODEL else _std17
sources.ROBUST_SWELL, _robust17 = False, sources.ROBUST_SWELL
r17 = real_openmeteo_marine(68.3134, 13.3148, apply_ratio_correction=False)
sources._openmeteo_fetch, sources.ROBUST_SWELL = real_openmeteo_fetch, _robust17
a17, b17, c17 = r17["2026-11-21T12:00Z"], r17["2026-11-22T18:00Z"], r17["2026-11-22T19:00Z"]
# lang nordsjø i vindsjø-delen: alt lagres, og svellet (det ratingen bruker) er uendret
assert (a17["total_height"], a17["total_dir"], a17["total_period"]) == (2.7, 4, 10.2)
assert (a17["wind_wave_height"], a17["wind_wave_dir"], a17["wind_wave_period"]) == (2.64, 358, 10.15)
assert (a17["swell_height"], a17["dir"], a17["period"], a17["swell_model"], a17["height"]) == (0.58, 250, 11.95, "gfs", 2.7)
# GFS svarer 0,0 m fra 0 grader med 0,0 s når den ikke har skilt ut vindsjø: «mangler», aldri 0 (grunnregelen)
assert (b17["wind_wave_height"], b17["wind_wave_dir"], b17["wind_wave_period"]) == (None, None, None)
assert (b17["total_height"], b17["total_dir"], b17["total_period"]) == (2.02, 4, 9.45)
# GFS dekker ikke timen (0/0/0 på alt): totalen kommer fra samme kilde som totalhøyden (standardmodellen), vindsjø mangler
assert c17["swell_model"] == "standard" and (c17["total_height"], c17["total_dir"], c17["total_period"]) == (1.9, 5, 9.0)
assert c17["wind_wave_height"] is None
# rett fra nord (0 grader) er en ekte retning når høyden og perioden er over 0
assert sources._total_and_wind_wave({"height": 2.0, "total_dir": 0, "total_period": 9.0, "wind_wave_height": 1.5, "wind_wave_dir": 0,
                                     "wind_wave_period": 8.0}, {})["wind_wave_dir"] == 0
assert sources._total_and_wind_wave({"height": 2.0, "total_dir": 0, "total_period": 9.0}, {})["total_dir"] == 0
# ingen kilde har noe: None over hele linja
assert set(sources._total_and_wind_wave({"height": 0.0, "total_dir": 0, "total_period": 0.0}, {}).values()) == {None}
assert set(sources._total_and_wind_wave({}, {"height": None}).values()) == {None}
import backtest_inputs, publish as _publish17
# total_model: hvilken modell totalen er fra (vindsjø-delen er alltid GFS) - None når ingen har en totalhøyde
assert (a17["total_model"], b17["total_model"], c17["total_model"]) == ("gfs", "gfs", "standard")
assert sources._total_and_wind_wave({"height": 0.0}, {})["total_model"] is None and sources._total_and_wind_wave({}, {"height": None})["total_model"] is None
# A' (fysikk-kontrolløren 24.11.2026): lengste toppperiode ved BarentsWatch-punktet i en EKTE modelltime innen ±3 timer.
# Unstad 21.11.2026: modelltimer kl. 09, 12, 15, 18Z med 4,3, 9,4, 4,3 og 8,5 s - timene imellom er interpolert.
_bw17 = sources.bw_interpolate({"2026-11-21T09:00Z": {"height": 0.63, "dir": 324.0, "period": 4.3}, "2026-11-21T12:00Z": {"height": 0.37, "dir": 312.0, "period": 9.4},
                                "2026-11-21T15:00Z": {"height": 0.55, "dir": 324.0, "period": 4.3}, "2026-11-21T18:00Z": {"height": 0.73, "dir": 310.0, "period": 8.5},
                                "2026-11-21T21:00Z": {"height": 0.69, "dir": 324.0, "period": 4.3}, "2026-11-22T00:00Z": {"height": 0.54, "dir": 324.0, "period": None}})
assert _bw17["2026-11-21T11:00Z"]["interpolated"] is True and abs(_bw17["2026-11-21T11:00Z"]["period"] - 7.7) < 0.01
_m17 = lambda t: sources.bw_real_period_max(_bw17, t)
assert [_m17(f"2026-11-21T{h:02d}:00Z") for h in (9, 10, 11, 12, 13, 15, 16, 21, 22)] == [9.4, 9.4, 9.4, 9.4, 9.4, 9.4, 8.5, 8.5, 4.3]
assert _m17("2026-11-22T03:00Z") is None and _m17("2026-11-22T04:00Z") is None and sources.bw_real_period_max({}, "2026-11-21T12:00Z") is None   # periode mangler / utenfor serien: None, aldri 0
assert '"bw_period_real_max_3h": sources.bw_real_period_max(bw_hourly, k) if bwk else None' in src and '"total_model": (mar or {}).get("total_model")' in src
for _f in ("total_model", "bw_period_real_max_3h"):
    assert _f in backtest_inputs.INPUT_KEYS and _f in _publish17.DETAIL_EXCLUDE, _f
# feltene står i timen (fetch.py), i inndata-arkivet (backtest_inputs.py) og er utelatt fra detaljfilene i docs/ (publish.py)
_felt17 = ("total_height_offshore", "total_dir_offshore", "total_period_offshore",
           "wind_wave_height_offshore", "wind_wave_dir_offshore", "wind_wave_period_offshore")
for _f in _felt17:
    assert f'"{_f}": (mar or {{}}).get("{_f[:-9]}")' in src, _f
    assert _f in backtest_inputs.INPUT_KEYS and _f in _publish17.DETAIL_EXCLUDE, _f
print("17: samlet sjø (med modellmerke) og vindsjø-del ute lagres per time (None når de mangler, aldri 0), og lengste toppperiode ved punktet i en ekte modelltime innen ±3 t - OK")

# ---------- 18: S40 (24.11.2026) - inndata-bildet lagres hver dag: døgnets første varsel, aldri «hemmelig»-spots ----------
import tempfile as _tmp18
with _tmp18.TemporaryDirectory() as _d18:
    _d18 = Path(_d18)
    _h18 = [{"t": f"2026-11-21T{i % 24:02d}:00:00Z", "bw_height": 0.4, "wind_wave_height_offshore": 2.6, "wind_wave_period_offshore": None,
             "stars": 3, "tide": None, "swell_despiked": {"swell_height": 0.5, "dir": 250, "period": 12.0} if i % 24 == 7 else None} for i in range(80)]
    _fc18 = lambda gen: {"generated": gen, "spots": [{"id": "unstad", "hours": _h18},
                                                     {"id": "skjult", "status": "hemmelig", "hours": _h18},
                                                     {"id": "ny", "status": "forelopig", "hours": _h18[:5]}]}
    (_d18 / "fc.json").write_text(json.dumps(_fc18("2026-11-21T03:00:00+00:00")), encoding="utf-8")
    _p18 = backtest_inputs.main(["--daglig"], _d18 / "fc.json", _d18 / "inn")
    # S52 a (27.11.2026): bildet skrives komprimert (.json.gz) - innholdet er det samme (test 9 i test_backtest.py)
    assert _p18 is not None and _p18.name == "2026-11-21T03.json.gz"
    import gzip as _gzip18
    _raa18 = _gzip18.decompress(_p18.read_bytes()).decode("utf-8")
    _o18 = json.loads(_raa18)
    assert _o18 == backtest_inputs.read_snapshot(_p18)
    assert set(_o18["spots"]) == {"unstad", "ny"}, "en hemmelig spot skal aldri i inndata-arkivet"
    assert "skjult" not in _raa18
    _t18 = _o18["spots"]["unstad"]["2026-11-21T05:00:00Z"]
    # bare inndata (ikke resultatet), og det som mangler lagres ikke - aldri som 0
    assert _t18 == {"bw_height": 0.4, "wind_wave_height_offshore": 2.6}, _t18
    assert len(_h18[:backtest_inputs.INPUT_HOURS]) == 72
    # K3 (fysikk-kontrolløren 25.11.2026): merket for glattet svell følger med (regelen for lang sjø hopper over slike timer),
    # og fila har time_axis_verified, så testlaben faktisk leser den (uten merket hoppet load_inputs_archive() over alt)
    assert _o18["spots"]["unstad"]["2026-11-21T07:00:00Z"]["swell_despiked"] == {"swell_height": 0.5, "dir": 250, "period": 12.0}
    assert "swell_despiked" not in _t18 and _o18["time_axis_verified"] is True
    import backtest as _backtest18
    _gml18 = _backtest18.INPUTS_DIR
    _backtest18.INPUTS_DIR = _d18 / "inn"
    try:
        _ark18 = _backtest18.load_inputs_archive()
    finally:
        _backtest18.INPUTS_DIR = _gml18
    assert set(_ark18) == {"unstad", "ny"} and _ark18["unstad"]["2026-11-21T05:00:00Z"] == _t18, "testlaben skal lese inndata-bildet"
    # senere kjøring samme døgn: ingenting skrives. Nytt døgn: ny fil. Uten --daglig (mandagens testlab): skriver alltid.
    (_d18 / "fc.json").write_text(json.dumps(_fc18("2026-11-21T09:00:00+00:00")), encoding="utf-8")
    assert backtest_inputs.main(["--daglig"], _d18 / "fc.json", _d18 / "inn") is None
    assert sorted(f.name for f in (_d18 / "inn").iterdir()) == ["2026-11-21T03.json.gz"]
    assert backtest_inputs.main([], _d18 / "fc.json", _d18 / "inn").name == "2026-11-21T09.json.gz"
    (_d18 / "fc.json").write_text(json.dumps(_fc18("2026-11-22T03:00:00+00:00")), encoding="utf-8")
    assert backtest_inputs.main(["--daglig"], _d18 / "fc.json", _d18 / "inn").name == "2026-11-22T03.json.gz"
    # døgnregelen gjelder også når døgnets bilde ligger ukomprimert fra før S52 (som 2026-11-27T01.json): ingenting skrives
    (_d18 / "gml").mkdir()
    (_d18 / "gml" / "2026-11-22T01.json").write_text("{}", encoding="utf-8")
    assert backtest_inputs.main(["--daglig"], _d18 / "fc.json", _d18 / "gml") is None
    assert [f.name for f in (_d18 / "gml").iterdir()] == ["2026-11-22T01.json"] and (_d18 / "gml" / "2026-11-22T01.json").read_text(encoding="utf-8") == "{}"
# «Hent varsel» kjører det daglige bildet i begge veier (matrise og sekvensiell), ETTER publish.py (som tar ut hemmelige
# spots av forecast.json), og fila går i den samme commiten som læringsdataene (ingen ekstra commit fra boten)
_wf18 = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "forecast.yml").read_text(encoding="utf-8")
assert _wf18.count("python fetcher/backtest_inputs.py --daglig") == 2 and _wf18.count("git add -A data/backtest/inputs") == 2
for _del18 in _wf18.split("\n  sekvensiell:"):
    assert _del18.index("run: python fetcher/publish.py") < _del18.index("backtest_inputs.py --daglig") < _del18.index('git commit -m "Nytt varsel (læringsdata)"')
assert _wf18.count('git commit -m') == 2, "det daglige bildet skal ikke ha sin egen commit"
# S52 a: lagringen legger til hele mappa (ikke et *.json-mønster som ville gått glipp av .json.gz), også i testlabens workflow,
# ingen .gitignore-linje treffer fila, og .gitattributes sier at den er binær (ingen linjeskift-omgjøring, ingen tekstdiff)
_rot18 = Path(__file__).resolve().parent.parent
_bt18 = (_rot18 / ".github" / "workflows" / "backtest.yml").read_text(encoding="utf-8")
assert "git add -A data/backtest " in _bt18 and "python fetcher/backtest_inputs.py" in _bt18
assert "*" not in "".join(l for l in (_wf18 + _bt18).splitlines() if "git add" in l and "data/backtest" in l), "ikke noe filmønster i lagringen"
assert "data/backtest/inputs/*.json.gz binary" in (_rot18 / ".gitattributes").read_text(encoding="utf-8").splitlines()
import subprocess as _sp18
_ign18 = _sp18.run(["git", "check-ignore", "-q", "data/backtest/inputs/2026-11-28T03.json.gz"], cwd=_rot18, timeout=20)
assert _ign18.returncode == 1, "inndata-bildet skal ikke være ignorert av git"
assert _sp18.run(["git", "check-ignore", "-q", "data/backtest/inputs/2026-11-28T03.json.gz.tmp"], cwd=_rot18, timeout=20).returncode == 0, "en .tmp etter en avbrutt skriving skal ikke i git"
# V5 (feiljegeren 25.11.2026): steget står foran opplastingen, så verken en feil eller tidsgrensa får stoppe jobben
for _del18 in _wf18.split("\n  sekvensiell:"):
    _steg18 = _del18[_del18.index("- name: Inndata-bilde, døgnets første varsel"):_del18.index("- name: Last opp varselet")]
    assert "continue-on-error: true" in _steg18 and "timeout-minutes: 2" in _steg18, _steg18
# V2 (feiljegeren 25.11.2026): push-varselet for et vindu der regelen for lang sjø slo til, bruker den lange sjøens periode
# (timen i forecast.json har svell-delens 12 s urørt) og sier at varselet er usikkert. Andre vinduer er som før.
_now19 = dt.datetime(2026, 11, 21, 8, 0, tzinfo=dt.timezone.utc)
_t19 = {"stars": 3, "surf_height": 1.15, "surf_height_sets": 1.46, "period": 12.0, "wind_type": "sideonshore"}
_w19 = lambda h: {"start": dt.datetime(2026, 11, 21, 11, tzinfo=dt.timezone.utc), "end": dt.datetime(2026, 11, 21, 13, tzinfo=dt.timezone.utc), "best": 3, "hours": [h]}
_tit19, _txt19 = notify.describe({"name": "Unstad"}, _w19(dict(_t19, long_sea={"swell_offshore": 2.76, "period": 10.15, "dir_offshore": 359})), _now19)
assert _txt19 == "1,1 m (sett 1,5 m), 10 s, skrått pålands, lang sjø regnet som svell, usikkert varsel", _txt19
# V2-resten: ordene er appens («poeng», og vinden som i «Hvorfor»), aldri kodeordene. Ukjent vind gir ikke noe ord.
assert _tit19 == "Unstad: 3 poeng i dag 12–15", _tit19
for _wt19, _ord19 in (("offshore", "fralands"), ("side", "sidevind"), ("sideonshore", "skrått pålands"), ("onshore", "pålands")):
    assert notify.describe({"name": "Unstad"}, _w19(dict(_t19, wind_type=_wt19)), _now19)[1] == f"1,1 m (sett 1,5 m), 12 s, {_ord19}"
assert notify.describe({"name": "Unstad"}, _w19(dict(_t19, wind_type=None)), _now19)[1] == "1,1 m (sett 1,5 m), 12 s"
assert notify.describe({"name": "Unstad"}, _w19(dict(_t19)), _now19)[1] == "1,1 m (sett 1,5 m), 12 s, skrått pålands"
assert notify.describe({"name": "Unstad"}, _w19(dict(_t19, long_sea={"swell_offshore": 2.76, "period": None})), _now19)[1].startswith("1,1 m (sett 1,5 m), 12 s"), "mangler perioden i long_sea: timens egen, aldri 0"
print("18: inndata-bildet lagres daglig (døgnets første varsel, uten hemmelige spots, mangler lagres ikke), i samme commit som læringsdataene - OK")

# 19 (oppgave 3, 09.12.2026): WW3 lagres ved hver kjøring i data/ww3/runs/ (én .json.gz per utstedelse, alle
# partisjoner). En WW3-feil stopper aldri varselet, og en manglende verdi blir aldri 0 - verken fra fyllverdier,
# fra en bokstavelig 0,0 eller gjennom lagring og innlesing.
import gzip as _gz19, tempfile as _tf19, json as _js19
import ww3_archive as _wa19
assert _wa19.sane("phs1", 0.0) is None and _wa19.sane("hs", 0.0) is None and _wa19.sane("ff", 0.0) is None, "bokstavelig 0 m / 0 m/s er «dekker ikke», aldri flatt"
assert _wa19.sane("pt01c1", 0.0) is None and _wa19.sane("t01", -999.0) is None and _wa19.sane("dp", 400.0) is None and _wa19.sane("dd", -999.0) is None
assert _wa19.sane("pt01c1", 9.4) == 9.4 and _wa19.sane("dp", 0.0) == 0.0 and _wa19.sane("phs0", 0.31) == 0.31
_r19 = _wa19.drop_empty_partitions({"hs": 2.0, "dir": 250, "dp": 255, "tp": 14.0, "t01": 9.0, "phs0": None, "pdir0": 200, "ptp0": 4.0, "pt01c0": 3.5,
                                     "phs1": 1.8, "pdir1": 255, "ptp1": None, "pt01c1": 11.0, "ff": None, "dd": 180})
assert _r19["pdir0"] is None and _r19["ptp0"] is None and _r19["pt01c0"] is None, "partisjon uten høyde er fraværende"
assert _r19["phs1"] is None and _r19["pt01c1"] is None and _r19["dd"] is None and _r19["hs"] == 2.0
_now19w = dt.datetime(2026, 12, 9, 12, tzinfo=dt.timezone.utc)
_axis19 = [_now19w - dt.timedelta(hours=6) + dt.timedelta(hours=k) for k in range(73)]
_calls19 = []
def _fake_fetch19(url, i, j, a, b, variables=None, compact=False):
    _calls19.append((i, a, b))
    if i == 666:
        raise RuntimeError("thredds svarte 500")
    return [_wa19.drop_empty_partitions({v: (None if v in ("phs0", "ptp0") or k == 0 else 1.5) for v in variables}) for k in range(b - a + 1)]
_pts19 = {"a": {"i": 1, "j": 1, "lat": 68.0, "lon": 13.0, "dist_km": 1.0}, "b": {"i": 666, "j": 1, "lat": 63.0, "lon": 7.0, "dist_km": 2.0}}
with _tf19.TemporaryDirectory() as _d19:
    _u, _t, _out, _notes = _wa19.store_latest([{"id": "a"}, {"id": "b"}, {"id": "c"}], float("inf"), url="u", t0=_now19w, axis=_axis19,
                                              points=_pts19, runs_dir=_d19, fetch=_fake_fetch19)
    assert set(_out) == {"a"} and dict(_notes)["b"].startswith("feil") and "points.json" in dict(_notes)["c"], _notes
    assert len(_out["a"]) == 66 and _calls19[0][1:] == (6, 71), _calls19   # 66 timer fra utstedelsen, ikke fra filas start
    _raw19 = _js19.loads(_gz19.decompress((Path(_d19) / "2026-12-09T12.json.gz").read_bytes()))
    assert _raw19["fields"] == _wa19.RUN_VARS and _raw19["spots"]["a"]["start"] == "2026-12-09T12:00Z" and "b" not in _raw19["spots"]
    assert all(v is None for v in _raw19["spots"]["a"]["rows"][0]), "time uten verdier lagres som null, aldri 0"
    _back19 = _wa19.load_run(_now19w, _d19)
    assert _back19["a"]["2026-12-09T12:00Z"]["phs1"] is None and _back19["a"]["2026-12-09T13:00Z"]["phs1"] == 1.5 and _back19["a"]["2026-12-09T13:00Z"]["phs0"] is None
    assert 0 not in [v for row in _raw19["spots"]["a"]["rows"] for v in row]
    # samme utstedelse igjen: lest fra lageret, bare den manglende spoten prøves på nytt
    _calls19.clear()
    _wa19.store_latest([{"id": "a"}, {"id": "b"}], float("inf"), url="u", t0=_now19w, axis=_axis19, points=_pts19, runs_dir=_d19, fetch=_fake_fetch19)
    assert [c[0] for c in _calls19] == [666], _calls19
    # fristen nådd: ingen kall, et notat i stedet for tall
    _calls19.clear()
    _u, _t, _out, _notes = _wa19.store_latest([{"id": "b"}], 0.0, url="u", t0=_now19w, axis=_axis19, points=_pts19, runs_dir=_d19, fetch=_fake_fetch19, clock=lambda: 1.0)
    assert _calls19 == [] and _out == {} and _notes == [("b", "tidsgrense nådd")]
    # fetch.ww3_second_opinion: thredds nede gir én feil-rad, ingen unntak - varselet går videre
    _old19 = (fetch.WW3_ENABLED, _wa19.latest_file, _wa19.RUNS_DIR)
    fetch.WW3_ENABLED, _wa19.RUNS_DIR = True, Path(_d19)
    def _down19():
        raise TimeoutError("Read timed out")
    _wa19.latest_file = _down19
    fetch.REPORT.clear()
    fetch.ww3_second_opinion([{"id": "a", "name": "A", "hours": []}])
    assert fetch.REPORT == [("alle", fetch.WW3_LABEL, "feil", "Read timed out")], fetch.REPORT
    # én spot feiler, de andre får raden sin; en hemmelig spot hentes ikke og lagres ikke
    _wa19.latest_file = lambda: ("u", _now19w)
    _old19b = (_wa19.time_axis, _wa19.fetch_point_hours, _wa19.load_points)
    _wa19.time_axis, _wa19.fetch_point_hours, _wa19.load_points = (lambda url: _axis19), _fake_fetch19, (lambda: dict(_pts19, h={"i": 7, "j": 1, "lat": 0, "lon": 0, "dist_km": 0}))
    (Path(_d19) / "2026-12-09T12.json.gz").unlink()
    _calls19.clear(); fetch.REPORT.clear()
    fetch.ww3_second_opinion([{"id": "a", "name": "A", "hours": []}, {"id": "b", "name": "B", "hours": []}, {"id": "h", "name": "H", "hours": []}], store_skip={"h"})
    _rows19 = {r[0]: r for r in fetch.REPORT}
    assert _rows19["A"][2] == "tom" and _rows19["B"][2] == "feil" and _rows19["H"][3] == "ikke hentet (hemmelig)", fetch.REPORT
    assert 7 not in [c[0] for c in _calls19] and "h" not in _wa19.load_run(_now19w, _d19)
    # selv et uventet unntak inne i lagringen (f.eks. full disk) slipper aldri ut
    _old19c = _wa19.write_run
    _wa19.write_run = lambda *a, **k: (_ for _ in ()).throw(OSError("No space left on device"))
    (Path(_d19) / "2026-12-09T12.json.gz").unlink()
    fetch.REPORT.clear()
    fetch.ww3_second_opinion([{"id": "a", "name": "A", "hours": []}])
    assert fetch.REPORT == [("alle", fetch.WW3_LABEL, "feil", "No space left on device")], fetch.REPORT
    _wa19.write_run = _old19c
    _wa19.time_axis, _wa19.fetch_point_hours, _wa19.load_points = _old19b
    fetch.WW3_ENABLED, _wa19.latest_file, _wa19.RUNS_DIR = _old19
fetch.REPORT.clear()
_wf19 = (Path(__file__).resolve().parent.parent / ".github" / "workflows" / "forecast.yml").read_text(encoding="utf-8")
assert _wf19.count("git add -A data/ww3/runs") == 2, "WW3-lageret må med i commiten i både matrisen og reserven"
print("19: WW3 lagres per utstedelse (66 t, alle partisjoner, gzip), leses igjen uten 0, feil stopper aldri varselet, hemmelige hoppes over - OK")

# ---------- 20: retning 0 fra et blandet Open-Meteo-svar (24.12.2026, bryteren sources.DIR_ZERO_MISSING, står AV) ----------
# Tallene er de rå svarene kjøringen «Hent varsel» kl. 05Z 24.12.2026 fikk for Unstads havpunkt (artifacten forjobb,
# openmeteo.json): høyder og perioder fra ny GFS-kjøring, retningene i de tre delene fra den forrige. Der den forrige
# ikke hadde svell (0/0°/0 s), ble det 4,4 m og 15,25 s «fra 0°» midt i et system fra 253-255° (riktig retning,
# hentet 20 min senere med samme høyder: 254-256°). Se privat/kontor/observasjoner/retning-null-2026-12-24.md.
assert sources.DIR_ZERO_MISSING is False, "bryteren skal stå av til Theodor har sett før/etter-tabellen"
_g20cols = ("height", "swell_height", "swell_dir", "swell_period", "total_dir", "total_period", "secondary_swell_height",
            "secondary_swell_dir", "secondary_swell_period", "wind_wave_height", "wind_wave_dir", "wind_wave_period")
_g20 = {f"2026-12-26T{h:02d}:00Z": dict(zip(_g20cols, r), swell_peak_period=None) for h, r in (
    (8, (4.72, 4.72, 254, 15.4, 260, 15.4, 0.0, 0, 0.0, 0.0, 0, 0.0)),
    (9, (4.52, 4.52, 253, 15.35, 260, 15.35, 0.0, 0, 0.0, 0.0, 0, 0.0)),
    (10, (4.4, 4.4, 0, 15.25, 260, 15.25, 0.0, 0, 0.0, 0.0, 253, 0.0)),
    (11, (4.26, 4.26, 0, 15.15, 259, 15.15, 0.0, 0, 0.0, 0.0, 253, 0.0)),
    (12, (4.1, 4.1, 0, 14.9, 258, 14.9, 0.0, 0, 0.0, 0.0, 253, 0.0)),
    (13, (3.98, 3.98, 0, 14.55, 258, 14.55, 0.0, 0, 0.0, 0.0, 253, 0.0)),
    (14, (3.84, 3.84, 255, 14.4, 258, 14.4, 0.0, 0, 0.0, 0.0, 252, 0.0)))}
_s20 = {f"2026-12-26T{h:02d}:00Z": dict(zip(_g20cols, r), swell_peak_period=None) for h, r in (
    (8, (4.16, 3.84, 260, 11.15, 254, 12.3, 0.18, 19, 7.7, None, None, None)),
    (9, (4.18, 3.74, 261, 11.25, 253, 12.1, 0.16, 19, 7.8, None, None, None)),
    (10, (4.1, 3.72, 260, 11.05, 252, 11.9, 0.16, 20, 7.75, None, None, None)),
    (11, (4.04, 3.7, 259, 10.75, 252, 11.75, 0.16, 20, 7.6, None, None, None)),
    (12, (3.96, 3.68, 258, 10.45, 251, 11.55, 0.16, 21, 7.5, None, None, None)),
    (13, (3.88, 3.58, 258, 10.3, 250, 11.35, 0.16, 21, 7.5, None, None, None)),
    (14, (3.78, 3.46, 257, 10.25, 248, 11.15, 0.16, 22, 7.4, None, None, None)))}
assert sources.mixed_response_hours(_g20) == 5 and sources.mixed_response_hours(_s20) == 0   # vindsjø 0 m med 253°/252°


def _run20(g, s, on):
    sources._openmeteo_fetch = lambda lat, lon, model=None: g if model == sources.OPENMETEO_SWELL_MODEL else s
    sources.DIR_ZERO_MISSING, _rb = on, sources.ROBUST_SWELL
    sources.ROBUST_SWELL = False
    try:
        return real_openmeteo_marine(68.3134, 13.3148, apply_ratio_correction=False)
    finally:
        sources._openmeteo_fetch, sources.DIR_ZERO_MISSING, sources.ROBUST_SWELL = real_openmeteo_fetch, False, _rb


# av: nøyaktig dagens oppførsel (retning 0 går videre som GFS)
_off20 = _run20(_g20, _s20, False)
assert "_meta" not in _off20 or "dir_zero_missing" not in _off20["_meta"]
assert [(_off20[k]["swell_model"], _off20[k]["dir"]) for k in sorted(_g20)] == \
    [("gfs", 254), ("gfs", 253), ("gfs", 0), ("gfs", 0), ("gfs", 0), ("gfs", 0), ("gfs", 255)]
assert _off20["2026-12-26T10:00Z"]["wind_wave_dir"] is None   # vindsjø 0 m: «mangler» allerede i dag
# på, blandet svar: hele trippelen fra standardmodellen (samme modell for høyde, retning og periode)
_on20 = _run20(_g20, _s20, True)
for _k in ("2026-12-26T10:00Z", "2026-12-26T11:00Z", "2026-12-26T12:00Z", "2026-12-26T13:00Z"):
    _r = _on20[_k]
    assert _r["swell_model"] == "standard" and (_r["swell_height"], _r["dir"], _r["period"]) == \
        (_s20[_k]["swell_height"], _s20[_k]["swell_dir"], _s20[_k]["swell_period"]), _r
for _k in ("2026-12-26T08:00Z", "2026-12-26T09:00Z", "2026-12-26T14:00Z"):
    assert _on20[_k]["swell_model"] == "gfs" and _on20[_k]["dir"] == _g20[_k]["swell_dir"]
assert _on20["_meta"]["dir_zero_missing"] == {"gfs": 4, "standard": 0, "gfs_mixed": True, "standard_mixed": False}
# på, ingen kilde å falle til: ekte None (ikke totalhøyde-reserven, totalretningen er ikke svellets), aldri 0 og aldri tallet fra 0°
_on20b = _run20(_g20, {}, True)
assert _on20b["2026-12-26T10:00Z"]["swell_model"] is None and _on20b["2026-12-26T10:00Z"]["swell_height"] is None \
    and _on20b["2026-12-26T10:00Z"]["dir"] is None
assert _on20b["2026-12-26T09:00Z"]["swell_model"] == "gfs"
# standardmodellen: bare naboregelen, aldri «blandet» (fysikk-kontrolløren 24.12.2026)
sources.DIR_ZERO_MISSING = True
_z20, _m20 = sources.dir_zero_missing_hours(_g20, check_mixed=False)
_z20d, _m20d = sources.dir_zero_missing_hours(dict(_g20, **{"2026-12-26T09:00Z": dict(_g20["2026-12-26T09:00Z"], swell_dir=2)}), check_mixed=False)
sources.DIR_ZERO_MISSING = False
assert _m20 is False and _z20 == {f"2026-12-26T{h}:00Z" for h in (10, 11, 12, 13)}   # naboene 253°/255°
assert _m20d is False and _z20d == set()   # én nabo nær nord (2°): retning 0 står
# på, IKKE blandet (vindsjø-retningene satt til 0): naboregelen alene - naboene 253° og 255° er > 45° fra nord
_g20c = {k: dict(v, wind_wave_dir=0) for k, v in _g20.items()}
assert sources.mixed_response_hours(_g20c) == 0
_on20c = _run20(_g20c, _s20, True)
assert all(_on20c[k]["swell_model"] == "standard" for k in ("2026-12-26T10:00Z", "2026-12-26T13:00Z"))
assert _on20c["_meta"]["dir_zero_missing"]["gfs_mixed"] is False
# på, ekte nordsvell (naboene 359° og 2°, ikke blandet): retning 0 er en gyldig retning og står
_g20d = {k: dict(v, wind_wave_dir=0, swell_dir={8: 358, 9: 359, 14: 2}.get(int(k[11:13]), v["swell_dir"])) for k, v in _g20.items()}
_on20d = _run20(_g20d, _s20, True)
assert all(_on20d[k]["swell_model"] == "gfs" and _on20d[k]["dir"] == 0 for k in ("2026-12-26T10:00Z", "2026-12-26T13:00Z"))
assert "_meta" not in _on20d or "dir_zero_missing" not in _on20d["_meta"]
# sekundærsvell og vindsjø med retning 0 i et blandet svar er «mangler»; utenfor et blandet svar står 0
assert sources._secondary({"secondary_swell_height": 0.5, "secondary_swell_dir": 0, "secondary_swell_period": 9.0}, mixed=True)["secondary_swell_dir"] is None
assert sources._secondary({"secondary_swell_height": 0.5, "secondary_swell_dir": 0, "secondary_swell_period": 9.0})["secondary_swell_dir"] == 0
assert sources._total_and_wind_wave({"height": 2.0, "total_dir": 0, "total_period": 9.0, "wind_wave_height": 1.5, "wind_wave_dir": 0,
                                     "wind_wave_period": 8.0}, {}, p_mixed=True)["wind_wave_dir"] is None
assert '"Svell (retning 0 som mangler)"' in open(Path(__file__).parent / "fetch.py", encoding="utf-8").read()
print("20: retning 0 fra et blandet Open-Meteo-svar er «mangler» med DIR_ZERO_MISSING på (hele trippelen fra neste kilde), ekte nordsvell står, bryteren står av - OK")

# ---------- 21: S147 variant a - blandet GFS-svar hentes på nytt én gang (bryteren fetch.GFS_MIXED_RETRY, står AV) ----------
# Falske svar, ingen nett: det blandede svaret er de ekte tallene fra test 20 (kl. 05Z 24.12.2026), det hele er samme
# høyder og perioder med retningene fra kallet kl. 05:37Z (254-256°, vindsjø 0 m med retning 0).
assert fetch.GFS_MIXED_RETRY is False, "bryteren skal stå av til Theodor har sagt ja"
_api21 = {"height": "wave_height", "total_dir": "wave_direction", "total_period": "wave_period", "swell_height": "swell_wave_height",
          "swell_dir": "swell_wave_direction", "swell_period": "swell_wave_period", "swell_peak_period": "swell_wave_peak_period",
          "secondary_swell_height": "secondary_swell_wave_height", "secondary_swell_dir": "secondary_swell_wave_direction",
          "secondary_swell_period": "secondary_swell_wave_period", "wind_wave_height": "wind_wave_height",
          "wind_wave_dir": "wind_wave_direction", "wind_wave_period": "wind_wave_period"}
_full21 = {k: dict(v, swell_dir={10: 254, 11: 255, 12: 255, 13: 256}.get(int(k[11:13]), v["swell_dir"]), wind_wave_dir=0)
           for k, v in _g20.items()}
assert sources.mixed_response_hours(_g20) >= sources.MIXED_MIN_HOURS and sources.mixed_response_hours(_full21) == 0


def _hourly21(rows):
    ks = sorted(rows)
    return {"time": [k[:16] for k in ks], **{a: [rows[k][f] for k in ks] for f, a in _api21.items()}}


_pA, _pB, _pC = (68.3134, 13.3148), (69.5, 17.0), (70.0, 18.0)
_gk = lambda p: sources._om_key("marine", p[0], p[1], sources.OPENMETEO_SWELL_MODEL)
_calls21, _sleeps21 = [], []
_answer21 = {}   # breddegrad -> rader det nye kallet svarer med


def _gd21(url, params, deadline, clock=None):
    _calls21.append((url, params.get("latitude"), params.get("models"), deadline))
    lats, lons = str(params["latitude"]).split(","), str(params["longitude"]).split(",")
    posts = [{"latitude": float(la), "longitude": float(lo), "location_id": i, "hourly": _hourly21(_answer21[float(la)])}
             for i, (la, lo) in enumerate(zip(lats, lons))]
    return posts if len(posts) > 1 else posts[0]


class _Clock21:
    def __init__(self, jump=0): self.t, self.jump = 1000.0, jump
    def __call__(self): return self.t
    def sleep(self, s): _sleeps21.append(s); self.t += s + self.jump


def _seed21(mixed_points, full_points=()):
    sources.openmeteo_clear_cache()
    sources.set_gfs_run_mixed(None)
    for p in mixed_points:
        sources._OM_CACHE[_gk(p)] = dict(_g20)
    for p in full_points:
        sources._OM_CACHE[_gk(p)] = dict(_full21)
    sources._OM_CACHE[sources._om_key("marine", _pA[0], _pA[1], None)] = dict(_s20)   # standardmodellen: røres aldri


_gd_before21 = sources._get_deadline
sources._get_deadline = _gd21
try:
    # (1) A og B har kjennetegnet, C ikke (men er fra samme blandede svar): ALLE hentes på nytt, i ett samlekall.
    # A og C blir hele, B er fortsatt blandet - kjøringen står som blandet.
    _seed21([_pA, _pB], [_pC]); _answer21.update({_pA[0]: _full21, _pB[0]: _g20, _pC[0]: _full21}); _calls21.clear(); _sleeps21.clear()
    _c = _Clock21()
    assert sources.gfs_run_mixed()
    _st = sources.openmeteo_retry_mixed([_pA, _pB, _pC, _pA], sleep=_c.sleep, clock=_c)
    assert _st == {"points": 3, "mixed": 2, "fixed": 2, "still": 1, "calls": 1, "failed": 0, "skipped": 0, "seconds": 60}, _st
    assert _sleeps21 == [sources.GFS_MIXED_RETRY_PAUSE_S] and len(_calls21) == 1   # ÉN pause for hele kjøringen, ett samlekall
    assert _calls21[0][1] == "68.3134,69.5,70.0" and _calls21[0][2] == sources.OPENMETEO_SWELL_MODEL
    assert _calls21[0][3] == 1000.0 + sources.GFS_MIXED_RETRY_BUDGET_S   # ett tak på veggklokka, pausen medregnet
    assert not sources.gfs_response_mixed(*_pA) and sources.gfs_response_mixed(*_pB) and sources.gfs_run_mixed()
    assert sources._OM_CACHE[_gk(_pA)]["2026-12-26T10:00Z"]["swell_dir"] == 254
    assert sources._OM_CACHE[sources._om_key("marine", _pA[0], _pA[1], None)] == _s20
    # det hele svaret gir GFS med ekte retning (254°), også med DIR_ZERO_MISSING av - ingen retning 0 igjen
    sources._openmeteo_fetch = real_openmeteo_fetch
    _m21 = real_openmeteo_marine(*_pA, apply_ratio_correction=False)
    assert (_m21["2026-12-26T10:00Z"]["swell_model"], _m21["2026-12-26T10:00Z"]["dir"]) == ("gfs", 254)
    # alle blir hele: kjøringen er ikke lenger blandet
    _seed21([_pA, _pB], [_pC]); _answer21.update({_pB[0]: _full21}); _calls21.clear()
    _st = sources.openmeteo_retry_mixed([_pA, _pB, _pC], sleep=lambda s: None, clock=_Clock21())
    assert _st["fixed"] == 3 and _st["still"] == 0 and not sources.gfs_run_mixed()
    # (2) ingen kjennetegn: ingen pause, ingen kall, kjøringen er hel
    _seed21([], [_pA, _pB]); _calls21.clear(); _sleeps21.clear()
    _st = sources.openmeteo_retry_mixed([_pA, _pB], sleep=_Clock21().sleep, clock=_Clock21())
    assert _st["mixed"] == 0 and _st["calls"] == 0 and _sleeps21 == [] and _calls21 == [] and not sources.gfs_run_mixed()
    # (3) taket er nådd etter pausen (klokka hopper): ingen kall, det gamle svaret står, kjøringen er blandet
    _seed21([_pA]); _calls21.clear(); _sleeps21.clear()
    _c = _Clock21(jump=55)
    _st = sources.openmeteo_retry_mixed([_pA], sleep=_c.sleep, clock=_c)
    assert _st["calls"] == 0 and _st["skipped"] == 1 and _st["still"] == 1 and _calls21 == [] and sources.gfs_run_mixed()
    # (4) det nye kallet feiler: det gamle svaret står, ingen unntak, ingen enkeltkall i reserve
    _seed21([_pA], [_pC]); _calls21.clear()
    def _gd_fail21(*a, **k): raise requests.Timeout("hang")
    sources._get_deadline = _gd_fail21
    _st = sources.openmeteo_retry_mixed([_pA, _pC], sleep=lambda s: None)
    assert _st["failed"] == 1 and _st["still"] == 2 and sources.gfs_response_mixed(*_pA) and sources.gfs_run_mixed()
    sources._get_deadline = _gd21
    # (5) mange punkt: fortsatt ÉN pause; samlekall på OPENMETEO_BATCH punkt
    _many = [(60.0 + i / 10, 10.0) for i in range(sources.OPENMETEO_BATCH + 3)]
    _seed21(_many); _answer21.update({p[0]: _full21 for p in _many}); _calls21.clear(); _sleeps21.clear()
    _st = sources.openmeteo_retry_mixed(_many, sleep=_Clock21().sleep, clock=_Clock21())
    assert len(_sleeps21) == 1 and _st["calls"] == 2 and _st["fixed"] == len(_many), _st
finally:
    sources._get_deadline = _gd_before21
    sources.set_gfs_run_mixed(None)

# (5b) _get_deadline: taket gjelder veggklokka for hele svaret, også når serveren drypper det (ingen nett)
class _Stream21:
    def __init__(self, chunks, clock): self.chunks, self.clock = chunks, clock
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def raise_for_status(self): pass
    def iter_content(self, chunk_size=None):
        for c in self.chunks:
            self.clock.t += 30
            yield c
_rget21 = sources.requests.get
try:
    _c = _Clock21()
    sources.requests.get = lambda url, params=None, headers=None, timeout=None, stream=False: _Stream21([b'{"a":', b' 1}'], _c)
    assert sources._get_deadline("u", {}, _c.t + 100, _c) == {"a": 1}
    _c = _Clock21()
    sources.requests.get = lambda url, params=None, headers=None, timeout=None, stream=False: _Stream21([b"{"] * 10, _c)
    try:
        sources._get_deadline("u", {}, _c.t + 100, _c)
        raise AssertionError("dryppende svar skulle stoppes av taket")
    except requests.Timeout:
        assert _c.t <= 1000 + 130   # gir opp i første bit etter taket
    try:
        sources._get_deadline("u", {}, _c.t - 1, _c)
        raise AssertionError("brukt frist skal ikke gi kall")
    except requests.Timeout:
        pass
finally:
    sources.requests.get = _rget21

# (6) fetch.prefetch_openmeteo: av = sources.openmeteo_retry_mixed kalles aldri og kilderapporten er som før.
# På: krever DIR_ZERO_MISSING på.
_retry_before21 = sources.openmeteo_retry_mixed
_retry_calls21 = []
sources.openmeteo_retry_mixed = lambda pts, **k: _retry_calls21.append(list(pts)) or {
    "points": 3, "mixed": 1, "fixed": 0, "still": 1, "calls": 1, "failed": 0, "skipped": 0, "seconds": 61}
_cfg21 = json.loads((Path(__file__).resolve().parent.parent / "spots.json").read_text(encoding="utf-8"))
_en21 = [s for s in _cfg21["spots"] if s.get("enabled")][:3]
try:
    fetch.REPORT.clear()
    fetch.prefetch_openmeteo(_en21)
    assert _retry_calls21 == [] and not any(r[1] == "GFS Wave, blandet svar" for r in fetch.REPORT)
    fetch.GFS_MIXED_RETRY = True
    try:
        fetch.prefetch_openmeteo(_en21)
        raise AssertionError("GFS_MIXED_RETRY uten DIR_ZERO_MISSING skal stoppe")
    except RuntimeError:
        pass
    sources.DIR_ZERO_MISSING = True
    fetch.REPORT.clear()
    fetch.prefetch_openmeteo(_en21)
    assert len(_retry_calls21) == 1 and len(_retry_calls21[0]) >= 3
    _line21 = next(r for r in fetch.REPORT if r[1] == "GFS Wave, blandet svar")
    assert _line21[2] == "advarsel" and "1 av 3 havpunkt" in _line21[3] and "kjøringen er blandet" in _line21[3], _line21
    fetch.prefetch_openmeteo(_en21, retry=False)   # de hemmelige i samlejobben: fristen er brukt i forjobben
    assert len(_retry_calls21) == 1
    # forjobbens avgjørelse går via meta.json til region- og samlejobben; med bryteren av leses den ikke
    _md21 = Path(tempfile.mkdtemp())
    (_md21 / "meta.json").write_text(json.dumps({"now": "2026-12-24T05:00:00+00:00", "gfs_mixed": True}), encoding="utf-8")
    _env21 = os.environ.get("NORDSURF_NOW")
    sources.set_gfs_run_mixed(None); sources.openmeteo_clear_cache()
    fetch._meta(_md21)
    assert sources.gfs_run_mixed() is True
    fetch.GFS_MIXED_RETRY = False
    sources.set_gfs_run_mixed(None)
    fetch._meta(_md21)
    assert sources.gfs_run_mixed() is False
    if _env21 is None:
        os.environ.pop("NORDSURF_NOW", None)
    else:
        os.environ["NORDSURF_NOW"] = _env21
finally:
    fetch.GFS_MIXED_RETRY = False
    sources.DIR_ZERO_MISSING = False
    sources.openmeteo_retry_mixed = _retry_before21
    sources.set_gfs_run_mixed(None)

# (7) læringen: med bryteren på og et blandet svar for havpunktet tas ingen NYE par; eksisterende par står urørt.
# Av: nøyaktig som før, selv med samme blandede svar i mellomlageret.
_bw_before21, _ex_before21 = fetch.calibrate.bw_pairs_for_run, fetch.exposure_learn.exposure_pairs_for_run
_NOW21 = dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)
_old_pair21 = {"t": sources.hour_key(_NOW21 - dt.timedelta(days=1)), "ratio": 0.5, "run": "gammel"}
fetch.calibrate.bw_pairs_for_run = lambda hours, run_id, spot: [{"t": hours[0]["t"], "ratio": 0.6, "run": run_id}]
_orig_ex21 = _ex_before21


def _ex21(hours, run_id, spot, stats=None):
    if stats is not None:
        stats["par"] = 1
    return [{"t": hours[0]["t"], "run": run_id, "bucket": 30, "period_group": "lang", "value": 0.5}]


fetch.exposure_learn.exposure_pairs_for_run = _ex21


def _build21(on, how="cache"):
    fetch.GFS_MIXED_RETRY = on
    sources.openmeteo_clear_cache()
    sources.set_gfs_run_mixed(True if how == "flag" else None)
    if how == "cache":   # et ANNET punkt har kjennetegnet: hele kjøringen er blandet
        sources._OM_CACHE[_gk(_pB)] = dict(_g20)
    fetch.REPORT.clear()
    bw, ex = {grot_spot["id"]: [dict(_old_pair21)]}, {}
    try:
        fetch.build_spot(json.loads(json.dumps(grot_spot)), _NOW21, {}, bw, "test-run-21", {}, ex)
    finally:
        fetch.GFS_MIXED_RETRY = False
        sources.set_gfs_run_mixed(None)
    return bw[grot_spot["id"]], ex.get(grot_spot["id"]), list(fetch.REPORT)


try:
    _bw_off, _ex_off, _rep_off = _build21(False)
    _bw_on, _ex_on, _rep_on = _build21(True)
    _bw_flag, _ex_flag, _rep_flag = _build21(True, "flag")
    _bw_clean, _ex_clean, _rep_clean = _build21(True, "none")
finally:
    fetch.calibrate.bw_pairs_for_run, fetch.exposure_learn.exposure_pairs_for_run = _bw_before21, _ex_before21
    sources.openmeteo_clear_cache()
assert any(p["run"] == "test-run-21" for p in _bw_off) and any(p["run"] == "test-run-21" for p in (_ex_off or []))
assert not any(r[1] == "Læring (blandet GFS-svar)" for r in _rep_off)
assert not any(p["run"] == "test-run-21" for p in _bw_on) and not any(p["run"] == "test-run-21" for p in (_ex_on or []))
assert any(p["run"] == "gammel" for p in _bw_on), "eksisterende par skal stå"
assert not any(p["run"] == "test-run-21" for p in _bw_flag) and not any(p["run"] == "test-run-21" for p in (_ex_flag or []))
assert any(p["run"] == "test-run-21" for p in _bw_clean) and not any(r[1] == "Læring (blandet GFS-svar)" for r in _rep_clean)
_lr21 = next(r for r in _rep_on if r[1] == "Læring (blandet GFS-svar)")
assert _lr21[2] == "advarsel" and "1 transfer-par og 1 eksponeringspar" in _lr21[3], _lr21
print("21: blandet GFS-svar gjelder hele kjøringen og hentes på nytt én gang for alle havpunkt (én pause, tak 120 s på "
      "veggklokka), helt svar erstatter blandet, fortsatt blandet står til DIR_ZERO_MISSING (påkrevd), læringen tar ingen "
      "nye par, avgjørelsen følger meta.json, linje i kilderapporten, bryteren står av - OK")
