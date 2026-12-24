"""Nettlesertest: tidspunktet i loggarket er norsk tid på enheter i alle tidssoner (gjennomgang 24.12.2026, V1).

Før: feltet ble fylt med klokkeslettet i Europe/Oslo, men lest i ENHETENS tidssone ved lagring - en PC på UTC lagret
loggen 1 time feil, en telefon i New York 6 timer feil, og loggen fikk varselets tall for en annen time. Det samme for
tidspunktet fra et bilde (EXIF og filnavn).

Testen kjører med timezone_id Europe/Oslo, UTC og America/New_York og viser at:
1.  «nå» (låst klokke) fylles inn som norsk tid, teksten under feltet sier det samme, og den lagrede loggen har riktig
    øyeblikk (t) og varselets periode for riktig time;
2.  et tidspunkt skrevet inn for hånd leses som norsk tid, også i vintertid og rundt begge sommertidsbyttene
    (02:30 natt til 29.03.2026 finnes ikke: blir 03:30 sommertid; 02:30 natt til 25.10.2026 finnes to ganger: blir
    den første, sommertid - det samme som Chromium selv gjør på en enhet på norsk tid);
3.  EXIF-tiden i et bilde (DateTimeOriginal, uten tidssone) og tiden i filnavnet leses som norsk tid.

Tidsgrenser (CLAUDE.md): hvert Playwright-steg maks 15 s, hele fila maks GRENSE_S sekunder (hardkill, exit 124),
testserveren stoppes uansett utfall. Kjør: python fetcher/test_loggtid_browser.py"""
import datetime as dt
import json
import os
import struct
import sys
import tempfile
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "fetcher"))
import publish  # noqa: E402
import testserver  # noqa: E402

GRENSE_S = 120
STEG_MS = 15_000
SPOT = "unstad"
TIDSSONER = ["Europe/Oslo", "UTC", "America/New_York"]
FORECAST = json.loads((ROOT / "fetcher" / "fixtures" / "forecast.json").read_text(encoding="utf-8"))
# 70 min etter kjøringen: 2026-10-14 20:10Z = 22:10 norsk sommertid
T0 = (dt.datetime.fromisoformat(FORECAST["generated"].replace("Z", "+00:00")) + dt.timedelta(minutes=70)).astimezone(dt.timezone.utc)

# (skrevet inn i feltet, ventet lagret t)
HAANDSKREVET = [
    ("2026-10-15T12:00", "2026-10-15T10:00:00.000Z"),   # sommertid (+2)
    ("2026-10-28T12:00", "2026-10-28T11:00:00.000Z"),   # vintertid (+1)
    ("2026-10-25T01:30", "2026-10-24T23:30:00.000Z"),   # før byttet om høsten (+2)
    ("2026-10-25T02:30", "2026-10-25T00:30:00.000Z"),   # finnes to ganger: den første (+2), som nettleseren selv
    ("2026-10-25T03:30", "2026-10-25T02:30:00.000Z"),   # etter byttet (+1)
    ("2026-03-29T01:30", "2026-03-29T00:30:00.000Z"),   # før byttet om våren (+1)
    ("2026-03-29T02:30", "2026-03-29T01:30:00.000Z"),   # finnes ikke: blir 03:30 sommertid
    ("2026-03-29T03:30", "2026-03-29T01:30:00.000Z"),   # etter byttet (+2)
    ("2026-12-31T23:59", "2026-12-31T22:59:00.000Z"),   # årsskifte i UTC samme døgn
]


def _watchdog():
    def _kill():
        print(f"TIDSAVBRUDD: test_loggtid_browser.py brukte over {GRENSE_S}s - avbrutt (se CLAUDE.md).", file=sys.stderr, flush=True)
        os._exit(124)
    t = threading.Timer(GRENSE_S, _kill); t.daemon = True; t.start(); return t


