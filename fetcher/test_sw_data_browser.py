"""Nettlesertest: service workeren legger ikke feilsvar for varseldata over reserven i cachen (gjennomgang 24.12.2026, V2).

Før (docs/sw.js): varseldata (data/oversikt.json og data/spots/<id>.json) ble lagt i cachen uansett status. Fikk appen
ett 404 eller 5xx, f.eks. under en halvferdig Pages-publisering, lå feilsvaret i cachen i stedet for den gode fila, og
uten nett viste spotsiden «Fikk ikke hentet detaljene».

Testen bruker ekte service worker (docs/sw.js) på en kopi av docs/ med testfiksturen som varsel, og viser at:
1.  etter at Unstad er åpnet med nett, ligger data/spots/unstad.json og data/oversikt.json i cachen med status 200;
2.  et 404 for unstad.json og et 503 for oversikt.json legger seg ikke i cachen: cachen har fortsatt de gode filene
    med samme innhold, og siden får den gode fila fra cachen i stedet for feilsvaret. Finnes ingen reserve
    (data/spots/tromvik.json er aldri hentet), får siden feilsvaret (404);
3.  uten nett (serveren stoppet, siden lastet på nytt) viser spotsiden Unstad, ikke «Fikk ikke hentet».

Tidsgrenser (CLAUDE.md): hvert Playwright-steg maks 15 s, hele fila maks GRENSE_S sekunder (hardkill, exit 124),
testserveren stoppes uansett utfall. Kjør: python fetcher/test_sw_data_browser.py"""
import datetime as dt
import http.server
import json
import os
import socket
import sys
import tempfile
import threading
import time
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "fetcher"))
import publish  # noqa: E402
import testserver  # noqa: E402

GRENSE_S = 90
STEG_MS = 15_000
FORECAST = json.loads((ROOT / "fetcher" / "fixtures" / "forecast.json").read_text(encoding="utf-8"))
T0 = (dt.datetime.fromisoformat(FORECAST["generated"].replace("Z", "+00:00")) + dt.timedelta(minutes=70)).astimezone(dt.timezone.utc)
SPOTFIL = "/data/spots/unstad.json"
OVERSIKT = "/data/oversikt.json"
UTEN_RESERVE = "/data/spots/tromvik.json"   # åpnes aldri i testen, så den finnes ikke i cachen
FEILSVAR = {}   # sti -> status som serveren svarer med i stedet for fila


class Handler(testserver.RangeHandler):
    """som testserveren, men kan svare med feilstatus for utvalgte stier, og alltid revalidering"""
    def send_head(self):
        for h in ("If-Modified-Since", "If-None-Match"):
            del self.headers[h]
        status = FEILSVAR.get(self.path.split("?")[0])
        if status:
            self.send_error(status)
            return None
        return super().send_head()

    def end_headers(self):
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


def serve(directory):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, directory=str(directory)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, port


def _watchdog():
    def _kill():
        print(f"TIDSAVBRUDD: test_sw_data_browser.py brukte over {GRENSE_S}s - avbrutt (se CLAUDE.md).", file=sys.stderr, flush=True)
        os._exit(124)
    t = threading.Timer(GRENSE_S, _kill); t.daemon = True; t.start(); return t


def bygg(tmp):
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


# status og innhold i service workerens cache for en sti (null hvis den mangler)
I_CACHE_JS = """async (sti) => { const navn = (await caches.keys()).filter(k => !k.endsWith('-fliser'));
  for (const k of navn) { const r = await (await caches.open(k)).match(new URL(sti.slice(1), location.href).href);
    if (r) return {status: r.status, tekst: await r.text()}; }
  return null; }"""
SPOT_TEKST_JS = "() => document.body.innerText.toLowerCase()"   # overskriftene er versaler i CSS


