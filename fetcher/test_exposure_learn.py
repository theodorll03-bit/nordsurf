"""Tester Del B (eksponering lært fra BarentsWatch). Kjør: python fetcher/test_exposure_learn.py"""
import datetime as dt

from exposure_learn import (
    bucket_of, period_group, exposure_pairs_for_run, merge_pairs,
    learned_bucket_value, geometric_reference_buckets, normalize_period_group,
    bucket_pair_counts, blend_curve, override_removal_suggestions, MIN_PAIRS_PER_BUCKET,
)

# 1: bucket_of()
assert bucket_of(0) == 0
assert bucket_of(9) == 0
assert bucket_of(10) == 1
assert bucket_of(359) == 35
assert bucket_of(300) == 30
print("1: bucket_of(0/9/10/359/300)", bucket_of(0), bucket_of(9), bucket_of(10), bucket_of(359), bucket_of(300))

# 2: period_group()
assert period_group(9.9) == "kort"
assert period_group(10.0) == "lang"
assert period_group(15) == "lang"
assert period_group(None) is None
print("2: period_group(9.9/10/15/None)", period_group(9.9), period_group(10.0), period_group(15), period_group(None))

# 3: exposure_pairs_for_run() - filtrering
base_hour = {"t": "2026-09-27T00:00Z", "height_source": "barentswatch", "bw_interpolated": False,
             "sources_disagree": False, "swell_offshore": 2.0, "swell_share": 0.9,
             "dir_offshore": 295, "bw_height": 1.0, "period": 12}

def mk(**over):
    return {**base_hour, **over}

# Fiktiv spot, egen geometri (ikke fra spots.json/exposure_baseline.json -
# denne fila skal være selvforsynt og rask). 330-349 er NÆR (1 km) OG BRED
# (5 km på tvers) - samme slags hindring som Farstadsanden/Nordneset (se
# STATUS.md), de andre gradene er åpne (rå eksponering 1,0, aldri blokkert).
NEAR_WIDE = range(330, 350)
spot_fx = {
    "swell_window": [284, 326],
    "exposure_raw": [0.0 if d in NEAR_WIDE else 1.0 for d in range(360)],
    "exposure_distance_km": [1.0 if d in NEAR_WIDE else None for d in range(360)],
    "exposure_width_km": [5.0 if d in NEAR_WIDE else None for d in range(360)],
}

p_ok = exposure_pairs_for_run([mk()], "run1", spot_fx)
assert len(p_ok) == 1
assert p_ok[0]["bucket"] == bucket_of(295) and p_ok[0]["period_group"] == "lang"
assert p_ok[0]["ratio"] == round(1.0 * 0.9 / 2.0, 4)

assert exposure_pairs_for_run([mk(height_source="svell_ute")], "r", spot_fx) == []
assert exposure_pairs_for_run([mk(bw_interpolated=True)], "r", spot_fx) == []
assert exposure_pairs_for_run([mk(sources_disagree=True)], "r", spot_fx) == []
assert exposure_pairs_for_run([mk(swell_offshore=0.4)], "r", spot_fx) == []
assert exposure_pairs_for_run([mk(swell_share=0.6)], "r", spot_fx) == []
assert exposure_pairs_for_run([mk(period=None)], "r", spot_fx) == []
assert exposure_pairs_for_run([mk(dir_offshore=None)], "r", spot_fx) == []
print("3: exposure_pairs_for_run() filtrering ok, 1 gyldig par av 8 varianter")

# 3b: 06.10.2026, Theodors rettelse (Farstadsanden/Nordneset) - svell ute fra
# en retning med en nær, BRED hindring skal IKKE bli et kalibreringspar,
# selv om BarentsWatch (her simulert av bw_height/swell_share som om alt var
# normalt) viser en vanlig, troverdig-seende høyde. Uten denne sjekken ville
# bøtte 33-34 (330-349) lært en falskt høy eksponering fra akkurat en slik
# modellsvikt hos BarentsWatch.
assert exposure_pairs_for_run([mk(dir_offshore=338)], "r", spot_fx) == []
# Kontroll: samme spot, en retning UTENFOR den smale/brede hindringen (295,
# brukt i p_ok over) blokkeres fortsatt ikke - sjekken er per retning, ikke
# en sperre for hele spoten.
assert len(exposure_pairs_for_run([mk(dir_offshore=295)], "r", spot_fx)) == 1
# 14.10.2026 (Theodor, punkt 4): utelatelsen telles, så den synes i kilderapporten
st3 = {}
assert len(exposure_pairs_for_run([mk(dir_offshore=338), mk(dir_offshore=295), mk(dir_offshore=338, swell_offshore=0.2)], "r", spot_fx, stats=st3)) == 1
assert st3 == {"naer_hindring": 1, "lite_svell": 1, "par": 1}, st3
print("3b: exposure_pairs_for_run() utelater par fra en nær, bred hindring (Nordneset-saken) - og teller dem (stats)")

