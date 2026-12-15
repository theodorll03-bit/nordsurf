"""De faste observasjonene med bryteren PÅ: kjører fetcher/test_rating.py (eller en annen test) med
rating.NORTH_WIND_EDGE_ON = True.

To steder i test_rating.py tester bevisst dagens oppførsel i 0-80° og MÅ endre seg når bryteren er på. De er ikke
observasjoner, og her kjøres de på Unstad UTEN regelen (fjernet fra spot-dicten), så resten av fila kan kjøres:
  - test 38, glidningen side_blend_deg på nordsiden (ca. 10-20°) og spranget ved 80° uten den (U38): den myke kanten
    ligger oppå begge.
  - test 54.3b, straffen 0,55 ved 75° (4 m/s, kast 18), som er kantglidningen 70-80° i main. Med bryteren på er den
    0,3 × 0,55 = 0,165.
  - test 55.1 og bryter-sjekken i 55: de krever at bryteren er AV.
Alt annet, også alle faste observasjoner for Unstad, kjøres uendret.
Kjør:  python3 tools/unstad_nordvind/faste.py [test_rating.py|test_backtest.py]"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "fetcher"))
import rating  # noqa: E402

test = sys.argv[1] if len(sys.argv) > 1 else "test_rating.py"
os.chdir(ROOT)
src = (ROOT / "fetcher" / test).read_text(encoding="utf-8")
BYTT = [
    # test 38, nordsiden: side_blend_deg prøves uten den myke kanten
    ('_p38 = [wind_penalty_parts(17.0, (_f38 + a) % 360, U38, 27.2)["pen"] for a in range(70, 91)]',
     '_p38 = [wind_penalty_parts(17.0, (_f38 + a) % 360, U38_uten_nord, 27.2)["pen"] for a in range(70, 91)]'),
    ('assert wind_penalty_parts(17.0, (_f38 + 79) % 360, U38)["kind"] == "sideonshore" and wind_penalty_parts(17.0, (_f38 + 81) % 360, U38)["kind"] == "side"',
     'assert wind_penalty_parts(17.0, (_f38 + 79) % 360, U38_uten_nord)["kind"] == "sideonshore" and wind_penalty_parts(17.0, (_f38 + 81) % 360, U38_uten_nord)["kind"] == "side"'),
    ('_u38_uten_side = {**U38, "wind_local"', '_u38_uten_side = {**U38_uten_nord, "wind_local"'),
    # test 54.3b: 4 m/s med kast 18 ved 75° (kantglidningen 70-80°, låst til 0,55 i main)
    ('assert abs(_r54.wind_penalty(4.0, 75.0, U54, 18.0, 1000.0) - 0.55) < 0.02, _r54.wind_penalty(4.0, 75.0, U54, 18.0, 1000.0)',
     'U54n = {k: v for k, v in U54.items() if k != "north_wind_edge"}\nassert abs(_r54.wind_penalty(4.0, 75.0, U54n, 18.0, 1000.0) - 0.55) < 0.02'),
    # test 55: bryter-sjekken og 55.1 krever AV
    ('assert _r55.NORTH_WIND_EDGE_ON is False, "bryteren skal stå AV til Theodor har sett før/etter-tabellen"', 'pass'),
    ('    _r55.NORTH_WIND_EDGE_ON = False\n    for d in _D55:', '    _r55.NORTH_WIND_EDGE_ON = False  # 55.1 kjøres med AV, som i fila\n    for d in _D55:'),
]
if test == "test_rating.py":
    for a, b in BYTT:
        assert src.count(a) == 1, a[:60]
        src = src.replace(a, b)
    src = src.replace('_f38 = U38["facing"]\n', '_f38 = U38["facing"]\nU38_uten_nord = {k: v for k, v in U38.items() if k != "north_wind_edge"}\n', 1)
rating.NORTH_WIND_EDGE_ON = True
sys.argv = [test]
g = {"__name__": "__main__", "__file__": str(ROOT / "fetcher" / test)}
exec(compile(src, str(ROOT / "fetcher" / test), "exec"), g)
print(f"(kjørt med rating.NORTH_WIND_EDGE_ON = True ved start; nå {rating.NORTH_WIND_EDGE_ON})")
