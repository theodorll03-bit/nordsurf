"""Varsler via ntfy når en spot får et godt vindu i brukbart lys.

Oppsett: installer ntfy-appen, abonner på et hemmelig emnenavn, og legg samme navn inn
som secret NTFY_TOPIC. Innstillinger i notify.json.
"""
import os
import json
import datetime as dt
from pathlib import Path

import requests

from longrange import NOTIFY_MIN_CONFIDENCE, dag_fram, hoydespenn_tekst
from rating import WIND_TYPE_WORD

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "data" / "notified.json"
TZ_OFFSET_NOTE = "Europe/Oslo"


def load_settings():
    p = ROOT / "notify.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def notifiable_hours(spot):
    """Spots med BarentsWatch skal bare varsle på ekte BarentsWatch-timer -
    reservemodellen (etter bw_until) er for usikker til å varsle på. Spots
    uten BarentsWatch i det hele tatt bruker alle timene, som før. Aldri
    timer der kildene er uenige (sources_disagree) - BarentsWatch-høyden
    ser grei ut, men er trolig mest vindsjø eller feil retning inn mot
    stranda, altså ikke surfbart."""
    hours = spot["hours"]
    if spot.get("bw_until"):
        hours = [h for h in hours if h.get("height_source") == "barentswatch"]
    # 06.10.2026, ROADMAP oppgave B: varsler bare for timer med sikkerhet på
    # minst 70 % (se longrange.py) - langtidsrader uten sikkerhet-felt
    # (eldre forecast.json) behandles som før.
    return [h for h in hours if not h.get("sources_disagree")
            and (h.get("confidence") is None or h["confidence"] >= NOTIFY_MIN_CONFIDENCE)]


def windows(spot, min_stars, hours_ahead, now):
    """Sammenhengende timer i brukbart lys med minst min_stars. Beste vindu først."""
    out, cur = [], None
    for h in notifiable_hours(spot):
        t = dt.datetime.fromisoformat(h["t"].replace("Z", "+00:00"))
        if t > now + dt.timedelta(hours=hours_ahead):
            break
        good = h["stars"] >= min_stars and h.get("daylight") is not False
        if good and cur and t - cur["end"] <= dt.timedelta(hours=1):
            cur["end"] = t
            cur["best"] = max(cur["best"], h["stars"])
            cur["hours"].append(h)
        elif good:
            cur = {"start": t, "end": t, "best": h["stars"], "hours": [h]}
            out.append(cur)
        else:
            cur = None
    return sorted(out, key=lambda w: (-w["best"], w["start"]))


def local(t):
    # Norsk tid: UTC+1 om vinteren, UTC+2 om sommeren (siste søndag i mars til siste søndag i oktober)
    y = t.year
    def last_sunday(m):
        d = dt.datetime(y, m, 31, 1, tzinfo=dt.timezone.utc)
        return d - dt.timedelta(days=(d.weekday() + 1) % 7)
    off = 2 if last_sunday(3) <= t < last_sunday(10) else 1
    return t + dt.timedelta(hours=off)