# 4: merge_pairs() - dedup og 120-dagers grense
now = dt.datetime(2026, 9, 27, tzinfo=dt.timezone.utc)
old_pair = {"t": "2026-01-01T00:00Z", "bucket": 0, "period_group": "lang", "ratio": 0.5, "run": "old"}
existing = [old_pair, {"t": "2026-09-26T00:00Z", "bucket": 1, "period_group": "lang", "ratio": 0.4, "run": "r0"}]
new = [{"t": "2026-09-26T00:00Z", "bucket": 1, "period_group": "lang", "ratio": 0.6, "run": "r1"},
       {"t": "2026-09-27T00:00Z", "bucket": 2, "period_group": "lang", "ratio": 0.7, "run": "r1"}]
merged = merge_pairs(existing, new, now)
assert old_pair not in merged  # over 120 dager gammel
assert len(merged) == 2
assert next(p for p in merged if p["t"] == "2026-09-26T00:00Z")["ratio"] == 0.6  # nyeste kjøring vinner
print("4: merge_pairs() dedup + 120-dagers grense ok,", len(merged), "par igjen")

# 5: learned_bucket_value() - minst 6 par over minst 2 døgn
few = [{"t": f"2026-09-2{i}T00:00Z", "ratio": 0.5} for i in range(3)]
assert learned_bucket_value(few) is None
same_day = [{"t": "2026-09-20T0" + str(i) + ":00Z", "ratio": 0.5} for i in range(6)]
assert learned_bucket_value(same_day) is None  # nok par, men bare 1 døgn
enough = [{"t": "2026-09-20T00:00Z", "ratio": 0.4}, {"t": "2026-09-20T03:00Z", "ratio": 0.5},
          {"t": "2026-09-21T00:00Z", "ratio": 0.6}, {"t": "2026-09-21T03:00Z", "ratio": 0.5},
          {"t": "2026-09-22T00:00Z", "ratio": 0.5}, {"t": "2026-09-22T03:00Z", "ratio": 0.7}]
assert learned_bucket_value(enough) == 0.5
print("5: learned_bucket_value() for få par / 1 døgn / nok -", learned_bucket_value(few), learned_bucket_value(same_day), learned_bucket_value(enough))

# 6: geometric_reference_buckets()
geo = [1.0] * 360
geo[45] = 0.5  # ødelegger bøtte 4 (40-49)
refs = geometric_reference_buckets(geo)
assert 4 not in refs
assert 3 in refs and 5 in refs
assert len(refs) == 35
print("6: geometric_reference_buckets() ekskluderer bøtte 4, beholder 35 av 36")

# 7: normalize_period_group() - full normalisering, ingen låning nødvendig
geo_open = [1.0] * 360
for i in range(100, 110):
    geo_open[i] = 0.0  # bøtte 10 er IKKE geometrisk åpen - skal ikke telle som referanse,
                        # selv om den også får en lært verdi (læres for alle bøtter med nok par)
pairs_lang = []
for b in (0, 1, 2):  # 3 referansebøtter, transfer skal bli medianen av disse (0,6)
    for i in range(MIN_PAIRS_PER_BUCKET):
        day = 20 + i % 3
        pairs_lang.append({"t": f"2026-09-{day:02d}T0{i}:00Z", "bucket": b, "period_group": "lang", "ratio": 0.6})
for i in range(MIN_PAIRS_PER_BUCKET):  # bøtte 10: lavere forhold - skal bli lært eksponering < 1
    day = 20 + i % 3
    pairs_lang.append({"t": f"2026-09-{day:02d}T1{i}:00Z", "bucket": 10, "period_group": "lang", "ratio": 0.3})

learned_lang, transfer_lang, ref_lang = normalize_period_group(pairs_lang, "lang", geo_open)
assert transfer_lang == 0.6
assert ref_lang == {0, 1, 2}
assert abs(learned_lang[10] - 0.5) < 1e-9  # 0.3 / 0.6
assert abs(learned_lang[0] - 1.0) < 1e-9   # 0.6 / 0.6
print("7: normalize_period_group() 'lang', transfer", transfer_lang, "learned[10]", learned_lang[10])

