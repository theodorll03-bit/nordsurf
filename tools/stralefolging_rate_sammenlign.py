"""Bevis for R2 (svar.md 16.12.2026): del C for Lofoten-naboene endrer ikke rate().

Spiller av alle inndata-bildene i et arkiv (data/backtest/inputs) gjennom rate() for alle spots, med koden og dataene
i ROT (et utpakket tre, f.eks. origin/main), og skriver ett linje per spot-time: «kjøring spot tid sha1(hele svaret)».
To slike filer sammenlignes med diff. Ingen nettverkskall, ingen skriving i ROT.

    python3 tools/stralefolging_rate_sammenlign.py ROT INNDATA UT

Oppsettet per spot er det samme som backtest og sammenligningen 15.12 (tools/unstad_nordvind/sammenlign.py):
backtest.prepare_spot() med ROT/data/exposure_baseline.json, bw_calibration.json, exposure.json og calibrate.learn(sid, []).
"""
import hashlib
import json
import sys
import warnings
from pathlib import Path

ROT, INNDATA, UT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), Path(sys.argv[3])
sys.path.insert(0, str(ROT / "fetcher"))
warnings.filterwarnings("ignore")
import backtest  # noqa: E402
import backtest_inputs  # noqa: E402
import calibrate  # noqa: E402
import rating  # noqa: E402

assert Path(rating.__file__).resolve().parent == ROT / "fetcher", rating.__file__
spots = backtest.load_spots()
les = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}  # noqa: E731
exposure = les(ROT / "data" / "exposure_baseline.json")
bw_calib = les(ROT / "data" / "bw_calibration.json")
learned_exp = les(ROT / "data" / "exposure.json")
oppsett = {}
n = feil = uten = 0
linjer = []
for stamp, files in backtest_inputs.snapshot_files(INNDATA):
    d = backtest_inputs.read_snapshot(files[0])
    for sid, hours in sorted(d["spots"].items()):
        if sid not in oppsett:
            oppsett[sid] = backtest.prepare_spot(sid, spots, exposure, bw_calib, calibrate.learn(sid, []),
                                                 exposure_learned=learned_exp) if sid in spots else None
        spot = oppsett[sid]
        if spot is None:
            uten += len(hours)
            continue
        for t, h in sorted(hours.items()):
            try:
                r = rating.rate(dict(h), spot)
            except Exception as e:  # noqa: BLE001 - en time som feiler, telles og vises
                r = {"error": repr(e)}
                feil += 1
            n += 1
            linjer.append(f"{stamp} {sid} {t} {hashlib.sha1(json.dumps(r, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()}")
UT.write_text("\n".join(linjer) + "\n", encoding="utf-8")
print(f"{ROT}: {n} spot-timer, {feil} feilet, {uten} uten oppsett, {len(oppsett)} spots -> {UT}")
