"""S4 (24.12.2026, proto/3d-kart): mål 3D-kartet for én Lofoten-spot og ta skjermbilder.

Samme oppsett som tools/maal_3d_hakk.py: Chromium med WebGL via SwiftShader (programvare-GPU), mobil 390x844, DPR 2,
4x CPU-struping, én oppvarming først. For spoten måles:
  forste_ms: fra kartet bes om (IntersectionObserver) til MapLibre har tegnet sitt første bilde (window.__t3dForsteMs);
  last_ms:   til stil og fliser for sluttbildet er lastet (window.__t3dLastMs, som før);
  fliser:    antall terrengfiler hentet (geo/terreng/...) og størrelsen deres på disk i MB, til kartet er ferdig vippet
             og i ro, og etter bevegelsene;
  fps:       de 8 første bevegelsene i maal_3d_hakk.BEVEGELSER (panorering, rotering, zoom), kartbilder per sekund
             (painter.render mens kameraet beveger seg), lengste bilde og bilder over 100 ms.
Varselet er testvarselet (fetcher/fixtures/forecast.json): Lofoten-spotene får Unstads timer, med sine egne
koordinater, facing, svellvindu og BarentsWatch-punkt fra spots.json. Bare kartet måles, ingen tall.
Skjermbilder av figuren: <bildemappe>/<spot>_390.png (mobil, lys, sluttbildet før bevegelsene) og <spot>_1440.png (PC).

Kjør: python3 tools/maal_3d_lofoten.py <spot> <utfil.json> <bildemappe>
Tidsgrenser: hvert steg 15 s, hele skriptet 240 s (hardkill), serveren stoppes uansett."""
import copy
import functools
import json
import os
import sys
import threading
from pathlib import Path
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

print = functools.partial(print, flush=True)  # noqa: A001
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
sys.path.insert(0, str(ROOT / "tools"))
import test_kart_browser as tk  # noqa: E402
import testserver  # noqa: E402
import publish  # noqa: E402
from maal_3d_hakk import BEVEGELSER, INSTALLER  # noqa: E402

STEG_MS, GRENSE_S = 15_000, 240
FELT = ("id", "name", "area", "region", "status", "spot", "offshore", "barentswatch_point", "barentswatch_point_near",
        "barentswatch_point_shadow", "swell_window", "swell_window_tegnet", "offshore_wind", "ideal_height", "max_height", "facing")


def varsel():
    """testvarselet med alle Lofoten-spotene: Unstads timer, egen plassering og geometri fra spots.json"""
    fc = copy.deepcopy(tk.FORECAST)
    u = next(s for s in fc["spots"] if s["id"] == "unstad")
    spots = json.loads((ROOT / "spots.json").read_text(encoding="utf-8"))
    spots = spots if isinstance(spots, list) else spots["spots"]
    for s in spots:
        if s.get("region") != "Lofoten" or s["id"] == "unstad":
            continue
        n = copy.deepcopy(u)
        for k in FELT:
            n.pop(k, None)
            if k in s:
                n[k] = copy.deepcopy(s[k])
        fc["spots"].append(n)
    ov, det = publish.split(fc, regions_cfg=None)
    return (json.dumps(ov, ensure_ascii=False, separators=(",", ":")),
            {sid: json.dumps(d, ensure_ascii=False, separators=(",", ":")) for sid, d in det.items()})