# 7b: for få referansebøtter og ingen å låne fra -> ingen normalisering
learned_none, transfer_none, ref_none = normalize_period_group(pairs_lang[:MIN_PAIRS_PER_BUCKET], "lang", geo_open)
assert transfer_none is None and learned_none == {} and ref_none == set()
print("7b: normalize_period_group() med bare 1 referansebøtte -> ingen normalisering")

# 8: 'kort' låner fra 'lang' når den mangler egne referansebøtter
pairs_kort = []
for i in range(MIN_PAIRS_PER_BUCKET):  # bare 1 bøtte lært i 'kort' - ikke nok til egen normalisering
    day = 20 + i % 3
    pairs_kort.append({"t": f"2026-09-{day:02d}T2{i}:00Z", "bucket": 20, "period_group": "kort", "ratio": 0.45})
learned_kort, transfer_kort, ref_kort = normalize_period_group(pairs_kort, "kort", geo_open,
                                                                borrow_from=(learned_lang, transfer_lang, ref_lang))
assert transfer_kort == transfer_lang  # lånt fra lang
assert ref_kort == ref_lang
assert abs(learned_kort[20] - 0.75) < 1e-9  # 0.45 / 0.6
print("8: 'kort' låner transfer/referanse fra 'lang' - transfer", transfer_kort, "learned[20]", learned_kort[20])

# 8b: 'kort' med for lite EGET og INGEN å låne fra -> ingen normalisering
learned_kort_alone, transfer_kort_alone, _ = normalize_period_group(pairs_kort, "kort", geo_open)
assert transfer_kort_alone is None and learned_kort_alone == {}
print("8b: 'kort' uten nok egne bøtter og ingen borrow_from -> ingen normalisering")

# 8c: bucket_pair_counts()
counts_lang = bucket_pair_counts(pairs_lang, "lang")
assert counts_lang[0] == MIN_PAIRS_PER_BUCKET and counts_lang[10] == MIN_PAIRS_PER_BUCKET
assert 20 not in counts_lang  # bøtte 20 har bare 'kort'-par
print("8c: bucket_pair_counts()", counts_lang)

# 9: blend_curve() - 0 par gir ren geometri, mange par nærmer seg lært verdi
geo_curve = [1.0] * 360
learned_bucket = {5: 0.2}
no_pairs = blend_curve(learned_bucket, geo_curve, {})
assert no_pairs[55] == 1.0  # bøtte 5 = grader 50-59, ingen par -> uendret geometri
many_pairs = blend_curve(learned_bucket, geo_curve, {5: 990})  # vekt = 990/1000 = 0.99
assert abs(many_pairs[55] - (0.99 * 0.2 + 0.01 * 1.0)) < 1e-9
few_pairs = blend_curve(learned_bucket, geo_curve, {5: 6})  # vekt = 6/16 = 0.375
assert abs(few_pairs[55] - (0.375 * 0.2 + 0.625 * 1.0)) < 1e-9
print("9: blend_curve() 0/6/990 par ->", no_pairs[55], round(few_pairs[55], 3), round(many_pairs[55], 3))

# 10: override_removal_suggestions()
overrides = [{"from": 311, "to": 330, "max": 0.2}]
# bøtte 31 (310-319) og 32 (320-329) dekker sektoren - lært under taket i bøtte 32
learned_short_ov = {}
learned_long_ov = {32: 0.1}
sugg = override_removal_suggestions(overrides, learned_short_ov, learned_long_ov)
assert len(sugg) == 1 and sugg[0]["learned_max"] == 0.1
# ingen lært verdi i sektoren -> ikke noe forslag
assert override_removal_suggestions(overrides, {}, {}) == []
# lært verdi OVER taket -> ikke noe forslag (overriden trengs fortsatt)
assert override_removal_suggestions(overrides, {}, {32: 0.5}) == []
print("10: override_removal_suggestions() foreslår fjerning bare når lært < tak,", sugg)

# 11: exposure_baseline.py (det geometriske utgangspunktet, del C) - de rene regnefunksjonene, uten kartdata.
# Modulen importerer basemap og shapely øverst (tunge, ikke i CI), så de byttes ut med tomme stubber her. Land er en
# falsk «prepared geometry» med contains(Point(lon, lat)), og Point er bare (x, y). Gjennomgangen 24.12.2026 funn 6.
import math as _m11
import sys as _sys11
import types as _types11
_stubs11 = {"mpl_toolkits": {}, "mpl_toolkits.basemap": {"Basemap": None}, "shapely": {},
            "shapely.geometry": {"Polygon": None, "Point": None}, "shapely.ops": {"unary_union": None},
            "shapely.prepared": {"prep": None}}