def describe(spot, w, now):
    s, e = local(w["start"]), local(w["end"] + dt.timedelta(hours=1))
    day = {0: "i dag", 1: "i morgen"}.get((s.date() - local(now).date()).days, ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "lørdag", "søndag"][s.weekday()])
    top = max(w["hours"], key=lambda h: h["stars"])
    # Surfehøyde (der bølgene brekker), ikke Hs - se rating.breaking_height().
    surf = top.get("surf_height")
    sets = top.get("surf_height_sets")
    height_txt = None
    if surf is not None:
        height_txt = f"{surf:.1f} m".replace(".", ",")
        if sets is not None:
            height_txt += f" (sett {sets:.1f} m)".replace(".", ",")
        # Fra dag 4 står usikkerhetsspennet som tillegg etter modellens høyde, som i appen (svar.md 27.11.2026 kl. 08.40):
        # «1,5 m (sett 1,9 m), kan bli flatt til 2,7 m». Modellens tall står som før. Dag 1-3 uendret.
        # Dagen telles i hele kalenderdager i norsk tid, som i appen (longrange.dag_fram), ikke med timens «day».
        dag = dag_fram(now, dt.datetime.fromisoformat(top["t"].replace("Z", "+00:00"))) if top.get("t") else None
        spenn = hoydespenn_tekst(surf, sets, dag)
        if spenn:
            height_txt += f", kan bli {spenn} m"
    # S40 (feiljegeren 25.11.2026, V2): i en time regnet med lang sjø (long_sea fra rating.rate()) er perioden den
    # lange sjøens, ikke svell-delens (timen i forecast.json har svell-delen urørt), og varselet sier at det er usikkert.
    ls = top.get("long_sea") if isinstance(top.get("long_sea"), dict) else None
    period = ls["period"] if ls and ls.get("period") is not None else top.get("period")
    usikkert = "lang sjø regnet som svell, usikkert varsel" if any(isinstance(h.get("long_sea"), dict) for h in w["hours"]) else None
    # Ordene er appens (feiljegeren 25.11.2026, V2-resten): «poeng», og vinden som i «Hvorfor» (rating.WIND_TYPE_WORD:
    # fralands, sidevind, skrått pålands, pålands), ikke kodeordene. Bare ord: samme tall og samme utsendingsregel.
    parts = [height_txt,
             f"{period:.0f} s" if period else None,
             WIND_TYPE_WORD.get(top.get("wind_type"), top.get("wind_type")), usikkert]
    return f"{spot['name']}: {w['best']} poeng {day} {s:%H}–{e:%H}", ", ".join(p for p in parts if p)


FIVE_STAR_DAYS_AHEAD = 7       # «Rått»-varselet ser 7 dager frem
FIVE_STAR_REPEAT_HOURS = 24    # høyst ett «Rått»-varsel per spot per døgn


def five_star_windows(spot, now, days_ahead=FIVE_STAR_DAYS_AHEAD):
    """Theodor 15.10.2026 (ROADMAP K, del 0.1b): sammenhengende timer med
    nøyaktig 5 poeng («Rått») de neste `days_ahead` dagene, i
    kronologisk rekkefølge. Timer i mørke tas ikke med (ingen kan sjekke og
    logge dem). Bare et varsel - ratingen røres ikke. Manglende poeng
    (None) teller aldri som 5."""
    out, cur = [], None
    end = now + dt.timedelta(days=days_ahead)
    for h in spot["hours"]:
        t = dt.datetime.fromisoformat(h["t"].replace("Z", "+00:00"))
        if t < now - dt.timedelta(hours=1):
            continue
        if t > end:
            break
        good = h.get("stars") == 5 and h.get("daylight") is not False
        if good and cur and t - cur["end"] <= dt.timedelta(hours=1):
            cur["end"] = t
            cur["hours"].append(h)
        elif good:
            cur = {"start": t, "end": t, "best": 5, "hours": [h]}
            out.append(cur)
        else:
            cur = None
    return out


def describe_five(spot, ws, now):
    """Tittel og tekst for «Rått»-varselet: spot, dag og tidsrom (første
    vindu), og hvor mange vinduer til som har 5 de neste 7 dagene."""
    title, body = describe(spot, ws[0], now)
    title = title.replace("5 poeng", "5 poeng («Rått»)", 1)
    more = len(ws) - 1
    extra = f" Og {more} vindu{'er' if more > 1 else ''} til med 5 de neste {FIVE_STAR_DAYS_AHEAD} dagene." if more else ""
    return title, " ".join(p for p in ((body + ".") if body else "", extra.strip(), "Sjekk gjerne og logg økta.") if p)


def five_star_alerts(forecast, now, state, topic):
    """Ett ntfy-varsel per spot når varselet har minst én time med 5 de
    neste 7 dagene, høyst ett per spot per døgn (nøkkel "five:<id>" i
    data/notified.json). Uavhengig av notify.json sin min_stars/spots-liste."""
    for spot in forecast["spots"]:
        ws = five_star_windows(spot, now)
        if not ws:
            continue
        key = f"five:{spot['id']}"
        prev = state.get(key)
        if prev and dt.datetime.fromisoformat(prev["sent"]) > now - dt.timedelta(hours=FIVE_STAR_REPEAT_HOURS):
            continue
        title, body = describe_five(spot, ws, now)
        msg = {"topic": topic, "title": title, "message": body, "tags": ["ocean", "star"], "priority": 4}
        if os.environ.get("APP_URL"):
            msg["click"] = os.environ["APP_URL"]
        try:
            requests.post("https://ntfy.sh/", json=msg, timeout=20).raise_for_status()
            print(f"Varslet (5 poeng): {title}")
            state[key] = {"sent": now.isoformat(), "end": now.isoformat()}
        except Exception as e:
            print(f"Varsel (5 poeng) feilet: {e}")


