"""S2 (ROADMAP oppgave S, Theodors ja 10.10.2026): delte datafiler for appen.

Leser varselet henteren har skrevet (docs/data/forecast.json - fetch.py er
uendret) og skriver filene appen faktisk laster:

  docs/data/oversikt.json       lastes ved åpning: alle spots med spotfeltene
                                (META_FIELDS: vindu, kalibrering, lokale regler ...),
                                nå-timene («naa») og dagssammendragene («dager»,
                                SUMMARY_DAYS døgn). Nå-timene og dagens beste time
                                har BARE feltene forsiden leser (NAA_FIELDS), dagene
                                har i tillegg sitt eget sammendrag - ingen andre timer
  docs/data/spots/<id>.json     lastes når en spot åpnes: alle timene med alle
                                felt unntatt de appen aldri leser (DETAIL_EXCLUDE)
  docs/data/forecast.json       hele varselet UTEN «hemmelig»-spots (publiseres i
                                overgangen for eldre app-versjoner, og er det
                                verktøyene henter - se hent_varsel.sh)

Alle filene har samme «run» (et fingeravtrykk av varselets innhold): appen
blander aldri oversikten fra én kjøring med en detaljfil fra en annen - to
kjøringer i samme time har samme «generated» (fetch.py runder ned til hel time).

Ren omforming - ingen tall regnes eller endres her, feltene kopieres som de
er (og et felt som mangler, mangler fortsatt: aldri 0, se grunnregelen).
Tre visningsregler er unntak, og ingen av dem endrer stjernene: vis_lang_sjo()
(S40), forklar_flatt() (low_reason «flat», R3 funn 3) og lys_klipp() (kantene av
«Best»-vinduet klippes til lyset, R3 funn 2).

Atomisk: alt skrives i en ny mappe ved siden av og byttes inn til slutt
(detaljfilene først, oversikt.json sist), så appen aldri ser en halv kjøring.

Spots med status «hemmelig» publiseres aldri - verken i oversikten, som
detaljfil eller i forecast.json (CLAUDE.md: en statisk side kan ikke holde noe
hemmelig; artifacten «varsel» i et offentlig repo kan lastes ned av alle).

Feltlistene er låst av testene: docs/js skal ikke lese noe felt i
DETAIL_EXCLUDE (test_publish.py), og forsiden skal se lik ut med bare
oversikten som med hele varselet (test_design_browser.py).

Kjør: python fetcher/publish.py [--src docs/data/forecast.json] [--out docs/data]"""
import argparse
import hashlib
import json
import math
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import longrange

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "docs" / "data" / "forecast.json"
OUT = ROOT / "docs" / "data"

# Detaljfila: ALLE timefelt unntatt de som aldri leses av docs/js (målt
# 14.10.2026 mot varselets 67 felt: 55 leses, disse 12 aldri - de blir igjen i
# henterens eget varsel og arkiv). Utelatt-liste, ikke tillatt-liste: et nytt
# felt henteren legger til, kommer med av seg selv - ord og forklaringer kan
# aldri forsvinne stille. test_publish.py sjekker at docs/js ikke leser noen av dem.
DETAIL_EXCLUDE = (
    "breaking_height", "bw_dir_raw", "bw_file_source", "bw_source", "dir_spot", "energy_period_source",
    "height_spot_model", "likely_flat", "spot_direction_offshore", "spot_direction_overridden",
    "swell_peak_period", "turn",
    "surf_height_shadow", "stars_shadow", "surf_height_shadow_noprior",   # 15.10.2026: skyggemodus, bare i forecast.json/arkivet
    # 24.11.2026 (S29 c del 1): samlet sjø og vindsjø-del ute - bare lagring i forecast.json og data/backtest/inputs/
    "total_model", "bw_period_real_max_3h", "total_height_offshore", "total_dir_offshore", "total_period_offshore",
    "wind_wave_height_offshore", "wind_wave_dir_offshore", "wind_wave_period_offshore",
    # K2 (25.11.2026): regelen for lang sjø traff, men vanlig regning vant - et merke for læringen. Ute av appens filer,
    # men offentlig i forecast.json som de andre feltene i denne lista (F4, se rating.rate()).
    "long_sea_seen",
)