try:   # ekte basemap/shapely finnes lokalt hos noen; da brukes de til importen (men ikke i testen, se eb.Point under)
    import mpl_toolkits.basemap, shapely.geometry, shapely.ops, shapely.prepared  # noqa: E401,F401
except ImportError:
    for _name11, _attrs11 in _stubs11.items():
        if _name11 not in _sys11.modules:   # bare det som mangler byttes ut; det som finnes, brukes
            _sys11.modules[_name11] = _types11.ModuleType(_name11)
            for _k11, _v11 in _attrs11.items():
                setattr(_sys11.modules[_name11], _k11, _v11)
import exposure_baseline as eb  # noqa: E402
eb.Point = lambda x, y: (x, y)   # også når ekte shapely finnes lokalt: testen bruker bare den falske landmassen


class _Land11:
    """Land der pred(lat, lon) er sann."""
    def __init__(self, pred):
        self.pred = pred

    def contains(self, p):
        return self.pred(p[1], p[0])


LAT11, LON11 = 69.0, 18.0
# 11a pt(): 110,57 km mot nord er én breddegrad; mot øst er lengdegraden kortere med cos(breddegrad)
assert all(abs(a - b) < 1e-9 for a, b in zip(eb.pt(LAT11, LON11, 0, 110.57), (LAT11 + 1, LON11)))
_la11, _lo11 = eb.pt(LAT11, LON11, 90, 10.0)
assert abs(_la11 - LAT11) < 1e-9 and abs(_lo11 - (LON11 + 10.0 / (111.32 * _m11.cos(_m11.radians(LAT11))))) < 1e-9
# 11b first_land_distance(): land 5 km nord for spoten -> treff ved 5 km (0,5 km steg); åpent hav sørover -> None
# (ingen hindring, ALDRI 0); spoten midt inne i land (ikke vann innen COAST_FUZZ) -> 0,0 (blokkert fra start)
_north11 = _Land11(lambda la, lo: la > LAT11 + 5.0 / 110.57)
assert abs(eb.first_land_distance(_north11, LAT11, LON11, 0) - 5.0) <= eb.STEP + 1e-9
assert eb.first_land_distance(_north11, LAT11, LON11, 180) is None
assert eb.first_land_distance(_Land11(lambda la, lo: True), LAT11, LON11, 0) == 0.0
# stranda selv (land de første 0,1 km) hoppes over innen kysttoleransen, hindringen 5 km ut finnes fortsatt
_beach11 = _Land11(lambda la, lo: la < LAT11 + 0.1 / 110.57 or la > LAT11 + 5.0 / 110.57)
_d11 = eb.first_land_distance(_beach11, LAT11, LON11, 0)
assert _d11 is not None and abs(_d11 - 5.0) <= eb.STEP + 1e-9, _d11
# 11c obstacle_width_deg(): nabogradene som treffer land på omtrent samme avstand (WIDTH_TOL 2 km), også rundt 0/360
_hits11 = [None] * 360
for _b11 in range(10, 20):
    _hits11[_b11] = 5.0
_hits11[20] = 8.0   # 3 km lenger ut: en annen hindring, ikke med i bredden
assert eb.obstacle_width_deg(_hits11, 15) == 10 and eb.obstacle_width_deg(_hits11, 10) == 10
_hits11w = [None] * 360
for _b11 in list(range(355, 360)) + list(range(0, 5)):
    _hits11w[_b11] = 3.0 + (0.1 if _b11 % 2 else 0.0)
assert eb.obstacle_width_deg(_hits11w, 0) == 10
# «blokkert fra start» (0,0, stranda eller neset selv) er ingen del av hindringen: tas den med, kan en nær hindring se
# bred ut og sperre bw_confirms feilaktig (fysikk-kontrolløren 24.12.2026)
# (treffet må ligge under WIDTH_TOL fra land, ellers stopper avstandskravet alene: 1,5 km her)
_hits11b = [None] * 360
for _b11 in range(10, 20):
    _hits11b[_b11] = 1.5
for _b11 in range(0, 10):
    _hits11b[_b11] = 0.0
