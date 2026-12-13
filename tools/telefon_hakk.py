"""Mål hakket i 3D-kartet på en ekte telefon (R2 i svar.md 10.12.2026 kl. 14.25, proto/3d-kart, 13.12.2026).

Bare lokalt, aldri publisert: skriptet serverer docs/ fra denne Macen på det lokale nettet (Wi-Fi), slik at en telefon på
samme nett kan åpne appen. Ingen ny tjeneste, ingen konto, ingenting lastes opp. Serveren går til du trykker Ctrl+C.

  python3 tools/telefon_hakk.py            (finner Macens lokale IP selv, port 8765)
  python3 tools/telefon_hakk.py --ip 127.0.0.1 --port 8765 --ut <mappe>

Skriptet skriver adressen, f.eks. http://192.168.1.23:8765/maal#spot=unstad. Den åpnes i Safari eller Chrome på
telefonen. Siden er appen med varsel-fixturen (fetcher/fixtures/forecast.json, samme som nettlesertestene) og et lite
målepanel øverst (tools/telefon_hakk.js, ikke en del av docs/):
  - «Mål hakk»: kartet kjører de samme 24 bevegelsene som tools/maal_3d_hakk.py (lista leses fra den fila), 1,5 s hver.
  - «Mål mens jeg drar»: måler i 20 s mens du selv flytter, vipper og roterer kartet med to fingre.
Etterpå viser panelet lengste bilde, antall bilder over 100 ms og bilder per sekund, og sender resultatet hit. Det
lagres som JSON i --ut (standard: privat/kontor/observasjoner/telefon-hakk/ i hovedmappa, utenfor git), og skrives i
terminalen.

Forskjeller fra appen på nett: ingen service worker (/sw.js svarer 404 her, så telefonen ikke cacher en måleutgave),
og varselet er fixturen, ikke dagens. Dataene er gamle, så appen kan si at varselet ikke er oppdatert. Det påvirker
ikke kartet.

Serveren bindes bare til den ene adressen (ikke 0.0.0.0) og svarer bare på GET for filer i docs/, /maal, fixturen og
POST /__maal/resultat. macOS kan spørre om python3 skal få ta imot innkommende tilkoblinger: svar Tillat, ellers når
ikke telefonen Macen.
"""
import argparse
import ast
import datetime as dt
import functools
import http.server
import json
import re
import socket
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
sys.path.insert(0, str(ROOT / "fetcher"))
import publish  # noqa: E402
import testserver  # noqa: E402

FIXTURE = ROOT / "fetcher" / "fixtures" / "forecast.json"
JS = Path(__file__).resolve().parent / "telefon_hakk.js"
# hovedmappa (nordsurf/), også når skriptet kjøres fra en worktree under nordsurf/.worktrees/
HOVED = ROOT.parent.parent if ROOT.parent.name == ".worktrees" else ROOT
UT_STD = HOVED / "privat" / "kontor" / "observasjoner" / "telefon-hakk"
MAKS_POST = 2_000_000


def bevegelser():
    """BEVEGELSER fra tools/maal_3d_hakk.py, så telefonen og den hodeløse målingen kjører nøyaktig samme rekke"""
    tre = ast.parse((ROOT / "tools" / "maal_3d_hakk.py").read_text(encoding="utf-8"))
    for n in tre.body:
        if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "BEVEGELSER" for t in n.targets):
            return ast.literal_eval(n.value)
    raise SystemExit("fant ikke BEVEGELSER i tools/maal_3d_hakk.py")


def lokal_ip():
    """adressen Macen bruker ut på det lokale nettet. UDP-connect sender ingen pakker, den velger bare grensesnittet."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))   # TEST-NET-1 (RFC 5737), aldri en ekte mottaker
        return s.getsockname()[0]
    finally:
        s.close()


def data():
    fc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    ov, det = publish.split(fc, regions_cfg=None)
    dump = functools.partial(json.dumps, ensure_ascii=False, separators=(",", ":"))
    return dump(ov).encode("utf-8"), {sid: dump(d).encode("utf-8") for sid, d in det.items()}


class Maal(testserver.RangeHandler):
    ov = b""
    det = {}
    side = b""
    ut = UT_STD

    def log_message(self, fmt, *a):
        pass

    def svar(self, kode, body, ctype):
        self.send_response(kode)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_GET(self):
        sti = self.path.split("?", 1)[0].split("#", 1)[0]
        if sti == "/sw.js":
            return self.svar(404, b"ingen service worker i maaleserveren", "text/plain; charset=utf-8")
        if sti in ("/maal", "/maal/"):
            return self.svar(200, self.side, "text/html; charset=utf-8")
        if sti == "/data/oversikt.json":
            return self.svar(200, self.ov, "application/json")
        m = re.fullmatch(r"/data/spots/([a-z0-9_-]+)\.json", sti)
        if m:
            b = self.det.get(m.group(1))
            return self.svar(200, b, "application/json") if b else self.svar(404, b"{}", "application/json")
        if sti.startswith("/data/"):
            return self.svar(404, b"", "application/json")
        return super().do_GET()

    do_HEAD = do_GET

    def do_POST(self):
        if self.path != "/__maal/resultat":
            return self.svar(404, b"", "text/plain")
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0 or n > MAKS_POST:
            return self.svar(413, b"", "text/plain")
        try:
            r = json.loads(self.rfile.read(n).decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return self.svar(400, b"", "text/plain")
        self.ut.mkdir(parents=True, exist_ok=True)
        modus = r.get("modus") if r.get("modus") in ("auto", "selv") else "maaling"   # aldri en sti fra telefonen
        navn = dt.datetime.now().strftime("%Y-%m-%d-%H%M%S") + f"-{modus}.json"
        (self.ut / navn).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        s = r.get("sammendrag", {})
        print(f"\nResultat lagret: {self.ut / navn}\n  {json.dumps(s, ensure_ascii=False)}", flush=True)
        return self.svar(200, json.dumps({"lagret": navn}).encode("utf-8"), "application/json")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ip", help="adressen serveren bindes til (standard: Macens lokale IP)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--ut", type=Path, default=UT_STD, help="mappa resultatene lagres i")
    o = ap.parse_args()
    ip = o.ip or lokal_ip()
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    tillegg = (f"<script>window.__BEVEGELSER = {json.dumps(bevegelser())};</script>\n"
               f"<script>{JS.read_text(encoding='utf-8')}</script>\n")
    if "</body>" not in html:
        raise SystemExit("fant ikke </body> i docs/index.html")
    Maal.side = html.replace("</body>", tillegg + "</body>", 1).encode("utf-8")
    Maal.ov, Maal.det = data()
    Maal.ut = o.ut
    srv = http.server.ThreadingHTTPServer((ip, o.port), functools.partial(Maal, directory=str(DOCS)))
    print(f"Åpne denne adressen på telefonen (samme Wi-Fi som Macen):\n\n    http://{ip}:{o.port}/maal#spot=unstad\n\n"
          f"Resultatene lagres i {o.ut}\nStopp med Ctrl+C.", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