# ---------- oversikt-2 (Tillegg 2, Theodor 15.10.2026): forsiden laster ikke timer ----------
# Per spot: «naa» (nå-timen) og «dager» (dagssammendrag for SUMMARY_DAYS døgn). Utvalg og
# maksverdier, ingen ny fysikk. Feltene i nå-timen/den beste timen er de appen trenger for
# ordet (ratingWord: stars/low_reason/zero_losses/faded_*/sources_disagree), høyden, vinden,
# svellet ute og lyset. bw_height bare der regel (c) krever det (Blåst ut/Stormsjø).
NAA_FIELDS = ("t", "stars", "faded", "light", "daylight", "surf_height", "surf_height_sets", "low_reason",
              "zero_losses", "faded_wind", "faded_tide", "sources_disagree", "period", "energy_swell_kj",
              "energy_total_kj", "swell_model", "local_rules",   # ordet ved 0 stjerner (zeroCause) og kjText trenger disse
              "wind_speed", "wind_type", "wind_dir", "swell_offshore", "dir_offshore", "gust", "zone",
              "directness", "bw_confirms",
              "long_sea",       # S40: timen er regnet med lang sjø (etiketten «Lang sjø ute» og «usikkert» i appen)
              "uncertain",      # S40 (V1): bare når timen er usikker - «usikkert» skal følge med ut av spotsiden
              "bw_period_missing",   # S112 (feiljegeren 24.12.2026): BarentsWatch mangler perioden - «usikkert» på forsiden som på spotsiden
              "krapp_sjo",      # 07.12.2026 (Unstad, rating.coast_chop()): bare når krapp sjø ved stranda kappet timen, så appen kan si det
              "wind_calm_ms")   # spotens egen vindgrense for ordet (calmWindWord i app.js); Utforsk (16.10): svellkilen bruker samme regel som spotsiden (app.js vinduStatus)
BW_WHEN = ("blown_out", "stormsjo")   # regel (c), app.js heightMForDisplay
SUMMARY_DAYS = 8   # 8 døgn: når dagens lys er over, starter appens 7 ruter på i morgen (nattjobben 15.10, PR #12 punkt c)
NAA_HOURS = 4   # nå-timen + de tre neste (henteren kjører hver 3. time om dagen - klokkas time finnes alltid)
# Fotavtrykk (Theodor 10.11.2026): «Hent varsel» kjører kl. 03:17-21:17 UTC hver 3. time (forecast.yml: 17 3-21/3),
# ikke kl. 00:17. Kveldens siste kjøring publiserer derfor nå-timene helt fram til den neste (7 i stedet for 4),
# ellers ville Hjem og Utforsk vist «–» fra kl. 01 til ca. 03:30 UTC (ui.js naaOf viser aldri en time som er over).
HENT_TIMER_UTC = tuple(range(3, 22, 3))
# spotfeltene forsiden/Utforsk/søket trenger - resten av meta ligger i detaljfila (spotsiden)
META_FIELDS = ("id", "name", "area", "region", "aliases", "spot", "status", "facing", "swell_window", "enabled", "local_rules", "calibration",
               "forelopig_fra", "restriksjoner",   # ROADMAP K del C.4: «Foreløpig» 14 dager og «Forbud nå» (bare visning)
               "henting_feilet",   # S6: regionjobben feilet - spoten står uten timer («mangler»), aldri 0
               "swell_window_tegnet",   # 24.11.2026: vinduet appen viser for fjord-spots (visVindu() i docs/js/app.js)
               "bw_tillit", "andel_forelopig")   # 23.11.2026: fjord-spots, og merkelappen «Foreløpig» når andelen er satt uten observasjon
# kalibreringen i oversikten uten de tunge delene (eksponeringskurven 4 KiB og accuracy 1 KiB per spot) -
# Logger-siden viser transfer/surf-faktor/par for alle spots uten å laste detaljfilene (fysikk-kontrollør
# 15.10.2026: ellers vises standardverdier som fakta); kurven tegnes når spoten er åpnet (detaljfila)
CALIBRATION_DROP = ("exposure_curve", "accuracy")
OSLO = ZoneInfo("Europe/Oslo")
REGION_MARGIN_DEG = (0.15, 0.4)   # (lat, lon) rundt rammen av spotene i regionen


