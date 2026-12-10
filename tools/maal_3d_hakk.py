"""R9-prototypen (proto/3d-kart): mål hakket i 3D-kartet når nye fliser kommer inn under bevegelse (R4, 10.12.2026).

Samme oppsett som tools/maal_3d.py og kartprøvene: Chromium med WebGL via SwiftShader (programvare-GPU), mobil 390x844,
DPR 2, 4x CPU-struping. Kartet lastes og vipper inn som på spotsiden, så kjøres en fast rekke med 24 bevegelser
(panorering, rotering, zoom og vipping, 1,5 s hver) fra sluttbildet. For hver bevegelse måles alle bilder (rAF) fra
bevegelsen starter til kartet er i ro med alle fliser tegnet ('idle', høyst 6 s etter bevegelsen):
lengste bilde, antall bilder over 100 ms og over 50 ms, og bilder per sekund.

Hvert lange bilde (over 100 ms) brytes ned med måling inne i MapLibre (ingen gjetning):
  render: tid i map._render (JS på hovedtråden, hele bildet), av det painter.render
  last:   tid i Tile.loadVectorData (fliser tas imot fra workeren på hovedtråden)
  opp:    tid i Tile.upload (geometri lastes opp til GPU)
  rtt:    antall terrengteksturer (render-to-texture) som tegnes på nytt
  fliser: nye fliser per kilde (hoy, lav, dem, skygge)
  gpu:    (bare med --gpu) tid i en gl.readPixels(1 px) etter hvert bilde = GPU-arbeidet bildet la igjen. Gjør kartet
          tregere, så det brukes bare til å finne årsaken, ikke til før/etter-tallene.

Kjør: python3 tools/maal_3d_hakk.py <utfil.json> [--runder N] [--gpu]
Tidsgrenser: hvert steg 15 s, hele skriptet 420 s (hardkill), serveren stoppes uansett."""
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

ARGS = [a for a in sys.argv[1:] if not a.startswith("--")]
UT = Path(ARGS[0] if ARGS else "/tmp/nordsurf-3d-hakk.json")
GPU = "--gpu" in sys.argv
RUNDER = int(sys.argv[sys.argv.index("--runder") + 1]) if "--runder" in sys.argv else 1
STEG_MS, GRENSE_S = 15_000, 420

# fast rekke: (type, verdi). pan = piksler [x, y], rot = grader, zoom = trinn, pitch = grader (absolutt)
BEVEGELSER = [
    ("pan", [160, -120]), ("rot", 70), ("pan", [-200, 80]), ("zoom", 0.8), ("rot", -100), ("pan", [220, 140]),
    ("zoom", -1.2), ("pan", [-180, -160]), ("rot", 120), ("pitch", 40), ("pan", [240, 0]), ("rot", -60),
    ("zoom", 1.0), ("pan", [0, -220]), ("rot", 90), ("pitch", 65), ("pan", [-240, 60]), ("zoom", -0.8),
    ("rot", -140), ("pan", [200, 200]), ("rot", 45), ("pan", [-120, -240]), ("zoom", 0.6), ("rot", -75),
]

