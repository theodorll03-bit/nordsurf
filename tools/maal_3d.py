"""R9-prototypen (proto/3d-kart): mål terrengkartet på spotsiden og ta skjermbilder.

Samme oppsett og grenser som kartprøvene (fetcher/test_kart_browser.py): Chromium med WebGL via SwiftShader, mobil
390x844 med 4x CPU-struping, lasting under 2 s uten WebGL-oppsettet, minst 50 bilder per sekund under bevegelse.
Her måles:
  a. lastetid: fra kartet bes om (IntersectionObserver) til MapLibre har lastet stil og terrengfliser (window.__t3dLastMs),
     og hele tiden fra navigasjon til kartet er ferdig vippet;
  b. bildefrekvens under flyturen inn (2,2 s), under panorering i 3D og under rotering i 3D.
Skjermbilder (mobil 390 og PC 1440, lys og mørk) skrives til mappa i første argument. Ingen Kartverket-raster
eller Norge i bilder er med i kartet - bare egne terrengfliser og OSM-kysten.

Tidsgrenser: hvert steg 15 s, hele skriptet 240 s (hardkill), serveren stoppes uansett.
Kjør: python3 tools/maal_3d.py <bildemappe>"""
import functools
import json
import os
import sys
import threading
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

print = functools.partial(print, flush=True)  # noqa: A001
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
import test_kart_browser as tk  # noqa: E402
import testserver  # noqa: E402

UT = Path(sys.argv[1] if len(sys.argv) > 1 else "/tmp/nordsurf-3d")
UT.mkdir(parents=True, exist_ok=True)
STEG_MS, GRENSE_S = 15_000, 240
FPS_JS = """async ([kind]) => {
  const m = window.__t3d; const times = []; let on = true;
  const tick = (t) => { times.push(t); if (on) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
  await new Promise(ok => {
    if (kind === 'inn') { const s = performance.now(); const vent = () => (m.isMoving() || performance.now() - s < 300) ? setTimeout(vent, 50) : ok(); window.Terreng3d._vippInn(); setTimeout(vent, 100); return; }
    m.once('moveend', ok);
    if (kind === 'pan') m.panBy([160, -120], {duration: 1500});
    else m.easeTo({bearing: m.getBearing() + 70, duration: 1500});
    setTimeout(ok, 8000);
  });
  on = false;
  const d = times.slice(1).map((t, i) => t - times[i]); const dur = times[times.length - 1] - times[0];
  return {fps: 1000 * d.length / dur, frames: d.length, dur, p90: d.sort((a, b) => a - b)[Math.floor(d.length * 0.9)], worst: d[d.length - 1], over50: d.filter(x => x > 50).length};
}"""