def bygg(tmp):
    """appen lenket inn, varselet er testfiksturen delt som i drift"""
    for p in DOCS.iterdir():
        if p.name in ("design", "data", "drift"):
            continue
        os.symlink(p, tmp / p.name)
    overview, details = publish.split(FORECAST)
    (tmp / "data" / "spots").mkdir(parents=True)
    (tmp / "data" / "oversikt.json").write_text(json.dumps(overview, ensure_ascii=False), encoding="utf-8")
    for sid, d in details.items():
        (tmp / "data" / "spots" / f"{sid}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    if (DOCS / "data" / "minikart").exists():
        os.symlink(DOCS / "data" / "minikart", tmp / "data" / "minikart")
    return details


def exif_jpeg(tid):
    """minste JPEG med EXIF DateTimeOriginal = tid ("ÅÅÅÅ:MM:DD tt:mm:ss"), little endian"""
    s = tid.encode("ascii") + b"\0"
    assert len(s) == 20
    tiff = b"II*\0" + struct.pack("<I", 8)
    tiff += struct.pack("<H", 1) + struct.pack("<HHII", 0x8769, 4, 1, 26) + struct.pack("<I", 0)      # IFD0 -> Exif-IFD på 26
    tiff += struct.pack("<H", 1) + struct.pack("<HHII", 0x9003, 2, 20, 44) + struct.pack("<I", 0)     # DateTimeOriginal på 44
    tiff += s
    app1 = b"Exif\0\0" + tiff
    return b"\xff\xd8" + b"\xff\xe1" + struct.pack(">H", len(app1) + 2) + app1 + b"\xff\xd9"


def main():
    t_start = time.time()
    watchdog = _watchdog()
    tmp = Path(tempfile.mkdtemp(prefix="nordsurf-loggtid-"))
    details = bygg(tmp)
    periode = {h["t"]: h.get("period") for h in details[SPOT]["hours"]}
    bilde = tmp / "bilde.jpg"; bilde.write_bytes(exif_jpeg("2026:10:15 08:05:00"))     # 06:05Z
    navnbilde = tmp / "IMG_20261028_090000.jpg"; navnbilde.write_bytes(b"\xff\xd8\xff\xd9")   # uten EXIF: filnavnet, 08:00Z
    srv, port = testserver.serve(tmp)
    feil = []
    try:
        with sync_playwright() as p:
            exe = os.environ.get("NORDSURF_CHROMIUM")
            browser = p.chromium.launch(args=["--lang=nb-NO", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
                                        **({"executable_path": exe} if exe else {}))
            try:
                for tz in TIDSSONER:
                    ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="nb-NO", timezone_id=tz)
                    page = ctx.new_page(); page.set_default_timeout(STEG_MS)
                    page.clock.set_fixed_time(T0)
                    errors = []
                    page.on("pageerror", lambda e: errors.append(str(e)))
                    page.goto(f"http://127.0.0.1:{port}/#logger")
                    page.wait_for_function("window.Front && typeof DATA !== 'undefined' && DATA")
                    assert page.evaluate("Intl.DateTimeFormat().resolvedOptions().timeZone") == tz

                    def lagre(felt=None):
                        page.evaluate("localStorage.removeItem('nordsurf.logs.v1')")
                        page.evaluate("(s) => openSheet(s)", SPOT); page.wait_for_selector("#sheet.open")
                        if felt is not None:
                            page.fill("#logTime", felt)
                            page.dispatch_event("#logTime", "input"); page.dispatch_event("#logTime", "change")
                        page.click("#starPick button[data-n='3']")
                        page.click("#saveLog")
                        page.wait_for_function("(JSON.parse(localStorage.getItem('nordsurf.logs.v1')||'[]')).length === 1")
                        return page.evaluate("JSON.parse(localStorage.getItem('nordsurf.logs.v1'))[0]")

                    # 1. nå
                    page.evaluate("(s) => openSheet(s)", SPOT); page.wait_for_selector("#sheet.open")
                    felt = page.input_value("#logTime")
                    page.evaluate("updateLogTimeText()")
                    tekst = page.text_content("#logTimeText")
                    page.evaluate("document.querySelector('#cancelLog').click()"); page.wait_for_timeout(300)
                    if felt != "2026-10-14T22:10":
                        feil.append(f"{tz}: feltet viser {felt}, ventet 2026-10-14T22:10 (norsk tid)")
                    if "22:10" not in (tekst or "") or "14. oktober" not in (tekst or ""):
                        feil.append(f"{tz}: teksten under feltet sier «{tekst}», ventet onsdag 14. oktober 22:10")
                    logg = lagre()
                    if logg["t"] != "2026-10-14T20:10:00.000Z":
                        feil.append(f"{tz}: «nå» lagret som {logg['t']}, ventet 2026-10-14T20:10:00.000Z")
                    if logg.get("forecastPeriod") != periode["2026-10-14T20:00Z"]:
                        feil.append(f"{tz}: loggen fikk periode {logg.get('forecastPeriod')}, ventet {periode['2026-10-14T20:00Z']} (timen 20Z)")

                    # 2. for hånd, rundt sommertid
                    for inn, ventet in HAANDSKREVET:
                        logg = lagre(inn)
                        if logg["t"] != ventet:
                            feil.append(f"{tz}: {inn} norsk tid lagret som {logg['t']}, ventet {ventet}")

                    # 3. bilde: EXIF, så filnavnet
                    for fil, ventet_felt, ventet_t in ((bilde, "2026-10-15T08:05", "2026-10-15T06:05:00.000Z"),
                                                       (navnbilde, "2026-10-28T09:00", "2026-10-28T08:00:00.000Z")):
                        page.evaluate("localStorage.removeItem('nordsurf.logs.v1')")
                        page.set_input_files("#logPhotoInput", str(fil))
                        page.wait_for_selector("#sheet.open")
                        page.wait_for_function("document.querySelector('#logTime').value !== ''")
                        felt = page.input_value("#logTime")
                        if felt != ventet_felt:
                            feil.append(f"{tz}: bildet {fil.name} ga feltet {felt}, ventet {ventet_felt} (norsk tid)")
                        page.click("#starPick button[data-n='3']")
                        page.click("#saveLog")
                        page.wait_for_function("(JSON.parse(localStorage.getItem('nordsurf.logs.v1')||'[]')).length === 1")
                        logg = page.evaluate("JSON.parse(localStorage.getItem('nordsurf.logs.v1'))[0]")
                        if logg["t"] != ventet_t:
                            feil.append(f"{tz}: bildet {fil.name} lagret som {logg['t']}, ventet {ventet_t}")
                        page.wait_for_function("!document.querySelector('#sheet').classList.contains('open')")
                    if errors:
                        feil.append(f"{tz}: pageerror {errors}")
                    ctx.close()
                    print(f"{tz}: ferdig", flush=True)
            finally:
                browser.close()
    finally:
        srv.shutdown(); srv.server_close()
        watchdog.cancel()
    if feil:
        print("FEIL:\n" + "\n".join(feil))
        sys.exit(1)
    print(f"Loggtid i {len(TIDSSONER)} tidssoner (nå, {len(HAANDSKREVET)} for hånd rundt sommertid, EXIF og filnavn): norsk tid - OK "
          f"({time.time() - t_start:.0f} s)")


if __name__ == "__main__":
    main()