def main():
    t_start = time.time()
    watchdog = _watchdog()
    tmp = Path(tempfile.mkdtemp(prefix="nordsurf-sw-data-"))
    bygg(tmp)
    gode = {sti: (tmp / sti[1:]).read_text(encoding="utf-8") for sti in (SPOTFIL, OVERSIKT)}
    srv, port = serve(tmp)
    stoppet = False
    feil = []
    try:
        with sync_playwright() as p:
            exe = os.environ.get("NORDSURF_CHROMIUM")
            # ingen andre verter enn testserveren (Supabase-skriptet går gjennom service workeren, som Playwright ikke ruter)
            browser = p.chromium.launch(args=["--lang=nb-NO", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
                                        **({"executable_path": exe} if exe else {}))
            try:
                ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="nb-NO", timezone_id="Europe/Oslo",
                                          service_workers="allow")
                ctx.add_init_script("window.__NORDSURF_SW_TEST__ = true;")
                page = ctx.new_page(); page.set_default_timeout(STEG_MS)
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                base = f"http://127.0.0.1:{port}/"

                def spot_klar():
                    # ferdig: Unstad med detaljer, eller en feilmelding («Fikk ikke hentet varselet/detaljene») et sted på siden
                    page.wait_for_function("""(() => { if (document.body.innerText.toLowerCase().includes('fikk ikke')) return true;
                      if (!(window.Front && typeof DATA !== 'undefined' && DATA)) return false;
                      const t = (document.querySelector('#viewSpot') || document.body).innerText.toLowerCase();
                      return t.includes('unstad') && !t.includes('henter detaljene'); })()""")

                page.goto(base + "#spot=unstad")
                page.wait_for_function("navigator.serviceWorker.controller !== null")
                page.reload(); spot_klar()       # nå styrt av service workeren: dataene går gjennom den
                page.wait_for_timeout(500)

                # 1. gode filer i cachen
                for sti in (SPOTFIL, OVERSIKT):
                    c = page.evaluate(I_CACHE_JS, sti)
                    if not c or c["status"] != 200 or c["tekst"] != gode[sti]:
                        feil.append(f"1: {sti} i cachen etter åpning med nett: {c and c['status']} (ventet 200 med fila)")

                # 2. feilsvar når siden, men ikke cachen
                FEILSVAR[SPOTFIL] = 404; FEILSVAR[OVERSIKT] = 503
                FEILSVAR[UTEN_RESERVE] = 404
                for sti in (SPOTFIL, OVERSIKT):
                    st, tekst = page.evaluate("(s) => fetch(s.slice(1), {cache: 'no-cache'}).then(async r => [r.status, await r.text()])", sti)
                    if st != 200 or tekst != gode[sti]:
                        feil.append(f"2: henting av {sti} med feilsvar fra serveren ga {st} til siden, ventet 200 med reserven fra cachen")
                st = page.evaluate("(s) => fetch(s.slice(1), {cache: 'no-cache'}).then(r => r.status)", UTEN_RESERVE)
                if st != 404:
                    feil.append(f"2: {UTEN_RESERVE} uten reserve i cachen ga {st} til siden, ventet 404 fra serveren")
                page.wait_for_timeout(800)   # en eventuell cache.put går i bakgrunnen
                if page.evaluate(I_CACHE_JS, UTEN_RESERVE) is not None:
                    feil.append(f"2: {UTEN_RESERVE} ligger i cachen etter et 404 - feilsvaret ble lagret")
                for sti in (SPOTFIL, OVERSIKT):
                    c = page.evaluate(I_CACHE_JS, sti)
                    if not c or c["status"] != 200 or c["tekst"] != gode[sti]:
                        feil.append(f"2: {sti} i cachen etter feilsvar: {c and c['status']} (ventet 200 med den gode fila) - feilsvaret la seg over reserven")
                FEILSVAR.clear()

                # 3. uten nett
                srv.shutdown(); srv.server_close(); stoppet = True
                page.reload(); spot_klar()
                tekst = page.evaluate(SPOT_TEKST_JS)
                if "fikk ikke" in tekst or "unstad" not in tekst or "svell" not in tekst:
                    feil.append(f"3: uten nett viser spotsiden «{tekst[:160]!r}», ventet Unstad fra cachen")
                if errors:
                    feil.append(f"pageerror: {errors}")
                ctx.close()
            finally:
                browser.close()
    finally:
        if not stoppet:
            srv.shutdown(); srv.server_close()
        watchdog.cancel()
    if feil:
        print("FEIL:\n" + "\n".join(feil))
        sys.exit(1)
    print(f"Service workeren: 404/503 for varseldata legger seg ikke over reserven, og Unstad virker uten nett etterpå - OK "
          f"({time.time() - t_start:.0f} s)")


if __name__ == "__main__":
    main()