# avrunding uten å flytte grenser appen bruker (period < 9 s i zeroCause, nf0 på vind): period og vind to
# desimaler, aldri én (fysikk-kontrollør 15.10.2026: 1 desimal + nf0 ga dobbel avrunding)
ROUND = {"surf_height": 2, "surf_height_sets": 2, "period": 2, "wind_speed": 2, "wind_dir": 0, "swell_offshore": 2,
         "dir_offshore": 0, "gust": 2, "energy_swell_kj": 0, "energy_total_kj": 0, "bw_height": 2}


def _naa_hour(h):
    """Timen slik forsiden trenger den: bare felt som finnes, avrundet (ikke ny fysikk - samme tall
    som detaljfila viser med nf1/nf0), None og «false»-standarder utelatt for plassen (100+ spots)."""
    out = {}
    for k in NAA_FIELDS:
        if k not in h or h[k] is None:
            continue
        v = h[k]
        if k in ROUND and isinstance(v, (int, float)) and not isinstance(v, bool):
            r = round(v, ROUND[k]) if ROUND[k] else int(round(v))
            # 24.11.2026 (fysikk-kontrolløren, S28): vind rett under spotens egen vindgrense (wind_calm_ms) rundes ned,
            # så 7,995-7,999 m/s ikke blir 8,00 og vises som «8» der ratingen regnet under grensa. Alt annet som før.
            calm = h.get("wind_calm_ms")
            if k == "wind_speed" and calm is not None and v < calm <= r:
                r = math.floor(v * 100) / 100
            v = r
        if k == "daylight" and h.get("light") is not None:
            continue
        if k in ("sources_disagree", "faded_wind", "faded_tide", "uncertain") and not v:
            continue
        if k == "long_sea":
            v = True   # forsiden trenger bare merket (etiketten «Lang sjø ute»); tallene står alt i swell_offshore/period/dir_offshore
        out[k] = v
    if h.get("low_reason") in BW_WHEN and h.get("bw_height") is not None:
        out["bw_height"] = round(h["bw_height"], 2)
    return out


def _light(h):
    l = h.get("light")
    if l is None:
        return "mørkt" if h.get("daylight") is False else ("dag" if h.get("daylight") is True else None)
    return l


def known(h):
    """Samme regel som appen (ui.js known()): 0 stjerner uten grunn og uten surfehøyde = tallet mangler."""
    return bool(h) and not (not (h.get("stars") or 0) and not h.get("low_reason") and h.get("surf_height") is None)


MUSHY_SURF_MIN_M = 0.8   # samme tall som i docs/js/app.js: fra 0,8 m er det bølger, og en blåst ut-time heter «Blåst ut»


def wind_blamed(h):
    """23.11.2026 (Theodor S26, feiljegeren 22.11): får vinden skylda i ordet for timen («Blåst ut» eller «For mye
    vind»)? Samme regel som appen: low_reason «blown_out» og IKKE svak vind uten poengtap (calmWindWord() i
    docs/js/app.js). Svak er effektiv vind med kast under 12 m/s fralands og under 8 m/s ellers
    (rating.blown_out_wind_strong). En spot med egen vindkurve har grensa si med i timen (wind_calm_ms):
    der er svak middelvind under grensa, uansett kast (Breivikeidet 8, og 12 fralands; Unstad hadde 14 m/s til 07.12.2026). Mangler surfehøyden eller vindstyrken, får vinden skylda som før
    (manglende data er aldri 0), og fra 0,8 m surfehøyde også. Bare til å velge dagens time i best_hour()."""
    import rating
    if not h or h.get("low_reason") != "blown_out":
        return False
    sh = h.get("surf_height")
    if sh is None or sh >= MUSHY_SURF_MIN_M:
        return True
    z = h.get("zero_losses") or {}
    if max(z.get("wind") or 0, h.get("faded_wind") or 0) > 0:
        return True
    return rating.blown_out_wind_strong(h.get("wind_speed"), h.get("gust"), h.get("wind_type"), h.get("wind_calm_ms")) is not False