def main():
    global SPOT
    SPOT, UT, BILDER = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    threading.Timer(GRENSE_S, lambda: (print("TIDSAVBRUDD maal_3d_lofoten.py"), os._exit(124))).start()
    BILDER.mkdir(parents=True, exist_ok=True)
    srv, port = testserver.serve(tk.DOCS)
    base = f"http://127.0.0.1:{port}/index.html#spot={SPOT}"
    ov, det = varsel()
    errors, hentet = [], []
    res = {"spot": SPOT}
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--lang=nb-NO", *testserver.WEBGL_ARGS])

            def side(vp, mobil=True):
                ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]}, color_scheme="light", locale="nb-NO", timezone_id="Europe/Oslo",
                                          device_scale_factor=2 if mobil else 1, is_mobile=mobil, has_touch=mobil, service_workers="block")
                pg = ctx.new_page(); pg.set_default_timeout(STEG_MS); pg.clock.set_fixed_time(tk.T0)
                pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.on("console", lambda m: errors.append(m.text) if m.type == "error" and "404" not in m.text and "ERR_FAILED" not in m.text else None)
                tk.route_data(pg, ov, det)
                return ctx, pg

            def til_kartet(pg):
                pg.goto(base); pg.wait_for_selector("#sp3d .t3d-fig")
                pg.eval_on_selector("#sp3d", "e => e.scrollIntoView({block: 'center'})")
                pg.wait_for_function("document.querySelector('.t3d-fig')?.dataset.lastet === '1'")
                pg.wait_for_function("!!window.__t3d && !window.__t3d.isMoving() && document.querySelector('.t3d-fig').dataset.vippet === '1' && window.__t3d.areTilesLoaded()")
                pg.wait_for_timeout(500)

            # oppvarming (WebGL-kaldstart i SwiftShader)
            ctx, pg = side((390, 844)); til_kartet(pg); ctx.close()

            ctx, pg = side((390, 844))
            def ny(req):
                u = urlparse(req.url).path
                if "/geo/terreng/" in u:
                    f = tk.DOCS / u.split("/", 1)[1] if u.startswith("/") else tk.DOCS / u
                    hentet.append(f.stat().st_size if f.exists() else 0)
            pg.on("requestfinished", ny)
            cdp = ctx.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
            til_kartet(pg)
            res["forste_ms"] = round(pg.evaluate("window.__t3dForsteMs"))
            res["last_ms"] = round(pg.evaluate("window.__t3dLastMs"))
            res["fliser_inn"] = {"antall": len(hentet), "MB": round(sum(hentet) / 1e6, 3)}
            pg.locator(".t3d-fig").screenshot(path=str(BILDER / f"{SPOT}_390.png"))
            pg.evaluate(INSTALLER, False)
            bev = []
            for kind, v in BEVEGELSER[:8]:
                pg.wait_for_function("window.__t3d.areTilesLoaded() && !window.__t3d.isMoving()")
                pg.wait_for_timeout(300)
                r = pg.evaluate("([k, v]) => window.__hakk.kjor(k, v)", [kind, v])
                k = r["kart"]
                bev.append({"kind": kind, "v": v, "kart_fps": k["fps"], "kart_verst_ms": k["worst"], "kart_over100": k["over100"],
                            "raf_fps": r["fps"], "raf_verst_ms": r["worst"], "raf_over100": r["over100"], "fliser": r["fliser"]})
            res["bevegelser"] = bev
            res["fliser_etter"] = {"antall": len(hentet), "MB": round(sum(hentet) / 1e6, 3)}
            fps = sorted(b["kart_fps"] or 0 for b in bev)
            res["kart_median_fps"] = round(fps[len(fps) // 2], 1)
            res["kart_laveste_fps"] = round(fps[0], 1)
            res["lengste_bilde_ms"] = round(max(max(b["kart_verst_ms"] or 0, b["raf_verst_ms"]) for b in bev))
            res["bilder_over_100ms"] = sum(b["kart_over100"] for b in bev)
            res["mottrykk"] = pg.evaluate("window.__t3d.__mottrykk || null")
            cdp.send("Emulation.setCPUThrottlingRate", {"rate": 1})
            ctx.close()

            ctx, pg = side((1440, 900), mobil=False); til_kartet(pg)
            pg.locator(".t3d-fig").screenshot(path=str(BILDER / f"{SPOT}_1440.png"))
            ctx.close()
            browser.close()
    finally:
        srv.shutdown()
    mappe = tk.DOCS / "geo" / "terreng"
    import re
    m = re.search(r'["\s]' + re.escape(SPOT) + r'"?: \{mappe: "([^"]+)"', (tk.DOCS / "js" / "terreng3d.js").read_text(encoding="utf-8"))
    d = mappe / (m.group(1) if m else SPOT)
    res["mappe"] = d.name
    res["disk_MB"] = {a: round(sum(f.stat().st_size for f in (d / a).rglob("*.png")) / 1e6, 2) for a in ("dem", "relieff", "skygge") if (d / a).exists()}
    res["feil"] = errors[:10]
    UT.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "bevegelser"}, ensure_ascii=False))
    os._exit(0)


if __name__ == "__main__":
    try:
        main()
    except BaseException:   # ellers holder tidsavbrudd-tråden prosessen i live til hardkill
        import traceback
        traceback.print_exc()
        os._exit(1)