INSTALLER = """(gpu) => {
  const m = window.__t3d, P = m.painter, now = () => performance.now();
  const H = window.__hakk = {gpu, c: null, frames: null};
  const nul = () => ({render: 0, paint: 0, last: 0, opp: 0, rtt: 0, gpu: 0, fliser: {}});
  H.c = nul(); H.nul = nul;
  const tid = (obj, navn, felt) => { const o = obj[navn]; obj[navn] = function (...a) { const t = now(); try { return o.apply(this, a); } finally { H.c[felt] += now() - t; } }; };
  tid(m, '_render', 'render'); tid(P, 'render', 'paint');
  const gl = P.context.gl;
  if (gpu) { const r = m._render, px = new Uint8Array(4); m._render = function (...a) { const x = r.apply(this, a); const t = now(); gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); H.c.gpu += now() - t; return x; }; }
  if (P.renderToTexture) { const pool = P.renderToTexture.pool, so = pool.stampObject; pool.stampObject = function (o) { H.c.rtt++; return so.call(this, o); }; }
  const tile = Object.values(m.style.tileManagers).flatMap(t => t._inViewTiles.getAllTiles())[0];
  const TP = Object.getPrototypeOf(tile);
  tid(TP, 'loadVectorData', 'last'); tid(TP, 'upload', 'opp');
  // kartbildene: når painter.render faktisk kjører, og om kameraet beveger seg (et hoppet bilde er ikke et kartbilde)
  const pr = P.render; H.r = null;
  P.render = function (...a) { if (H.r) H.r.push({t: now(), mov: m.isMoving()}); return pr.apply(this, a); };
  m.on('data', e => { if (e.dataType === 'source' && e.tile) H.c.fliser[e.sourceId] = (H.c.fliser[e.sourceId] || 0) + 1; });
  H.kjor = async (kind, v) => {
    const frames = []; let on = true, prev = null;
    H.c = nul();
    const tick = (t) => { if (prev !== null) { frames.push({dt: t - prev, ...H.c}); H.c = nul(); } prev = t; if (on) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
    await new Promise(ok => requestAnimationFrame(() => ok()));
    const t0 = now(); H.r = []; let tEnd = null;
    m.once('moveend', () => { tEnd = now(); });
    await new Promise(ok => {
      let ferdig = false; const slutt = () => { if (!ferdig) { ferdig = true; ok(); } };
      m.once('moveend', () => { if (m.loaded() && m.areTilesLoaded() && !m.isMoving()) { setTimeout(() => m.loaded() ? slutt() : m.once('idle', slutt), 50); } else m.once('idle', slutt); setTimeout(slutt, 6000); });
      if (kind === 'pan') m.panBy(v, {duration: 1500});
      else if (kind === 'rot') m.easeTo({bearing: m.getBearing() + v, duration: 1500});
      else if (kind === 'zoom') m.easeTo({zoom: m.getZoom() + v, duration: 1500});
      else m.easeTo({pitch: v, duration: 1500});
      setTimeout(slutt, 9500);
    });
    on = false;
    const rr = H.r.filter(x => x.mov && x.t <= (tEnd || 1e15)); H.r = null;
    const g = rr.slice(1).map((x, i) => x.t - rr[i].t);
    const bev = rr.length > 1 ? rr[rr.length - 1].t - rr[0].t : 0;
    const kart = {bilder: rr.length, fps: bev ? 1000 * (rr.length - 1) / bev : null, worst: g.length ? Math.max(...g) : null, over100: g.filter(x => x > 100).length};
    const dur = now() - t0, d = frames.map(f => f.dt), lange = frames.filter(f => f.dt > 100);
    const sum = (k) => frames.reduce((a, f) => a + f[k], 0);
    const fl = {}; for (const f of frames) for (const s in f.fliser) fl[s] = (fl[s] || 0) + f.fliser[s];
    return {kind, v, dur, kart, frames: d.length, fps: 1000 * d.length / d.reduce((a, b) => a + b, 0.0001), worst: Math.max(...d),
      over100: lange.length, over50: d.filter(x => x > 50).length, fliser: fl, rtt: sum('rtt'), renders: frames.filter(f => f.paint > 0).length,
      gpu_ms: Math.round(sum('gpu')), paint_ms: Math.round(sum('paint')),
      lange: lange.map(f => ({dt: Math.round(f.dt), render: Math.round(f.render), paint: Math.round(f.paint), last: Math.round(f.last), opp: Math.round(f.opp), rtt: f.rtt, gpu: Math.round(f.gpu), fliser: f.fliser}))};
  };
  return true;
}"""