def best_hour(hours):
    """Den beste timen blant de gitte (én dag): flest stjerner, ved likhet høyest surf_height, bare
    timer der lyset ikke er «mørkt» (ukjent lys teller ikke) og tallet finnes. Samme regel som
    appen bruker (dayBest/bestOfDay i ui.js/spotgraf.js) - flyttet hit og testet her (Tillegg 2).
    Ved likt poeng og lik surf_height (Theodor S26, 23.11.2026, etter feiljegeren 22.11): en time der vinden får
    skylda i ordet (wind_blamed) går foran en der den ikke gjør det, ellers den første. Da kan dagen ikke hete
    «Flatt» når en like god time samme dag heter «Blåst ut»: dagens ord lover aldri mer enn den verste av de
    like timene, og timen appen viser for dagen (bestOfDay i spotgraf.js) er den samme.
    Returnerer (time, status): status «ok», «miss» (en lys time mangler tall) eller «dark»."""
    best, miss, light, unk = None, False, False, False
    for h in hours:
        l = _light(h)
        if l is None:
            unk = True
            if not known(h) or (h.get("stars") or 0) >= 1:
                miss = True
            continue
        if l == "mørkt":
            continue
        light = True
        if not known(h):
            miss = True
            continue
        st, bst = h.get("stars") or 0, (best.get("stars") or 0) if best is not None else None
        hh, bhh = h.get("surf_height") or 0, (best.get("surf_height") or 0) if best is not None else None
        if best is None or st > bst or (st == bst and hh > bhh) or (st == bst and hh == bhh and wind_blamed(h) and not wind_blamed(best)):
            best = h
    if best is not None and (best.get("stars") or 0) >= 1:
        return best, "ok"
    if miss or (not light and unk):   # bare ukjent lys hele dagen er «mangler», ikke «mørkt» (som dayBest på main)
        return None, "miss"
    if not light:
        return None, "dark"
    return best, "ok"


def _iso_min(t):
    return t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def lys_klipp(start, slutt, lys):
    """R3 funn 2 (svar.md 10.12.2026 kl. 14.25, F1): «Best» skal ikke gå forbi lyset. Vinduet er timene start til og med
    slutt, altså fram til slutt + 1 time. En time regnes som lys når midten av timen er lys (sun.light()), så første og
    siste time kan være lys bare en del av timen: Skagsanden 10.12 hadde lys til 13:40Z og vinduet til 14:00Z («Best
    12-15» under «Lys 09:20-14:40»). Vinduet klippes til lyset (light_days, de samme tallene som «Lys» på spotsiden):
    {"fra": ...} når lyset begynner etter start, {"til": ...} når det slutter før slutt + 1 time, ellers {}. Timene og
    dagens tall er de samme, bare kantene av vinduet flyttes. Mangler lyset for dagen, klippes ingenting."""
    if not lys or not lys.get("start") or not lys.get("end"):
        return {}
    a, z = datetime.fromisoformat(start.replace("Z", "+00:00")), datetime.fromisoformat(slutt.replace("Z", "+00:00")) + timedelta(hours=1)
    la, lz = datetime.fromisoformat(lys["start"].replace("Z", "+00:00")), datetime.fromisoformat(lys["end"].replace("Z", "+00:00"))
    out = {}
    if a < la < z:
        out["fra"] = _iso_min(la)
    if a < lz < z:
        out["til"] = _iso_min(lz)
    return out


def day_summary(hours, lys=None):
    """Dagssammendrag for én dag: beste time (best_hour) med feltene appen trenger, slutt på vinduet
    (sammenhengende lyse timer samme dag med samme stjerner), laveste surf_height blant lyse timer
    over 0 og høyeste surf_height_sets i lyse timer. Mangler tall: «miss», mørkt hele dagen: «dark».
    lys: dagens lys fra light_days ({start, end}); vinduet får da «fra»/«til» når det går forbi lyset (lys_klipp())."""
    b, status = best_hour(hours)
    out = {"status": status}
    if b is None:
        return out
    out["h"] = _naa_hour(b)
    st = b.get("stars") or 0
    idx = next(i for i, h in enumerate(hours) if h is b)
    same = lambda h: _light(h) not in (None, "mørkt") and (h.get("stars") or 0) == st and known(h)
    start, end = idx, idx
    while start - 1 >= 0 and same(hours[start - 1]):
        start -= 1
    while end + 1 < len(hours) and same(hours[end + 1]):
        end += 1
    out["start"], out["slutt"] = hours[start]["t"], hours[end]["t"]   # vinduet: sammenhengende lyse timer med samme stjerner
    out.update(lys_klipp(out["start"], out["slutt"], lys))   # F1: kantene av vinduet går ikke forbi lyset
    lys = [h for h in hours if _light(h) not in (None, "mørkt") and known(h)]
    over0 = [h["surf_height"] for h in lys if h.get("surf_height") is not None and h["surf_height"] > 0]
    sets = [h.get("surf_height_sets") if h.get("surf_height_sets") is not None else h.get("surf_height") for h in lys]
    sets = [x for x in sets if x is not None]
    if over0 and sets and max(sets) > 0:
        out["lo"], out["hi"] = round(min(over0), 2), round(max(sets), 2)
    return out


