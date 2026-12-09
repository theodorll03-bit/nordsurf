"""Prototype (proto/unstad-ww3-hoyde, svar.md 09.12.2026 kl. 21.30 oppgave 6): henter WW3 4 km fra met.no sitt
thredds-ARKIV (ww3_4km_archive_files/ÅÅÅÅ/MM/DD/ww3_4km_<dato>T<HH>Z.nc) for Unstads fasittimer, alle partisjoner
(WW3-fila har to: 0 = vindsjø, 1 = svell), og lagrer dem i data/ww3/hoyde_proto/unstad_fasit.json.

Bare enkeltpunkter via OPeNDAP .ascii (samme punkt som data/ww3/points.json, indeks (564, 298)), aldri hele filer.
Tidsaksen slås alltid opp (filene begynner før utstedelsen). For hver time brukes den SISTE kjøringen som er
utstedt før eller ved timen (minst ledetid). Mangler en verdi, blir den None - aldri 0 (grunnregelen).

Kjør: perl -e 'alarm 3600; exec @ARGV or die' python3 fetcher/ww3_hoyde_fasit.py
"""
import datetime as dt
import json
import sys
import time
from pathlib import Path

import subprocess

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ww3_archive as wa  # noqa: E402
import ww3_explore as wx  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "ww3" / "hoyde_proto" / "unstad_fasit.json"
ARCHIVE = "https://thredds.met.no/thredds/dodsC/ww3_4km_archive_files"
LATEST = "https://thredds.met.no/thredds/dodsC/ww3_4km_latest_files"
VARS = ["hs", "dir", "tp", "phs0", "ptp0", "pdir0", "pt01c0", "phs1", "ptp1", "pdir1", "pt01c1"]

# Fasitdagene (svar.md 21.30 punkt 4) med timene rundt observasjonen (UTC)
DAYS = {
    "2026-09-26": range(10, 16), "2026-09-27": range(4, 11), "2026-09-28": range(4, 16),
    "2026-10-03": range(8, 14), "2026-10-05": range(6, 12), "2026-11-21": range(8, 15),
    "2026-11-22": range(10, 15), "2026-12-02": range(7, 14), "2026-12-03": range(7, 15),
    "2026-12-05": range(7, 15), "2026-12-06": range(7, 15), "2026-12-07": range(7, 15),
    "2026-12-09": range(6, 16), "2026-12-10": range(7, 16),
}


def sane(var, v):
    if v is None or v != v:
        return None
    if "dir" in var:
        lo, hi = 0.0, 360.0
    elif var.startswith(("tp", "ptp", "pt0")):
        lo, hi = 1.0, 40.0
    else:
        lo, hi = 0.0, 30.0
    return round(v, 3) if lo <= v <= hi else None


def curl(url):
    """Henting med curl (python-requests fikk ikke svar fra thredds 09.12.2026, curl svarte på 0,1 s). Første oppslag i en arkivfil tar 1-3 min (fila hentes fram hos met.no), så tidsgrensen er 280 s."""
    r = subprocess.run(["curl", "-sf", "--max-time", "280", "-A", "nordsurf-ww3-proto", url], capture_output=True, text=True, timeout=290)
    if r.returncode != 0:
        raise RuntimeError(f"curl {r.returncode}: {url[-80:]}")
    return r.stdout


def _fetch_ascii(var_expr):
    text = curl(f"{wx.BASE}.ascii?" + var_expr.replace("[", "%5B").replace("]", "%5D"))
    time.sleep(0.5)
    return text


wx.fetch_ascii = _fetch_ascii   # ww3_archive.time_axis() og parse-hjelperne bruker denne


def file_url(t0, latest=False):
    if latest:
        return f"{LATEST}/ww3_{t0:%Y%m%dT%H}Z.nc"
    return f"{ARCHIVE}/{t0:%Y/%m/%d}/ww3_4km_{t0:%Y%m%dT%H}Z.nc"


def exists(url):
    try:
        curl(url + ".dds")
        return True
    except Exception:
        return False


def fetch_rows(url, i, j, k0, k1):
    wx.BASE = url
    expr = ",".join(f"{v}.{v}[{k0}:1:{k1}][{i}][{j}]" for v in VARS)
    text = wx.fetch_ascii(expr)
    cols = {v: [sane(v, r[0]) if r else None for r in wx.parse_grid_block(text, v)] for v in VARS}
    n = min(len(c) for c in cols.values())
    rows = []
    for k in range(n):
        row = {v: cols[v][k] for v in VARS}
        for p in ("0", "1"):   # partisjon uten periode er fraværende, ikke 0 m
            if row["ptp" + p] is None:
                row["phs" + p] = row["pdir" + p] = row["pt01c" + p] = None
        rows.append(row)
    return rows


def main():
    pts = json.loads((ROOT / "data" / "ww3" / "points.json").read_text(encoding="utf-8"))["unstad"]
    i, j = pts["i"], pts["j"]
    out = json.loads(OUT.read_text(encoding="utf-8")) if OUT.exists() else {"point": pts, "hours": {}}
    for day, hours in DAYS.items():
        d0 = dt.datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=dt.timezone.utc)
        todo = [d0 + dt.timedelta(hours=h) for h in hours if (d0 + dt.timedelta(hours=h)).strftime("%Y-%m-%dT%H:00Z") not in out["hours"]]
        if not todo:
            continue
        # kjøringene 00Z samme dag, 18Z dagen før - den første som finnes og dekker timene
        cands = [d0, d0 - dt.timedelta(hours=6), d0 - dt.timedelta(hours=12), d0 - dt.timedelta(hours=24)]
        done = False
        for t0 in cands:
            for latest in (False, True):
                url = file_url(t0, latest)
                if not exists(url):
                    continue
                try:
                    axis = wa.time_axis(url)
                except Exception as e:
                    print(f"  {url}: {e}")
                    continue
                ks = [wa.index_of(axis, t) for t in todo]
                if any(k is None for k in ks):
                    continue
                rows = fetch_rows(url, i, j, min(ks), max(ks))
                for t, k in zip(todo, ks):
                    out["hours"][t.strftime("%Y-%m-%dT%H:00Z")] = {**rows[k - min(ks)], "issued": f"{t0:%Y-%m-%dT%H}Z", "file": url}
                print(f"{day}: {len(todo)} timer fra {url}")
                done = True
                break
            if done:
                break
        if not done:
            print(f"{day}: ingen fil funnet - mangler (aldri 0)")
        OUT.parent.mkdir(parents=True, exist_ok=True)
        OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8")
        time.sleep(1.0)


if __name__ == "__main__":
    main()