def main():
    threading.Timer(GRENSE_S, lambda: (print("TIDSAVBRUDD maal_3d_hakk.py"), os._exit(124))).start()
    srv, port = testserver.serve(tk.DOCS)
    base = f"http://127.0.0.1:{port}/index.html#spot=unstad"
    ov, det = tk.bodies()
    res = {"gpu_sync": GPU, "runder": []}
    errors = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--lang=nb-NO", *testserver.WEBGL_ARGS])

            def side(vp):
                ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme="light", locale="nb-NO", timezone_id="Europe/Oslo",
                                          device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
                pg = ctx.new_page(); pg.set_default_timeout(STEG_MS); pg.clock.set_fixed_time(tk.T0)
                pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and "404" not in m.text and "ERR_FAILED" not in m.text else None)
                tk.route_data(pg, ov, det)
                return ctx, pg

            # oppvarming (WebGL-kaldstart i SwiftShader), som i maal_3d.py
            ctx, pg = side((390, 844)); pg.goto(base); pg.wait_for_selector("#sp3d"); pg.eval_on_selector("#sp3d", "e => e.scrollIntoView({block: 'center'})")
            pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.lastet === '1'"); ctx.close()

            for runde in range(RUNDER):
                ctx, pg = side((390, 844))
                cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
                pg.goto(base); pg.wait_for_selector("#sp3d")
                pg.eval_on_selector("#sp3d", "e => e.scrollIntoView({block: 'center'})")
                pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.lastet === '1'")
                last_ms = pg.evaluate("window.__t3dLastMs")
                pg.wait_for_function("!window.__t3d.isMoving() && document.querySelector('.t3d-fig').dataset.vippet === '1' && window.__t3d.areTilesLoaded()")
                pg.wait_for_timeout(500)
                nett = pg.evaluate("(() => { const t = window.__t3d.terrain; return {nett: t && t.meshSize, fliser: t ? t.tileManager._renderableTilesKeys.map(k => t.tileManager.getTileByID(k).tileID.canonical.z) : []}; })()")
                pg.evaluate(INSTALLER, GPU)
                bev = []
                for kind, v in BEVEGELSER:
                    pg.wait_for_function("window.__t3d.areTilesLoaded() && !window.__t3d.isMoving()")
                    pg.wait_for_timeout(300)
                    r = pg.evaluate("([k, v]) => window.__hakk.kjor(k, v)", [kind, v])
                    bev.append(r)
                    k = r["kart"]
                    print(f"r{runde} {kind:5} {str(v):12} verst {r['worst']:6.0f} ms  >100: {r['over100']:2}  fps {r['fps']:5.1f} | kartbilder: verst {k['worst'] or 0:6.0f} ms >100: {k['over100']:2} fps {k['fps'] or 0:5.1f} | fliser {r['fliser']}  rtt {r['rtt']}")
                mot = pg.evaluate("window.__t3d.__mottrykk || null")
                res["runder"].append({"last_ms": last_ms, "terreng": nett, "mottrykk": mot, "bevegelser": bev})
                cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
                ctx.close()
            browser.close()
    finally:
        srv.shutdown()
    alle = [b for r in res["runder"] for b in r["bevegelser"]]
    med = [b for b in alle if b["over100"]]
    res["sammendrag"] = {
        "bevegelser": len(alle),
        "med_bilde_over_100ms": len(med),
        "lengste_bilde_ms": round(max(b["worst"] for b in alle)),
        "bilder_over_100ms": sum(b["over100"] for b in alle),
        "median_fps": sorted(b["fps"] for b in alle)[len(alle) // 2],
        "laveste_fps": round(min(b["fps"] for b in alle), 1),
        "kart_med_over_100ms": sum(1 for b in alle if b["kart"]["over100"] or b["over100"]),
        "kart_lengste_ms": round(max(max(b["kart"]["worst"] or 0, b["worst"]) for b in alle)),
        "kart_over_100ms": sum(b["kart"]["over100"] for b in alle),
        "kart_median_fps": round(sorted(b["kart"]["fps"] or 0 for b in alle)[len(alle) // 2], 1),
        "kart_laveste_fps": round(min(b["kart"]["fps"] or 0 for b in alle), 1),
        "last_ms": [round(r["last_ms"]) for r in res["runder"]],
        "terrengnett": [r["terreng"]["nett"] for r in res["runder"]],
        "mottrykk": [r["mottrykk"] for r in res["runder"]],
    }
    res["feil"] = errors[:10]
    UT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps(res["sammendrag"], ensure_ascii=False))
    os._exit(0)


if __name__ == "__main__":
    try:
        main()
    except BaseException:   # ellers holder tidsavbrudd-tråden prosessen i live til hardkill
        import traceback
        traceback.print_exc()
        os._exit(1)