# B4 steg 6 (forsiden på PC, SPEC 6D «Beste i dag»): tidsstripa 06-18 per spot trenger timene for de første
# døgnene, men oversikten har ingen timer. «timer» er én tegnkode per klokketime kl. 06-18 (Oslo-tid):
# «0»-«5» stjerner i en lys time med tall, «m» mørk time (ingen vurdering i mørket), «x» lys time uten
# tall eller ukjent lys, eller en kommende time som ikke finnes i varselet (mangler - aldri 0, grunnregelen),
# «.» timen er over (varselet starter ved kjøringen, så dagens tidligere timer finnes ikke).
# Bare utvalg av stjernene som allerede finnes - ingen tall regnes. Tre døgn: forsiden velger mellom de to
# første dagene appen viser, og når dagens lys er over (status «over») er det døgn 2 og 3 i oversikten.
TIMER_DAYS = 3
TIMER_KL = tuple(range(6, 19))


def timer_kode(hours, now, d):
    """Tegnkoden for kl. 06-18 døgnet d (dato i Oslo-tid, se TIMER_DAYS): timene må høre til det døgnet."""
    per_kl = {}
    for h in hours:
        per_kl.setdefault(_t(h).astimezone(OSLO).hour, h)
    out = []
    for kl in TIMER_KL:
        h = per_kl.get(kl)
        if datetime(d.year, d.month, d.day, kl, tzinfo=OSLO) + timedelta(hours=1) <= now:
            out.append(".")
            continue
        if h is None:   # hull i varselet: mangler, ikke «over» (fysikk-kontrolløren 16.11.2026)
            out.append("x")
            continue
        l = _light(h)
        if l == "mørkt":
            out.append("m")
        elif l is None or not known(h):
            out.append("x")
        else:
            out.append(str(min(5, max(0, int(h.get("stars") or 0)))))
    return "".join(out)


def naa_hours(now):
    """Antall nå-timer i oversikten: fra «generated» (hel time) til og med timen den neste planlagte kjøringen
    starter i - 4 om dagen, 7 for kjøringen kl. 21 UTC (natthullet 21:17 → 03:17), aldri færre enn NAA_HOURS."""
    h = now.astimezone(timezone.utc).hour
    neste = next((r for r in HENT_TIMER_UTC if r > h), HENT_TIMER_UTC[0] + 24)
    return max(NAA_HOURS, neste - h + 1)


