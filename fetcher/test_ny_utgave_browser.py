"""Nettlesertest for linja «Ny utgave. Trykk for å oppdatere» (S51 a, svar.md 27.11.2026 kl. 10.25).

Testen bytter faktisk utgave: en kopi av docs/ (små filer kopiert, store mapper lenket) serveres med ekte service worker
(docs/sw.js) på localhost, og index.html og sw.js skrives på nytt underveis (utgave A, B og C). Den viser at:

1.  første gang (ingen service worker fra før) vises ikke linja. Publiseres utgave B i den samme første økta, kommer
    linja likevel (ikke mens en peker er nede), og et trykk uten nett laster ikke: appen sier «Du er uten nett. Prøv
    igjen når du er på nett.» og varselet står. Varseldataene er flyttet over i den nye cachen;
2.  når utgaven alt er ny, vises ikke linja, heller ikke når appen ser etter ny utgave eller tegner varselet på nytt.
    Et loggark som bare er åpnet, er ikke ulagret. Tekst i søkefeltet er det;
3.  en åpen app oppdager utgave C når den blir synlig igjen (uten sidelasting), viser linja med teksten ordrett, og
    laster ALDRI på nytt av seg selv (samme dokument, gammel utgave på skjermen). Er siden rullet, står lesestedet stille;
4.  linja er en knapp i et rolig varslingsområde (role=status), står øverst på Hjem, spotsiden, Utforsk, Logger, Søk
    og Innstillinger uten å dekke noe som kan trykkes, uten vannrett rulling og uten at noe havner under fanelinja,
    også på 320 px med 200 % tekst og på 1280 px;
5.  loggarket åpner fra toppen («Avbryt», «Spot» og «Når» synlige) på sju skjermstørrelser med linja, «Lagre økt» kan
    alltid nås, og et trykk på linja med et halvskrevet loggark spør først: svarer brukeren nei, står arket og valgene
    der, og siden er ikke lastet på nytt. Det samme gjelder et endret tekstfelt i Innstillinger;
6.  trykk (her: Enter på tastaturet) uten ulagret arbeid gir utgave C i HTML, CSS og JS, linja er borte, og den lagrede
    økta finnes;
7.  åpnes appen etter en publisering (utgave D), kommer skallet fra cache (C) og linja kommer; med gammelt varsel står
    banneret for gammelt varsel under linja. Svarer brukeren ja på spørsmålet, lastes utgave D;
8.  med trygg sone øverst (utgave D har 47 px i stedet for env(safe-area-inset-top), utgave E legges ut): bare linja
    tar sonen, og dagvelgeren står rett under linja når siden er rullet;
9.  uten nett (serveren stoppet) åpner appen fra cache uten feil og uten linje.

Bilder (bare når NY_UTGAVE_BILDER peker på en mappe): linja på 390 px lyst og mørketid, 320 px, 1280 px, over loggarket
(390×844 og 375×548), med 200 % tekst, trykk uten nett og sammen med banneret for gammelt varsel.

Tidsgrenser (CLAUDE.md): hvert Playwright-steg maks 15 s, hele fila maks GRENSE_S sekunder (hardkill, exit 124),
testserveren stoppes uansett utfall. Kjør: python fetcher/test_ny_utgave_browser.py"""
import datetime as dt
import http.server
import json
import os
import re
import shutil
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
LINJE = "Ny utgave. Trykk for å oppdatere"   # ordrett fra svar.md 27.11.2026 kl. 10.25
UTEN_NETT = "Du er uten nett. Prøv igjen når du er på nett."
SPOR = "Du har noe som ikke er lagret. Det forsvinner hvis du oppdaterer nå. Oppdatere likevel?"
FORECAST = json.loads((ROOT / "fetcher" / "fixtures" / "forecast.json").read_text(encoding="utf-8"))
T0 = (dt.datetime.fromisoformat(FORECAST["generated"].replace("Z", "+00:00")) + dt.timedelta(minutes=70)).astimezone(dt.timezone.utc)
BILDER = os.environ.get("NY_UTGAVE_BILDER")
HJEM_KLAR = "#viewHjem:not([hidden]) :is(#forside, .hjem-linje)"
KNAPP = "#nyUtgaveKnapp"


class Handler(testserver.RangeHandler):
    """som testserveren, men alltid revalidering og alltid hele svaret: ellers kan nettleserens HTTP-cache gi service workeren gamle filer"""
    def send_head(self):
        # aldri 304: testserveren sammenligner endringstid i hele sekunder, og to utgaver skrevet i samme sekund kunne ellers
        # forveksles (feiljegeren 27.11.2026, kosmetisk 9)
        for h in ("If-Modified-Since", "If-None-Match"):
            del self.headers[h]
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
        print(f"TIDSAVBRUDD: test_ny_utgave_browser.py brukte over {GRENSE_S}s - avbrutt (se CLAUDE.md).", file=sys.stderr, flush=True)
        os._exit(124)
    t = threading.Timer(GRENSE_S, _kill); t.daemon = True; t.start(); return t


