"""Henter varsel for alle spots og skriver docs/data/forecast.json.

Kjør lokalt:  python fetcher/fetch.py
Kjøres automatisk hver tredje time kl. 03:17-21:17 UTC av GitHub Actions (forecast.yml; ikke kl. 00:17 - fotavtrykk 10.11.2026).
"""

import os
import json
import math
import datetime as dt
from pathlib import Path

import sources
import calibrate
import exposure_learn
import notify
import sun
import tide as tidemod
import longrange
from exposure import spot_checksum
from rating import (angle_diff, directness, rate, swell_share, bw_period_factor, bw_period_factor_for,
                     SURF_FACTOR_DEFAULT, SURF_FACTOR_MIN, SURF_FACTOR_MAX)

ROOT = Path(__file__).resolve().parent.parent
SPOTS = ROOT / "spots.json"
OUT = ROOT / "docs" / "data" / "forecast.json"
BW_CALIB = ROOT / "data" / "bw_calibration.json"
EXPOSURE_BASELINE = ROOT / "data" / "exposure_baseline.json"
EXPOSURE_LEARNED = ROOT / "data" / "exposure.json"
# 06.10.2026, ROADMAP oppgave B: 16 døgn (var 5), men stopper fortsatt ved
# kortest tilgjengelige kilde. Dag 8-16 lagres hver 6. time, se longrange.py.
HOURS_AHEAD_MAX = longrange.HOURS
ARCHIVE_DIR = longrange.ARCHIVE_DIR   # overstyres av test_pipeline.py (tmp)
LEDGER = longrange.LEDGER
# 06.10.2026, Theodors rettelse (manglende svelldata ble tolket som 0, se
# CLAUDE.md og STATUS.md): forsiktig anslått svellandel for en time der
# sources.openmeteo_marine() måtte bruke totalhøyden som reserve (ingen
# kilde har et ekte, utskilt svellfelt) - IKKE beregnet, et bevisst
# forsiktig Theodor-tall (se build_spot()).
SWELL_SHARE_FALLBACK_ESTIMATE = 0.6
REPORT = []  # kilderapport, vises i Actions
# Del B i SKYGGEMODUS (Theodor 14.10.2026): eksponeringen lært fra BarentsWatch-
# par (data/exposure.json - lagres i git fra 14.10.2026, før det startet hver
# kjøring tom) regnes ut hver kjøring og vises i kilderapporten og Logger-fanen,
# men kobles IKKE inn i ratingen før testlaben (variant laert_eksponering) viser
# at den treffer observasjonene minst like godt som i dag, og de viktigste
# retningene per spot har nok par - krever Theodors ja (ROADMAP oppgave O,
# CLAUDE.md). Gjelder både den lærte kurven og transferen normaliseringen gir
# (transfer_source «eksponering»). Testlabens grunnlinje følger denne bryteren.
EXPOSURE_LEARNED_IN_RATING = False
# S89 d (svar.md 14.12.2026 kl. 22.35, R1): ekstra BarentsWatch-punkter på 15 og 20 m dyp rett ut fra
# Unstads facing (294,8°), bare LOGGING, så S89 (flytte punktet?) kan avgjøres med en tidsserie. AV som
# standard. Påvirker ALDRI ratingen, kalibreringen, docs/ eller forecast.json: tallene skrives bare til
# data/bw_deep_points/<kjøring>.json (ikke publisert). Koordinatene er snittpunktene i
# data/bw_point_search/result.json (BarentsWatch hadde tall i 18 av 18 timer 15.-17.10.2026); dybden er
# Kartverkets loddskudd (IDW), se privat/kontor/observasjoner/dybde-unstad-punkt-2026-12-13.md.
# Koster to BarentsWatch-kall per kjøring (tools/kallregnskap.py teller dem når bryteren er på).
# PÅ fra 18.12.2026 (S99 a, svar 15.12 kl. 07.40 og 18.12 kl. 12.10: slås på etter at PR 80 er flettet).
BW_DEEP_POINTS_LOG = True
BW_DEEP_POINTS = {
    "unstad": {
        "15m": {"lat": 68.273009, "lon": 13.55876, "dybde_m": 15.0, "m_fra_spot": 1000},
        "20m": {"lat": 68.274147, "lon": 13.552152, "dybde_m": 20.3, "m_fra_spot": 1300},
    },
}
BW_DEEP_DIR = ROOT / "data" / "bw_deep_points"   # overstyres av test_pipeline.py (tmp)
BW_DEEP_KEY = "_bw_deep_log"   # sidekanal i spot-dicten fra build_spot() til finish(), fjernes før forecast.json
EXPOSURE_REPORT = []  # del B per spot: lært vs geometri per retning, med antall par (kilderapporten)
# Advarsler om at retningskonvensjonen mot BarentsWatch kan ha blitt feil
# igjen (se build_spot()) - vises ØVERST i kilderapporten, ikke i selve
# tabellen, og endrer aldri ratingen automatisk.
CONVENTION_WARNINGS = []
# 27.09.2026, Theodors rettelse (Unstad for lav - se STATUS.md): fornufts-
# sjekk mot at BarentsWatch-justeringen (svellandel/periode/retning) trekker
# for hardt ned - se low_adjustment_warning(). Samme plassering/prinsipp som
# CONVENTION_WARNINGS over.
LOW_ADJUSTMENT_WARNINGS = []
# 05.10.2026, Theodors rettelse (Farstadsanden - se STATUS.md): sikring mot
# at et BarentsWatch-punkt ligger i le - se bw_point_in_lee_warning().
BW_LEE_WARNINGS = []


def pick(*vals):
    return next((v for v in vals if v is not None), None)


