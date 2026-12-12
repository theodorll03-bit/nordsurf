"""Designrunde 1 (09.10.2026), Theodors regel 2: BARE visning. Denne testen
bekrefter at ingenting som lager tallene er endret på designgrenen:

1. Filene som regner ratingen og henter data (fetcher/rating.py, fetch.py,
   sources.py, calibrate.py, exposure_learn.py, exposure.py, longrange.py,
   tide.py, sun.py, notify.py) og spots.json er BYTE FOR BYTE like filene på
   grenens felles utgangspunkt med main (merge-base mot origin/main, eller
   main lokalt). Går main videre mens grenen lever (henteren pusher «Nytt
   varsel» hver tredje time), er det fortsatt bare grenens EGNE endringer
   som telles.
2. (Til 14.10.2026: docs/data/forecast.json lik main sin. Fra S2 ligger
   varselet ikke lenger i git - det publiseres via Pages-artifact - så det er
   ingen varselfil å sammenligne. Testenes faste varsel,
   fetcher/fixtures/forecast.json, endres bare med vilje.)
3. Tallene i ratingen er uendret: alle faste observasjoner (test_rating.py)
   gir samme stjerner og surfehøyde som før - kjøres som en del av den
   vanlige testkjøringen, men sjekkes her én gang til mot en fast tabell.

Kjør: python fetcher/test_display_only.py   (ingen nett, under 10 s)."""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))

RATING_FILES = ["fetcher/rating.py", "fetcher/fetch.py", "fetcher/sources.py", "fetcher/calibrate.py", "fetcher/exposure_learn.py",
                "fetcher/exposure.py", "fetcher/longrange.py", "fetcher/tide.py", "fetcher/sun.py", "fetcher/notify.py", "spots.json"]
DATA_FILES = []   # S2: varselet ligger ikke i git lenger (publiseres via Pages-artifact)


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=30)


def main_ref():
    # Sammenligner mot FELLES UTGANGSPUNKT (merge-base) med main, ikke main sin
    # spiss: henteren pusher «Nytt varsel» (forecast.json) til main hver tredje
    # time, og det skal ikke gjøre en designgren rød - spørsmålet er om GRENEN
    # har rørt filene, ikke om main har gått videre (CI-rødt 09.10.2026, PR #3).
    for ref in ("origin/main", "main"):
        if git("rev-parse", "--verify", ref).returncode == 0:
            mb = git("merge-base", "HEAD", ref)
            return mb.stdout.strip() if mb.returncode == 0 and mb.stdout.strip() else ref
    return None


def sha_ref(ref, path):
    r = git("show", f"{ref}:{path}")
    return hashlib.sha256(r.stdout.encode("utf-8")).hexdigest() if r.returncode == 0 else None


def sha_file(path):
    p = ROOT / path
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


ref = main_ref()
assert ref, "fant ikke main (origin/main eller main) å sammenligne mot"
head = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
# 14.10.2026: regelen gjelder DESIGNGRENER (design/*). I CI på pull_request er HEAD
# flettecommiten («HEAD») - da sier GITHUB_HEAD_REF hvilken gren PR-en kommer fra
# (15.10.2026: uten det kjørte sjekken på PR-en fra fiks/farstad-vind, som endrer
# ratingen med vilje). En annen gren kan endre henteren med vilje (f.eks.
# farstadsanden/transekt: skyggepunkt i spots.json/fetch.py) - der er det
# fysikk-kontrolløren og stopp-regelen som gjelder, ikke denne sjekken.
if head == "HEAD" and os.environ.get("GITHUB_HEAD_REF"):
    head = os.environ["GITHUB_HEAD_REF"]
if head == "main":
    print(f"1-2: står på main selv ({ref}) - ingenting å sammenligne, hopper over hash-sjekken")
elif head != "HEAD" and not head.startswith("design/"):
    print(f"1-2: grenen «{head}» er ikke en designgren (design/*) - hopper over hash-sjekken (fysikk-kontrollør og stopp-regel gjelder i stedet)")
else:
    bad = []
    for path in RATING_FILES + DATA_FILES:
        a, b = sha_file(path), sha_ref(ref, path)
        if a != b:
            bad.append(path)
    assert not bad, f"designgrenen har endret filer som lager tallene (skal være like {ref}): {bad}"
    print(f"1-2: {len(RATING_FILES)} rating-/hentefiler og {len(DATA_FILES)} datafil(er) er byte for byte like grenens utgangspunkt {ref[:12]}")

# 3: faste observasjoner gir samme tall som før (fast tabell, uavhengig av test_rating.py)
import backtest  # noqa: E402
cases, results, _ = backtest.run(["grunnlinje"], logs=[])
rows = {x["case"]["id"]: (x["r"]["stars"], x["r"]["surf_height"]) for x in results["grunnlinje"]["rows"]}
EXPECTED = {
    "grotfjord_2409_metno": (0, 0.0), "grotfjord_2409_bw": (0, 0.0), "grotfjord_2409_windy": (0, 0.1), "grotfjord_2509": (0, 0.0),
    # 15.10.2026, 5-stjerners-porten: unstad_2609 (26.09-rekonstruksjonen, Theodor observerte 4) oppfyller alle vilkår og får 5 -
    # KREVER THEODORS JA (merge av fiks/fem-stjerner = ja), se STATUS.md
    # 10.11.2026 (Theodors ja til Unstads myke tidevannsregel, T2c): en femte stjerne krever nå lav eller middels vannstand.
    # Rekonstruksjonen har ikke tidevann, og økta var på høyvann, så unstad_2609 er tilbake på 4 - det Theodor observerte.
    "grotfjord_2609": (0, 0.0), "lenangsoyra_2609": (0, 0.0), "unstad_2609": (4, 2.42),
    # 09.12.2026 (svar.md 09.12 kl. 14.45 og 21.30, oppgave 5): rettede datoer, ekte varseltimer fra git-historikken
    # (data/observasjoner/unstad_timer.json). 27.09 er nå kl. 06-08Z (var 04-06Z rekonstruert), og «28.09 kl. 12-15»
    # er 03.10 kl. 09-12Z. Ratingkoden er uendret - bare inndataene til sakene er byttet.
    "unstad_2709_06": (3, 1.48), "unstad_2709_07": (3, 1.35), "unstad_2709_08": (3, 1.26),
    "unstad_0310_09": (3, 1.23), "unstad_0310_10": (3, 1.24), "unstad_0310_11": (3, 1.26), "unstad_0310_12": (3, 1.23),
    "farstadsanden_338": (0, 1.28),
}
diff = {k: (rows.get(k), v) for k, v in EXPECTED.items() if rows.get(k) is None or rows[k][0] != v[0] or abs((rows[k][1] or 0) - v[1]) > 0.005}
assert not diff, f"stjerner/surfehøyde har endret seg for faste observasjoner: {diff}"
print(f"3: {len(EXPECTED)} faste observasjoner gir samme stjerner og surfehøyde som før")
print("Alle tester ok")
