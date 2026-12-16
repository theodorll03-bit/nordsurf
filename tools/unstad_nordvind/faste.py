"""De faste observasjonene med bryteren PÅ.

Fra 16.12.2026 (S103 b) står rating.NORTH_WIND_EDGE_ON = True i rating.py, og test_rating.py og test_backtest.py
kjører da med bryteren på uten hjelp. Test 54.3b låser main sin kantglidning (0,55 ved 75°) på Unstad uten regelen
og regelen sin 0,3 × 0,55 med den. Test 38 (17 m/s med kast 27) ligger over grensa på 12 m/s middelvind og er uendret.
Skriptet er beholdt så kommandoene i rapporten 15.12 fortsatt virker: det setter bryteren PÅ og kjører testen.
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
rating.NORTH_WIND_EDGE_ON = True
sys.argv = [test]
g = {"__name__": "__main__", "__file__": str(ROOT / "fetcher" / test)}
exec(compile(src, str(ROOT / "fetcher" / test), "exec"), g)
print(f"(kjørt med rating.NORTH_WIND_EDGE_ON = True ved start; nå {rating.NORTH_WIND_EDGE_ON})")