def summarise(hours, now, days=SUMMARY_DAYS, light_days=None):
    """{«naa»: nå-timen, «dager»: [sammendrag per døgn fra i dag]} for ett spot. light_days: spotens lys per norsk
    dato (fetch.py, sun.light_days()), brukt til å klippe «Best»-vinduet til lyset (lys_klipp())."""
    naa, n_naa = [], naa_hours(now)
    for h in hours:
        if _t(h) + timedelta(hours=1) > now:
            naa.append(h)
        if len(naa) >= n_naa:
            break
    if not naa and hours:
        naa = [hours[-1]]
    today = now.astimezone(OSLO).date()
    by_day = {}
    for h in hours:
        d = _t(h).astimezone(OSLO).date()
        if d < today:
            continue
        by_day.setdefault(d, []).append(h)
    dager = []
    for k in range(days):
        d = today + timedelta(days=k)
        hs = [h for h in by_day.get(d, []) if _t(h) + timedelta(hours=1) > now]
        lyse = lambda hh: [h for h in hh if _light(h) not in (None, "mørkt")]
        if k == 0 and hs and all(_light(h) == "mørkt" for h in hs) and lyse(by_day.get(d + timedelta(days=1), [])):
            # dagens lys er over (Theodor 15.10, PR #12 punkt c): alle timene igjen i dag er mørke (hull eller
            # ukjent lys er fortsatt «miss» - grunnregelen, fysikk-kontrollør 15.10), og i morgen
            # har lys (ikke mørketid - da er dagen «mørkt» som før). Varselet starter ved kjøringen, så
            # dagens tidligere lyse timer finnes ikke i dataene. «over», ikke «mørkt»/«mangler» - appen
            # viser ingenting for dagen og starter på neste dag med dagslys.
            summ = {"status": "over"}
        else:
            summ = day_summary(hs, (light_days or {}).get(d.isoformat())) if hs else {"status": "miss"}
            if k == 0 and lyse(hs):
                summ["lys_til"] = lyse(hs)[-1]["t"]   # siste lyse time i dag - appen regner dagen som over etter den
        if k < TIMER_DAYS:
            summ["timer"] = timer_kode(by_day.get(d, []), now, d)   # B4 steg 6: tidsstripa på forsiden (PC)
        summ["d"] = d.isoformat()
        dager.append(summ)
    return {"naa": [_naa_hour(h) for h in naa], "dager": dager}


def regions_for(spots, regions_cfg):
    """Regionliste med rekkefølge (spots.json) og kartutsnitt: rammen rundt spotene pluss margin."""
    cfg = {r["name"]: r for r in (regions_cfg or [])}
    names = []
    for s in spots:
        r = s.get("region") or s.get("area")
        if r and r not in names:
            names.append(r)
    names.sort(key=lambda n: (cfg.get(n, {}).get("order", 999), n))
    out = []
    for n in names:
        pts = [(s["spot"]["lat"], s["spot"]["lon"]) for s in spots if (s.get("region") or s.get("area")) == n and s.get("spot")]
        reg = {"name": n, "n": len(pts)}
        if pts:
            la, lo = [p[0] for p in pts], [p[1] for p in pts]
            reg["extent"] = [round(min(la) - REGION_MARGIN_DEG[0], 3), round(min(lo) - REGION_MARGIN_DEG[1], 3),
                             round(max(la) + REGION_MARGIN_DEG[0], 3), round(max(lo) + REGION_MARGIN_DEG[1], 3)]
        out.append(reg)
    return out


def load_spots_cfg(path=None):
    """(regioner med rekkefølge, {id: spot}) fra spots.json - region/aliases legges på spots i
    varselet som mangler dem (eldre varsel, testfila). Tom hvis fila mangler."""
    p = Path(path) if path else ROOT / "spots.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [], {}
    return d.get("regions", []), {s["id"]: s for s in d.get("spots", [])}



def _t(h):
    return datetime.fromisoformat(h["t"].replace("Z", "+00:00"))


def _pick(h, fields):
    # bare felt som FINNES i timen - et felt som mangler skal fortsatt mangle (aldri 0/None lagt til)
    return {k: h[k] for k in fields if k in h}


LONG_SEA_SHOWN = ("swell_offshore", "period", "dir_offshore", "height_offshore")


def vis_lang_sjo(h):
    """S40 (svar.md 24.11.2026 kl. 22.25): «Appen viser den lange sjøen fra nord i stedet for «svell 0,6 m fra VSV».»
    I en time der ratingen har regnet lang sjø som svell (feltet long_sea fra rating.rate(), i dag bare Unstad),
    viser appens filer den sjøen ratingen brukte: høyde, periode og retning (og GFS sin totalhøyde, som er nevneren
    i svellandelen). Ellers ville 3 poeng stått ved siden av et lite svell fra feil kant. Svell-delen slik GFS
    skilte den ut, ligger igjen i long_sea.gfs_swell. Bare visning: forecast.json, inndata-arkivet og læringen
    har timen urørt. Andre timer returneres som de er (samme objekt). Mangler et tall i long_sea, byttes det ikke."""
    ls = h.get("long_sea")
    if not isinstance(ls, dict):
        return h
    return dict(h, **{k: ls[k] for k in LONG_SEA_SHOWN if ls.get(k) is not None})


