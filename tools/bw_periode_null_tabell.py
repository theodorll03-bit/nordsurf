"""S107 (18.12.2026): før/etter-tabell for «BarentsWatch-periode 0 blir None» (sources.barentswatch_point()).

Rå BarentsWatch-svar lagres ikke noe sted (verken i varsel-artifacten eller i data/). Det nærmeste er varselets
egne timer: de EKTE modelltimene (bw_interpolated False) er rådataene etter lesingen, og timene imellom er
bw_interpolate() sin lineære utjevning av dem. Skriptet setter derfor sammen rådataene igjen fra modelltimene,
bruker den nye regelen (periode 0 -> None, høyden urørt), kjører den ekte sources.bw_interpolate() og
sources.bw_real_period_max() på nytt, og rater de endrede timene med rating.rate() før og etter.

Kontroll: «før» rates med samme kode og skal gi nøyaktig de publiserte stjernene og surfehøyden (står i tabellen).
Spotoppsettet er backtest.prepare_spot() med transfer og surf_factor fra selve varselet (kalibreringsfila i
data/ har endret seg siden kjøringen).

Inndata-bildene i data/backtest/inputs/ har ikke alle felt henteren gir rate() (bl.a. bw_dir_raw og
vanntemperatur) - de merkes «inndata-bilde» i tabellen, og kontrollen før = publisert gjelder bare varsel-fila.

Kjør: python3 tools/bw_periode_null_tabell.py <forecast.json> [<inndata-bilde.json.gz> ...]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "fetcher"))
import backtest  # noqa: E402
import backtest_inputs  # noqa: E402
import rating  # noqa: E402
import sources  # noqa: E402

# Feltene henteren har i timen FØR rate() (fetch.build_spot()), uten utdata fra ratingen.
PRE_RATE_KEYS = (
    "t", "height_offshore", "height_spot_model", "swell_offshore", "swell_model", "secondary_swell_height",
    "secondary_swell_dir", "secondary_swell_period", "bw_height", "bw_dir", "bw_period", "bw_interpolated",
    "bw_period_real_max_3h", "bw_height_max", "bw_source", "bw_file_source", "bw_dir_raw", "bw_height_near",
    "bw_height_shadow", "dir_offshore", "dir_spot", "turn", "period", "swell_peak_period", "swell_despiked",
    "total_model", "total_height_offshore", "total_dir_offshore", "total_period_offshore",
    "wind_wave_height_offshore", "wind_wave_dir_offshore", "wind_wave_period_offshore", "water_temp",
    "wind_speed", "wind_dir", "gust", "air_temp", "wind_interpolated", "wind_source", "light", "daylight", "tide")


def fm(v, nd=2):
    return "–" if v is None else f"{v:.{nd}f}".replace(".", ",")


def rebuild(hours, fix):
    """Rådata (modelltimene) -> bw_interpolate(), med eller uten den nye regelen."""
    raw = {}
    for t, h in hours.items():
        if h.get("bw_interpolated") is False and h.get("bw_height") is not None:
            p = h.get("bw_period")
            zero = p is not None and float(p) == 0
            raw[t] = {"height": h["bw_height"], "dir": h.get("bw_dir"), "max_height": h.get("bw_height_max"),
                      "dir_raw": h.get("bw_dir_raw"), "period": None if (fix and zero) else p, "period_zero_raw": zero}
    return raw, sources.bw_interpolate(raw)


def spot_setup(sid, fc_spot, ctx):
    spot = backtest.prepare_spot(sid, *ctx)
    for k in ("transfer", "surf_factor"):
        if fc_spot.get(k) is not None:
            spot[k] = fc_spot[k]
    return spot


def table(label, spots_hours, fc_spots, ctx, check_published):
    rows, mism, zeros = [], 0, []
    for sid, hours in spots_hours.items():
        raw, old = rebuild(hours, fix=False)
        zero_keys = sorted(t for t, v in raw.items() if v["period_zero_raw"])
        if not zero_keys:
            continue
        zeros.append((sid, zero_keys))
        _, new = rebuild(hours, fix=True)
        spot = spot_setup(sid, fc_spots.get(sid, {}), ctx)
        for t in sorted(hours):
            h = hours[t]
            if t not in old:
                continue
            o_p, n_p = old[t].get("period"), new[t].get("period")
            o_m, n_m = sources.bw_real_period_max(old, t), sources.bw_real_period_max(new, t)
            if o_p == n_p and o_m == n_m:
                continue
            inp = {k: h.get(k) for k in PRE_RATE_KEYS if k in h}
            before = rating.rate({**inp, "bw_period": o_p, "bw_period_real_max_3h": o_m}, spot)
            after = rating.rate({**inp, "bw_period": n_p, "bw_period_real_max_3h": n_m}, spot)
            pub = (h.get("stars"), h.get("surf_height")) if check_published else None
            if pub is not None and (pub[0] != before["stars"] or abs((pub[1] or 0) - (before["surf_height"] or 0)) > 1e-6):
                mism += 1
            rows.append((sid, t, "modell" if h.get("bw_interpolated") is False else "utjevnet", o_p, n_p, o_m, n_m,
                         before["stars"], after["stars"], before["surf_height"], after["surf_height"],
                         before.get("low_reason"), after.get("low_reason"), pub))
    out = [f"### {label}", ""]
    out.append("Modelltimer med periode 0 i rådata: "
               + ("; ".join(f"{sid} {', '.join(ks)}" for sid, ks in zeros) if zeros else "ingen"))
    out.append("")
    out.append("| spot | time (UTC) | time-type | bw_period før | etter | maks ±3 t før | etter | stjerner før | etter "
               "| surfehøyde før | etter | low_reason før | etter | publisert (stj., m) |")
    out.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        pub = "–" if r[13] is None else f"{r[13][0]}, {fm(r[13][1])}"
        out.append(f"| {r[0]} | {r[1]} | {r[2]} | {fm(r[3])} | {fm(r[4])} | {fm(r[5])} | {fm(r[6])} | {r[7]} | {r[8]} "
                   f"| {fm(r[9])} | {fm(r[10])} | {r[11] or '–'} | {r[12] or '–'} | {pub} |")
    up = sum(1 for r in rows if r[8] > r[7])
    down = sum(1 for r in rows if r[8] < r[7])
    out.append("")
    out.append(f"{len(rows)} timer endret i inndata; stjerner opp {up}, ned {down}; surfehøyde endret "
               f"{sum(1 for r in rows if r[9] != r[10])}."
               + (f" Kontroll før = publisert: {len(rows) - mism} av {len(rows)} stemmer." if check_published else
                  " (Inndata-bilde: ingen publisert kontroll, mangler noen felt - se docstring.)"))
    return "\n".join(out), up


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    spots_cfg = backtest.load_spots()
    exposure = json.loads((ROOT / "data" / "exposure_baseline.json").read_text(encoding="utf-8"))
    calib_p = ROOT / "data" / "bw_calibration.json"
    calib = json.loads(calib_p.read_text(encoding="utf-8")) if calib_p.exists() else {}
    ctx = (spots_cfg, exposure, calib)
    fc = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    fc_spots = {s["id"]: s for s in fc["spots"]}
    parts, ups = [], 0
    txt, up = table(f"Varsel {fc['generated']} ({argv[0]})", {s["id"]: {h["t"]: h for h in s["hours"]}
                    for s in fc["spots"] if s["id"] in spots_cfg}, fc_spots, ctx, True)
    parts.append(txt)
    ups += up
    for f in argv[1:]:
        snap = backtest_inputs.read_snapshot(f)
        txt, up = table(f"Inndata-bilde {snap['generated']} ({Path(f).name})",
                        {sid: hrs for sid, hrs in snap["spots"].items() if sid in spots_cfg}, fc_spots, ctx, False)
        parts.append(txt)
        ups += up
    print("\n\n".join(parts))
    print(f"\nTimer med flere stjerner etter endringen: {ups}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