HEALTH_ALERT_REPEAT_HOURS = 24  # samme helseproblem varsles høyst én gang per døgn


def alert(title, body, key, now, state_path=None):
    """ROADMAP oppgave G (overvåking av henteren): ett driftsvarsel til
    Theodor via ntfy (samme NTFY_TOPIC som surfevarslene, høy prioritet,
    egen tag) - f.eks. "en kilde mangler for alle spots". Dedupe: samme
    `key` sendes ikke på nytt før HEALTH_ALERT_REPEAT_HOURS har gått
    (lagres i samme data/notified.json som surfevarslene, under
    "health:<key>"). Uten NTFY_TOPIC: bare skrevet til loggen. Returnerer
    True hvis varselet faktisk ble sendt."""
    topic = os.environ.get("NTFY_TOPIC")
    path = state_path or STATE
    state = json.loads(path.read_text()) if path.exists() else {}
    skey = f"health:{key}"
    prev = state.get(skey)
    if prev and dt.datetime.fromisoformat(prev["sent"]) > now - dt.timedelta(hours=HEALTH_ALERT_REPEAT_HOURS):
        print(f"Driftsvarsel (allerede sendt siste {HEALTH_ALERT_REPEAT_HOURS} t, hopper over): {title}")
        return False
    if not topic:
        print(f"Driftsvarsel (NTFY_TOPIC ikke satt, bare logget): {title} - {body}")
        return False
    msg = {"topic": topic, "title": title, "message": body, "tags": ["warning"], "priority": 4}
    if os.environ.get("APP_URL"):
        msg["click"] = os.environ["APP_URL"]
    try:
        requests.post("https://ntfy.sh/", json=msg, timeout=20).raise_for_status()
    except Exception as e:
        print(f"Driftsvarsel feilet: {e}")
        return False
    print(f"Driftsvarsel sendt: {title}")
    state[skey] = {"sent": now.isoformat(), "end": now.isoformat()}
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(state, ensure_ascii=False, indent=1))
    return True


def run(forecast, now):
    topic = os.environ.get("NTFY_TOPIC")
    cfg = load_settings()
    if not topic:
        print("Varsler: NTFY_TOPIC er ikke satt, hopper over.")
        return
    min_stars, ahead = cfg.get("min_stars", 3), cfg.get("hours_ahead", 36)
    only = set(cfg.get("spots") or [])
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    # glem gamle varsler
    state = {k: v for k, v in state.items() if dt.datetime.fromisoformat(v["end"]) > now - dt.timedelta(days=1)}
    for spot in forecast["spots"]:
        if only and spot["id"] not in only:
            continue
        ws = windows(spot, min_stars, ahead, now)
        if not ws:
            continue
        w = ws[0]
        key = f"{spot['id']}:{w['start'].date().isoformat()}"
        prev = state.get(key)
        if prev and prev["best"] >= w["best"]:
            continue  # allerede varslet om dette, og det har ikke blitt bedre
        title, body = describe(spot, w, now)
        msg = {"topic": topic, "title": title, "message": body, "tags": ["ocean"],
               "priority": 4 if w["best"] >= 4 else 3}
        if os.environ.get("APP_URL"):
            msg["click"] = os.environ["APP_URL"]
        try:
            requests.post("https://ntfy.sh/", json=msg, timeout=20).raise_for_status()
            print(f"Varslet: {title}")
            state[key] = {"best": w["best"], "end": w["end"].isoformat()}
        except Exception as e:
            print(f"Varsel feilet: {e}")
    five_star_alerts(forecast, now, state, topic)
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1))
