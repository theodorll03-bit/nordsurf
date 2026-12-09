"""Tillegg 2 (Theodor 15.10.2026): appen skal tåle 100+ spots. Nettlesertest med 100 syntetiske
spots spredt langs hele kysten (fetcher/synthetic_spots.py på testfila fetcher/fixtures/forecast.json),
publisert som oversikt-2 + detaljfiler (fetcher/publish.py), servert slik appen får dem, fast klokke:

1. oversikt.json under 60 KiB gzip ved 100 spots (måles på det som faktisk serveres);
2. Hjem (mobil og PC), søk på «a», Utforsk (hele kartet og én region) og nett-tabellen rendres
   uten JavaScript-feil - skjermbilder i docs/design/skalering/etter/;
3. ingen overlappende merkelapper på kartet (bounding boxes for .mk-pill og klynger);
4. Hjem laster bare oversikt.json (ingen spots/<id>.json før en spot åpnes); å åpne en spot laster
   nøyaktig én detaljfil;
5. søk på «a» grupperer per region og viser maks 20 før «Vis flere»;
6. forsiden på PC (B4 steg 6, «Beste i dag») starter i valgt region (Innstillinger -> Område, standard Troms),
   aldri alle 100 før man velger «Alle»;
7. første visning av Hjem under 1,5 s på simulert 4G (CDP: 9 Mbit/s ned, 150 ms latens) - målt fra
   navigasjonsstart til #forside (PC) eller topplinja (mobil, B 4.0: «Beste økt» er borte der) er synlig;
8. forsidetabellen på PC: regionfaner, «Vis alle» og matrisen per region/spot, overskriftsraden står fast (sticky).

Tidsgrenser (CLAUDE.md): hvert Playwright-steg maks 15 s, hele fila maks 5 minutter (hardkill),
testserveren stoppes uansett utfall. Kjør: python fetcher/test_skalering_browser.py"""
import datetime as dt
import gzip
import http.server
import json
import os
import re
import socket
import sys
import threading
import time
from functools import partial
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
SHOT_DIR = DOCS / "design" / "skalering" / "etter"
SHOT_DIR.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT / "fetcher"))
import publish  # noqa: E402
import testserver  # noqa: E402
import synthetic_spots  # noqa: E402

ELEMENT_TIMEOUT_MS = 15_000
FILE_TIMEOUT_S = 300
FIXTURE = ROOT / "fetcher" / "fixtures" / "forecast.json"
FORECAST = json.loads(FIXTURE.read_text(encoding="utf-8"))
T0 = (dt.datetime.fromisoformat(FORECAST["generated"].replace("Z", "+00:00")) + dt.timedelta(minutes=70)).astimezone(dt.timezone.utc)
N_SPOTS = 100


def _watchdog():
    def _kill():
        print(f"TIDSAVBRUDD: test_skalering_browser.py brukte over {FILE_TIMEOUT_S}s - avbrutt (se CLAUDE.md).", file=sys.stderr, flush=True)
        os._exit(124)
    t = threading.Timer(FILE_TIMEOUT_S, _kill); t.daemon = True; t.start(); return t


def serve():
    # S3: med HTTP Range (206) som GitHub Pages - PMTiles-kartet trenger det (fetcher/testserver.py)
    return testserver.serve(DOCS)