def forklar_flatt(h):
    """R3 funn 3 (svar.md 10.12.2026 kl. 14.25, E1 og F3): en time med 0 poeng og surfehøyde 0 skal ha en grunn.
    rating.classify_low_rating() kaller timen «flat» bare når BarentsWatch-tallet ved punktet også er lite (under 0,5 m).
    Når punktet viser minst 0,5 m, men høyden er kuttet under flat-sperren fordi BarentsWatch-perioden er kort (regnet
    som vindsjø), og ingen annen grunn slår til, ble low_reason stående tom (Skagsanden 11.12 kl. 08Z: 0,53 m ved
    punktet, 0,18 m etter justeringen; Berlevåg 12.12 kl. 07-12Z). «Hvorfor» sa likevel «Surfehøyde: flatt», og appen
    viste «Flatt» uten forklaring. Her får slike timer low_reason «flat», det samme ordet appen alt viste. Bare visning,
    som vis_lang_sjo(): stjernene, surfehøyden, forecast.json, inndata-arkivet og læringen er urørt. Andre timer
    returneres som de er (samme objekt). Bare når surfehøyden er et tall og nøyaktig 0, aldri når den mangler."""
    if h.get("low_reason") is not None or (h.get("stars") or 0) != 0:
        return h
    sh = h.get("surf_height")
    if sh is None or isinstance(sh, bool) or sh != 0:
        return h
    return dict(h, low_reason="flat")


def public_forecast(forecast):
    """Varselet uten «hemmelig»-spots (samme objekt hvis det ikke finnes noen)."""
    spots = forecast.get("spots", [])
    if not any(s.get("status") == "hemmelig" for s in spots):
        return forecast
    return dict(forecast, spots=[s for s in spots if s.get("status") != "hemmelig"])