def main():
    threading.Timer(GRENSE_S, lambda: (print("TIDSAVBRUDD maal_3d.py"), os._exit(124))).start()
    srv, port = testserver.serve(tk.DOCS)
    base = f"http://127.0.0.1:{port}/index.html#spot=unstad"
    ov, det = tk.bodies()
    res = {}
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--lang=nb-NO", *testserver.WEBGL_ARGS])

            def side(vp, scheme="light", reduced=False):
                mob = vp[0] < 1024
                ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme=scheme, locale="nb-NO", timezone_id="Europe/Oslo",
                                          device_scale_factor=2 if mob else 1, is_mobile=mob, has_touch=mob, service_workers="block",
                                          reduced_motion="reduce" if reduced else "no-preference")
                pg = ctx.new_page(); pg.set_default_timeout(STEG_MS); pg.clock.set_fixed_time(tk.T0)
                pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and "404" not in m.text and "ERR_FAILED" not in m.text else None)
                tk.route_data(pg, ov, det)
                return ctx, pg

            # oppvarming (WebGL-kaldstart i SwiftShader, som i kartprøvene)
            ctx, pg = side((390, 844)); pg.goto(base); pg.wait_for_selector("#sp3d"); pg.eval_on_selector("#sp3d", "e => e.scrollIntoView({block: 'center'})")
            pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.lastet === '1'"); ctx.close()

            # ---- mobil, 4x CPU ----
            ctx, pg = side((390, 844))
            cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            pg.goto(base); pg.wait_for_selector("#sp3d")
            # stopp flyturen til vi måler den: ta kartet til syne bare 40 % (under terskelen 0,5)
            t0 = time.monotonic()
            pg.eval_on_selector("#sp3d", "e => e.scrollIntoView({block: 'center'})")
            pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.lastet === '1' && window.__t3d.areTilesLoaded()")
            res["last_ms"] = pg.evaluate("window.__t3dLastMs")
            res["gl_ms"] = pg.evaluate("window.__t3dOppsettMs")
            pg.wait_for_function("!window.__t3d.isMoving() && document.querySelector('.t3d-fig').dataset.vippet === '1'", timeout=STEG_MS)
            res["til_vippet_s"] = time.monotonic() - t0
            pg.wait_for_function("window.__t3d.areTilesLoaded()")
            # flyturen igjen, målt: flat, så inn
            pg.evaluate("(() => { const s = DATA.spots.find(x => x.id === 'unstad'); window.__t3d.jumpTo({center: [s.spot.lon, s.spot.lat], pitch: 0, bearing: 0, zoom: 11.6}); })()")
            pg.wait_for_timeout(600)
            r_inn = pg.evaluate("""async () => { const m = window.__t3d; const times = []; let on = true;
              const tick = (t) => { times.push(t); if (on) requestAnimationFrame(tick); }; requestAnimationFrame(tick);
              window.Terreng3d._vippInn(true);   // den ekte flyturen (2,2 s)
              await new Promise(ok => { m.once('moveend', ok); setTimeout(ok, 8000); }); on = false;
              const d = times.slice(1).map((t, i) => t - times[i]); const dur = times[times.length - 1] - times[0];
              return {fps: 1000 * d.length / dur, p90: d.sort((a, b) => a - b)[Math.floor(d.length * 0.9)], worst: d[d.length - 1]}; }""")
            pg.wait_for_function("window.__t3d.areTilesLoaded()")
            r_pan = pg.evaluate(FPS_JS, ["pan"]); pg.wait_for_function("window.__t3d.areTilesLoaded()")
            r_rot = pg.evaluate(FPS_JS, ["rot"]); pg.wait_for_function("window.__t3d.areTilesLoaded()")
            # andre runde: samme bevegelser tilbake, med flisene allerede lastet (skiller tegning fra flislasting)
            r_rot2 = pg.evaluate(FPS_JS.replace("+ 70", "- 70"), ["rot"]); pg.wait_for_function("window.__t3d.areTilesLoaded()")
            r_pan2 = pg.evaluate(FPS_JS.replace("[160, -120]", "[-160, 120]"), ["pan"])
            res.update({"inn": r_inn, "pan": r_pan, "rot": r_rot, "rot_igjen": r_rot2, "pan_igjen": r_pan2})
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            ctx.close()

            # ---- forsiden og Utforsk er flate ----
            ctx, pg = side((390, 844))
            pg.goto(base.replace("#spot=unstad", "#utforsk")); pg.wait_for_function(tk.READY_JS)
            flat = pg.evaluate("(() => { const m = window.__kart; m.setPitch(50); return {p: m.getPitch(), rot: m.dragRotate.isEnabled(), tp: m.touchPitch.isEnabled()}; })()")
            res["utforsk"] = flat
            ctx.close()

            # ---- reduced motion: rett til sluttbildet ----
            ctx, pg = side((390, 844), reduced=True)
            pg.goto(base); pg.wait_for_selector("#sp3d"); pg.eval_on_selector("#sp3d", "e => e.scrollIntoView({block: 'center'})")
            pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.vippet === '1'")
            res["redusert"] = pg.evaluate("({p: window.__t3d.getPitch(), moving: window.__t3d.isMoving()})")
            ctx.close()

            # ---- skjermbilder ----
            for vp, navn in (((390, 844), "mobil-390"), ((1440, 900), "pc-1440")):
                for scheme in ("light", "dark"):
                    ctx, pg = side(vp, scheme)
                    pg.goto(base); pg.wait_for_selector("#sp3d")
                    pg.eval_on_selector(".t3d", "e => e.scrollIntoView({block: 'start'})")
                    pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.vippet === '1' && !window.__t3d.isMoving() && window.__t3d.areTilesLoaded()", timeout=STEG_MS)
                    pg.wait_for_timeout(400)
                    pg.evaluate("window.scrollBy(0, -60)")
                    pg.wait_for_timeout(200)
                    pg.screenshot(path=str(UT / f"{navn}-{'lys' if scheme == 'light' else 'mork'}.png"))
                    if scheme == "light":
                        # flatt, før flyturen (sammenligning)
                        pg.evaluate("window.__t3d.jumpTo({pitch: 0, bearing: 0, zoom: 12.4})")
                        pg.wait_for_function("window.__t3d.areTilesLoaded()"); pg.wait_for_timeout(300)
                        pg.screenshot(path=str(UT / f"{navn}-lys-flatt-for.png"))
                    ctx.close()
            browser.close()
    finally:
        srv.shutdown()
    res["feil"] = errors[:10]
    print(json.dumps(res, ensure_ascii=False, indent=1))
    os._exit(0)


if __name__ == "__main__":
    main()