def bygg(tmp):
    """kopi av appen: filene testen skriver om er kopiert, resten lenket. Varselet er testfiksturen, delt som i drift."""
    for p in DOCS.iterdir():
        if p.name in ("design", "data", "drift"):
            continue
        if p.is_dir() and p.name not in ("js", "css"):
            os.symlink(p, tmp / p.name)
        elif p.is_dir():
            shutil.copytree(p, tmp / p.name)
        else:
            shutil.copy2(p, tmp / p.name)
    overview, details = publish.split(FORECAST)
    (tmp / "data" / "spots").mkdir(parents=True)
    (tmp / "data" / "oversikt.json").write_text(json.dumps(overview, ensure_ascii=False), encoding="utf-8")
    for sid, d in details.items():
        (tmp / "data" / "spots" / f"{sid}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    os.symlink(DOCS / "data" / "minikart", tmp / "data" / "minikart")


def utgave(tmp, navn, trygg_sone=None):
    """skriv utgave `navn`: merke i index.html, i css/ui.css og i js/strings.js, og nytt cache-navn i sw.js (det er det
    nettleseren oppdager). sw.js sist. trygg_sone: px som settes inn for env(safe-area-inset-top) i CSS-en (punkt 8)."""
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert "<title>Nordsurf</title>" in html
    (tmp / "index.html").write_text(html.replace("<title>Nordsurf</title>", f'<meta name="utgave" content="{navn}"><title>Nordsurf</title>'), encoding="utf-8")
    for fil in ("ui.css", "app.css"):
        css = (DOCS / "css" / fil).read_text(encoding="utf-8")
        if trygg_sone is not None:
            assert "env(safe-area-inset-top,0px)" in css
            css = css.replace("env(safe-area-inset-top,0px)", f"{trygg_sone}px")
        (tmp / "css" / fil).write_text(css + (f'\n:root{{--utgave:"{navn}"}}\n' if fil == "ui.css" else ""), encoding="utf-8")
    (tmp / "js" / "strings.js").write_text((DOCS / "js" / "strings.js").read_text(encoding="utf-8") + f'\nwindow.__UTGAVE_JS__ = "{navn}";\n', encoding="utf-8")
    sw = (DOCS / "sw.js").read_text(encoding="utf-8")
    ny, n = re.subn(r'const CACHE = "nordsurf-[^"]*";', f'const CACHE = "nordsurf-utgave{navn}";', sw)
    assert n == 1
    (tmp / "sw.js").write_text(ny, encoding="utf-8")


# utgaven på skjermen: merket i HTML, i CSS-en og i JS-en skal være det samme
UTGAVE_JS = """(() => { const u = [document.querySelector('meta[name=utgave]').content, getComputedStyle(document.documentElement).getPropertyValue('--utgave').trim().replace(/"/g, ''), window.__UTGAVE_JS__];
  return u[0] === u[1] && u[1] === u[2] ? u[0] : u.join('/'); })()"""
ARK_JS = r"""() => { const s = document.querySelector('#sheet'), k = document.querySelector('#nyUtgaveKnapp'), sr = s.getBoundingClientRect();
  const synlig = sel => { const e = document.querySelector(sel), r = e.getBoundingClientRect(); return r.top >= sr.top - 0.5 && r.bottom <= innerHeight + 0.5 && s.contains(document.elementFromPoint(r.left + r.width / 2, r.top + Math.min(r.height / 2, 10))); };
  const ut = {rullet: s.scrollTop, ark: sr.top, linje: k.hidden ? 0 : k.getBoundingClientRect().bottom, avbryt: synlig('#cancelLog'), spot: synlig('#logSpot'), naar: synlig('#logTime')};
  const b = document.querySelector('#saveLog'); b.scrollIntoView({block: 'end'}); const r = b.getBoundingClientRect();
  ut.lagre = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b && r.bottom <= innerHeight + 0.5; s.scrollTop = 0; return ut; }"""
# elementene som stikker ut til høyre (de innerste først), for feilmeldingen når siden kan rulles vannrett
STIKKER_UT_JS = r"""() => [...document.querySelectorAll('body *')].filter(e => { const r = e.getBoundingClientRect();
    return r.width > 0 && r.right > innerWidth + 1 && ![...e.children].some(c => c.getBoundingClientRect().right > innerWidth + 1); })
  .slice(0, 8).map(e => { const r = e.getBoundingClientRect();
    return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''}${e.className && typeof e.className === 'string' ? '.' + e.className.trim().split(/\s+/).join('.') : ''} `
      + `[${Math.round(r.left)}-${Math.round(r.right)}] ${JSON.stringify((e.textContent || '').trim().slice(0, 40))} ws=${getComputedStyle(e).whiteSpace}`; })"""
LINJE_JS = r"""() => { const k = document.querySelector('#nyUtgaveKnapp'), r = k.getBoundingClientRect();
  return {skjult: k.hidden, tekst: k.textContent, topp: r.top, venstre: r.left, bredde: r.width, hoyde: r.height,
          nyh: parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--ny-h')) || 0,
          ramme: k.parentElement.getAttribute('role'), plass: k.parentElement.getBoundingClientRect().height,
          tag: k.tagName, type: k.type, tab: k.tabIndex,
          overst: k.hidden ? null : document.elementFromPoint(innerWidth / 2, r.top + r.height / 2) === k,
          renner: k.scrollWidth > k.clientWidth + 1, hscroll: document.documentElement.scrollWidth > innerWidth + 1}; }"""
# Alt som kan trykkes eller er overskrift i den åpne visningen (og toppen på PC): ingenting skal ligge under linja øverst på siden.
# rullet: det som står fast øverst (søkefeltet, dagvelgeren, toppen på PC) skal stå under linja også når siden er rullet.
DEKKET_JS = r"""(rullet) => { const k = document.querySelector('#nyUtgaveKnapp').getBoundingClientRect();
  const sel = rullet ? '.soktopp, .spot-topp, .sp-inn > .dagvelger, .topbar, .fs-tabell thead th'
                     : 'main .view:not([hidden]) :is(button, a, input, select, h1, .banner), .topbar :is(a, button, input)';
  return [...document.querySelectorAll(sel)].filter(e => { if(e.closest('[hidden]')) return false; const b = e.getBoundingClientRect();
      return b.width > 0 && b.height > 0 && b.top < k.bottom - 1 && b.bottom > k.top + 1 && (!rullet || getComputedStyle(e).position === 'sticky'); })
    .map(e => `${e.tagName}.${e.className} «${(e.textContent || '').trim().slice(0, 20)}» topp ${e.getBoundingClientRect().top.toFixed(0)}`); }"""


def main():
    t_start = time.time()
    watchdog = _watchdog()
    tmp = Path(tempfile.mkdtemp(prefix="nordsurf-ny-utgave-"))
    bygg(tmp); utgave(tmp, "A")
    srv, port = serve(tmp)
    stoppet = False
    errors, lastinger, dialoger = [], [], []
    svar = {"ja": False}
    if BILDER:
        Path(BILDER).mkdir(parents=True, exist_ok=True)
    try:
        with sync_playwright() as p:
            exe = os.environ.get("NORDSURF_CHROMIUM")
            nb_env = {**os.environ, "LANG": "nb_NO.UTF-8", "LANGUAGE": "nb_NO", "LC_ALL": "nb_NO.UTF-8"}
            # ingen andre verter enn testserveren: service workeren henter også fremmede adresser (Supabase-skriptet), og
            # Playwright sine ruter ser ikke forespørsler som går gjennom en service worker
            browser = p.chromium.launch(args=["--lang=nb-NO", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", *testserver.WEBGL_ARGS],
                                        env=nb_env, **({"executable_path": exe} if exe else {}))
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="light", locale="nb-NO", timezone_id="Europe/Oslo",
                                      device_scale_factor=2, service_workers="allow")
            ctx.add_init_script("window.__NORDSURF_SW_TEST__ = true;")
            page = ctx.new_page(); page.set_default_timeout(STEG_MS)
            page.clock.set_fixed_time(T0)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("load", lambda _p: lastinger.append(time.time()))

            def paa_dialog(d):
                dialoger.append((d.type, d.message))
                d.accept() if svar["ja"] else d.dismiss()
            page.on("dialog", paa_dialog)
            base = f"http://127.0.0.1:{port}/"

            def klar():
                page.wait_for_function("window.Front && typeof DATA !== 'undefined' && DATA")
                page.wait_for_selector(HJEM_KLAR)

            def ga(hash_, sel):
                page.evaluate("(h) => { location.hash = h; }", hash_); page.wait_for_selector(sel); page.wait_for_timeout(150)

            def linje():
                return page.evaluate(LINJE_JS)

            def se_etter():
                """det appen gjør når den hentes fram fra bakgrunnen mer enn en halvtime etter forrige sjekk"""
                se_etter.t += dt.timedelta(hours=1)
                page.clock.set_fixed_time(se_etter.t)
                page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            se_etter.t = T0

            def bilde(navn):
                if BILDER:
                    page.wait_for_timeout(200); page.screenshot(path=str(Path(BILDER) / f"{navn}.png"))

            def tema(mork):
                page.emulate_media(color_scheme="dark" if mork else "light")
                page.evaluate("(m) => { document.documentElement.dataset.theme = m ? 'dark' : 'light'; }", mork)

            def aapne_ark():
                ga("#logger", "#viewSide:not([hidden]) #newLog")
                page.click("#newLog"); page.wait_for_selector("#sheet.open"); page.wait_for_timeout(450)

            def lukk_ark():
                page.evaluate("document.querySelector('#cancelLog').click()"); page.wait_for_timeout(350)

            # ---- 1. første gang: ingen service worker fra før, ingen linje ----
            page.goto(base + "#hjem"); klar()
            assert page.evaluate("navigator.serviceWorker.controller === null"), "første åpning skal være uten service worker"
            page.wait_for_function("navigator.serviceWorker.controller !== null")   # installert og tatt over (clients.claim)
            page.wait_for_timeout(300)
            l = linje()
            assert l["skjult"] and l["nyh"] == 0 and l["plass"] == 0, f"første installasjon skal ikke gi linje: {l}"
            assert page.evaluate(UTGAVE_JS) == "A" and len(lastinger) == 1
            # loggarket uten linja på den laveste skjermen: åpner fra toppen (sammenlignes med linja i punkt 5)
            page.set_viewport_size({"width": 375, "height": 548}); page.wait_for_timeout(300)
            aapne_ark(); ark_uten = page.evaluate(ARK_JS); lukk_ark()
            assert ark_uten["rullet"] == 0 and ark_uten["avbryt"] and ark_uten["spot"] and ark_uten["naar"] and ark_uten["lagre"], f"loggarket uten linja på 375×548: {ark_uten}"
            page.set_viewport_size({"width": 390, "height": 844}); page.wait_for_timeout(300)
            # utgave B publiseres i den samme første økta: linja skal komme (viktig 3a), men ikke mens en peker er nede (viktig 4)
            ga("#spot=unstad", "#viewSpot:not([hidden]) .sp-inn")   # detaljfila hentes under utgave A
            ga("#hjem", HJEM_KLAR)
            i_cache = "(navn) => caches.open(navn).then(c => c.keys()).then(k => k.map(r => new URL(r.url).pathname).filter(u => u.includes('/data/')))"
            for _ in range(25):   # wait_for_function venter ikke på løfter: spør til detaljfila ligger i cachen (høyst 5 s)
                if "/data/spots/unstad.json" in page.evaluate(i_cache, "nordsurf-utgaveA"): break
                page.wait_for_timeout(200)
            else:
                raise AssertionError(f"detaljfila skal ligge i den gamle cachen før byttet: {page.evaluate(i_cache, 'nordsurf-utgaveA')}")
            utgave(tmp, "B")
            page.evaluate("window.__sammeDokument = true; navigator.serviceWorker.addEventListener('controllerchange', () => { window.__byttet = true; })")
            page.mouse.move(200, 500); page.mouse.down()
            se_etter()
            page.wait_for_function("window.__byttet === true")   # utgave B har tatt over
            page.wait_for_timeout(700)
            assert linje()["skjult"], "linja skal ikke komme mens en peker er nede"
            page.mouse.up()
            page.wait_for_selector(KNAPP + ":not([hidden])")
            assert page.evaluate(UTGAVE_JS) == "A" and page.evaluate("window.__sammeDokument === true"), "første økt: gammel utgave står til trykk"
            # varseldataene fra den gamle cachen er flyttet over (detaljfila for Unstad er ikke hentet etter byttet)
            # «controllerchange» (og dermed linja) kommer når aktiveringen STARTER, før activate-hendelsen er ferdig med å flytte
            # dataene. Appen tåler det (nettleseren holder forespørsler tilbake til aktiveringen er ferdig), testen må vente på det samme
            page.wait_for_function("navigator.serviceWorker.controller && navigator.serviceWorker.controller.state === 'activated'")
            flyttet = page.evaluate(i_cache, "nordsurf-utgaveB")
            assert "/data/spots/unstad.json" in flyttet, f"varseldataene skal overleve utgavebyttet: {flyttet}, cacher {page.evaluate('caches.keys()')}"
            # trykk uten nett: ingen lasting, appen sier hvorfor, og varselet står
            ctx.set_offline(True)
            assert page.evaluate("navigator.onLine") is False
            n_last = len(lastinger); dialoger.clear()
            page.click(KNAPP); page.wait_for_timeout(500)
            u = page.evaluate("({toast: document.querySelector('#toast').textContent, vist: document.querySelector('#toast').classList.contains('show'), samme: window.__sammeDokument === true, feil: document.querySelector('#feil').hidden, hjem: !!document.querySelector('#viewHjem:not([hidden]) :is(#forside, .hjem-linje)')})")
            assert u == {"toast": UTEN_NETT, "vist": True, "samme": True, "feil": True, "hjem": True} and len(lastinger) == n_last and not dialoger, f"trykk uten nett: {u}, {dialoger}"
            assert page.evaluate("STR.nyUtgave.utenNett") == UTEN_NETT
            bilde("390-lys-trykk-uten-nett")
            ctx.set_offline(False)
            with page.expect_navigation():
                page.click(KNAPP)
            klar()
            assert page.evaluate(UTGAVE_JS) == "B", f"trykket skal gi utgave B i HTML, CSS og JS: {page.evaluate(UTGAVE_JS)}"

            # ---- 2. samme utgave, styrt av service workeren fra start: ingen linje ----
            assert page.evaluate("navigator.serviceWorker.controller !== null"), "andre åpning skal styres av service workeren"
            se_etter()
            page.evaluate("async () => { const r = await navigator.serviceWorker.getRegistration(); await r.update(); }")
            page.evaluate("Front.refresh()")   # varselet tegnes på nytt
            ga("#logger", "#viewSide:not([hidden]) #newLog"); ga("#hjem", HJEM_KLAR)
            page.wait_for_timeout(500)
            l = linje()
            assert l["skjult"] and l["nyh"] == 0, f"samme utgave skal ikke gi linje: {l}"
            for_h = page.evaluate("document.querySelector('main .view:not([hidden])').getBoundingClientRect().top")
            # ulagret: et loggark som bare er åpnet, teller ikke. Tekst i søkefeltet teller
            aapne_ark()
            assert page.evaluate("NyUtgave.ulagret()") is False, "et urørt loggark er ikke ulagret"
            page.select_option("#logSpot", index=2)
            assert page.evaluate("NyUtgave.ulagret()") is True, "byttet spot i loggarket er ulagret"
            lukk_ark()
            ga("#sok", "#viewSok:not([hidden]) input")
            assert page.evaluate("NyUtgave.ulagret()") is False
            page.fill("#viewSok input", "unst")
            assert page.evaluate("NyUtgave.ulagret()") is True, "tekst i søkefeltet er ulagret"
            page.fill("#viewSok input", "")

            # ---- 3a. utgave C publiseres mens appen står åpen og siden er rullet ----
            ga("#hjem", HJEM_KLAR)
            utgave(tmp, "C")
            page.evaluate("window.__sammeDokument = true")
            n_last = len(lastinger)
            page.evaluate("window.scrollTo(0, 300)"); page.wait_for_timeout(150)
            # visningen selv er ankeret: innholdet tegnes på nytt når timen skifter (se_etter flytter klokka), rammen står
            page.evaluate("window.__anker = document.querySelector('main .view:not([hidden])'); window.__y0 = window.__anker.getBoundingClientRect().top")
            se_etter()   # appen blir synlig igjen: reg.update() finner ny sw.js
            page.wait_for_selector(KNAPP + ":not([hidden])")
            t_vist = time.time()
            hopp = page.evaluate("({dy: window.__anker.getBoundingClientRect().top - window.__y0, rull: window.scrollY, nyh: document.querySelector('#nyUtgaveKnapp').getBoundingClientRect().height})")
            assert abs(hopp["dy"]) < 1 and abs(hopp["rull"] - 300 - hopp["nyh"]) < 1, f"rullet side: lesestedet skal stå stille når linja kommer: {hopp}"
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(1500)   # ingenting lastes på nytt av seg selv
            l = linje()
            assert l["tekst"] == LINJE, f"teksten skal være ordrett: {l['tekst']!r}"
            assert page.evaluate("window.__sammeDokument === true") and len(lastinger) == n_last, "siden ble lastet på nytt uten trykk"
            assert page.evaluate(UTGAVE_JS) == "B", "skjermen skal fortsatt vise den gamle utgaven til brukeren trykker"
            assert page.evaluate("STR.nyUtgave.linje") == LINJE and page.evaluate("STR.nyUtgave.ulagret") == SPOR

            # ---- 4. linja: knapp, rolig varslingsområde, øverst på alle skjermer ----
            assert l["tag"] == "BUTTON" and l["type"] == "button" and l["tab"] == 0 and l["ramme"] == "status", f"knapp i role=status: {l}"
            assert not page.evaluate("document.querySelector('#nyUtgaveKnapp').closest('[aria-live=assertive], [role=alert]')"), "linja skal ikke rope"

            def sjekk_linja(hva, bredde, rulling=True):
                l = linje()
                assert not l["skjult"] and l["overst"], f"{hva}: linja skal ligge øverst og kunne trykkes: {l}"
                assert abs(l["topp"]) < 0.5 and abs(l["venstre"]) < 0.5 and abs(l["bredde"] - bredde) < 1.5, f"{hva}: full bredde øverst: {l}"
                assert l["hoyde"] >= 44 and abs(l["nyh"] - l["hoyde"]) < 0.6 and abs(l["plass"] - l["hoyde"]) < 0.6, f"{hva}: 44 px og plassen holdt av: {l}"
                if rulling and l["hscroll"]:   # si hvilket element som stikker ut (stille når alt får plass)
                    l["stikker_ut"] = page.evaluate(STIKKER_UT_JS)
                assert not l["renner"] and not (rulling and l["hscroll"]), f"{hva}: teksten skal få plass uten vannrett rulling: {l}"
                return l

            def sjekk_visninger(bredde, pc):
                spot_klar = "#viewSpot:not([hidden]) " + (".spw" if pc else ".sp-inn")
                for hash_, sel in (("#hjem", HJEM_KLAR), ("#spot=unstad", spot_klar), ("#utforsk", "#viewUtforsk:not([hidden]) #utforskChips button"),
                                   ("#logger", "#viewSide:not([hidden]) #newLog"), ("#sok", "#viewSok:not([hidden]) input" if not pc else "#sokPC"),
                                   ("#innstillinger", "#viewSide:not([hidden]) #syncRepo")):
                    ga(hash_, sel)
                    hva = f"{hash_} på {bredde} px"
                    sjekk_linja(hva, bredde)
                    dekket = page.evaluate(DEKKET_JS, False)
                    assert not dekket, f"{hva}: linja dekker {dekket}"
                    if not pc:
                        fane = page.evaluate("document.querySelector('.tabbar').getBoundingClientRect().top")
                        if hash_ == "#utforsk":   # kartet fyller skjermen: dagvalget skal fortsatt stå over fanelinja, og siden skal ikke rulle
                            u = page.evaluate("({dag: document.querySelector('#dagChips').getBoundingClientRect().bottom, rull: document.documentElement.scrollHeight - innerHeight})")
                            assert u["dag"] <= fane + 0.5 and u["rull"] <= 1, f"{hva}: dagvalget under fanelinja eller siden ruller: {u}, fanelinja {fane}"
                        else:   # rullet helt ned: det siste innholdet står over fanelinja
                            page.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)"); page.wait_for_timeout(100)
                            siste = page.evaluate("""() => { const v = document.querySelector('main .view:not([hidden])');
                                const e = [...v.querySelectorAll('*')].filter(x => !x.closest('[hidden]') && x.getBoundingClientRect().height > 0).pop(); return e.getBoundingClientRect().bottom; }""")
                            assert siste <= fane + 0.5, f"{hva}: innhold under fanelinja ({siste:.0f} mot {fane:.0f})"
                    # rullet: det som står fast øverst, står under linja
                    page.evaluate("window.scrollTo(0, 400)"); page.wait_for_timeout(100)
                    sjekk_linja(hva + " (rullet)", bredde)
                    dekket = page.evaluate(DEKKET_JS, True)
                    assert not dekket, f"{hva}: rullet ligger dette under linja: {dekket}"
                    page.evaluate("window.scrollTo(0, 0)")

            ga("#hjem", HJEM_KLAR)
            l = sjekk_linja("Hjem", 390)
            etter_h = page.evaluate("document.querySelector('main .view:not([hidden])').getBoundingClientRect().top")
            assert abs((etter_h - for_h) - l["hoyde"]) < 0.6, f"innholdet skal flyttes ned linjas høyde: {for_h} -> {etter_h}, linja {l['hoyde']}"
            bilde("390-lys-hjem")
            sjekk_visninger(390, False)
            ga("#spot=unstad", "#viewSpot:not([hidden]) .sp-inn"); bilde("390-lys-spot")
            tema(True)
            ga("#hjem", HJEM_KLAR); sjekk_linja("Hjem i mørketid", 390); bilde("390-mork-hjem")
            ga("#spot=unstad", "#viewSpot:not([hidden]) .sp-inn"); bilde("390-mork-spot")
            ga("#utforsk", "#viewUtforsk:not([hidden]) #utforskChips button"); page.wait_for_timeout(600); bilde("390-mork-utforsk")
            tema(False)
            # 320 px, og 200 % tekst
            page.set_viewport_size({"width": 320, "height": 568}); page.wait_for_timeout(300)
            sjekk_visninger(320, False)
            ga("#hjem", HJEM_KLAR); bilde("320-lys-hjem")
            page.evaluate("document.documentElement.style.fontSize = '200%'"); page.wait_for_timeout(300)
            # Hjem ruller vannrett på 320 px med 200 % tekst også UTEN linja (målt 27.11.2026: scrollWidth 480 med og uten), så her
            # sjekkes bare at linja selv holder seg innenfor skjermen og at siden ikke blir bredere av den
            bredde_for = page.evaluate("document.documentElement.scrollWidth")
            page.evaluate("document.querySelector('#nyUtgaveKnapp').hidden = true"); page.wait_for_timeout(100)
            bredde_uten = page.evaluate("document.documentElement.scrollWidth")
            page.evaluate("document.querySelector('#nyUtgaveKnapp').hidden = false"); page.wait_for_timeout(200)
            assert bredde_for == bredde_uten, f"linja skal ikke gjøre siden bredere: {bredde_uten} uten, {bredde_for} med"
            l200 = sjekk_linja("320 px med 200 % tekst", 320, rulling=False)
            assert l200["hoyde"] > 60, f"200 % tekst: linja skal vokse med teksten: {l200}"
            assert not page.evaluate(DEKKET_JS, False), f"200 % tekst: linja dekker {page.evaluate(DEKKET_JS, False)}"
            bilde("320-lys-hjem-200")
            # loggarket med 200 % tekst på den minste skjermen: arket begynner under linja
            aapne_ark()
            a = page.evaluate(ARK_JS)
            assert a["ark"] >= a["linje"] - 0.5 and a["rullet"] == 0 and a["avbryt"] and a["lagre"], f"320 px og 200 %: loggarket skal begynne under linja og åpne fra toppen: {a}"
            bilde("320-lys-loggark-200")
            lukk_ark()
            page.evaluate("document.documentElement.style.fontSize = ''")
            # PC 1280
            page.set_viewport_size({"width": 1280, "height": 800}); page.wait_for_timeout(400)
            sjekk_visninger(1280, True)
            ga("#hjem", HJEM_KLAR); bilde("1280-lys-hjem")
            tema(True); bilde("1280-mork-hjem"); tema(False)
            page.set_viewport_size({"width": 390, "height": 844}); page.wait_for_timeout(400)

            # ---- 5. loggarket med linja: åpner fra toppen på alle størrelsene, og et halvskrevet ark overlever et trykk ----
            for w, h in ((320, 568), (360, 640), (375, 548), (375, 667), (390, 664), (430, 932), (390, 844)):
                page.set_viewport_size({"width": w, "height": h}); page.wait_for_timeout(250)
                aapne_ark()
                a = page.evaluate(ARK_JS)
                assert a["rullet"] == 0 and a["avbryt"] and a["spot"] and a["naar"] and a["lagre"] and a["ark"] >= a["linje"] - 0.5, f"loggarket med linja på {w}×{h}: {a}"
                if (w, h) == (375, 548):
                    assert a["avbryt"] == ark_uten["avbryt"] and a["spot"] == ark_uten["spot"] and a["rullet"] == ark_uten["rullet"], f"375×548: likt med og uten linja: {a} mot {ark_uten}"
                    bilde("375x548-lys-loggark")
                lukk_ark()
            aapne_ark()
            page.click('#starPick button[data-n="4"]')
            page.click('#sheet [data-group="size"] button >> nth=1')
            storrelse = page.evaluate("logDraft.size")
            assert page.evaluate("logDraft.stars") == 4 and storrelse
            sjekk_linja("over loggarket", 390)
            a = page.evaluate("""() => { const s = document.querySelector('#sheet').getBoundingClientRect(), k = document.querySelector('#nyUtgaveKnapp').getBoundingClientRect();
                const b = document.querySelector('#saveLog'); b.scrollIntoView({block: 'end'}); const r = b.getBoundingClientRect();
                return {ark: s.top, linje: k.bottom, lagre: document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2) === b, lagreTopp: r.top}; }""")
            assert a["ark"] >= a["linje"] - 0.5 and a["lagre"], f"linja skal ikke dekke arket eller «Lagre økt»: {a}"
            bilde("390-lys-loggark")
            n_last = len(lastinger); dialoger.clear(); svar["ja"] = False
            page.click(KNAPP); page.wait_for_timeout(600)
            assert dialoger == [("confirm", SPOR)], f"trykk med åpent loggark skal spørre først: {dialoger}"
            assert page.evaluate("window.__sammeDokument === true") and len(lastinger) == n_last, "svaret var nei: siden skal ikke lastes"
            u = page.evaluate("""({aapent: document.querySelector('#sheet').classList.contains('open'), stjerner: logDraft.stars, str: logDraft.size,
                trykket: document.querySelector('#starPick button[data-n="4"]').getAttribute('aria-pressed'), lagre: document.querySelector('#saveLog').disabled})""")
            assert u == {"aapent": True, "stjerner": 4, "str": storrelse, "trykket": "true", "lagre": False}, f"det halvskrevne loggarket skal stå som det var: {u}"
            page.click("#saveLog"); page.wait_for_function("!document.querySelector('#sheet').classList.contains('open')")
            logger = page.evaluate("loadLogs().length")
            assert logger == 1, f"økta skal være lagret: {logger}"
            # et endret tekstfelt (Innstillinger) spør også. Uendret felt spør ikke.
            ga("#innstillinger", "#viewSide:not([hidden]) #syncRepo")
            assert page.evaluate("NyUtgave.ulagret()") is False, "ingenting er endret: skal ikke regnes som ulagret"
            page.fill("#syncRepo", "noen/logger")
            dialoger.clear(); page.click(KNAPP); page.wait_for_timeout(400)
            assert dialoger == [("confirm", SPOR)] and page.evaluate("window.__sammeDokument === true"), f"endret felt skal spørre: {dialoger}"
            assert page.input_value("#syncRepo") == "noen/logger"
            page.fill("#syncRepo", "")

            # ---- 6. trykk (tastatur) uten ulagret arbeid: utgave C ----
            ga("#hjem", HJEM_KLAR)
            dialoger.clear()
            page.focus(KNAPP)
            assert page.evaluate("document.activeElement.id") == "nyUtgaveKnapp"
            with page.expect_navigation():
                page.keyboard.press("Enter")
            klar()
            t_ny = time.time()
            assert not dialoger, f"uten ulagret arbeid skal det ikke spørres: {dialoger}"
            assert page.evaluate(UTGAVE_JS) == "C", f"trykket skal gi den nye utgaven i HTML, CSS og JS: {page.evaluate(UTGAVE_JS)}"
            page.wait_for_timeout(500)
            l = linje()
            assert l["skjult"] and l["nyh"] == 0 and l["plass"] == 0, f"ny utgave er i bruk: linja skal være borte: {l}"
            assert page.evaluate("loadLogs().length") == 1, "den lagrede økta skal finnes etter oppdateringen"
            navn = page.evaluate("caches.keys()")
            assert "nordsurf-utgaveC" in navn and not [n for n in navn if "utgaveA" in n or "utgaveB" in n], f"ny cache i bruk og de gamle ryddet: {navn}"

            # ---- 7. appen åpnes etter en publisering (utgave D, med 47 px trygg sone i CSS-en), med gammelt varsel ----
            utgave(tmp, "D", trygg_sone=47)
            se_etter.t = T0 + dt.timedelta(hours=20); page.clock.set_fixed_time(se_etter.t)
            page.reload(); klar()
            assert page.evaluate(UTGAVE_JS) == "C", "skallet kommer fra cache: første åpning viser forrige utgave"
            n_last = len(lastinger)
            page.wait_for_selector(KNAPP + ":not([hidden])")
            page.wait_for_timeout(800)
            assert len(lastinger) == n_last and page.evaluate(UTGAVE_JS) == "C", "siden ble lastet på nytt uten trykk"
            b = page.evaluate("""() => { const b = document.querySelector('#viewHjem .banner.stale'), k = document.querySelector('#nyUtgaveKnapp').getBoundingClientRect();
                return b ? {banner: b.getBoundingClientRect().top, tekst: b.textContent, linje: k.bottom} : null; }""")
            assert b and "gammelt" in b["tekst"] and b["banner"] >= b["linje"], f"banneret for gammelt varsel skal stå under linja: {b}"
            sjekk_linja("sammen med banneret for gammelt varsel", 390)
            bilde("390-lys-begge")
            tema(True); bilde("390-mork-begge"); tema(False)
            # halvskrevet loggark, brukeren svarer ja: da lastes den nye utgaven
            aapne_ark()
            page.click('#starPick button[data-n="2"]')
            dialoger.clear(); svar["ja"] = True
            with page.expect_navigation():
                page.click(KNAPP)
            page.wait_for_function("window.Front && typeof DATA !== 'undefined' && DATA")
            assert dialoger == [("confirm", SPOR)]
            assert page.evaluate(UTGAVE_JS) == "D" and linje()["skjult"]

            # ---- 8. trygg sone øverst (47 px i utgave D): bare linja tar den ----
            ga("#spot=unstad", "#viewSpot:not([hidden]) .sp-inn")
            uten = page.evaluate("({dv: getComputedStyle(document.querySelector('.sp-inn > .dagvelger')).top, hode: document.querySelector('.sp-knapper').getBoundingClientRect().top})")
            assert uten["dv"] == "47px", f"uten linja står dagvelgeren under den trygge sonen som før: {uten}"
            utgave(tmp, "E", trygg_sone=47)
            se_etter()
            page.wait_for_selector(KNAPP + ":not([hidden])"); page.wait_for_timeout(200)
            s = page.evaluate("""() => { const k = document.querySelector('#nyUtgaveKnapp').getBoundingClientRect(); const ut = {linje: k.height, hode: document.querySelector('.sp-knapper').getBoundingClientRect().top};
                window.scrollTo(0, 700); ut.dv = document.querySelector('.sp-inn > .dagvelger').getBoundingClientRect().top; window.scrollTo(0, 0); return ut; }""")
            assert abs(s["linje"] - 91) < 1, f"linja skal ta den trygge sonen selv (44 + 47 px): {s}"
            assert abs((s["hode"] - uten["hode"]) - 44) < 1, f"innholdet skal bare flyttes 44 px, ikke 44 + 47: {s} mot {uten}"
            assert abs(s["dv"] - s["linje"]) < 1, f"rullet: dagvelgeren skal stå rett under linja, uten glipe: {s}"
            dialoger.clear()
            with page.expect_navigation():
                page.click(KNAPP)
            page.wait_for_function("window.Front && typeof DATA !== 'undefined' && DATA")
            assert page.evaluate(UTGAVE_JS) == "E" and not dialoger

            # ---- 9. uten nett: appen åpner fra cache, ingen feil, ingen linje ----
            srv.shutdown(); srv.server_close(); stoppet = True
            ga("#hjem", HJEM_KLAR)
            n_last = len(lastinger)
            page.reload(); klar()   # ekte sidelasting uten nett
            assert len(lastinger) == n_last + 1
            se_etter()
            page.wait_for_timeout(800)
            assert page.evaluate(UTGAVE_JS) == "E" and linje()["skjult"], "uten nett: samme utgave fra cache og ingen linje"
            assert page.evaluate("document.querySelector('#feil').hidden"), "uten nett skal varselet komme fra cache"
            assert not errors, f"JavaScript-feil: {errors}"
            browser.close()
        print(f"Ny utgave: oppdaget på {t_vist - t_start:.0f} s, ny utgave i bruk etter trykk på {t_ny - t_start:.0f} s. "
              f"OK på {time.time() - t_start:.0f} s (grense {GRENSE_S} s)" + (f". Bilder i {BILDER}" if BILDER else ""))
    finally:
        watchdog.cancel()
        if not stoppet:
            srv.shutdown(); srv.server_close()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