def main():
    watchdog = _watchdog()
    srv, port = serve()
    big, regions_cfg = synthetic_spots.make(FORECAST, N_SPOTS)
    # ROADMAP K del C.4: dagens «Beste økt» i Troms (test078) blir en ny, foreløpig spot, og test079 får et
    # surfeforbud som gjelder nå (1.10-31.3) - begge skal få merkelapp og holdes utenfor «Beste økt»
    by_id = {s["id"]: s for s in big["spots"]}
    by_id["test078"].update(status="forelopig", forelopig_fra=T0.date().isoformat())
    by_id["test079"]["restriksjoner"] = [{"type": "surfeforbud", "fra": "10-01", "til": "03-31", "gjelder": "sjø", "grunn": "fuglefredning",
                                          "verneomrade": "Testfredning fuglefredningsområde"}]
    overview, details = publish.split(big, regions_cfg=regions_cfg)
    OV_BODY = json.dumps(overview, ensure_ascii=False, separators=(",", ":"))
    DET_BODY = {sid: json.dumps(d, ensure_ascii=False, separators=(",", ":")) for sid, d in details.items()}
    gz = len(gzip.compress(OV_BODY.encode("utf-8")))
    assert gz < 60 * 1024, f"oversikt.json med {N_SPOTS} spots er {gz / 1024:.1f} KiB gzip"
    print(f"1: oversikt.json med {N_SPOTS} spots i {len(overview['regions'])} regioner: {gz / 1024:.1f} KiB gzip ({len(OV_BODY) // 1024} KiB rå) - OK")
    errors = []
    try:
        with sync_playwright() as p:
            exe = os.environ.get("NORDSURF_CHROMIUM")
            nb_env = {**os.environ, "LANG": "nb_NO.UTF-8", "LANGUAGE": "nb_NO", "LC_ALL": "nb_NO.UTF-8"}
            browser = p.chromium.launch(args=["--lang=nb-NO", *testserver.WEBGL_ARGS], env=nb_env, **({"executable_path": exe} if exe else {}))
            for label, vp in (("mobil", (390, 844)), ("pc", (1440, 900))):
                mobile = vp[0] < 1024
                ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme="light", locale="nb-NO", timezone_id="Europe/Oslo",
                                          device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
                page = ctx.new_page(); page.set_default_timeout(ELEMENT_TIMEOUT_MS)
                page.clock.set_fixed_time(T0)
                page.on("pageerror", lambda e, label=label: errors.append(f"{label}: {e}"))
                page.on("console", lambda m, label=label: errors.append(f"{label} console: {m.text}") if m.type == "error" and "ERR_FAILED" not in m.text and "404" not in m.text else None)
                for pat in ("https://cdn.jsdelivr.net/**", "https://*.supabase.co/**", "https://fonts.googleapis.com/**", "https://fonts.gstatic.com/**",
                    "https://cache.kartverket.no/**"):   # Kartverket blokkert: Utforsk viser OSM-reserven, likt lokalt og i CI
                    page.route(pat, lambda r, req: r.abort())
                loaded = {"ov": 0, "det": []}
                def data_route(rt, req):
                    path = req.url.split("?")[0]
                    if path.endswith("/data/oversikt.json"):
                        loaded["ov"] += 1
                        return rt.fulfill(status=200, content_type="application/json", body=OV_BODY, headers={"content-encoding": "identity"})
                    sid = path.rsplit("/", 1)[-1][:-5]
                    loaded["det"].append(sid)
                    rt.fulfill(status=200, content_type="application/json", body=DET_BODY.get(sid, "{}"))
                page.route("**/data/oversikt.json", data_route)
                page.route("**/data/spots/*.json", data_route)
                page.route("**/data/minikart/*.json", lambda rt, req: rt.fulfill(status=404, body=""))
                # 7. simulert 4G (CDP) for første visning
                cdp = ctx.new_cdp_session(page)
                cdp.send("Network.enable")
                cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 150, "downloadThroughput": 9 * 1024 * 1024 / 8, "uploadThroughput": 3 * 1024 * 1024 / 8})
                t_start = time.monotonic()
                page.goto(f"http://127.0.0.1:{port}/index.html#hjem")
                page.wait_for_selector("#viewHjem:not([hidden]) :is(#forside, .hjem-linje)")
                first_paint = time.monotonic() - t_start
                cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 0, "downloadThroughput": -1, "uploadThroughput": -1})
                assert first_paint < 1.5, f"første visning av Hjem tok {first_paint:.2f} s på simulert 4G ({label})"
                assert loaded["ov"] >= 1 and not loaded["det"], f"Hjem skal bare laste oversikten: {loaded}"
                print(f"7/4 ({label}): første visning av Hjem {first_paint:.2f} s på simulert 4G, bare oversikten lastet - OK")

                def shot(name):
                    page.screenshot(path=str(SHOT_DIR / f"{name}_{label}.png"), full_page=False)
                def go(hash_, sel):
                    page.evaluate(f"location.hash = '{hash_}'"); page.wait_for_selector(sel); page.wait_for_timeout(300)

                # 6. Hjem: mobil «Spots i Troms»; PC (B4 steg 6): forsiden starter på regionfanen fra Innstillinger -> Område
                troms = sum(1 for s in overview["spots"] if s["region"] == "Troms")
                if mobile:
                    n_rows = page.evaluate("document.querySelectorAll('#viewHjem .regionliste a.favlinje').length")   # fase 2: regionlista bruker favorittraden
                    assert n_rows == min(troms, 5) or n_rows == troms, (n_rows, troms)
                    assert page.text_content("#viewHjem").count("Spots i Troms") == 1
                    # PR #12 punkt a: valgt regionbrikke synlig, rekkefølge som oversikt.regions (spots.json, nord til sør)
                    chip = page.evaluate("""() => { const row = document.querySelector('#viewHjem .regionvelger'); const c = row && row.querySelector('[aria-pressed="true"]');
                        if(!c) return null; const r = row.getBoundingClientRect(), b = c.getBoundingClientRect();
                        return {txt: c.textContent.trim(), inside: b.left >= r.left - 1 && b.right <= r.right + 1,
                                order: [...row.querySelectorAll('button')].map(x => x.textContent.trim()).filter(t => t !== 'Alle')}; }""")   # fase 2: tekstfaner, ikke brikker
                else:
                    chip = page.evaluate("""() => { const row = document.querySelector('#forside .fs-faner'); const c = row && row.querySelector('[aria-pressed="true"]');
                        if(!c) return null; const r = row.getBoundingClientRect(), b = c.getBoundingClientRect();
                        return {txt: c.dataset.fsreg, inside: b.left >= r.left - 1 && b.right <= r.right + 1,
                                order: [...row.querySelectorAll('[data-fsreg]')].map(x => x.dataset.fsreg).filter(Boolean)}; }""")
                    rader = page.evaluate("[...document.querySelectorAll('#forside table.fs-tabell tr.s')].map(r => DATA.spots.find(s => s.id === r.dataset.spot).region)")
                    assert rader and set(rader) == {"Troms"}, f"forsiden viser andre regioner enn Troms før «Alle» er valgt: {set(rader)}"
                assert chip and chip["txt"] == "Troms" and chip["inside"], f"valgt region ikke synlig ({label}): {chip}"
                assert chip["order"] == [r["name"] for r in overview["regions"]] and chip["order"][0] == "Finnmark", chip["order"]
                # PR #12 punkt b/c: aldri «0,0» i ukerutene/tabellen; dagens lys er over kl. 22:10 → ingen «I dag».
                # B4 steg 2: rutene viser tallet 0-5, så «0» er en ekte vurdering der (aldri en høyde)
                if mobile:
                    # Runde 2 (feiljegeren 24.11.2026): regionradene har ingen høyde lenger, så vakten mot «0,0» ser på feltet som har
                    # en: setningen i favorittradene («1,1–1,5 m, 11 s fra VSV …»). De 30 første spotene gjøres til favoritter mens
                    # det leses, og minst én setning må ha en høyde, ellers kan ikke vakten slå til.
                    page.evaluate("() => { window.__authV = window.Auth; window.Auth = {state: {ready: true, user: {id: 't'}, profile: null, favorites: new Set(DATA.spots.slice(0, 30).map(s => s.id))}, toggleFavorite: async () => {}}; Front.refresh(); }")
                    page.wait_for_selector("#viewHjem .favliste:not(.regionliste) a.favlinje")
                    setn = page.evaluate("[...document.querySelectorAll('#viewHjem .favliste:not(.regionliste) a.favlinje .setn')].map(e => e.textContent.trim().replace(/\\u00a0/g, ' '))")   # hardt mellomrom før enheten (07.12.2026) leses som vanlig
                    hoyder = [m for t in setn for m in re.findall(r"\d+(?:,\d)?(?:–\d+(?:,\d)?)? m(?![/\w])", t)]
                    assert hoyder, f"ingen av favorittsetningene har en høyde, så vakten mot «0,0» prøver ingenting: {setn[:5]}"
                    txt = hoyder + [d for t in setn for d in t.replace(".", "").split(", ")]
                    page.evaluate("() => { window.Auth = window.__authV; delete window.__authV; Front.refresh(); }")
                    page.wait_for_function("!document.querySelector('#viewHjem .favliste:not(.regionliste)')")
                    uke = page.evaluate("[...document.querySelectorAll('#viewHjem .uke i')].map(e => e.textContent.trim())")
                    tomme = page.evaluate("[...document.querySelectorAll('#viewHjem .uke i.miss, #viewHjem .uke i.dark, #viewHjem .uke i.forbud, #viewHjem .uke i.over')].map(e => e.textContent.trim())")
                    heads = page.evaluate("[...document.querySelectorAll('#viewHjem .regionliste .uke b')].map(e => e.textContent.trim())")
                    # ukestripa på mobil starter alltid i dag (Theodor 02.12.2026 kl. 15.20): etter mørket er i dag første rute, grå «–»
                    forste = page.evaluate("[...document.querySelectorAll('#viewHjem .regionliste .ukelenker')].map(u => [u.querySelector('i').className, u.querySelector('i').textContent.trim(), u.querySelector('b').className])")
                    assert forste and all("over" in c and t == "–" and b == "idag" for c, t, b in forste), forste[:3]
                    idag = None
                else:
                    txt = page.evaluate("[...document.querySelectorAll('#forside td.fs-sv, #forside td.fs-bst, #forside .fs-fakta')].map(e => e.textContent.trim().replace(/\\u00a0/g, ' '))")
                    uke = page.evaluate("[...document.querySelectorAll('#forside .t-listetall, #forside .fs-tall, #forside .fs-matrise .mx')].map(e => e.textContent.trim())")
                    # celler uten tall (mangler, mørkt, forbud, over) har ord eller «–», aldri et siffer
                    tomme = [t for t in page.evaluate("[...document.querySelectorAll('#forside .fs-matrise td.tom')].map(e => e.textContent.trim())") if re.search(r"\d", t)]
                    heads = page.evaluate("[...document.querySelectorAll('#forside .fs-matrise thead th, #forside .fs-seg button')].map(e => e.textContent.trim())")
                    idag = page.query_selector("#forside .fs-matrise thead th.idag")
                assert not any(t in ("0,0", "0", "0 m") or t.startswith("0,0") for t in txt), [t for t in txt if t.startswith("0")][:5]
                assert uke and all(t in ("0", "1", "2", "3", "4", "5") or (mobile and t in ("", "–")) for t in uke), [t for t in uke if len(t) != 1][:5]
                assert not any(t not in ("", "–") for t in tomme), [t for t in tomme if t][:5]
                assert heads and not any(h.startswith("I dag") for h in heads) and not idag, heads[:8]
                print(f"PR #12 a-c ({label}): valgt region «{chip['txt']}» synlig, rekkefølge nord-sør, ingen «0,0», tabellen (PC) starter på i morgen og ukestripa (mobil) på i dag med «–» etter mørket - OK")
                # ROADMAP K del C.4: «Foreløpig»/«Forbud nå» ved navnet, og ikke som dagens beste (hovedbildet på PC)
                # «Beste økt» er borte på mobil (B 4.0 steg 5, Theodors svar 16.11.2026 punkt 3b); på PC er hovedbildet dagens beste
                best_name = page.text_content("#forside .fs-helt .fs-navn").strip() if page.query_selector("#forside .fs-helt") else "(ikke på mobil)"
                assert best_name not in ("Testspot 078", "Testspot 079"), f"foreløpig/forbudt spot som dagens beste: {best_name}"
                assert bool(page.query_selector("#viewHjem #bestKort, #viewHjem .fs-helt")) == (vp[0] >= 1024), f"dagens beste skal bare vises på PC ({label})"
                if not mobile and page.query_selector("#fsAlle"):
                    page.click("#fsAlle"); page.wait_for_selector("#forside table.fs-tabell"); page.wait_for_timeout(150)
                lbl = page.evaluate("""() => Object.fromEntries([...document.querySelectorAll('#viewHjem .regionliste a.favlinje, #forside table.fs-tabell tr.s')]
                    .map(r => [r.querySelector('.t-navn').textContent.trim(), r.textContent]).filter(([n]) => n === 'Testspot 078' || n === 'Testspot 079'))""")
                if lbl:   # radene vises (mobil: 5 beste; PC: tabellen etter «Vis alle»)
                    assert all(("Foreløpig" in t) if n == "Testspot 078" else ("Surfing forbudt" in t) for n, t in lbl.items()), lbl
                assert mobile or len(lbl) == 2, f"Testspot 078/079 mangler i forsidetabellen etter «Vis alle»: {sorted(lbl)}"
                # 23.11.2026 (bw_tillit): en andel satt uten observasjon (andel_forelopig) gir samme merkelapp, én gang,
                # og holder ikke spoten ute av «Beste økt» (det gjør bare en ny spot)
                fm = page.evaluate("""() => { const H = Front.helpers, a = {area: 'Lyngen', region: 'Troms', andel_forelopig: true};
                    return [H.stedText(a), H.stedText({...a, status: 'forelopig'}), H.stedText({area: 'Lyngen', region: 'Troms'}), H.iBesteOkt(a, Date.now()), STR.forelopig]; }""")
                assert fm == ["Lyngen · Troms · Foreløpig", "Lyngen · Troms · Foreløpig", "Lyngen · Troms", True, "Foreløpig"], fm
                # 24.11.2026 (feiljegeren, funn 2-4): fjord-spots viser det tegnede vinduet, og andelshøyden står som anslag.
                # Tallene er Russelv og Breivikeidet i varselet 24.11 kl. 05Z (26.11 kl. 08Z, svell fra 25°).
                fj = page.evaluate("""() => {
                    const rus = {bw_tillit: 'fjord', swell_window: [[5, 15], [349, 356]], swell_window_tegnet: [345, 30]};
                    const bre = {bw_tillit: 'fjord', swell_window: [345, 30], swell_window_tegnet: [345, 30]};
                    const kyst = {swell_window: [[5, 15], [349, 356]], swell_window_tegnet: [345, 30]};
                    const h = (d, dn) => ({dir_offshore: d, directness: dn});
                    const lin = (o) => surfAdjustmentLine({height: 0.39, bw_height: 0.2, height_source: 'barentswatch', ...o});
                    return [windowText(rus), windowText(kyst), inSwellWindow(25, rus), inSwellWindow(25, kyst), inSwellWindow(33, rus),
                            vinduStatus(h(25, 0.417), rus).txt, vinduStatus(h(25, 1.0), bre).txt, vinduStatus(h(25, 0.417), kyst).txt,
                            vinduStatus(h(28, 0.352), rus).txt, vinduStatus(h(28, 0.8), bre).txt, vinduTreff(h(28, 0.352), rus) === vinduTreff(h(28, 0.8), bre),
                            [343, 345, 347, 350, 0, 26, 28, 30, 31].every(d => { const dn = {343: 0.533, 345: 0.667, 347: 0.8, 350: 1, 0: 1, 26: 0.933, 28: 0.8, 30: 0.667, 31: 0.6}[d];
                                return vinduStatus(h(d, 0.3), rus).txt === vinduStatus(h(d, dn), bre).txt; }),
                            vinduStatus(h(40, 0.127), rus).txt,
                            lin({gap_floor: true, share_height: true, breakdown: ['Løftet til 0,4 m: svell ute 1,8 m gjennom gapet, andel 0,22. Anslag, ikke kystmodellens tall']}),
                            lin({gap_floor: true, share_height: true, height: 0.1, bw_height: 0.9, breakdown: ['0,1 m: svell ute 0,5 m gjennom gapet, andel 0,22. Anslag, ikke kystmodellens tall']}),
                            lin({share_height: true, height_source: 'svell_ute', bw_height: null}), lin({gap_floor: true}), lin({}),
                            andelsHoyde({share_height: true}), andelsHoyde({gap_floor: true}), andelsHoyde({}), andelsHoyde(null)]; }""")
                assert fj == ["Vindu 345–30°", "Vindu 5–15°, 349–356°", True, False, False,
                              "Innenfor vinduet", "Innenfor vinduet", "Utenfor vinduet",
                              "I kanten av vinduet", "I kanten av vinduet", True, True, "Utenfor vinduet",
                              "Løftet til 0,4 m: svell ute gjennom gapet (anslag)", "0,1 m: svell ute gjennom gapet (anslag)",
                              "0,4 m: svell ute gjennom gapet (anslag)", "Løftet til 0,4 m: svell ute gjennom gapet (anslag)", "",
                              True, True, False, False], fj
                # 09.12.2026 (F0, Unstad): forklaringen av høyden når punktets faktor har løftet den, i «ute»-timer, når
                # toppperioden mangler, og explain.js sin tekst om kildene uenige og «Stormsjø» der punktets tegn gjelder.
                f0 = page.evaluate("""() => {
                    const b = {height: 0.8, bw_height: 0.9, height_source: 'barentswatch', swell_share: 0.26, bw_period_factor: 0.65,
                               spot_direction_factor: 1.0, point_factor_override: true};
                    const how = (h) => EXPLAIN.notice.how(h).join(' ');
                    return [surfAdjustmentLine({...b, point_factor: 0.906, bw_period: 10.04, bw_period_basis: 'bw'}),
                            surfAdjustmentLine({...b, point_factor: 1.0, bw_period: 5.9, bw_period_basis: 'ute'}),
                            surfAdjustmentLine({...b, point_factor: null, bw_period: 0}),
                            surfAdjustmentLine({...b, point_factor_override: false, point_factor: 0.906, bw_period: 10.0}),
                            how({point_signs: true}).includes('mest vindsjø'), how({point_signs: true}).includes('krapp sjø ved punktet'),
                            how({}).includes('mest vindsjø'), how({}).includes('Stormsjø\": mye av totalhøyden er vindsjø')]; }""")
                assert f0 == ["Etter justering 0,8 m (faktor fra punktet 91 %, toppperiode 10,0 s)",
                              "Etter justering 0,8 m (nesten alt ute er svell)",
                              "Etter justering 0,8 m (svellandel 26 %, toppperioden ved punktet mangler)",
                              "Etter justering 0,8 m (svellandel 26 %)",
                              False, True, True, True], f0
                f79 = page.evaluate("""() => { const H = Front.helpers, s = DATA.spots.find(x => x.id === 'test079'), n = DATA.spots.find(x => x.id === 'test000');
                    const fi = H.forbudInfo(s), v = H.naaVisning(s, H.naaOf(s));
                    return [H.forbudNa(s), H.stedText(s), H.forbudNa(s, Date.parse('2026-05-01T12:00:00Z')), H.forbudNa(n), H.iBesteOkt(s, Date.parse('2026-05-01T12:00:00Z')),
                            fi && fi.tittel, fi && fi.periode, v.st, v.oh.ord, v.oh.hoyde]; }""")
                # Theodor 16.10: i perioden «Surfing forbudt nå» + «1. okt–31. mars, fuglefredning», ingen stjerner/høyde; linje om forbudet alltid
                assert f79[0] is True and "Surfing forbudt 1. okt–31. mars" in f79[1] and f79[2] is False and f79[3] is False and f79[4] is True, f79
                assert f79[5] == "Surfing forbudt nå" and f79[6] == "1. okt–31. mars, fuglefredning" and f79[7] == 0 and f79[8] == "Surfing forbudt nå" and f79[9] is None, f79
                print(f"C.4 ({label}): dagens beste = {best_name}, merkelapper {sorted(lbl)}, «Surfing forbudt nå» 1.10-31.3 (ikke 1.5) - OK")
                shot("hjem")
                # 8. forsidetabellen (PC): regionfaner, «Vis alle», matrisen per region/spot, sticky overskrift
                if not mobile:
                    assert page.evaluate("getComputedStyle(document.querySelector('table.fs-tabell thead th')).position") == "sticky"
                    page.click("[data-fsreg='']"); page.wait_for_timeout(200)
                    mx = page.evaluate("[...document.querySelectorAll('table.fs-matrise tbody th')].map(th => th.textContent.trim())")
                    assert mx == [r["name"] for r in overview["regions"]], mx
                    n_alle = page.evaluate("document.querySelectorAll('table.fs-tabell tr.s').length")
                    assert 0 < n_alle <= 10, f"«Alle» skal vise de beste radene før «Vis alle», ikke alle {len(overview['spots'])}: {n_alle}"
                    page.click("#fsAlle"); page.wait_for_timeout(200)
                    n_alle = page.evaluate("document.querySelectorAll('table.fs-tabell tr.s').length + document.querySelectorAll('#forside .fs-helt').length")
                    assert n_alle == len(overview["spots"]), (n_alle, len(overview["spots"]))
                    shot("tabell")
                    page.click("[data-fsreg='Troms']"); page.wait_for_timeout(200)
                    mx = page.evaluate("[...document.querySelectorAll('table.fs-matrise tbody th')].map(th => th.textContent.trim())")
                    assert len(mx) == troms and "Troms" not in mx, mx[:5]
                    print(f"8 (pc): forsidetabellen med «Vis alle» ({n_alle} spots), matrisen per region og per spot i Troms ({len(mx)}), sticky overskrift - OK")
                # 5. søk på «a»
                if mobile:
                    page.click(".sokknapp"); page.wait_for_selector("#sokM"); page.fill("#sokM", "a"); page.wait_for_selector("#sokRes .srad")
                    root = "#sokRes"
                else:
                    page.fill("#sokPC", "a"); page.wait_for_selector("#sokDrop:not([hidden]) .srad")
                    root = "#sokDrop"
                n_hits = page.evaluate(f"document.querySelectorAll('{root} .srad').length")
                n_groups = page.evaluate(f"document.querySelectorAll('{root} .sokgrupper .sek h2').length")   # fase 2: gruppene starter med seksjonsstreken (før h3)
                assert n_hits <= 20 and n_groups >= 2 and page.query_selector(f"{root} #sokFlere"), (n_hits, n_groups)
                shot("sok-a")
                page.click(f"{root} #sokFlere"); page.wait_for_timeout(200)
                assert page.evaluate(f"document.querySelectorAll('{root} .srad').length") > 20
                if mobile:
                    page.click("#sokAvbryt"); page.wait_for_selector("#viewHjem:not([hidden])")
                else:
                    page.fill("#sokPC", ""); page.keyboard.press("Escape")
                # 2/3. Utforsk: hele kartet og én region, ingen overlappende lapper
                go("#utforsk", "#viewUtforsk:not([hidden]) .mk, #viewUtforsk:not([hidden]) .klynge")
                def pills_ok(where):
                    bad = page.evaluate("""() => { const b = el => el.getBoundingClientRect();
                        const els = [...document.querySelectorAll('.mk:not(.bare) .mk-pill, .klynge .ring')].map(e => ({r: b(e), id: (e.closest('.mk')||e.closest('.klynge')).dataset.id || 'klynge'}));
                        const out = []; for(let i=0;i<els.length;i++) for(let j=i+1;j<els.length;j++){ const a = els[i].r, c = els[j].r;
                          if(a.left < c.right - 2 && a.right > c.left + 2 && a.top < c.bottom - 2 && a.bottom > c.top + 2) out.push([els[i].id, els[j].id]); } return out; }""")
                    assert not bad, f"overlappende merkelapper ({label}, {where}): {bad[:6]}"
                # dagbrikkene etter mørket (T0 kl. 22:10): «Nå» først, så «I morgen» = dagen etter oversiktens første dag
                dchips = page.evaluate("[...document.querySelectorAll('#dagChips .chip')].map(b => [b.textContent.trim(), b.dataset.day])")
                d1 = overview["spots"][0]["dager"][1]["d"]
                assert dchips[0] == ["Nå", ""] and dchips[1] == ["I morgen", d1] and len(dchips) == 8, dchips
                page.click("#utforskChips [data-view='']"); page.wait_for_timeout(900); pills_ok("hele kartet"); shot("utforsk-hele")
                n_cl = int(page.evaluate("document.querySelector('#markersLayer').dataset.clusters || '0'"))
                reg_chip = page.query_selector("#utforskChips [data-view='Troms']")
                assert reg_chip, "regionbrikken Troms mangler"
                reg_chip.click(); page.wait_for_timeout(900); pills_ok("Troms"); shot("utforsk-troms")
                if not mobile:   # Theodor 16.10: forbudt spot i Utforsk-lista - ordet i stedet for stjerner, st 0 (farger ikke klyngen)
                    row = page.evaluate("""() => { const a = [...document.querySelectorAll('#utforskListe .srad')].find(r => r.textContent.includes('Testspot 079'));
                        return a ? [a.textContent, a.className, a.getAttribute('aria-label')] : null; }""")
                    assert row and "Surfing forbudt nå" in row[0] and "r-0" in row[1] and "1. okt–31. mars" in row[2], row
                    print(f"Utforsk ({label}): forbudt spot vises som «Surfing forbudt nå», r-0 - OK")
                print(f"2/3 ({label}): Utforsk hele kartet ({n_cl} klynger) og Troms uten overlappende lapper - OK")
                # 4. åpne en spot laster nøyaktig én detaljfil
                first = overview["spots"][0]["id"] if any(s["region"] == "Troms" for s in overview["spots"]) else overview["spots"][0]["id"]
                troms_id = next(s["id"] for s in overview["spots"] if s["region"] == "Troms")
                go(f"#spot={troms_id}", "#viewSpot:not([hidden]) .dom")
                assert loaded["det"] == [troms_id], loaded["det"]
                # spotsiden i design B 4.0 (steg 4 mobil, steg 6 PC): «Surfing forbudt» og perioden i dommen, ingen tall noe sted
                go("#spot=test079", "#viewSpot:not([hidden]) .dom")
                page.wait_for_selector("#tstripe .segs")
                fb = page.evaluate("""(() => { const q = (s) => [...document.querySelectorAll('#viewSpot ' + s)];
                    return {ord: q('.dom-ord b').map(e => e.textContent.trim()), setn: q('.dom-setn').map(e => e.textContent.trim()).join(' '), tall: q('.dom .t-tall, .dom .t-vindu, .tdom').length,
                            time: q('#spOver .sek-spot .sub').map(e => e.textContent.trim()), segs: q('#tstripe .tk').filter(k => +k.dataset.i >= 0).map(k => [k.querySelector('.segs').className, k.querySelector('.segs').children.length]),
                            knapp: q('.dagknapp[aria-pressed="true"] :is(.rute, .dk-v)').map(e => [e.closest('.dagknapp').className + ' ' + e.className, e.textContent.trim()]), surf: q('#spOver .maal').map(m => m.textContent.replace(/\\s+/g, ' ').trim()).filter(t => /^Surf/i.test(t)),
                            aria: document.querySelector('#tstripeVelg').getAttribute('aria-valuetext')}; })()""")
                assert fb["ord"] == ["Surfing forbudt"] and "1. okt–31. mars" in fb["setn"] and "fuglefredning" in fb["setn"] and fb["tall"] == 0, fb
                assert fb["time"] == ["Surfing forbudt"] and "surfing forbudt" in fb["aria"], fb
                # timestripa: forbudstimene har ingen segmenter - aldri «0» (stars:0 i forbudKopi er ikke en vurdering fra modellen)
                assert fb["segs"] and all(n == 0 and ("forbud" in c.split() or c == "segs") for c, n in fb["segs"]) and any("forbud" in c.split() for c, _ in fb["segs"]), fb["segs"]
                assert fb["knapp"] and all("forbud" in c.split() and not re.search(r"\d", x) and (x == "" or not mobile) for c, x in fb["knapp"]) and not any(re.search(r"\d", t) for t in fb["surf"]), (fb["knapp"], fb["surf"])   # surf-raden: ordet, aldri en høyde
                print(f"Forbud på spotsiden ({label}): «{fb['ord'][0]}», «{fb['setn'][:60]}», stripa uten tall - OK")
                ctx.close()
            # Theodor 16.10.2026 (punkt 1c): gammelt varsel eller gammelt format → banner på Hjem, Utforsk og spotsiden;
            # ferskt varsel (alt over, klokka 70 min etter generated) → ingen banner
            gammel_ov = json.dumps({**json.loads(OV_BODY), "format": "oversikt-1",
                                    "spots": [{k: v for k, v in s.items() if k not in ("naa", "dager")} for s in json.loads(OV_BODY)["spots"]]})
            # fotavtrykk 10.11.2026: «Hent varsel» kjører ikke kl. 00:17 UTC - over natthullet (21:17 → 03:17) tåles 9 t, ellers 6
            D0 = T0.replace(hour=0, minute=0, second=0, microsecond=0)   # varselets døgn (UTC) - klokka holdes innenfor timene i fila
            def gen_ov(time):
                return json.dumps({**json.loads(OV_BODY), "generated": (D0 + dt.timedelta(hours=time)).isoformat()})
            def kl_utc(dag, time, minutt):
                return D0 + dt.timedelta(days=dag, hours=time, minutes=minutt)
            for navn, klokke, body, tekst in (("ferskt", T0, OV_BODY, None),
                                              ("10 t gammelt", T0 + dt.timedelta(hours=10), OV_BODY, "Varselet er 11 timer gammelt"),
                                              ("natt: kl. 21 UTC sett kl. 03:40", kl_utc(1, 3, 40), gen_ov(21), None),
                                              ("natt: kl. 21 UTC sett kl. 06:40", kl_utc(1, 6, 40), gen_ov(21), "Varselet er 9 timer gammelt"),
                                              # grensa følger varselets alder, ikke klokka: likt svar før og etter kl. 00:17 UTC
                                              ("natt: kl. 18 UTC sett kl. 00:10", kl_utc(1, 0, 10), gen_ov(18), None),
                                              ("natt: kl. 18 UTC sett kl. 00:30", kl_utc(1, 0, 30), gen_ov(18), None),
                                              ("natt: kl. 18 UTC sett kl. 03:10", kl_utc(1, 3, 10), gen_ov(18), "Varselet er 9 timer gammelt"),
                                              ("kveld: kl. 15 UTC sett kl. 21:10", kl_utc(0, 21, 10), gen_ov(15), "Varselet er 6 timer gammelt"),
                                              ("dag: kl. 12 UTC sett kl. 18:40", kl_utc(0, 18, 40), gen_ov(12), "Varselet er 6 timer gammelt"),
                                              ("gammelt format", T0, gammel_ov, "eldre format enn appen")):
                ctx = browser.new_context(viewport={"width": 390, "height": 844}, locale="nb-NO", timezone_id="Europe/Oslo")
                page = ctx.new_page(); page.set_default_timeout(ELEMENT_TIMEOUT_MS); page.clock.set_fixed_time(klokke)
                page.on("pageerror", lambda e, navn=navn: errors.append(f"banner {navn}: {e}"))
                for pat in ("https://cdn.jsdelivr.net/**", "https://*.supabase.co/**", "https://fonts.googleapis.com/**", "https://fonts.gstatic.com/**",
                    "https://cache.kartverket.no/**"):   # Kartverket blokkert: Utforsk viser OSM-reserven, likt lokalt og i CI
                    page.route(pat, lambda r, req: r.abort())
                page.route("**/data/oversikt.json", lambda rt, req, body=body: rt.fulfill(status=200, content_type="application/json", body=body))
                gen = json.loads(body)["generated"]
                def det_route(rt, req, gen=gen):
                    det = DET_BODY.get(req.url.split("?")[0].rsplit("/", 1)[-1][:-5], "{}")
                    if gen != json.loads(OV_BODY)["generated"]:   # detaljfila må være fra samme kjøring som oversikten (app.js)
                        det = json.dumps({**json.loads(det), "generated": gen})
                    rt.fulfill(status=200, content_type="application/json", body=det)
                page.route("**/data/spots/*.json", det_route)
                page.route("**/data/minikart/*.json", lambda rt, req: rt.fulfill(status=404, body=""))
                sid = json.loads(OV_BODY)["spots"][0]["id"]
                funn = {}
                for side, hsh, sel in (("Hjem", "#hjem", "#viewHjem:not([hidden])"), ("Utforsk", "#utforsk", "#viewUtforsk:not([hidden])"),
                                       ("spotsiden", f"#spot={sid}", "#viewSpot:not([hidden]) .sp-hode")):
                    page.goto(f"http://127.0.0.1:{port}/index.html{hsh}"); page.wait_for_selector(sel); page.wait_for_timeout(600)
                    funn[side] = page.evaluate(f"[...document.querySelectorAll('{sel.split(' ')[0]} .banner.stale')].map(b => b.textContent).join(' | ')")
                for side, t in funn.items():
                    if tekst is None:
                        assert not t, f"banner ved ferskt varsel på {side}: {t}"
                    else:
                        assert tekst in t, f"{navn}: mangler banner «{tekst}» på {side}: «{t}»"
                print(f"1c ({navn}): {'ingen banner' if tekst is None else 'banner'} på Hjem, Utforsk og spotsiden - OK")
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()
        watchdog.cancel()
    assert not errors, "JavaScript-feil: " + "\n".join(errors[:8])
    print(f"OK: test_skalering_browser ({N_SPOTS} spots, {len(list(SHOT_DIR.glob('*.png')))} skjermbilder i {SHOT_DIR.relative_to(ROOT)})")


if __name__ == "__main__":
    main()