def _hours_available(source_dict, now):
    """Timer fra now til siste tilgjengelige tidspunkt i kilden. 0 hvis tom."""
    if not source_dict:
        return 0
    last = sources.parse_iso(max(source_dict))
    return max(0, int((last - now).total_seconds() // 3600) + 1)


def _timestep_summary(raw, now):
    """27.09.2026: horisont og hvor tidssteget mellom påfølgende tidspunkter
    endrer seg for en RÅ kildedict (før evt. interpolering) - til
    kilderapporten, se ROADMAP ("vinden forsvinner fra onsdag kl. 12").
    met.no sitt Locationforecast (vind) går fra time- til 6-timerssteg etter
    ca. 51 timer (live sjekket 27.09.2026) - Oceanforecast og Open-Meteo
    Marine har IKKE samme problem, bekreftet her ved at de ikke viser noen
    endring. Returnerer (horisont_timer, tekst)."""
    if not raw:
        return 0, "ingen data"
    times = sorted(raw)
    last = sources.parse_iso(times[-1])
    horizon = max(0, int((last - now).total_seconds() // 3600) + 1)
    parsed = [sources.parse_iso(t) for t in times]
    prev_gap = None
    for a, b in zip(parsed, parsed[1:]):
        gap = round((b - a).total_seconds() / 3600)
        if prev_gap is not None and gap != prev_gap:
            return horizon, f"tidssteg endres fra {prev_gap}t til {gap}t ved {sources.hour_key(a)}"
        prev_gap = gap
    return horizon, "jevnt tidssteg hele horisonten"


def resolve_exposure(spot, exposure_data, name):
    """Glattet OG rå eksponering (del C) for spoten, hvis den finnes og
    sjekksummen stemmer med spots.json sitt NÅVÆRENDE innhold - ellers
    (None, None) (rating.py sine exposure()/raw_exposure_zero() faller da
    tilbake til directness()/vindu-grensa). Rådataene brukes til å avgjøre
    NÅR reservemodellen skal dempe Hb en ekstra gang (se rating.py sin
    raw_exposure_zero(), Theodors rettelse 27.09.2026 tredje runde).
    Returnerer (smoothed_eller_None, raw_eller_None, advarsel_eller_None)."""
    entry = exposure_data.get(spot["id"])
    if entry is None:
        return None, None, (f"{name}: ingen eksponeringsdata bygget ennå (kjør fetcher/exposure_baseline.py "
                             f"manuelt) - bruker vindu og skyggekurve som reserve")
    if entry.get("checksum") != spot_checksum(spot):
        return None, None, (f"{name}: eksponeringens sjekksum stemmer ikke med spots.json - facing, "
                             f"svellvindu eller koordinater er endret siden siste kjøring av "
                             f"fetcher/exposure_baseline.py. Bruker vindu og skyggekurve som reserve")
    return entry["smoothed"], entry["raw"], None


def resolve_obstacle_geometry(spot, exposure_data):
    """06.10.2026, Theodors rettelse (Farstadsanden 337 grader, Nordneset -
    se STATUS.md): avstand OG bredde (km) til nærmeste hindring per grad,
    samme sjekksum-vern som resolve_exposure() - men ALDRI en advarsel i
    kilderapporten for seg selv (resolve_exposure() sitt kall varsler
    allerede om sjekksum-avvik). (None, None) (ingen blokkering mulig, samme
    trygge retning som blocked_by_near_obstacle() sin egen fallback) hvis
    eksponeringsdata mangler, sjekksummen ikke stemmer, eller fila er fra
    FØR distance_km/width_km fantes (eldre exposure_baseline.json)."""
    entry = exposure_data.get(spot["id"])
    if entry is None or entry.get("checksum") != spot_checksum(spot):
        return None, None
    return entry.get("distance_km"), entry.get("width_km")


def sanitize_hour_fields(hour):
    """06.10.2026, Theodors rettelse (HASTER-funn, Unstad 14 dager frem
    viste "Flatt, svell 0,0 m fra 0 grader, periode 0 s" - manglende data
    var tolket som 0 hele veien, se CLAUDE.md sin nye grunnregel). To
    uavhengige opprensker, begge FØR rate() kalles (slik at både ratingen
    OG breakdown-teksten får de riktige, sanerte tallene - ikke bare
    visningen etterpå):

    1. Svell ute markert `swell_model=="total_fallback"` (se
       sources.openmeteo_marine()) har fått `swell_offshore` satt til
       TOTALHØYDEN (reserve, ingen kilde hadde et ekte, utskilt svellfelt) -
       dempes her med SWELL_SHARE_FALLBACK_ESTIMATE, et forsiktig ANSLAG
       (ikke beregnet - vi vet bokstavelig talt ikke den ekte svellandelen
       for timen).
    2. Kast kan fysisk ikke være lavere enn middelvinden - settes til None
       for å unngå å vise en selvmotsigende kombinasjon ("16 m/s med kast
       3"). rating.effective_wind() ignorerer allerede kast under
       middelvinden (kun gust>speed gir et tillegg), så dette endrer ALDRI
       ratingen - bare visningen og breakdown-teksten ("mangler kast, vis
       bare vind", se CLAUDE.md).

    Muterer `hour` i stedet (kalt rett før rate(), samme mønster som resten
    av build_spot()). Returnerer True hvis kast ble nullstilt (til
    fornuftssjekken i kilderapporten sin telling), ellers False."""
    if hour.get("swell_model") == "total_fallback" and hour.get("swell_offshore") is not None:
        hour["swell_offshore"] *= SWELL_SHARE_FALLBACK_ESTIMATE
    gust, wind_speed = hour.get("gust"), hour.get("wind_speed")
    if gust is not None and wind_speed is not None and gust < wind_speed:
        hour["gust"] = None
        return True
    return False


def convention_warning(hours, spot, name):
    """Sikring på SPOTNIVÅ mot at BarentsWatch-retningskonvensjonen
    ("mot"->"fra", +180 i sources.py) skulle bli feil igjen: blant timene
    med ekte svell ute mot vinduet (swell_offshore over 0,5 m OG directness
    over 0,5 - "eksponering", se rating.directness), sjekk hvor mange som
    har BarentsWatch-retning over 150 grader fra facing (går ut fra land,
    se rating.spot_direction_factor). Mer enn halvparten: en fungerende
    konvensjon skal ikke gi det mønsteret når det samtidig ER ekte svell på
    vei inn - returner en varselstekst. Endrer ALDRI ratingen selv."""
    relevant = [
        h for h in hours
        if h.get("swell_offshore") is not None and h["swell_offshore"] > 0.5
        and directness(h.get("dir_offshore"), spot) > 0.5
        and h.get("bw_dir") is not None
    ]
    offshore = [h for h in relevant if h.get("spot_direction_diff") is not None
                and h["spot_direction_diff"] > 150]
    if relevant and len(offshore) > len(relevant) / 2:
        return (f"Mulig feil i BarentsWatch-retningskonvensjonen for {name}: "
                f"{len(offshore)} av {len(relevant)} timer med ekte svell ute mot vinduet "
                f"har BarentsWatch-retning over 150 grader fra facing ved spoten. "
                f"Ratingen er ikke endret automatisk.")
    return None


BW_PLAUSIBILITY_WIND_MIN = 10.0  # m/s
BW_PLAUSIBILITY_SHARE_MAX = 0.3  # svellandel
BW_PLAUSIBILITY_DEG = 60  # grader fra vindretningen


def bw_direction_plausible(hour):
    """27.09.2026: permanent plausibilitetssjekk (se ROADMAP og STATUS.md,
    "test source/fileSource-hypotesen med data" - hypotesen om at ulike
    BarentsWatch-kilder/filer kan bruke ulik retningskonvensjon ble tidligere
    avvist på resonnement alene, aldri testet mot ekte data).

    I timer med sterk vind (10 m/s+) og lav svellandel (under 30 %) er sjøen
    ved punktet stort sett vindsjø - da BØR BarentsWatch-retningen ("fra")
    ligge innenfor ca 60 grader av vindretningen (vindsjø følger vinden).
    Sjekker BÅDE med (bw_dir, dagens konverterte "fra") og uten (bw_dir_raw,
    rått "mot" fra API-et) omregningen - stemmer én konsekvent og den andre
    ikke, er det et konkret tegn på at konvensjonen varierer med kilden.

    Krever en ekte BarentsWatch-retning for timen (bw_dir ikke None) - ellers
    ville reservemodell-timer (ingen BarentsWatch i det hele tatt, f.eks.
    lokalt uten nøkler) telt som "gjelder", med matches=None tolket som
    "stemmer ikke" av en gal grunn (mangler data, ikke feil retning).

    Endrer ALDRI ratingen - bare rapportert (kilderapport og, etter neste
    Actions-kjøring, en tabell i STATUS.md). Returnerer
    (gjelder_denne_timen, stemmer_med_omregning, stemmer_uten_omregning) -
    de to siste er None når sjekken ikke gjelder eller rå-retningen mangler."""
    wind_speed, wind_dir = hour.get("wind_speed"), hour.get("wind_dir")
    bw_dir = hour.get("bw_dir")
    share, share_known = swell_share(hour)
    if wind_speed is None or wind_dir is None or bw_dir is None or not share_known:
        return False, None, None
    if wind_speed < BW_PLAUSIBILITY_WIND_MIN or share >= BW_PLAUSIBILITY_SHARE_MAX:
        return False, None, None
    bw_dir_raw = hour.get("bw_dir_raw")
    matches = angle_diff(bw_dir, wind_dir) <= BW_PLAUSIBILITY_DEG
    matches_raw = angle_diff(bw_dir_raw, wind_dir) <= BW_PLAUSIBILITY_DEG if bw_dir_raw is not None else None
    return True, matches, matches_raw


def bw_plausibility_report(hours, name):
    """Teller opp bw_direction_plausible() sitt resultat per source/fileSource
    for denne spoten sin kjøring, og legger en rad i kilderapporten hvis noen
    timer var aktuelle. Selve tabellen (per spot OG per source/fileSource,
    slik ROADMAP ber om) bygges i STATUS.md etter neste Actions-kjøring, når
    det finnes ekte tall - denne rapporten er grunnlaget den bygges fra.

    27.09.2026, fysikk-kontrollør sitt funn: interpolerte timer har ekte,
    interpolerte bw_dir/bw_dir_raw-verdier (satt av sources.bw_interpolate()),
    men ALDRI bw_source/bw_file_source (ingen ekte kilde for en syntetisk
    mellomtime) - de ville endt i en uspesifisert "?/?"-bøtte og utvannet
    nettopp per-kilde-statistikken denne rapporten skal bygge. Samme filter
    som bw_sources-tellingen rett over i build_spot()."""
    by_source = {}
    for h in hours:
        if h.get("bw_interpolated"):
            continue
        applies, matches, matches_raw = bw_direction_plausible(h)
        if not applies:
            continue
        key = (h.get("bw_source"), h.get("bw_file_source"))
        rec = by_source.setdefault(key, {"n": 0, "match": 0, "match_raw": 0})
        rec["n"] += 1
        rec["match"] += bool(matches)
        rec["match_raw"] += bool(matches_raw)
    if not by_source:
        return
    parts = [f"{src or '?'}/{file_src or '?'}: {rec['match']}/{rec['n']} med omregning, "
             f"{rec['match_raw']}/{rec['n']} uten"
             for (src, file_src), rec in sorted(by_source.items())]
    REPORT.append((name, "BarentsWatch-retning vs. vind (plausibilitet)", "ok", "; ".join(parts)))


BW_LEE_RATIO = 0.10  # se bw_point_in_lee_warning()
BW_LEE_MIN_OFFSHORE = 2.0  # m, se bw_point_in_lee_warning()


def bw_point_in_lee_warning(hours, spot, name):
    """05.10.2026, Theodors rettelse (Farstadsanden - se STATUS.md): generell
    sikring mot at et BarentsWatch-punkt ligger i le (f.eks. bak en odde,
    eller i en skjermet lomme/grunt vann nær land som BarentsWatch sin egen,
    finmaskede modell demper kraftig, men som vår grovere kystlinjesjekk
    ikke nødvendigvis fanger opp). Et slikt punkt gir en kunstig lav
    totalhøyde UANSETT hvor mye energi det faktisk er ute - verken
    is_blown_out() eller classify_low_rating() kan se forskjell på et ekte
    flatt punkt og et punkt som bare måler feil, siden begge bare ser
    BarentsWatch sin egen bw_height.

    Fysikk-kontrollør fant (05.10.2026) at en første versjon av denne
    manglet retningsfiltreringen convention_warning() over allerede har, og
    derfor ga falsk alarm for Grøtfjord 25.09.2026 (en FAST observasjon i
    CLAUDE.md: helt flatt fordi svellet var 3 grader UTENFOR vinduet, ikke
    fordi noe punkt ligger i le) - lav bw_height når svellet ute ikke engang
    treffer vinduet er forventet og sier INGENTING om punktets plassering.
    Bare timer der svellet ute faktisk ER mot vinduet (directness over 0,5,
    samme grense og funksjon som convention_warning()) telles derfor med.

    Hvis bw_height er under BW_LEE_RATIO (10 %) av totalhøyden ute
    (height_offshore) i MER ENN HALVPARTEN av disse timene der totalhøyden
    ute i tillegg er over BW_LEE_MIN_OFFSHORE (2 m - så stille dager med
    lite energi totalt ikke trigger dette ved en tilfeldighet), er det et
    tegn på at punktet systematisk ligger i le. Endrer ALDRI ratingen selv -
    bare rapportert."""
    stormy = [h for h in hours if h.get("height_offshore") is not None
              and h["height_offshore"] > BW_LEE_MIN_OFFSHORE and h.get("bw_height") is not None
              and directness(h.get("dir_offshore"), spot) > 0.5]
    if not stormy:
        return None
    low = [h for h in stormy if h["bw_height"] < BW_LEE_RATIO * h["height_offshore"]]
    if len(low) <= len(stormy) / 2:
        return None
    return (f"BarentsWatch-punktet for {name} ligger trolig i le. BarentsWatch-høyden er under "
            f"{int(BW_LEE_RATIO * 100)} % av totalhøyden ute i {len(low)} av {len(stormy)} timer "
            f"med svell mot vinduet og over {BW_LEE_MIN_OFFSHORE:.0f} m totalt ute.")


LOW_ADJUSTMENT_RATIO = 0.25  # se low_adjustment_warning()


def low_adjustment_warning(hours, name, spot=None):
    """27.09.2026, Theodors rettelse (Unstad for lav - se STATUS.md, punkt 5):
    fornuftssjekk mot at BarentsWatch-justeringen (min(svellandel, periode-
    faktor) × retningsfaktor, se rating.barentswatch_height()) trekker for
    hardt ned. Hvis den justerte høyden (hour["height"]) er under
    LOW_ADJUSTMENT_RATIO (25 %) av BarentsWatch sin egen totalhøyde
    (bw_height) i MER ENN HALVPARTEN av spotens DAGSLYS-timer med
    BarentsWatch-data, er det et tegn på at ett av leddene systematisk
    trekker for hardt ned for akkurat denne spoten - varsler med hvilket
    ledd (gjennomsnittet blant de lave timene, samme min()-logikk som
    avgjør hvilket ledd som faktisk er det begrensende). Endrer ALDRI
    ratingen selv - bare rapportert, som convention_warning()."""
    day_bw = [h for h in hours if h.get("daylight") and h.get("height_source") == "barentswatch"
              and h.get("bw_height") and h.get("height") is not None]
    if not day_bw:
        return None
    low = [h for h in day_bw if h["height"] < LOW_ADJUSTMENT_RATIO * h["bw_height"]]
    if len(low) <= len(day_bw) / 2:
        return None
    shares, pfs, dirfacs = [], [], []
    for h in low:
        share, share_known = swell_share(h)
        # samme periodefaktor som ratingen brukte (bw_period_factor_for, 16.11.2026) når spoten er kjent
        pf = bw_period_factor_for(h, spot)[0] if spot is not None else bw_period_factor(h.get("bw_period"))
        if share <= pf:
            shares.append(share)
        else:
            pfs.append(pf)
        if h.get("spot_direction_factor") is not None and h["spot_direction_factor"] < 0.999:
            dirfacs.append(h["spot_direction_factor"])
    terms = []
    if shares:
        terms.append(f"svellandel (snitt {round(100 * sum(shares) / len(shares))} %)")
    if pfs:
        terms.append(f"BarentsWatch-periodefaktoren (snitt {sum(pfs) / len(pfs):.2f})")
    if dirfacs:
        terms.append(f"retningsfaktoren ved punktet (snitt {sum(dirfacs) / len(dirfacs):.2f})")
    worst = ", ".join(terms) if terms else "et ukjent ledd"
    return (f"{name}: justert høyde er under {int(LOW_ADJUSTMENT_RATIO * 100)} % av BarentsWatch sin "
            f"totalhøyde i {len(low)} av {len(day_bw)} dagslystimer med BarentsWatch-data. "
            f"Mest sannsynlig årsak: {worst}.")


# S127 (24.12.2026, prototype, AV som standard): varsel i kilderapporten når en kilde står helt stille. Bakgrunn:
# privat/kontor/observasjoner/datakvalitet-2026-12-24.md (S-utkast 3) og stillestaende-kilde-2026-12-24.md. Arkivet
# 07.10-23.12 viser at begge mønstrene stort sett er kildens eget tall (avrunding, rolig sjø), ikke et utfall - derfor
# bare et varsel, og bare bak bryteren. Endrer ALDRI ratingen, kalibreringen, docs/ eller forecast.json.
STALE_SOURCE_WARN = False
STALE_BW_MIN_STEPS = 3        # ekte (ikke-interpolerte) BarentsWatch-steg, 3 t mellom hvert
STALE_BW_MIN_M = 0.15         # under dette er stillstand stille vann i le (kildens eget, datakvalitet del 1)
STALE_METNO_MIN_STEPS = 6     # met.no er timevis med 0,1 m oppløsning: 3 like timer er hverdag, 6 er sjekken i R2
STALE_METNO_GFS_SPAN_M = 0.5  # met.no teller bare som stille når GFS samlet sjø endres mer enn dette i de samme timene
STALE_SOURCE_WARNINGS = []


def _stale_runs(rows, value, step_h, min_steps):
    """Påfølgende rader (sortert på t, nøyaktig step_h timer mellom) der value(row) er lik og ikke None. None bryter
    alltid en rekke (manglende data er aldri «stille»). Returnerer lister med rader, hver minst min_steps lang."""
    out, cur = [], []
    for r in rows:
        v = value(r)
        if v is None:
            if len(cur) >= min_steps:
                out.append(cur)
            cur = []
            continue
        same = (cur and value(cur[-1]) == v
                and (sources.parse_iso(r["t"]) - sources.parse_iso(cur[-1]["t"])).total_seconds() == step_h * 3600)
        if same:
            cur.append(r)
        else:
            if len(cur) >= min_steps:
                out.append(cur)
            cur = [r]
    if len(cur) >= min_steps:
        out.append(cur)
    return out


def stale_source_findings(hours):
    """S127: perioder der en kilde står helt stille i timene (rader) til én spot. To sjekker:
      - BarentsWatch: minst STALE_BW_MIN_STEPS ekte steg (bw_interpolated ikke sann) på rad med identisk høyde,
        periode og retning, og høyde over STALE_BW_MIN_M. Mangler ett av de tre feltene, bryter timen rekka.
      - met.no (height_spot_model ved spoten og height_offshore ute, hver for seg): minst STALE_METNO_MIN_STEPS timer
        på rad med identisk verdi mens GFS samlet sjø (total_height_offshore, total_model gfs) endres mer enn
        STALE_METNO_GFS_SPAN_M i de samme timene. NB: height_offshore er pick(met.no, Open-Meteo) - i arkivet har den
        alltid met.no sin 0,1 m-oppløsning, men feltet kan i prinsippet være Open-Meteo.
    Returnerer [{"kilde", "felt", "fra", "til", "steg", "verdi"}]. Bare til rapportering."""
    rows = sorted((h for h in hours if h.get("t")), key=lambda h: h["t"])
    found = []
    bw_real = [h for h in rows if h.get("bw_height") is not None and not h.get("bw_interpolated")]

    def bw_val(h):
        v = (h.get("bw_height"), h.get("bw_period"), h.get("bw_dir"))
        return v if None not in v and v[0] > STALE_BW_MIN_M else None
    for run in _stale_runs(bw_real, bw_val, 3, STALE_BW_MIN_STEPS):
        found.append({"kilde": "BarentsWatch", "felt": "bw_height/bw_period/bw_dir", "fra": run[0]["t"],
                      "til": run[-1]["t"], "steg": len(run), "verdi": bw_val(run[0])})
    for felt, sted in (("height_spot_model", "ved spoten"), ("height_offshore", "ute")):
        for run in _stale_runs(rows, lambda h, f=felt: h.get(f), 1, STALE_METNO_MIN_STEPS):
            gfs = [h["total_height_offshore"] for h in run
                   if h.get("total_height_offshore") is not None and h.get("total_model") == "gfs"]
            if gfs and max(gfs) - min(gfs) > STALE_METNO_GFS_SPAN_M:
                found.append({"kilde": f"met.no {sted}", "felt": felt, "fra": run[0]["t"], "til": run[-1]["t"],
                              "steg": len(run), "verdi": run[0][felt], "gfs_spenn": round(max(gfs) - min(gfs), 2)})
    return found


def stale_source_warning(hours, name):
    """Én varselstekst for spoten (eller None) fra stale_source_findings(). Bare et varsel: ratingen endres ikke."""
    found = stale_source_findings(hours)
    if not found:
        return None
    parts = []
    for f in found[:4]:
        v = f["verdi"]
        vtxt = (f"{v[0]:.2f} m / {v[1]:.1f} s / {v[2]:.0f}°" if isinstance(v, tuple) else f"{v:.1f} m").replace(".", ",")
        extra = f", GFS samlet endres {f['gfs_spenn']:.2f} m".replace(".", ",") if "gfs_spenn" in f else ""
        parts.append(f"{f['kilde']} {f['fra'][8:10]}.{f['fra'][5:7]} kl. {f['fra'][11:13]}Z-{f['til'][8:10]}.{f['til'][5:7]} "
                     f"kl. {f['til'][11:13]}Z ({f['steg']} {'ekte steg' if f['kilde'] == 'BarentsWatch' else 'timer'}, {vtxt}{extra})")
    more = f" og {len(found) - 4} til" if len(found) > 4 else ""
    return (f"Kilde står stille for {name}: " + "; ".join(parts) + more
            + ". Kan være kildens eget tall (avrunding, rolig sjø). Ratingen er ikke endret.")


def safe(spot, label, fn, *args, default=None):
    try:
        res = fn(*args)
        if isinstance(res, dict):
            # "_"-prefikserte nøkler er sidekanaler, ikke tidssteg (sett i
            # praksis: sources.openmeteo_marine() sin "_meta") - telt med her
            # ville gitt kilderapporten ett tidssteg for mye, fysikk-
            # kontrollørens funn 07.10.2026.
            n = sum(1 for k in res if not (isinstance(k, str) and k.startswith("_")))
        else:
            n = len(res) if hasattr(res, "__len__") else 1
        REPORT.append((spot, label, "ok" if n else "tom", n))
        return res
    except Exception as e:
        REPORT.append((spot, label, "feil", str(e)[:120]))
        print(f"  {label} feilet: {e}")
        return {} if default is None else default


def learned_exposure(pairs, exposure_smoothed, exposure_raw):
    """Del B regnet ut, IKKE koblet inn: lærte, normaliserte bøtteverdier per
    periodegruppe, transferen de ble normalisert mot, referansebøttene, antall
    par per bøtte og de blandede kurvene (lært + geometri). Tomt når geometrisk
    rå-eksponering mangler (ingen referansebøtter å normalisere mot). Brukes av
    build_spot() OG testlabens prepare_spot() - én funksjon, så de aldri glir
    fra hverandre."""
    out = {"learned_lang": {}, "learned_kort": {}, "transfer_lang": None, "transfer_kort": None,
           "ref_lang": set(), "ref_kort": set(), "counts_lang": {}, "counts_kort": {}, "curve_lang": None, "curve_kort": None}
    if exposure_raw is None or exposure_smoothed is None:
        return out
    ll, tl, rl = exposure_learn.normalize_period_group(pairs, "lang", exposure_raw)
    lk, tk, rk = exposure_learn.normalize_period_group(pairs, "kort", exposure_raw, borrow_from=(ll, tl, rl))
    cl, ck = exposure_learn.bucket_pair_counts(pairs, "lang"), exposure_learn.bucket_pair_counts(pairs, "kort")
    out.update(learned_lang=ll, learned_kort=lk, transfer_lang=tl, transfer_kort=tk, ref_lang=rl, ref_kort=rk, counts_lang=cl, counts_kort=ck)
    if ll:
        out["curve_lang"] = exposure_learn.blend_curve(ll, exposure_smoothed, cl)
    if lk:
        out["curve_kort"] = exposure_learn.blend_curve(lk, exposure_smoothed, ck)
    return out


def apply_learned_exposure(spot, le):
    """Kobler del B inn i ratingen for denne spoten: de blandede kurvene rate()
    leser (exposure_smoothed_lang/_kort). Returnerer transferen normaliseringen
    ga ('lang') til transfer_source «eksponering», eller None. Kalles bare når
    EXPOSURE_LEARNED_IN_RATING er på - eller av testlabens variant laert_eksponering."""
    if le["curve_lang"] is not None:
        spot["exposure_smoothed_lang"] = le["curve_lang"]
    if le["curve_kort"] is not None:
        spot["exposure_smoothed_kort"] = le["curve_kort"]
    return le["transfer_lang"]


def exposure_shadow_report(name, spot, le, exposure_smoothed, pairs_before, pairs_new, stats, transfer_used):
    """Del B til kilderapporten (Theodor 14.10.2026, punkt 1): per retning
    (10-graders bøtte) med par - geometrien (del C) ved siden av den lærte
    verdien, med antall par og døgn - så det synes hva læringen ville sagt."""
    def days(pg, b):
        return len({q["t"][:10] for q in pairs_before if q["period_group"] == pg and q["bucket"] == b})
    rows = []
    for b in sorted(set(le["counts_lang"]) | set(le["counts_kort"])):
        rows.append({"from": b * 10, "to": b * 10 + 9,
                     "geometric": round(exposure_smoothed[b * 10 + 5], 3) if exposure_smoothed is not None else None,
                     "learned_lang": le["learned_lang"].get(b), "pairs_lang": le["counts_lang"].get(b, 0), "days_lang": days("lang", b),
                     "learned_kort": le["learned_kort"].get(b), "pairs_kort": le["counts_kort"].get(b, 0), "days_kort": days("kort", b)})
    EXPOSURE_REPORT.append({"spot": name, "mode": "aktiv" if EXPOSURE_LEARNED_IN_RATING else "skyggemodus",
                            "pairs": len(pairs_before), "new": len(pairs_new), "blocked_near": stats.get("naer_hindring", 0),
                            "ref_lang": len(le["ref_lang"]), "ref_kort": len(le["ref_kort"]),
                            "transfer_shadow": le["transfer_lang"], "transfer_used": transfer_used,
                            "window": spot.get("swell_window"), "rows": rows})


def exposure_report_text():
    """Markdown for kilderapporten: del B per spot og retning."""
    if not EXPOSURE_REPORT:
        return ""
    mode = EXPOSURE_REPORT[0]["mode"]
    L = [f"### Eksponering lært fra BarentsWatch (del B) - {mode}"
         + (" - IKKE i ratingen (ROADMAP oppgave O, krever Theodors ja)" if mode == "skyggemodus" else ""), ""]
    f2 = lambda v: "–" if v is None else f"{v:.2f}"
    for e in EXPOSURE_REPORT:
        L.append(f"**{e['spot']}** - {e['pairs']} par (+{e['new']} nye denne kjøringen, {e['blocked_near']} utelatt: nær hindring), "
                 f"referansebøtter lang/kort {e['ref_lang']}/{e['ref_kort']}, transfer lært {f2(e['transfer_shadow'])} (i bruk {f2(e['transfer_used'])}), vindu {e['window']}")
        if not e["rows"]:
            L += ["", f"ingen eksponeringsdata (del C) å normalisere mot - {e['pairs']} par venter" if e["pairs"] else "ingen par ennå", ""]
            continue
        L += ["", "| Retning | Geometri (del C) | Lært lang | Par lang (døgn) | Lært kort | Par kort (døgn) |", "|---|---|---|---|---|---|"]
        for r in e["rows"]:
            L.append(f"| {r['from']}–{r['to']}° | {f2(r['geometric'])} | {f2(r['learned_lang'])} | {r['pairs_lang']} ({r['days_lang']}) | "
                     f"{f2(r['learned_kort'])} | {r['pairs_kort']} ({r['days_kort']}) |")
        L.append("")
    L.append("Lært = median av bw_height·svellandel/svell_ute i bøtta, delt på transferen fra referansebøttene (fri sikt i geometrien); «–» = færre enn 6 par over 2 døgn, eller ingen referansebøtter å normalisere mot. Par fra retninger med en nær, bred hindring (blocked_by_near_obstacle) tas aldri med.")
    return "\n".join(L)


def build_spot(spot, now, learned, bw_calib, run_id, exposure_data, exposure_learned_data, ledger=None):
    name = spot["name"]
    ledger = ledger or {}
    print(name)
    # Kopi FØR noe muteres under (exposure_smoothed/exposure_raw/transfer/
    # surf_factor osv. settes rett på denne dicten) - ellers ville config
    # sin egen spots.json-liste blitt endret i minnet, ikke bare den lokale
    # kopien som brukes til å bygge dette svaret.
    spot = dict(spot)
    s, o = spot["spot"], spot["offshore"]
    ocean_spot = safe(name, "met.no hav (spot)", sources.metno_ocean, s["lat"], s["lon"])
    ocean_off = safe(name, "met.no hav (ute)", sources.metno_ocean, o["lat"], o["lon"])
    marine = safe(name, "Open-Meteo svell (ute)", sources.openmeteo_marine, o["lat"], o["lon"])
    # "_meta" er en sidekanal, ikke en time (se sources.openmeteo_marine() sin
    # docstring) - må plukkes ut FØR noe annet rører denne dicten, ellers
    # sorterer strengen "_meta" seg inn blant tidsstempel-nøklene (f.eks.
    # _hours_available() under sin max(source_dict), eller kilderapporten sin
    # min(marine)/max(marine)) og gir feil horisont/feil rapport.
    marine_meta = marine.pop("_meta", {}) if marine else {}
    gfs_standard_ratio = marine_meta.get("gfs_standard_ratio")
    if gfs_standard_ratio is not None:
        # 07.10.2026, Theodors instruks: samme metode for alle spots, "så
        # alt følger én regel" - forholdet er nå BRUKT (ikke bare vist), se
        # sources.openmeteo_marine(). Koden DELER på forholdet (ikke ganger) -
        # presisert i teksten (fysikk-kontrollørens funn, tredje runde:
        # "skalert med 0,744" kan lese som ×0,744, koden gir faktisk ×1,34).
        ratio_seam = marine_meta.get("ratio_seam")
        detail = (f"GFS sin svellhøyde delt på {gfs_standard_ratio:.3f} (×{1/gfs_standard_ratio:.3f}) "
                  f"(GFS/standard i overlappet) etter at standardmodellen sin egen dekning tok slutt ({ratio_seam})")
        # Stoppregelen sitt 48-timersvindu: INGEN hardkodet sperre her (i
        # motsetning til Lyngen sin krysspunkt-korreksjon, som har en
        # ubetinget day_index-sjekk) - skjøten er alltid standardmodellens
        # EGEN horisont, som i praksis har ligget langt utenfor 48 timer
        # (se STATUS.md), men IKKE en strukturell garanti. Varsler synlig i
        # kilderapporten hvis det en dag skulle endre seg, i stedet for å
        # stille anta det fortsatt er trygt (fysikk-kontrollørens forslag).
        if ratio_seam and sources.parse_iso(ratio_seam) - now < dt.timedelta(hours=48):
            detail += " - ADVARSEL: skjøten er innenfor 48-timersvinduet, sjekk stoppregelen før commit"
        REPORT.append((name, "Svell (GFS/standard-forhold)", "ok", detail))
    despiked = marine_meta.get("despiked_hours")
    if despiked:
        REPORT.append((name, "Svell (robust, enkelttimer)", "ok",
                       f"{despiked} time(r) der GFS byttet hovedsvellsystem i én time er erstattet av snittet av naboene "
                       f"(høyde, retning, periode samlet; originalen i timens swell_despiked)"))
    weather_raw = safe(name, "met.no vind", sources.metno_weather, s["lat"], s["lon"])
    # 27.09.2026, ROADMAP oppgave 1: Locationforecast (vind) går fra time- til
    # 6-timerssteg etter ca. 51 timer - interpolert her (se
    # sources.weather_interpolate() sin docstring) slik at ingen time mister
    # vind helt og får datafeil-straffen for ukjent vind. Oceanforecast og
    # Open-Meteo Marine sjekket for samme problem (se _timestep_summary()
    # under) - ingen av dem trenger tilsvarende interpolering.
    weather = sources.weather_interpolate(weather_raw)
    # 06.10.2026, ROADMAP oppgave B: met.no så langt den rekker (ca. 10 døgn,
    # 6-timers steg mot slutten, interpolert over), deretter Open-Meteo
    # GFS-vind til dag 16. Hver time får wind_source ("metno"/"openmeteo").
    wind_lr_raw = safe(name, "Open-Meteo GFS-vind (langtid)", sources.openmeteo_wind, s["lat"], s["lon"])
    weather = sources.merge_wind(weather, wind_lr_raw)
    # 07.10.2026, Theodors rettelse (Lyngen-spotene viste "-" i hele
    # langtidssonen fra fredag av): havpunktet kan ligge innenfor en GFS
    # Wave-rutenettcelle (0,25 grader) som regnes som land fordi CELLA
    # (ikke nødvendigvis selve punktet) har nok landareal i seg - bokstavelig
    # 0,0 ALLE 16 dagene, ikke bare enkelttimer. RETTET 07.10.2026 av
    # fysikk-kontrollør: Lyngen-punktene ligger selv i åpent hav (GSHHS,
    # 11-13 km fra land) - årsaken er hvilken node GFS velger for cella, ikke
    # et smalt sund. Kan derfor i prinsippet ramme et hvilket som helst
    # havpunkt nær en slik rutenettgrense, se fetcher/find_longrange_point.py.
    # Open-Meteo sin standardmodell dekker ofte de første dagene der likevel
    # (egen, kortere horisont, ca. 7-9 dager) - resultatet blir da ekte None
    # (aldri 0, se CLAUDE.md) bare for SELVE langtidssonen (dag 8+), der
    # INGEN av kildene når frem.
    # offshore_longrange (valgfritt per spot i spots.json) er et sekundært
    # havpunkt lenger ute i samme retning - brukt BARE for de timene som
    # uansett ville vært langtid OG der hovedpunktet ikke har noe som helst
    # (swell_model er None - ikke når det bare mangler et utskilt svellfelt,
    # se sources.openmeteo_marine()). Bevarer det sekundære punktet sin
    # EGEN swell_model (gfs/standard/total_fallback) uendret, slik at all
    # eksisterende nedstrøms-logikk (usikker-merking, svellandel-anslag for
    # total_fallback) fortsatt virker likt - legger bare til et merke for
    # kilderapporten.
    #
    # 07.10.2026, fysikk-kontrollørens presisering: dag-grensa (over
    # RESERVE_LAST_DAY) er det som i praksis holder dette unna
    # kalibreringsparene (calibrate.bw_pairs_for_run()/exposure_learn.py
    # krever begge BarentsWatch som høydekilde, og BarentsWatch rekker i
    # dag bare til ca. dag 3) - IKKE en eksplisitt sjekk mot BarentsWatch.
    # Skulle BarentsWatch sin horisont noen gang nå dag 8+, ville retning/
    # periode/svellandel i en slik time likevel komme fra DENNE substituerte
    # marine-dataen (de leses derfra uavhengig av høydekilde) - koblingen er
    # implisitt, ikke en feil i dag, men verdt å huske hvis BarentsWatch sin
    # horisont noen gang utvides.
    longrange_hours_used = 0
    if spot.get("offshore_longrange"):
        ol = spot["offshore_longrange"]
        # apply_ratio_correction=False (siste, positional - safe() støtter ikke
        # keyword-argumenter): fysikk-kontrollørens funn (tredje runde) - uten
        # dette ville offshore_longrange fått SIN EGEN samme-punkt-korreksjon
        # her, FØR krysspunkt-korreksjonen under deler på et ANNET forhold en
        # gang til (dobbel korreksjon, opptil +53 % målt live, se STATUS.md).
        marine_lr = safe(name, "Open-Meteo svell (langtid-reserve)", sources.openmeteo_marine, ol["lat"], ol["lon"], False)
        marine_lr.pop("_meta", None)  # ingen _meta når apply_ratio_correction=False - ingenting å kaste, men trygt uansett
        # 07.10.2026, Theodors rettelse: samme forholds- og glidningsmekanisme
        # som GFS/standardmodell-skjøten over (sources.ratio_blend_correction()),
        # men her mellom hovedpunktet sin EGEN svellhøyde (primary - det
        # punktet faktisk når, uansett hvilken modell) og offshore_longrange
        # sin EGEN svellhøyde (fill). De to punktene ligger et stykke fra
        # hverandre og kan derfor ligge på systematisk ulik skala (se
        # STATUS.md for dagens målte forhold) - rettes her i stedet for et
        # rått skifte midt i tallrekka. ANNEN skjøt enn GFS/standard-saken
        # over (som nå kjører for alle spots, Theodors valg) - her er
        # premisset (hovedpunktet viser faktisk standardmodellen helt til
        # standardmodellens egen horisont tar slutt - live sett ca. dag
        # 7-10, varierer noe mellom kjøringer - offshore_longrange sin GFS
        # tar over etterpå) bekreftet riktig av fysikk-kontrolløren
        # 07.10.2026 - denne delen kjører derfor uendret.
        #
        # marine_lr sin EGEN GFS/standard-korreksjon (inni openmeteo_marine()
        # selv) er BEVISST AVSLÅTT for akkurat dette kallet
        # (apply_ratio_correction=False, se der) - marine_lr sin swell_height
        # er derfor GFS sin RÅ verdi her, IKKE dobbelt-korrigert. Fysikk-
        # kontrollørens funn (tredje runde, 07.10.2026): da samme-punkt-
        # mekanismen ble slått PÅ for alle spots, kom nettopp denne doble
        # korreksjonen tilbake (opptil +53 % målt live) FØR denne sperren ble
        # lagt til - se STATUS.md. IKKE fjern apply_ratio_correction=False
        # over uten å lese den saken.
        # Bare "gfs"/"standard" (ekte, utskilt svellmål) teller i selve
        # forholdstallet - IKKE "total_fallback" (vindsjø-forurenset reserve,
        # satt til totalhøyden, se sources.openmeteo_marine()) - det ville
        # blandet inn vindsjø og gjort forholdet mindre representativt for
        # selve svellet.
        REAL_MODELS = ("gfs", "standard")
        primary_series = {t: v["swell_height"] for t, v in marine.items() if v.get("swell_model") in REAL_MODELS}
        fill_series = {t: v["swell_height"] for t, v in marine_lr.items() if v.get("swell_model") in REAL_MODELS}
        corrected_lr, cross_ratio, cross_seam = sources.ratio_blend_correction(primary_series, fill_series)
        for t, v in marine.items():
            if v.get("swell_model") is not None:
                continue
            if longrange.day_index(now, sources.parse_iso(t)) <= longrange.RESERVE_LAST_DAY:
                continue
            lr = marine_lr.get(t)
            if lr and lr.get("swell_model") is not None:
                lr = dict(lr)
                if t in corrected_lr:
                    lr["swell_height"] = round(corrected_lr[t], 3)
                marine[t] = lr
                longrange_hours_used += 1
        if longrange_hours_used:
            detail = (f"offshore_longrange brukt for {longrange_hours_used} rå timer (før 6-timers tynning) "
                       f"der hovedpunktet ikke hadde noe i det hele tatt")
            if cross_ratio is not None:
                detail += (f", svellhøyde delt på {cross_ratio:.3f} (×{1/cross_ratio:.3f}) "
                            f"(offshore_longrange/hovedpunkt i overlappet, skjøt {cross_seam})")
            REPORT.append((name, "Svell (langtid-reserve)", "ok", detail))
    for label, raw_src in (("met.no hav (spot)", ocean_spot), ("met.no hav (ute)", ocean_off),
                            ("Open-Meteo svell (ute)", marine), ("met.no vind", weather_raw)):
        _, txt = _timestep_summary(raw_src, now)
        REPORT.append((name, f"{label}, tidssteg", "ok" if raw_src else "tom", txt))
    swell_values = [v.get("swell_height") for v in marine.values() if v.get("swell_height") is not None]
    if marine and not swell_values:
        REPORT.append((name, "Open-Meteo svellhøyde", "tom", "havpunktet gir ingen svellhøyde, bruker met.no"))

    # barentswatch_point (like utenfor brytesonen (150-900 m ut, se data/bw_point_search/)) er punktet ratingen og kalibreringen
    # bruker. barentswatch_point_near (ca 150 m ut, det opprinnelige punktet)
    # hentes i tillegg og lagres bare til sammenligning (bw_height_near) - se
    # spots.json sin _info. Gir 250 m-punktet ingen data, brukes 150 m-punktet
    # i ratingen for dette spotet også, og det logges i kilderapporten.
    bw_raw = {}
    if spot.get("barentswatch_point"):
        p = spot["barentswatch_point"]
        bw_raw = safe(name, "BarentsWatch (250 m)", sources.barentswatch_point, p["lat"], p["lon"])
    bw_raw_near = {}
    if spot.get("barentswatch_point_near"):
        pn = spot["barentswatch_point_near"]
        bw_raw_near = safe(name, "BarentsWatch (150 m)", sources.barentswatch_point, pn["lat"], pn["lon"])
    # 14.10.2026 (Theodors oppgave, Farstadsanden): et SKYGGEPUNKT (barentswatch_point_shadow,
    # Theodors egen nål) hentes og logges bare - bw_height_shadow per time og én rad i
    # kilderapporten mot punktet i bruk. Brukes ALDRI i ratingen eller kalibreringen.
    bw_raw_shadow = {}
    if spot.get("barentswatch_point_shadow"):
        ps = spot["barentswatch_point_shadow"]
        bw_raw_shadow = safe(name, "BarentsWatch (skyggepunkt)", sources.barentswatch_point, ps["lat"], ps["lon"])

    # S89 d: dype punkter, bare logging (se BW_DEEP_POINTS_LOG). Rå timer, ikke interpolert.
    bw_raw_deep = {}
    if BW_DEEP_POINTS_LOG:
        for label, pd in BW_DEEP_POINTS.get(spot.get("id"), {}).items():
            bw_raw_deep[label] = safe(name, f"BarentsWatch (dypt punkt {label}, bare logging)",
                                      sources.barentswatch_point, pd["lat"], pd["lon"]) or {}

    bw_fallback = not bw_raw and bool(bw_raw_near)
    bw_used = bw_raw_near if bw_fallback else bw_raw
    if bw_fallback:
        REPORT.append((name, "BarentsWatch 250 m", "feil", "ingen data - bruker 150 m-punktet i ratingen for dette spotet"))

    bw_hourly = sources.bw_interpolate(bw_used)
    bw_hourly_near = sources.bw_interpolate(bw_raw_near)
    bw_hourly_shadow = sources.bw_interpolate(bw_raw_shadow)
    if bw_raw_shadow:
        # skyggepunktet mot punktet i bruk: rå timer (ikke interpolerte) på samme tidspunkt
        pairs_sh = [(bw_used[k]["height"], bw_raw_shadow[k]["height"]) for k in bw_raw_shadow
                    if k in bw_used and bw_used[k].get("height") is not None and bw_raw_shadow[k].get("height") is not None]
        if pairs_sh:
            mu, ms = sum(a for a, _ in pairs_sh) / len(pairs_sh), sum(b for _, b in pairs_sh) / len(pairs_sh)
            REPORT.append((name, "BarentsWatch skyggepunkt", "ok",
                           f"{len(pairs_sh)} timer: i bruk snitt {mu:.2f} m (maks {max(a for a, _ in pairs_sh):.2f}), "
                           f"skyggepunkt snitt {ms:.2f} m (maks {max(b for _, b in pairs_sh):.2f}) - brukes ikke i ratingen"))
    bw_until = max(bw_used) if bw_used else None
    if bw_used:
        REPORT.append((name, "BarentsWatch periode", "ok", f"{min(bw_used)} -> {max(bw_used)}, bw_until {bw_until}"))

    horizon = min(HOURS_AHEAD_MAX, _hours_available(marine, now), _hours_available(weather, now))
    REPORT.append((name, "Horisont", "ok", f"{horizon} timer"))

    tides = safe(name, "Kartverket tidevann", sources.kartverket_tide, s["lat"], s["lon"],
                 now - dt.timedelta(hours=12), now + dt.timedelta(hours=HOURS_AHEAD_MAX + 12), default=[])

    # 27.09.2026, ROADMAP oppgave 2: glattet eksponering (del C) erstatter
    # vindu+skyggekurve for reservemodellen (se rating.exposure()) - men bare
    # når sjekksummen stemmer med spots.json sitt NÅVÆRENDE innhold. Endres
    # facing/vindu/koordinater uten å bygge exposure_baseline.py på nytt,
    # faller spoten tilbake til directness() (varslet i kilderapporten) i
    # stedet for å bruke utdaterte eksponeringstall stille. Gjøres FØR
    # transfer under, siden del B sin lærte transfer (om den finnes) trenger
    # denne geometrien (referansebøttene) for å normalisere seg selv.
    exposure_smoothed, exposure_raw, exposure_warning = resolve_exposure(spot, exposure_data, name)
    if exposure_smoothed is not None:
        spot["exposure_smoothed"] = exposure_smoothed
        spot["exposure_raw"] = exposure_raw
    if exposure_warning:
        REPORT.append((name, "Eksponering (del C)", "feil", exposure_warning))

    # 06.10.2026, Theodors rettelse (Farstadsanden 337 grader, Nordneset -
    # se STATUS.md): avstand/bredde til nærmeste hindring, til
    # rating.blocked_by_near_obstacle() - samme kilde (exposure_baseline.json)
    # og sjekksum-vern som eksponeringen over, bare de to ekstra feltene.
    exposure_distance_km, exposure_width_km = resolve_obstacle_geometry(spot, exposure_data)
    if exposure_distance_km is not None:
        spot["exposure_distance_km"] = exposure_distance_km
    if exposure_width_km is not None:
        spot["exposure_width_km"] = exposure_width_km

    # 27.09.2026, ROADMAP oppgave 4 (del B): eksponering LÆRT fra BarentsWatch,
    # per 10-graders bøtte og periodegruppe (kort/lang) - blandet med den
    # geometriske kurven (se exposure_learn.py sin modul-docstring for hele
    # metoden). Samme unngå-sirkularitet-mønster som transfer over: bruker
    # PAR FRA FØR denne kjøringen (nye par fra timene som bygges under kan
    # ikke brukes her - de trenger selv rate() sitt resultat, se lenger ned).
    # Krever gyldig geometrisk rå-eksponering (referansebøttene, se
    # exposure_learn.geometric_reference_buckets()) - ingen normalisering
    # uten den.
    exposure_pairs_existing = exposure_learned_data.get(spot["id"], [])
    le = learned_exposure(exposure_pairs_existing, exposure_smoothed, exposure_raw)
    learned_lang, learned_kort = le["learned_lang"], le["learned_kort"]
    counts_lang, counts_kort = le["counts_lang"], le["counts_kort"]
    transfer_kort = le["transfer_kort"]
    # skyggemodus (Theodor 14.10.2026): kurvene og transferen kobles ikke inn -
    # transfer_lang er da None for ratingen, men vises i kilderapporten (le)
    transfer_lang = apply_learned_exposure(spot, le) if EXPOSURE_LEARNED_IN_RATING else None

    # Effektiv transfer for reserven brukes med kalibreringshistorikk FRA FØR
    # denne kjøringen - nye par fra akkurat nå legges til historikken lenger
    # ned og gjelder først fra neste kjøring (unngår sirkularitet: parene
    # bygges av bw_height/svell/directness og trenger ikke selve transferen).
    # 27.09.2026, ROADMAP oppgave 4: del B sin transfer (medianforholdet i
    # referansebøttene den lærte kurven normaliseres mot, se
    # exposure_learn.normalize_period_group()) er mer presis enn den gamle,
    # retningsløse bw_transfer() - brukes derfor FØR den når den finnes.
    # 14.10.2026: i skyggemodus (EXPOSURE_LEARNED_IN_RATING = False) er
    # transfer_lang None her - verdien vises bare (kilderapporten, Logger-fanen).
    # Bruker alltid "lang" periodegruppe her (samme antagelse som den
    # geometriske modellen sin bølgelengde, ~12 s) - "kort" sin transfer er
    # uansett lik "lang" sin med mindre "lang" ikke er lært ennå.
    bw_pairs_existing = bw_calib.get(spot["id"], [])
    if learned.get("transfer"):
        transfer_value, transfer_source = learned["transfer"], "logs"
    elif transfer_lang is not None and not spot.get("transfer_locked"):   # S27: låst andel (calibrate.effective_transfer())
        transfer_value, transfer_source = round(min(1.2, max(0.05, transfer_lang)), 2), "eksponering"
    else:
        transfer_value, transfer_source = calibrate.effective_transfer(spot, learned, bw_pairs_existing)
    # surf_factor: rekkefølge 1) lært fra loggene (calibrate.learn(), minst
    # MIN_LOGS logger), 2) surf_factor_prior i spots.json (en startverdi satt
    # fra ekte, navngitte observasjoner FØR det finnes nok logger til å lære
    # selv - se Unstad sin _surf_factor_prior-kommentar, 30.09.2026), 3)
    # SURF_FACTOR_DEFAULT (1,0). En lært verdi overstyrer ALLTID prioren så
    # snart det finnes nok logger - prioren er bare et bedre startpunkt enn
    # 1,0 for en spot der formelen er kjent å bomme systematisk.
    if learned.get("surf_factor") is not None:
        surf_factor_value, surf_factor_source = learned["surf_factor"], "logs"
    elif spot.get("surf_factor_prior") is not None:
        surf_factor_value = round(min(SURF_FACTOR_MAX, max(SURF_FACTOR_MIN, spot["surf_factor_prior"])), 2)
        surf_factor_source = "prior"
    else:
        surf_factor_value, surf_factor_source = SURF_FACTOR_DEFAULT, "standard"
    spot["transfer"], spot["surf_factor"] = transfer_value, surf_factor_value
    # Bare til bruk i rate()/build_breakdown() under (samme mønster som
    # exposure_smoothed) - ekskludert fra offentlig utdata lenger ned,
    # siden calibration.surf_factor_source allerede dekker det samme.
    spot["surf_factor_source"] = surf_factor_source

    hours = []
    gust_lower_than_wind = 0  # se data_sanity_warnings() under
    for i in range(horizon):
        t = now + dt.timedelta(hours=i)
        k = sources.hour_key(t)
        # ROADMAP oppgave B: dag 8-16 bare hver 6. time (filstørrelse, se longrange.py).
        day = longrange.day_index(now, t)
        if not longrange.keep_row(t, day):
            continue
        sp, off, mar, w = ocean_spot.get(k), ocean_off.get(k), marine.get(k), weather.get(k)
        if not sp and not mar:
            continue
        # Svellretningen skal ALDRI komme fra met.no sin samlede sjøtilstand
        # (svell 1, svell 2 og vindsjø blandet) - bare fra Open-Meteo sitt
        # svellfelt (GFS Wave, med standardmodellen som reserve, se sources.py).
        # met.no brukes fortsatt til reservehøyden (metno_korrigert under) og
        # til dreiningsdiagnosen (turn), via dir_spot.
        dir_off = (mar or {}).get("dir")
        dir_spot = (sp or {}).get("dir")
        turn = angle_diff(dir_off, dir_spot) if dir_off is not None and dir_spot is not None else None
        light = sun.light(s["lat"], s["lon"], t)
        bwk = bw_hourly.get(k)
        bwk_near = bw_hourly_near.get(k)
        bwk_shadow = bw_hourly_shadow.get(k)
        hour = {
            "t": k,
            "height_offshore": pick((off or {}).get("height"), (mar or {}).get("height")),
            "height_spot_model": (sp or {}).get("height"),
            "swell_offshore": (mar or {}).get("swell_height"),
            "swell_model": (mar or {}).get("swell_model"),
            "secondary_swell_height": (mar or {}).get("secondary_swell_height"),
            "secondary_swell_dir": (mar or {}).get("secondary_swell_dir"),
            "secondary_swell_period": (mar or {}).get("secondary_swell_period"),
            "bw_height": bwk.get("height") if bwk else None,
            "bw_dir": bwk.get("dir") if bwk else None,
            "bw_period": bwk.get("period") if bwk else None,
            "bw_interpolated": bwk.get("interpolated") if bwk else None,
            # 24.11.2026 (S29 c, fysikk-kontrollørens variant A'): lengste toppperiode ved punktet i en EKTE
            # modelltime (ikke interpolert) innen ±3 timer. Bare lagring: ratingen leser den ikke så lenge
            # rating.LONG_SEA_AS_SWELL er av (på for Unstad fra S40). None når BarentsWatch mangler i timen eller i hele vinduet.
            "bw_period_real_max_3h": sources.bw_real_period_max(bw_hourly, k) if bwk else None,
            # Maks bølgehøyde fra BarentsWatch - bare til visning, se
            # sources.barentswatch_point sin docstring for hvorfor.
            "bw_height_max": bwk.get("max_height") if bwk else None,
            # 27.09.2026: hvilken BarentsWatch-kilde/fil punktet kom fra -
            # permanent sjekk (se ROADMAP og STATUS.md, "test source/
            # fileSource-hypotesen med data"). None for interpolerte timer
            # (ingen ekte kilde for en syntetisk mellomverdi). Brukes ALDRI
            # til å velge eller endre verdier - bare rapportert.
            "bw_source": bwk.get("source") if bwk else None,
            "bw_file_source": bwk.get("file_source") if bwk else None,
            # Rå (ukonvertert) BarentsWatch-retning - bare til
            # plausibilitetssjekken under, ALDRI brukt i ratingen (bw_dir,
            # over, er den konverterte "fra"-verdien som brukes der).
            "bw_dir_raw": bwk.get("dir_raw") if bwk else None,
            # 150 m-punktet, bare til sammenligning (Logger-fanen). Brukes
            # ALDRI i ratingen eller kalibreringen - bw_height (over) er det.
            "bw_height_near": bwk_near.get("height") if bwk_near else None,
            # 14.10.2026: skyggepunktet (Theodors nål) - bare til sammenligning, aldri i ratingen
            "bw_height_shadow": bwk_shadow.get("height") if bwk_shadow else None,
            "dir_offshore": dir_off,
            "dir_spot": dir_spot,
            "turn": turn,
            "period": (mar or {}).get("period"),
            # 07.10.2026, Theodors oppgave (energien skal måles likt som
            # surf-forecast): svellets TOPPERIODE, bare til energy_kj() (se
            # rating.energy_period()) - "period" over er fortsatt
            # middelperioden, uendret, brukt i surfehøyde-formelen som før.
            "swell_peak_period": (mar or {}).get("peak_period"),
            # 16.10.2026 (robust svell ute, sources.despike_swell()): timen er erstattet av snittet av naboene -
            # originalverdiene fra GFS her, så en erstattet time aldri ser ut som et ekte modelltall (kontrollør).
            "swell_despiked": (mar or {}).get("swell_despiked"),
            # 24.11.2026 (S29 c del 1, Theodors ja i svar.md 23.11.2026): den samlede sjøen ute (høyde, retning,
            # middelperiode, samme Open-Meteo-kilde som svellet) og GFS sin vindsjø-del. BARE LAGRING, så en regel
            # for lang sjø som GFS kaller vindsjø kan prøves bakover (Unstad 21.11.2026). Ratingen leser dem ikke
            # der regelen for lang sjø ikke slår til (rating.long_sea(), på for Unstad fra S40). height_offshore over er met.no først, derfor egen totalhøyde.
            # Mangler: None, aldri 0 (sources._total_and_wind_wave()).
            # total_model: "gfs" eller "standard" - vindsjø-delen er alltid GFS (se sources._total_and_wind_wave()).
            # Svellhøyden over skaleres og glattes etter skjøten, vindsjø-høyden gjør ikke det: ikke legg dem sammen der.
            "total_model": (mar or {}).get("total_model"),
            "total_height_offshore": (mar or {}).get("total_height"),
            "total_dir_offshore": (mar or {}).get("total_dir"),
            "total_period_offshore": (mar or {}).get("total_period"),
            "wind_wave_height_offshore": (mar or {}).get("wind_wave_height"),
            "wind_wave_dir_offshore": (mar or {}).get("wind_wave_dir"),
            "wind_wave_period_offshore": (mar or {}).get("wind_wave_period"),
            "water_temp": (sp or {}).get("water_temp"),
            **(w or {}),
            "light": light,
            "daylight": light != "mørkt",  # brukbart lys, også skumring i mørketida
            "tide": tidemod.state_at(tides, t + dt.timedelta(minutes=30)) if tides else None,
        }
        if sanitize_hour_fields(hour):
            gust_lower_than_wind += 1
        hour_inn = dict(hour)   # inndata FØR ratingen - skyggeratingen under skal ikke arve i-bruk-ratingens utdata
        hour.update(rate(hour, spot))
        # 15.10.2026 (Theodors oppgave, skyggemodus 14 dager for BarentsWatch-punktene): ratingen
        # regnet med SKYGGEPUNKTET sine BarentsWatch-tall (høyde, retning, periode, maks) - lagres
        # bare (surf_height_shadow/stars_shadow), appen og kalibreringen bruker aldri dem. For
        # spots med surf_factor_prior (Unstad) også uten prioren (surf_height_shadow_noprior),
        # siden prioren trolig kompenserer for at dagens punkt ligger i brytesonen. Mangler
        # skyggepunktet tall for timen: None, aldri 0.
        hour["surf_height_shadow"] = hour["stars_shadow"] = hour["surf_height_shadow_noprior"] = None
        if bwk_shadow and bwk_shadow.get("height") is not None:
            hour_sh = {**hour_inn, "bw_height": bwk_shadow.get("height"), "bw_dir": bwk_shadow.get("dir"),
                       "bw_dir_raw": bwk_shadow.get("dir_raw"), "bw_period": bwk_shadow.get("period"),
                       "bw_height_max": bwk_shadow.get("max_height"), "bw_interpolated": bwk_shadow.get("interpolated"),
                       "bw_period_real_max_3h": sources.bw_real_period_max(bw_hourly_shadow, k)}
            r_sh = rate(hour_sh, spot)
            hour["surf_height_shadow"], hour["stars_shadow"] = r_sh["surf_height"], r_sh["stars"]
            if spot.get("surf_factor_source") == "prior":
                r_np = rate(hour_sh, {**spot, "surf_factor": SURF_FACTOR_DEFAULT, "surf_factor_source": "standard"})
                hour["surf_height_shadow_noprior"] = r_np["surf_height"]
        # ROADMAP oppgave B: sone, dag frem og sikkerhet i prosent (kapper
        # ALDRI stjernene - bare merket). "målt" når spoten har nok
        # sammenligninger for dette antallet dager frem, ellers "anslag".
        hour["day"] = day
        hour["zone"] = longrange.zone_for(hour["height_source"], day)
        hour["confidence"], hour["confidence_source"] = longrange.confidence_for(ledger, spot["id"], day)
        hours.append(hour)

    if not hours and horizon:
        # Kildene rapporterte data (horisont > 0), men ingen enkelttime hadde
        # verken met.no- eller Open-Meteo-data på forventet klokkeslett - tyder
        # på at klokkeslettene i kildene ikke stemmer med "now" som ventet.
        # Logg nok til å diagnostisere uten en ny runde med skjermbilder.
        expected_k = sources.hour_key(now)
        REPORT.append((name, "Ingen timer bygget", "feil",
                       f"horisont {horizon}t men 0 bygget. Ventet nøkkel {expected_k}. "
                       f"met.no hav (spot): {min(ocean_spot) if ocean_spot else '-'} .. {max(ocean_spot) if ocean_spot else '-'} ({len(ocean_spot)}t). "
                       f"Open-Meteo: {min(marine) if marine else '-'} .. {max(marine) if marine else '-'} ({len(marine)}t)."))

    gfs_hours = sum(1 for h in hours if h.get("swell_model") == "gfs")
    std_hours = sum(1 for h in hours if h.get("swell_model") == "standard")
    total_fallback_hours = sum(1 for h in hours if h.get("swell_model") == "total_fallback")
    none_hours = sum(1 for h in hours if h.get("swell_model") is None)
    # 07.10.2026, Theodors rettelse (ROADMAP-oppfølging, Lyngen-spotene):
    # samme telling som none_hours over, men brutt ned PER SONE - til å
    # oppdage et nytt GFS-rutenett-hull (se offshore_longrange over) hos
    # ANDRE spots tidlig, før noen legger merke til "-" i appen selv.
    # 07.10.2026, fysikk-kontrollørens presisering: `hours` her er de
    # TYNNEDE utdata-RADENE (etter longrange.keep_row(), hver 6. time i
    # langtid-sonen) - IKKE de samme rå timetallene som "Svell
    # (langtid-reserve)"-raden over teller. To ulike, men begge riktige,
    # enheter - presisert i teksten under for å unngå forveksling.
    none_by_zone = {z: sum(1 for h in hours if h.get("swell_model") is None and h.get("zone") == z)
                     for z in ("barentswatch", "reserve", "langtid")}
    # S1 (10.10.2026): «delvis» når GFS Wave ikke ga en eneste time selv om det
    # finnes svelldata - da har GFS-kallene feilet (samlekall OG enkeltkall), og
    # dag 1-9 kommer fra standardmodellen. Skal være synlig uten å lese tallet.
    REPORT.append((name, "Svellmodell", "ok" if (gfs_hours or not (std_hours or total_fallback_hours)) else "delvis",
                   f"GFS Wave {gfs_hours}t, standardmodell (reserve) {std_hours}t, "
                   f"totalhøyde-reserve {total_fallback_hours}t, ingen svelldata {none_hours}t "
                   f"(rader uten svelldata: BarentsWatch-sonen {none_by_zone['barentswatch']}, "
                   f"reserve-sonen {none_by_zone['reserve']}, langtid-sonen {none_by_zone['langtid']})"))
    # 06.10.2026, Theodors rettelse (punkt 6, se CLAUDE.md): fornuftssjekk -
    # tilfeller der tallene motsier hverandre, telt per sone (ikke bare
    # totalt), til å fange nye varianter av "manglende data tolket som 0"
    # tidlig, i kilderapporten, uten å vente på at noen legger merke til det
    # i appen.
    sanity_zones = ("barentswatch", "reserve", "langtid")
    height_no_swell = {z: 0 for z in sanity_zones}
    zero_period = {z: 0 for z in sanity_zones}
    for h in hours:
        z = h.get("zone")
        if z not in height_no_swell:
            continue
        if (h.get("height_offshore") or 0) > 1 and not h.get("swell_offshore"):
            height_no_swell[z] += 1
        if h.get("period") == 0:
            zero_period[z] += 1
    sanity_hits = sum(height_no_swell.values()) + sum(zero_period.values()) + gust_lower_than_wind
    sanity_txt = (f"totalhøyde over 1 m men svell 0/mangler: BarentsWatch {height_no_swell['barentswatch']}, "
                  f"reserve {height_no_swell['reserve']}, langtid {height_no_swell['langtid']}. "
                  f"Periode nøyaktig 0: BarentsWatch {zero_period['barentswatch']}, reserve {zero_period['reserve']}, "
                  f"langtid {zero_period['langtid']}. Kast lavere enn vind (nullstilt): {gust_lower_than_wind}.")
    REPORT.append((name, "Fornuftssjekk (manglende data)", "ok" if sanity_hits == 0 else "feil", sanity_txt))
    zones = {z: sum(1 for h in hours if h.get("zone") == z) for z in ("barentswatch", "reserve", "langtid")}
    winds = {w: sum(1 for h in hours if h.get("wind_source") == w) for w in ("metno", "openmeteo")}
    REPORT.append((name, "Soner (rader)", "ok", f"BarentsWatch {zones['barentswatch']}, reserve {zones['reserve']}, langtid {zones['langtid']} (hver 6. time)"))
    REPORT.append((name, "Vindkilde (rader)", "ok" if winds["metno"] else "tom",
                   f"met.no {winds['metno']}, Open-Meteo GFS {winds['openmeteo']}, ingen {len(hours) - winds['metno'] - winds['openmeteo']}"))

    # 27.09.2026: hvilke BarentsWatch source/fileSource-kombinasjoner som
    # faktisk ble brukt denne kjøringen - permanent sjekk (se ROADMAP og
    # STATUS.md, "test source/fileSource-hypotesen med data"). Bare
    # RÅ (ikke-interpolerte) timer har en ekte kilde å telle.
    bw_sources = {}
    for h in hours:
        if h.get("bw_interpolated"):
            continue
        if h.get("bw_source") is None and h.get("bw_file_source") is None:
            continue
        key = (h.get("bw_source"), h.get("bw_file_source"))
        bw_sources[key] = bw_sources.get(key, 0) + 1
    if bw_sources:
        src_txt = ", ".join(f"{src or '?'} / {file_src or '?'}: {n}t" for (src, file_src), n in sorted(bw_sources.items()))
        REPORT.append((name, "BarentsWatch source/fileSource", "ok", src_txt))

    bw_plausibility_report(hours, name)

    low_adj = low_adjustment_warning(hours, name, spot)
    if low_adj:
        LOW_ADJUSTMENT_WARNINGS.append(low_adj)

    bw_lee = bw_point_in_lee_warning(hours, spot, name)
    if bw_lee:
        BW_LEE_WARNINGS.append(bw_lee)

    if STALE_SOURCE_WARN:   # S127, prototype bak bryter: bare et varsel øverst i kilderapporten
        stale = stale_source_warning(hours, name)
        if stale:
            STALE_SOURCE_WARNINGS.append(stale)

    # 27.09.2026, andre runde: BarentsWatch-retning over 150 grader fra facing
    # betyr nå bare at bølgene ved punktet faktisk går ut fra land (ordinær
    # straff, retningsfaktor 0 - se rating.spot_direction_factor), IKKE et
    # feiltegn i seg selv. MEN hvis konvensjonen ("mot"->"fra", +180) skulle
    # bli feil igjen en gang i fremtiden, ville det vise seg nettopp som en
    # bølge av slike >150-timer akkurat når det samtidig ER ekte svell ute
    # mot vinduet - det skal en fungerende konvensjon aldri gi mye av.
    # Sikring på SPOTNIVÅ (ikke per time), endrer ALDRI ratingen automatisk.
    warning = convention_warning(hours, spot, name)
    if warning:
        CONVENTION_WARNINGS.append(warning)

    new_pairs = calibrate.bw_pairs_for_run(hours, run_id, spot)
    merged_pairs = calibrate.merge_bw_pairs(bw_pairs_existing, new_pairs, now)
    bw_calib[spot["id"]] = merged_pairs
    bw_days = len({p["t"][:10] for p in merged_pairs})

    # Del B: nye eksponeringspar bygges FRA hours (trenger swell_share,
    # sources_disagree osv. - rate() sitt resultat), og lagres for BRUK NESTE
    # KJØRING (se kommentaren over exposure_pairs_existing lenger opp).
    pair_stats = {}
    new_exposure_pairs = exposure_learn.exposure_pairs_for_run(hours, run_id, spot, stats=pair_stats)
    merged_exposure_pairs = exposure_learn.merge_pairs(exposure_pairs_existing, new_exposure_pairs, now)
    exposure_shadow_report(name, spot, le, exposure_smoothed, exposure_pairs_existing, new_exposure_pairs, pair_stats, transfer_value)
    exposure_learned_data[spot["id"]] = merged_exposure_pairs
    exposure_override_suggestions = exposure_learn.override_removal_suggestions(
        spot.get("exposure_override"), learned_kort, learned_lang)

    # exposure_smoothed/exposure_raw/exposure_smoothed_lang/exposure_smoothed_kort
    # er interne tall (én per grad) bare til bruk i rate() over - ikke noe
    # appen trenger å vise, ekskludert fra utdata. exposure_distance_km/
    # exposure_width_km (06.10.2026) er samme slags tabell, bare til
    # rating.blocked_by_near_obstacle() - resultatet (directness/bw_confirms
    # per time) er allerede i hours, ikke rå-tabellene selv.
    _internal_keys = {"exposure_smoothed", "exposure_raw", "exposure_smoothed_lang", "exposure_smoothed_kort",
                       "surf_factor_source", "exposure_distance_km", "exposure_width_km"}
    public = {k: v for k, v in spot.items() if not k.startswith("_") and k not in _internal_keys}
    # 06.10.2026, Theodors rettelse (punkt 4): var 4 dager (funksjonens egen
    # standardverdi) - for kort til et 16-dagers varsel. Dag 9-16 viste
    # dermed "–" for lys/mørketid der appen faktisk har time- og
    # dagbrikke-data (langtid-sonen).
    light_days = sun.light_days(s["lat"], s["lon"], now, days=longrange.DAYS)
    calibration = {
        **learned,
        "transfer_logs": learned.get("transfer"),
        "transfer_bw": calibrate.bw_transfer(merged_pairs),
        "bw_pairs": len(merged_pairs),
        "bw_days": bw_days,
        "transfer_used": transfer_value,
        "transfer_source": transfer_source,
        "surf_factor_used": surf_factor_value,
        "surf_factor_source": surf_factor_source,
        "surf_factor_prior_n": spot.get("surf_factor_prior_n"),
        # Del B, ROADMAP oppgave 4 - hvor mye eksponering som er lært akkurat
        # nå (par fra FØR denne kjøringen, se over), til Logger-fanen og
        # STATUS.md.
        "exposure_pairs": len(merged_exposure_pairs),
        "exposure_buckets_learned_lang": len(learned_lang),
        "exposure_buckets_learned_kort": len(learned_kort),
        "exposure_override_suggestions": exposure_override_suggestions,
        # Theodor 14.10.2026: del B i skyggemodus - vises, påvirker ikke ratingen
        "exposure_learned_mode": "aktiv" if EXPOSURE_LEARNED_IN_RATING else "skygge",
        "exposure_transfer_shadow": round(le["transfer_lang"], 3) if le["transfer_lang"] is not None else None,
        "exposure_pairs_new": len(new_exposure_pairs),
        "exposure_pairs_blocked_near": pair_stats.get("naer_hindring", 0),
        # ROADMAP oppgave B: treffprosent per antall dager frem (Logger-fanen),
        # fra kjøringene FØR denne (denne kjøringens egen scoring skjer etter
        # at spotene er bygget, se main()).
        "accuracy": longrange.accuracy_table(ledger, spot["id"]),
        # Til figuren i Logger-fanen: én rad per 10-graders bøtte. "geometrisk"
        # er del C sin glattede kurve midt i bøtta (uendret av del B) - til
        # sammenligning med det som faktisk er lært.
        "exposure_curve": ([
            {
                "from": b * 10, "to": b * 10 + 9,
                "geometric": round(exposure_smoothed[b * 10 + 5], 3),
                "learned_lang": round(learned_lang[b], 3) if b in learned_lang else None,
                "learned_kort": round(learned_kort[b], 3) if b in learned_kort else None,
                "pairs_lang": counts_lang.get(b, 0),
                "pairs_kort": counts_kort.get(b, 0),
            }
            for b in range(36)
        ] if exposure_smoothed is not None else None),
    }
    out = {**public, "hours": hours, "tide_events": tides, "bw_until": bw_until,
           "calibration": calibration, "light_days": light_days}
    if BW_DEEP_POINTS_LOG and spot.get("id") in BW_DEEP_POINTS:
        out[BW_DEEP_KEY] = bw_deep_log(spot, bw_used, bw_raw_shadow, bw_raw_deep, bw_fallback)
    return out


def _bw_row(v):
    """[høyde, retning (fra), topperiode, maks, kilde, fil] for én rå BarentsWatch-time. Perioden er BarentsWatch sin
    TOPPERIODE (totalPeakPeriod), ikke GFS sin middelperiode - derfor feltnavnet periode_topp. Mangler: None, aldri 0."""
    v = v or {}
    return [v.get("height"), v.get("dir"), v.get("period"), v.get("max_height"), v.get("source"), v.get("file_source")]


def bw_deep_log(spot, bw_used, bw_raw_shadow, bw_raw_deep, bw_fallback=False):
    """S89 d: én spot sin logg for kjøringen - de dype punktene og, til sammenligning, punktet i bruk og
    skyggepunktet (de er allerede hentet, ingen ekstra kall). Bare rå timer (ikke interpolerte). Et punkt
    uten svar gir en tom timeliste, aldri 0."""
    pts = {"i_bruk": {**(spot.get("barentswatch_point_near" if bw_fallback else "barentswatch_point") or {})}, "skygge": {**(spot.get("barentswatch_point_shadow") or {})},
           **{k: dict(v) for k, v in BW_DEEP_POINTS.get(spot.get("id"), {}).items()}}
    series = {"i_bruk": bw_used or {}, "skygge": bw_raw_shadow or {}, **{k: bw_raw_deep.get(k) or {} for k in BW_DEEP_POINTS.get(spot.get("id"), {})}}
    return {"felt": ["hoyde", "retning_fra", "periode_topp", "maks", "source", "file_source"], "punkter": pts,
            "timer": {k: {t: _bw_row(v) for t, v in sorted(ser.items())} for k, ser in series.items()}}


def write_bw_deep_log(now, spots, out_dir=None):
    """S89 d: fjerner sidekanalen fra spotene (så forecast.json er byte-identisk med bryteren av og på) og
    skriver data/bw_deep_points/<kjøring>.json når minst én spot har en logg. Returnerer stien eller None.
    Sidekanalen fjernes ALLTID; en skrivefeil gir en feil-rad i kilderapporten og stopper aldri varselet
    (fysikk-kontrolløren 15.12.2026, samme prinsipp som WW3-lageret)."""
    logs = {s["id"]: s.pop(BW_DEEP_KEY) for s in spots if BW_DEEP_KEY in s}
    if not logs:
        return None
    try:
        d = out_dir or BW_DEEP_DIR
        d.mkdir(parents=True, exist_ok=True)
        p = d / f"{longrange.run_key(now)}.json"
        p.write_text(json.dumps({"issued": now.isoformat(), "spots": logs}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        return p
    except Exception as e:  # noqa: BLE001 - ren logging, aldri en grunn til å stoppe varselet
        print(f"  BarentsWatch dype punkter: loggen ble ikke skrevet (varselet går videre): {str(e)[:160]}")
        REPORT.append(("alle", "BarentsWatch dype punkter (S89 d)", "feil", str(e)[:120]))
        return None


HEALTH_MIN_HOURS = 48  # færre timer enn dette for en spot er et tegn på at kildene sviktet


def health_check(spots):
    """ROADMAP oppgave G (overvåking av henteren), 07.10.2026: enkel
    helsesjekk av en ferdig kjøring - alle spots har data fra hver kilde,
    ingen tomme eller ugyldige tall, horisont som forventet. Legger rader i
    kilderapporten og returnerer en liste problemer (tom = frisk). Hvert
    problem sendes som driftsvarsel til Theodor (notify.alert()) av main().

    Kildene sjekkes på det som faktisk ender i forecast.json per time (ikke
    på REPORT-radene) - det er det appen ser. "Mangler for alle spots" er
    kriteriet (ROADMAP): én spot uten BarentsWatch er normalt (punktet kan
    ligge utenfor dekningen), alle uten er et utfall eller en utgått nøkkel.
    BarentsWatch sjekkes bare når nøkler finnes (BW_CLIENT_ID) - lokalt og
    i testene finnes de ikke, og det er ikke et utfall."""
    problems = []
    n = len(spots)
    if not n:
        REPORT.append(("alle", "Helsesjekk", "feil", "ingen spots bygget"))
        return ["ingen spots bygget"]
    checks = [
        ("met.no vind", lambda s: any(h.get("wind_source") == "metno" for h in s["hours"])),
        ("Open-Meteo svell ute", lambda s: any(h.get("swell_offshore") is not None for h in s["hours"])),
        ("Kartverket tidevann", lambda s: any(h.get("tide") is not None for h in s["hours"])),
    ]
    if os.environ.get("BW_CLIENT_ID"):
        checks.append(("BarentsWatch", lambda s: any(h.get("bw_height") is not None for h in s["hours"])))
    else:
        REPORT.append(("alle", "Helsesjekk: BarentsWatch", "info", "ingen nøkler i miljøet - ikke sjekket"))
    for label, fn in checks:
        ok = sum(1 for s in spots if fn(s))
        REPORT.append(("alle", f"Helsesjekk: {label}", "ok" if ok == n else ("feil" if ok == 0 else "delvis"),
                       f"{ok} av {n} spots har data"))
        if ok == 0:
            problems.append(f"{label} mangler for alle {n} spots")
    for s in spots:
        hrs = s.get("hours") or []
        if len(hrs) < HEALTH_MIN_HOURS:
            problems.append(f"{s['name']}: bare {len(hrs)} timer i varselet (ventet minst {HEALTH_MIN_HOURS})")
        bad = [h.get("t") for h in hrs
               if not (isinstance(h.get("stars"), int) and 0 <= h["stars"] <= 5)
               or any(isinstance(v, float) and (math.isnan(v) or math.isinf(v)) for v in h.values())]
        if bad:
            problems.append(f"{s['name']}: {len(bad)} timer med ugyldige tall (første {bad[0]})")
    REPORT.append(("alle", "Helsesjekk", "ok" if not problems else "feil",
                   "; ".join(problems) if problems else f"alle {n} spots har data, gyldige tall og minst {HEALTH_MIN_HOURS} timer"))
    return problems


# WW3 4 km (met.no) som ANNENMENING i kilderapporten - Theodors ja
# 07.10.2026 etter testlaben (se STATUS.md): WW3 så svellet 1,1-1,8 ganger
# høyere enn GFS ved alle havpunkter, og uenig om retningen ved Unstad 26.09.
# Vises bare - ALDRI brukt i tallene. Tidsstyrt av WW3_ENABLED (tester slår
# den av; thredds.met.no nås ikke fra alle miljøer).
WW3_ENABLED = os.environ.get("NORDSURF_WW3", "1") != "0"
WW3_DISAGREE_RATIO = 1.5   # høyde: mer enn 1,5× den ene eller andre veien ...
WW3_MIN_HEIGHT = 0.5       # ... og bare når minst én av høydene er over 0,5 m (ellers støy)
WW3_DISAGREE_DEG = 30      # retning: mer enn 30 grader
WW3_BUDGET_S = 240         # samlet frist for annenmening + lagring, 27 spots × ett kall (CLAUDE.md: ingenting uten tidsgrense)
WW3_LABEL = "WW3 4 km (annenmening, ikke kilde)"


def ww3_compare(hours, ww3_hours):
    """Sammenligner GFS-svellet ute (timer med swell_model "gfs" - standard-
    modellen og total_fallback er ikke GFS-svell og hoppes over, fysikk-
    kontrollørens punkt 07.10.2026) time for time med WW3 sin svellpartisjon
    (phs1/ptp1/pdir1, allerede "fra"-retning). Returnerer (status, detaljer)
    for kilderapporten, eller None uten felles timer. Snitt over felles timer
    (periode og retning bare der begge har tall), pluss antall timer uenige
    i HØYDE (over WW3_DISAGREE_RATIO fra hverandre, og minst én over
    WW3_MIN_HEIGHT) og i RETNING (over WW3_DISAGREE_DEG) hver for seg. Status
    "uenig" når over halvparten av timene er uenige i minst én av delene -
    en pekepinn for Theodor, ingen effekt på ratingen."""
    pairs, skipped = [], 0
    for h in hours:
        w = ww3_hours.get(h.get("t"))
        if not w or w.get("phs1") is None or h.get("swell_offshore") is None:
            continue
        if h.get("swell_model") != "gfs":
            skipped += 1
            continue
        pairs.append((h, w))
    if not pairs:
        return None
    n = len(pairs)
    g_h = sum(h["swell_offshore"] for h, _ in pairs) / n
    w_h = sum(w["phs1"] for _, w in pairs) / n
    per = [(h["period"], w["ptp1"]) for h, w in pairs if h.get("period") and w.get("ptp1")]
    dirs = [((w["pdir1"] - h["dir_offshore"] + 180) % 360) - 180 for h, w in pairs if h.get("dir_offshore") is not None and w.get("pdir1") is not None]
    bad_h = bad_d = bad_any = 0
    for h, w in pairs:
        a, b = h["swell_offshore"], w["phs1"]
        dh = max(a, b) > WW3_MIN_HEIGHT and ((min(a, b) <= 0) or max(a, b) / min(a, b) > WW3_DISAGREE_RATIO)
        dd = h.get("dir_offshore") is not None and w.get("pdir1") is not None and angle_diff(h["dir_offshore"], w["pdir1"]) > WW3_DISAGREE_DEG
        bad_h += dh
        bad_d += dd
        bad_any += dh or dd
    ratio = f"{w_h / g_h:.2f}×" if g_h > 0 else "–"
    parts = [f"svell snitt WW3 {w_h:.2f} m mot GFS {g_h:.2f} m ({ratio})"]
    if per:
        parts.append(f"toppperiode Tp (WW3) {sum(b for _, b in per) / len(per):.1f} s mot middelperiode (GFS) {sum(a for a, _ in per) / len(per):.1f} s i {len(per)} felles timer (Tp ligger normalt 10-30 % over)")
    if dirs:
        parts.append(f"retning WW3 − GFS {sum(dirs) / len(dirs):+.0f}° i snitt, {sum(abs(x) for x in dirs) / len(dirs):.0f}° i absolutt snitt")
    parts.append(f"uenig i {bad_any} av {n} timer (høyde over {WW3_DISAGREE_RATIO}× i {bad_h}, retning over {WW3_DISAGREE_DEG}° i {bad_d})")
    if skipped:
        parts.append(f"{skipped} timer uten GFS-svell hoppet over")
    parts.append("vises bare, ikke brukt i tallene")
    return ("uenig" if bad_any > n / 2 else "ok"), "; ".join(parts).replace(".", ",")


def ww3_second_opinion(spots, budget_s=WW3_BUDGET_S, store_skip=()):
    """Henter WW3 ved hvert havpunkt fra siste fil i ww3_4km_latest_files
    (indeks slått opp i tidsaksen - se ww3_archive.py), LAGRER alle feltene
    66 timer fram i data/ww3/runs/ (oppgave 3, Theodors ja 09.12.2026 - en
    fil per WW3-utstedelse, se ww3_archive.store_latest) og legger én rad per
    spot i kilderapporten. Spots i `store_skip` (status «hemmelig») hentes
    ikke og lagres ikke (git-repoet er offentlig). Samlet frist
    budget_s: spots som ikke rekkes får raden "tom"/"tidsgrense nådd".
    Feiler ALDRI videre - varselet er allerede skrevet når dette kjører, og en
    WW3-feil skal aldri stoppe det (én linje i loggen og en feil-rad)."""
    if not WW3_ENABLED:
        return
    import time as _time
    deadline = _time.monotonic() + budget_s
    try:
        import ww3_archive as wa
        stored = [s for s in spots if s["id"] not in store_skip]
        url, t0, hours_by_spot, notes = wa.store_latest(stored, deadline)
        note = dict(notes)
        print(f"  WW3 {t0:%Y-%m-%dT%H}Z: {len(hours_by_spot)} spots lagret/lest, {len(notes)} uten tall")
        for s in spots:
            w = hours_by_spot.get(s["id"])
            if w is None:
                why = note.get(s["id"], "ikke hentet (hemmelig)" if s["id"] in store_skip else "mangler")
                REPORT.append((s["name"], WW3_LABEL, "feil" if why.startswith("feil") else "tom", why))
                continue
            res = ww3_compare(s["hours"], w)
            REPORT.append((s["name"], WW3_LABEL, *res) if res else (s["name"], WW3_LABEL, "tom", "ingen felles timer med GFS-svell"))
    except Exception as e:  # noqa: BLE001 - WW3 er annenmening og lager, aldri en grunn til å stoppe varselet
        print(f"  WW3 feilet (varselet går videre): {str(e)[:160]}")
        REPORT.append(("alle", WW3_LABEL, "feil", str(e)[:120]))


def write_report():
    lines = ["| Spot | Kilde | Status | Detaljer |", "|---|---|---|---|"]
    lines += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in REPORT]
    text = "\n".join(lines)
    expo = exposure_report_text()
    if expo:
        text += "\n\n" + expo
    all_warnings = CONVENTION_WARNINGS + LOW_ADJUSTMENT_WARNINGS + BW_LEE_WARNINGS + STALE_SOURCE_WARNINGS
    if all_warnings:
        text = "\n".join(f"**{w}**" for w in all_warnings) + "\n\n" + text
    print("\nKilderapport\n" + text)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("## Kilderapport\n\n" + text + "\n")


def run_now():
    """Kjøringens time. S6: matrisejobbene får forjobbens tid (NORDSURF_NOW), så alle regioner regner mot samme
    time selv om jobbene starter på ulike tidspunkt."""
    v = os.environ.get("NORDSURF_NOW")
    if v:
        return dt.datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    return dt.datetime.now(dt.timezone.utc).replace(minute=0, second=0, microsecond=0)


def prepare(now):
    """Felles inndata for en kjøring: loggene, ledgeren, kalibreringen og eksponeringen (fra git)."""
    config = json.loads(SPOTS.read_text(encoding="utf-8"))
    return {
        "config": config, "now": now, "run_id": now.isoformat(),
        "logs": safe("alle", "Loggene dine (GitHub)", sources.github_logs, default=[]),
        "ledger": longrange.load_ledger(LEDGER),
        "bw_calib": json.loads(BW_CALIB.read_text(encoding="utf-8")) if BW_CALIB.exists() else {},
        "exposure_data": json.loads(EXPOSURE_BASELINE.read_text(encoding="utf-8")) if EXPOSURE_BASELINE.exists() else {},
        "exposure_learned_data": json.loads(EXPOSURE_LEARNED.read_text(encoding="utf-8")) if EXPOSURE_LEARNED.exists() else {},
        "enabled": [s for s in config["spots"] if s.get("enabled")],
    }


def prefetch_openmeteo(enabled):
    # S1 (ROADMAP oppgave S): Open-Meteo hentes i samlekall FØR spot-løkka
    # (ett kall per modell for alle havpunkt, ett for alle vindpunkt) og
    # mellomlagres - spot-løkka under finner svarene i mellomlageret og gjør
    # ingen Open-Meteo-kall selv med mindre samlekallet feilet for punktet.
    sources.openmeteo_clear_cache()
    marine_points = [(s["offshore"]["lat"], s["offshore"]["lon"]) for s in enabled]
    marine_points += [(s["offshore_longrange"]["lat"], s["offshore_longrange"]["lon"]) for s in enabled if s.get("offshore_longrange")]
    wind_points = [(s["spot"]["lat"], s["spot"]["lon"]) for s in enabled]
    try:
        st = sources.openmeteo_prefetch(marine_points, wind_points)
        REPORT.append(("alle", "Open-Meteo samlekall", "ok" if not st.get("failed") else "delvis",
                       f"{st.get('points', 0)} unike punkt ({st.get('jobs', 0)} punkt×modell) i {st.get('calls', 0)} kall, "
                       f"{st.get('failed', 0)} kall feilet (hentes enkeltvis), {st.get('cached', 0)} fra mellomlager"))
    except Exception as e:  # noqa: BLE001 - samlekallet er bare en snarvei, løkka henter enkeltvis
        REPORT.append(("alle", "Open-Meteo samlekall", "feil", str(e)[:120]))
        print(f"  Open-Meteo samlekall feilet: {e}")


def build_spots(ctx, subset):
    return [build_spot(s, ctx["now"], calibrate.learn(s["id"], ctx["logs"]), ctx["bw_calib"], ctx["run_id"],
                       ctx["exposure_data"], ctx["exposure_learned_data"], ctx["ledger"]) for s in subset]


def finish(ctx, spots):
    now = ctx["now"]
    deep = write_bw_deep_log(now, spots)   # S89 d: FØR forecast.json - sidekanalen skal aldri dit
    if deep:
        REPORT.append(("alle", "BarentsWatch dype punkter (S89 d)", "ok", f"logget til {deep.name}, brukes ikke i ratingen"))
    forecast = {"generated": now.isoformat(), "spots": spots,
                "notify": {k: v for k, v in notify.load_settings().items() if not k.startswith("_")}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(forecast, ensure_ascii=False), encoding="utf-8")
    print(f"Skrev {OUT}")
    # ROADMAP oppgave B: arkiver denne kjøringen (små filer), mål eldre
    # varsel mot fasit (denne kjøringens nærmeste timer + loggene), lagre.
    longrange.write_archive(now, spots, ARCHIVE_DIR)
    pruned = longrange.prune_archives(now, ARCHIVE_DIR)
    scored_now, scored_logs = longrange.score_runs(now, spots, ctx["logs"], ctx["ledger"], ARCHIVE_DIR)
    longrange.save_ledger(ctx["ledger"], LEDGER)
    REPORT.append(("alle", "Treffsikkerhet (langtid)", "ok",
                   f"{scored_now} nye sammenligninger mot eget varsel, {scored_logs} mot logger, {pruned} arkiv slettet"))
    BW_CALIB.parent.mkdir(parents=True, exist_ok=True)
    BW_CALIB.write_text(json.dumps(ctx["bw_calib"], ensure_ascii=False, indent=1), encoding="utf-8")
    EXPOSURE_LEARNED.parent.mkdir(parents=True, exist_ok=True)
    EXPOSURE_LEARNED.write_text(json.dumps(ctx["exposure_learned_data"], ensure_ascii=False, indent=1), encoding="utf-8")
    notify.run(forecast, now)
    # annenmening i kilderapporten og WW3-lager i data/ww3/runs/, aldri i tallene
    ww3_second_opinion(spots, store_skip={s["id"] for s in ctx["enabled"] if s.get("status") == HEMMELIG})
    # ROADMAP oppgave G: helsesjekk til slutt (alt over er skrevet uansett -
    # et halvdårlig varsel er bedre enn ingen), ett driftsvarsel per problem.
    for problem in health_check(spots):
        notify.alert("Nordsurf: henteren har et problem", problem, problem, now)
    write_report()


def main():
    """Sekvensiell kjøring (som før S6, og reserven i forecast.yml): alle spots i én prosess."""
    ctx = prepare(run_now())
    prefetch_openmeteo(ctx["enabled"])
    finish(ctx, build_spots(ctx, ctx["enabled"]))


# ---------------------------------------------------------------------------
# S6 (ROADMAP seksjon S): henter per region som matrise i GitHub Actions.
#   forjobb:  python fetcher/fetch.py --forjobb DIR      tid + Open-Meteo-samlekallet for ALLE punkt (én takt mot
#             Open-Meteo), skrevet til DIR (artifact); regionlista til $GITHUB_OUTPUT («regions»)
#   region:   python fetcher/fetch.py --region NAVN --fra DIR --til DIR2   bygger regionens spots med forjobbens
#             tid og Open-Meteo-svar (ingen egne Open-Meteo-kall når samlekallet lyktes), skriver DIR2/region-<slug>.json
#   samle:    python fetcher/fetch.py --samle DIR2 --fra DIR   setter sammen i spots.json-rekkefølge og gjør resten
#             som før (forecast.json, arkiv, treffsikkerhet, kalibrering, varsler, helsesjekk, kilderapport)
# Loggene (privat repo) hentes i hver jobb og legges ALDRI i en artifact (offentlige i et offentlig repo).
# Byte for byte samme forecast.json og læringsdata som main() - test_matrise.py sjekker det.
# ---------------------------------------------------------------------------
UTEN_REGION = "Uten region"
HEMMELIG = "hemmelig"


def offentlige(enabled):
    """Spots som kan gå gjennom matrisens artifacts (offentlige i et offentlig repo) - aldri status «hemmelig»
    (CLAUDE.md). De hemmelige hentes av samlejobben selv, uten artifact, så henteren kan fortsatt lære på dem."""
    return [s for s in enabled if s.get("status") != HEMMELIG]


def region_of(spot):
    return spot.get("region") or UTEN_REGION


def region_slug(name):
    import re
    import unicodedata
    n = unicodedata.normalize("NFD", name.lower().replace("æ", "ae").replace("ø", "o").replace("å", "a"))
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in n if unicodedata.category(c) != "Mn")).strip("-") or "region"


def regions_in_order(config, enabled):
    order = [r["name"] for r in sorted(config.get("regions", []), key=lambda r: r.get("order", 999))]
    have = []
    for s in enabled:
        r = region_of(s)
        if r not in have:
            have.append(r)
    return [r for r in order if r in have] + [r for r in have if r not in order]


def _om_cache_dump():
    return [[list(k), v] for k, v in sources._OM_CACHE.items()]


def _om_cache_load(items):
    sources.openmeteo_clear_cache()
    for k, v in items:
        sources._OM_CACHE[tuple(k)] = v


def forjobb(out_dir):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    now = run_now()
    config = json.loads(SPOTS.read_text(encoding="utf-8"))
    enabled = offentlige([s for s in config["spots"] if s.get("enabled")])
    prefetch_openmeteo(enabled)
    regions = regions_in_order(config, enabled)
    (out_dir / "meta.json").write_text(json.dumps({"now": now.isoformat(), "regions": regions, "report": REPORT}, ensure_ascii=False), encoding="utf-8")
    (out_dir / "openmeteo.json").write_text(json.dumps(_om_cache_dump(), ensure_ascii=False), encoding="utf-8")
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"regions={json.dumps(regions, ensure_ascii=False)}\n")
    print(f"Forjobb: {now.isoformat()}, {len(regions)} regioner {regions}, {len(sources._OM_CACHE)} Open-Meteo-svar i mellomlageret")


def _meta(from_dir):
    m = json.loads((Path(from_dir) / "meta.json").read_text(encoding="utf-8"))
    os.environ["NORDSURF_NOW"] = m["now"]
    return m


def region_job(name, from_dir, out_dir):
    _meta(from_dir)
    _om_cache_load(json.loads((Path(from_dir) / "openmeteo.json").read_text(encoding="utf-8")))
    ctx = prepare(run_now())
    subset = [s for s in offentlige(ctx["enabled"]) if region_of(s) == name]
    spots = build_spots(ctx, subset)
    ids = [s["id"] for s in subset]
    out = {"region": name, "spots": spots,
           "bw_calib": {i: ctx["bw_calib"][i] for i in ids if i in ctx["bw_calib"]},
           "exposure_learned": {i: ctx["exposure_learned_data"][i] for i in ids if i in ctx["exposure_learned_data"]},
           # loggene hentes i hver jobb - linja om dem står én gang (fra samlejobben)
           "report": [r for r in REPORT if r[1] != "Loggene dine (GitHub)"], "exposure_report": EXPOSURE_REPORT, "convention": CONVENTION_WARNINGS,
           "low_adjustment": LOW_ADJUSTMENT_WARNINGS, "bw_lee": BW_LEE_WARNINGS, "stale_source": STALE_SOURCE_WARNINGS}
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    p = Path(out_dir) / f"region-{region_slug(name)}.json"
    p.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Region {name}: {len(spots)} spots → {p}")


def samle(regions_dir, from_dir):
    meta = _meta(from_dir)
    ctx = prepare(run_now())
    REPORT.extend(tuple(r) for r in meta.get("report", []))
    by_id, missing = {}, []
    for name in meta["regions"]:
        p = Path(regions_dir) / f"region-{region_slug(name)}.json"
        if not p.exists():
            missing.append(name)   # regionjobben feilet: spotene mangler i dette varselet (grunnregelen - aldri 0)
            continue
        r = json.loads(p.read_text(encoding="utf-8"))
        for sp in r["spots"]:
            by_id[sp["id"]] = sp
        ctx["bw_calib"].update(r["bw_calib"])
        ctx["exposure_learned_data"].update(r["exposure_learned"])
        REPORT.extend(tuple(x) for x in r["report"])
        EXPOSURE_REPORT.extend(r["exposure_report"])
        CONVENTION_WARNINGS.extend(r["convention"])
        LOW_ADJUSTMENT_WARNINGS.extend(r["low_adjustment"])
        BW_LEE_WARNINGS.extend(r["bw_lee"])
        STALE_SOURCE_WARNINGS.extend(r.get("stale_source", []))   # .get: regionfiler fra før S127
    # hemmelige spots: hentes her (aldri i en artifact) - eget Open-Meteo-kall for punktene deres
    hemmelige = [s for s in ctx["enabled"] if s.get("status") == HEMMELIG]
    if hemmelige:
        prefetch_openmeteo(hemmelige)
        for sp in build_spots(ctx, hemmelige):
            by_id[sp["id"]] = sp
    # en region som feilet: spotene tas med uten timer (grunnregelen - mangler, aldri 0), så de ikke forsvinner
    # fra oversikten, kartet og favorittene; appen viser «–»/«mangler» for alle timer (publish.py: naa tom, dager «miss»)
    for name in missing:
        REPORT.append(("alle", f"Region {name}", "feil", "regionjobben leverte ikke - spotene står uten timer (mangler) i dette varselet"))
        for s in ctx["enabled"]:
            if region_of(s) == name and s["id"] not in by_id:
                by_id[s["id"]] = mangler_spot(s)
    # samme rekkefølge og samme nøkkelrekkefølge i kalibreringsfilene som den sekvensielle kjøringen
    ordered_ids = [s["id"] for s in ctx["enabled"]]
    bw_old = json.loads(BW_CALIB.read_text(encoding="utf-8")) if BW_CALIB.exists() else {}
    ex_old = json.loads(EXPOSURE_LEARNED.read_text(encoding="utf-8")) if EXPOSURE_LEARNED.exists() else {}
    ctx["bw_calib"] = _ordered(bw_old, ctx["bw_calib"], ordered_ids)
    ctx["exposure_learned_data"] = _ordered(ex_old, ctx["exposure_learned_data"], ordered_ids)
    finish(ctx, [by_id[i] for i in ordered_ids if i in by_id])
    if missing:
        notify.alert("Nordsurf: en region feilet", f"Regionjobb(er) uten resultat: {', '.join(missing)}", "region:" + ",".join(missing), ctx["now"])


def mangler_spot(s):
    """Spoten med meta fra spots.json og ingen timer - for en region der hentingen feilet (aldri 0-verdier)."""
    out = {k: v for k, v in s.items() if not k.startswith("_")}
    out.update(hours=[], henting_feilet=True, bw_until=None)
    return out


def _ordered(old, merged, ids):
    """Nøkkelrekkefølge som når build_spot() fyller dicten i spot-rekkefølge: gamle nøkler der de sto, nye bakerst."""
    out = {k: merged[k] for k in old if k in merged}
    for k in ids:
        if k in merged and k not in out:
            out[k] = merged[k]
    for k in merged:
        if k not in out:
            out[k] = merged[k]
    return out


def cli(argv):
    import argparse
    ap = argparse.ArgumentParser(description="Hent varsel (sekvensielt, eller S6: forjobb/region/samle)")
    ap.add_argument("--forjobb", metavar="DIR")
    ap.add_argument("--region", metavar="NAVN")
    ap.add_argument("--samle", metavar="DIR")
    ap.add_argument("--fra", metavar="DIR")
    ap.add_argument("--til", metavar="DIR")
    a = ap.parse_args(argv)
    if a.forjobb:
        forjobb(a.forjobb)
    elif a.region:
        region_job(a.region, a.fra, a.til)
    elif a.samle:
        samle(a.samle, a.fra)
    else:
        main()


if __name__ == "__main__":
    import sys
    cli(sys.argv[1:])