def run_id(forecast):
    """Fingeravtrykk av varselets innhold (12 hex) - likt for samme varsel, ulikt ellers."""
    return hashlib.sha256(json.dumps(forecast, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:12]


def tide_terskler():
    """Grensene mellom lav/middels/høy vannstand slik tide.state_at() regner dem (nivå 0-1 fra fjære til flo),
    lest ut av selve funksjonen med halvering på tiden - ikke egne tall. state_at() klassifiserer på det uavrundede
    nivået (1 - cos(π·andel))/2 mellom fjære og flo, så grensenivået er det nivået i grensetidspunktet.
    Brukes av tidevannskortet (Theodor 16.10.2026)."""
    import math
    import tide as tidemod
    t0 = datetime(2026, 1, 1, tzinfo=timezone.utc)
    ev = [{"time": t0.isoformat(), "type": "fjære"}, {"time": (t0 + timedelta(hours=6)).isoformat(), "type": "flo"}]

    def state(frac):
        return tidemod.state_at(ev, t0 + timedelta(seconds=frac * 6 * 3600))["state"]

    def grense(fra):
        a, b = 0.0, 1.0
        for _ in range(48):
            m = (a + b) / 2
            if state(m) == fra:
                a = m
            else:
                b = m
        return (1 - math.cos(math.pi * b)) / 2
    return {"lav_maks": round(grense("lav"), 4), "hoy_min": round(grense("middels"), 4)}


def tide_regel(meta_all):
    """Spotens foretrukne vannstand med nøyaktig samme regel som ratingen (rating._tide_prefer) og tersklene fra
    tide.state_at - eller None når spoten ikke har noen preferanse (da tåler den alt tidevann)."""
    import rating
    prefer = rating._tide_prefer(meta_all)
    if not prefer:
        return None
    return {"prefer": list(prefer), **tide_terskler(), "_kilde": "rating._tide_prefer + tide.state_at (lav < lav_maks, høy > hoy_min)"}


def split(forecast, exclude=DETAIL_EXCLUDE, now=None, regions_cfg=None, days=SUMMARY_DAYS):
    """(oversikt, {spot_id: detalj}) fra et helt varsel. Endrer ikke varselet.
    oversikt-2: per spot bare meta (META_FIELDS), nå-timen og dagssammendrag - ingen timer.
    Detaljfila har spotens hele meta og alle timene (unntatt DETAIL_EXCLUDE)."""
    forecast = public_forecast(forecast)
    spots = forecast.get("spots", [])
    run = run_id(forecast)
    if now is None:
        now = datetime.fromisoformat(forecast["generated"].replace("Z", "+00:00")) if forecast.get("generated") else datetime.now(ZoneInfo("UTC"))
    cfg_spots = {}
    if regions_cfg is None:
        regions_cfg, cfg_spots = load_spots_cfg()
    top = {k: v for k, v in forecast.items() if k != "spots"}
    overview = dict(top, format="oversikt-2", run=run, summary_days=days, regions=[], spots=[])
    # Høydespennet langt fram og linja fra dag 8 (svar.md 27.11.2026 kl. 08.40): bare visning, se longrange.hoydespenn()
    overview["langt_fram"] = longrange.langt_fram()
    details = {}
    for s in spots:
        # S40: timer med lang sjø vises med den sjøen ratingen brukte. F3: en flat time uten grunn får «flat» (forklar_flatt())
        hours = [forklar_flatt(vis_lang_sjo(h)) for h in s.get("hours", [])]
        meta_all = {k: v for k, v in s.items() if k != "hours"}
        cfg = cfg_spots.get(s["id"], {})
        for k in ("region", "aliases"):
            if k not in meta_all and cfg.get(k) is not None:
                meta_all[k] = cfg[k]
        meta = {k: v for k, v in meta_all.items() if k in META_FIELDS}
        if isinstance(meta.get("calibration"), dict):
            meta["calibration"] = {k: v for k, v in meta["calibration"].items() if k not in CALIBRATION_DROP}
        if "region" not in meta and s.get("area"):
            meta["region"] = s["area"]
        overview["spots"].append(dict(meta, **summarise(hours, now, days, s.get("light_days"))))
        details[s["id"]] = dict(meta_all, format="spot-2", generated=forecast.get("generated"), run=run,
                                tide_regel=tide_regel(meta_all),
                                hours=[{k: v for k, v in h.items() if k not in exclude} for h in hours])
    overview["regions"] = regions_for(overview["spots"], regions_cfg)
    return overview, details


def write(forecast, out_dir=OUT):
    """Skriv oversikt.json, spots/<id>.json og forecast.json (uten «hemmelig») atomisk inn i out_dir."""
    out_dir = Path(out_dir)
    overview, details = split(forecast)
    public = public_forecast(forecast)
    tmp = out_dir / ".publish-tmp"
    if tmp.exists():
        shutil.rmtree(tmp)
    (tmp / "spots").mkdir(parents=True)
    for sid, d in details.items():
        (tmp / "spots" / f"{sid}.json").write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (tmp / "oversikt.json").write_text(json.dumps(overview, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # samme formatering som fetch.py - uten «hemmelig» er fila byte for byte den henteren skrev
    (tmp / "forecast.json").write_text(json.dumps(public, ensure_ascii=False), encoding="utf-8")
    # bytt inn: detaljfilene først, oversikten sist (appen leser oversikten først)
    old_spots = out_dir / "spots"
    if old_spots.exists():
        shutil.rmtree(old_spots)
    (tmp / "spots").rename(old_spots)
    (tmp / "forecast.json").replace(out_dir / "forecast.json")
    (tmp / "oversikt.json").replace(out_dir / "oversikt.json")
    shutil.rmtree(tmp)
    return overview, details


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    forecast = json.loads(Path(a.src).read_text(encoding="utf-8"))
    overview, details = write(forecast, a.out)
    ov = Path(a.out) / "oversikt.json"
    sizes = [(Path(a.out) / "spots" / f"{sid}.json").stat().st_size for sid in details]
    print(f"Skrev {ov} ({ov.stat().st_size // 1024} KiB, {len(overview['spots'])} spots, "
          f"{len(overview['spots'][0]['dager']) if overview['spots'] else 0} dager og {len(overview['spots'][0]['naa']) if overview['spots'] else 0} nå-timer per spot, "
          f"{len(overview.get('regions', []))} regioner) og {len(details)} detaljfiler "
          f"(snitt {sum(sizes) // max(1, len(sizes)) // 1024} KiB)")


if __name__ == "__main__":
    main()