assert eb.obstacle_width_deg(_hits11b, 15) == 10
# WIDTH_TOL 2 km: 7,0 km ved et treff på 5,0 er samme hindring, 7,1 km er ikke
assert eb.WIDTH_TOL == 2.0
_hits11t = list(_hits11)
_hits11t[20] = 7.0
assert eb.obstacle_width_deg(_hits11t, 15) == 11
_hits11t[20] = 7.1
assert eb.obstacle_width_deg(_hits11t, 15) == 10
# 11d shadow_exposure(): åpent = 1,0; blokkert fra start = 0,0 med avstand 0,0 (ikke None); ellers skyggelengden
# L = W^2 / lambda (lambda 0,225 km, ca. 12 s svell): spoten innenfor L står i dyp skygge (0), utenfor 1 - L/avstand
assert eb.WAVELENGTH == 0.225 and abs(9.81 * 12 ** 2 / (2 * _m11.pi) / 1000 - eb.WAVELENGTH) < 0.001
assert eb.shadow_exposure(_hits11, 100) == (1.0, None, None, None)
_hits11z = [None] * 360
_hits11z[50] = 0.0
assert eb.shadow_exposure(_hits11z, 50) == (0.0, 0.0, None, None)
# nær og bred (60 grader på 2 km, som et nes): W = 2,09 km, L = 19,5 km > 2 km -> dyp skygge
_hits11n = [None] * 360
for _b11 in range(300, 360):
    _hits11n[_b11] = 2.0
_raw11, _dist11, _w11, _L11 = eb.shadow_exposure(_hits11n, 330)
assert _raw11 == 0.0 and _dist11 == 2.0 and abs(_w11 - _m11.radians(60) * 2.0) < 1e-9 and abs(_L11 - _w11 ** 2 / 0.225) < 1e-9
# langt og smalt (ett skjær, 1 grad på 20 km): W = 0,35 km, L = 0,54 km -> nesten åpent, 1 - L/20
_hits11s = [None] * 360
_hits11s[200] = 20.0
_raw11, _, _w11, _L11 = eb.shadow_exposure(_hits11s, 200)
assert abs(_raw11 - (1 - (_m11.radians(1) * 20) ** 2 / 0.225 / 20)) < 1e-9 and 0.97 < _raw11 < 0.98, _raw11
# 11e gaussian_smooth(): bevarer et jevnt felt og summen, er symmetrisk, og går rundt 0/360 (sirkulært)
assert all(abs(v - 0.4) < 1e-12 for v in eb.gaussian_smooth([0.4] * 360))
_spike11 = [0.0] * 360
_spike11[0] = 1.0
_sm11 = eb.gaussian_smooth(_spike11)
assert abs(sum(_sm11) - 1.0) < 1e-9 and max(_sm11) == _sm11[0] and all(abs(_sm11[k] - _sm11[-k]) < 1e-12 for k in range(1, 40))
assert _sm11[359] > 0 and _sm11[1] == _sm11[359] and _sm11[180] == 0.0
# en hard kant (0 til 1 ved 180 grader) gir omtrent halvparten på kanten, ikke et sprang
_step11 = eb.gaussian_smooth([0.0] * 180 + [1.0] * 180)
assert 0.45 <= _step11[180] <= 0.55 and _step11[150] < 0.01 and _step11[210] > 0.99, (_step11[150], _step11[180], _step11[210])
# 11f build_spot_baseline(): samme felt som data/exposure_baseline.json, avstand 0,0 lagres som 0,0 (ikke None),
# åpent hav som None, og sjekksummen er exposure.spot_checksum(spot)
from exposure import spot_checksum as _cs11  # noqa: E402
_orig11 = eb.build_land
eb.build_land = lambda la, lo: _Land11(lambda a, o: a > LAT11 + 5.0 / 110.57)
try:
    _spot11 = {"spot": {"lat": LAT11, "lon": LON11}, "swell_window": [180, 300], "facing": 240}
    _bl11 = eb.build_spot_baseline(_spot11)
finally:
    eb.build_land = _orig11
assert set(_bl11) == {"checksum", "raw", "smoothed", "distance_km", "width_km"} and _bl11["checksum"] == _cs11(_spot11)
assert all(len(_bl11[k]) == 360 for k in ("raw", "smoothed", "distance_km", "width_km"))
assert _bl11["raw"][180] == 1.0 and _bl11["distance_km"][180] is None and _bl11["width_km"][180] is None
assert _bl11["distance_km"][0] is not None and abs(_bl11["distance_km"][0] - 5.0) <= eb.STEP and _bl11["raw"][0] == 0.0
assert all(0.0 <= v <= 1.0 for v in _bl11["raw"] + _bl11["smoothed"])
print("11: exposure_baseline - pt, first_land_distance (None = åpent, 0,0 = blokkert fra start), bredde på tvers, "
      "skyggelengde W²/λ (nær og bred: skygge, langt og smalt: nesten åpent), sirkulær glatting - OK")

print("Alle tester ok")
