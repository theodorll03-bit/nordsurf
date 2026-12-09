"""R3 (svar.md 09.12 kl. 21.40): hvor mye bommer met.no-modellvinden på RETNING og styrke mot Frost-stasjonene?

Bruk: python3 tools/frost_retning.py <model_best.json> <repo> [maks_ledetid=24] > tabell.md
model_best.json: {spot: {t: [ledetid_t, middel, retning, kast, kilde]}}, korteste ledetid >= 0 per gyldig time,
bygd av tools/frost_modellvind.py fra varsel-artifacts, data/backtest/inputs og git-historikken (samme grunnlag som oppgave 1).
Retningsfeil = modell - målt, pakket til [-180, 180). Positiv = modellen ligger med klokka (mer vestlig ved S-SV-vind).
Bare timer der både modell og stasjon har middelvind >= MIN_U (retning er støy i svak vind). Manglende verdier hoppes over, aldri 0.
"""
import json, sys, statistics as st

MIN_U = 3.0
STATIONS = {
    "SN85560": ("unstad", "Leknes lufthavn"), "SN85480": ("unstad", "E10 Gimsøystraumen bru"), "SN86740": ("unstad", "Bø i Vesterålen III"),
    "SN62860": ("farstadsanden", "Fv64 Atlanterhavsvegen"), "SN62270": ("farstadsanden", "Molde lufthavn"), "SN62480": ("farstadsanden", "Ona II"),
    "SN90270": ("grotfjord", "Klokkarelvosen"), "SN90490": ("grotfjord", "Tromsø - Langnes"), "SN88690": ("grotfjord", "Hekkingen fyr"),
    "SN90295": ("tromvik", "Sessøya"), "SN88650": ("ersfjordstranda", "Senja - Botnhamn"), "SN91010": ("breivikeidet", "Fv91 Breivikeidet"),
    "SN91670": ("russelv", "Uløya - Holten"), "SN90760": ("russelv", "Fakken"), "SN90730": ("lenangsoyra", "Grøtsundet - Solheim"),
}
SECT = ["N", "NØ", "Ø", "SØ", "S", "SV", "V", "NV"]
CLS = [(0, 5, "<5"), (5, 10, "5–10"), (10, 15, "10–15"), (15, 99, ">15")]
UNSTAD_FACING = 294.8


def sect(d): return SECT[int(((d + 22.5) % 360) // 45)]
def cls(u): return next(c[2] for c in CLS if c[0] <= u < c[1])
def wrap(a): return (a + 180.0) % 360.0 - 180.0


def q(xs):
    if len(xs) < 4: return None
    qs = st.quantiles(xs, n=4)
    return qs[0], st.median(xs), qs[2]


def fq(x, d=0):
    return "–" if x is None else f"{x[1]:+.{d}f} ({x[0]:+.{d}f} til {x[2]:+.{d}f})"


def fm(xs, d=0):
    return "–" if len(xs) < 4 else f"{st.median(xs):.{d}f}"


def load(model_path, repo, maxlead):
    M = json.load(open(model_path))
    pairs = {}
    for sn, (spot, _name) in STATIONS.items():
        obs = json.load(open(f"{repo}/data/wind_obs/stasjon_{sn}.json"))["hours"]
        P = []
        for t, o in obs.items():
            m = M.get(spot, {}).get(t)
            if not m or m[0] > maxlead: continue
            lead, mu, md, mg, _src = m
            if None in (mu, md, o.get("speed"), o.get("dir")): continue
            P.append(dict(t=t, lead=lead, mu=mu, md=md, mg=mg, ou=o["speed"], od=o["dir"], og=o.get("gust")))
        pairs[sn] = P
    return M, pairs


def stats(P):
    D = [p for p in P if p["mu"] >= MIN_U and p["ou"] >= MIN_U]
    e = [wrap(p["md"] - p["od"]) for p in D]
    r = [p["mu"] / p["ou"] for p in P if p["ou"] >= MIN_U]
    return dict(n=len(D), e=q(e), abs=[abs(x) for x in e], gt30=sum(abs(x) > 30 for x in e), r=q(r), nr=len(r))


def main():
    model_path, repo = sys.argv[1], sys.argv[2]
    maxlead = float(sys.argv[3]) if len(sys.argv) > 3 else 24.0
    M, pairs = load(model_path, repo, maxlead)
    out = {}
    print(f"Maks ledetid {maxlead:.0f} t. Retningsfeil = modell − målt (grader, + = modellen med klokka). Bare timer der modell og stasjon begge har middelvind ≥ {MIN_U:.0f} m/s. "
          "Sektor og styrkeklasse er MODELLENS retning og middelvind ved spoten. Styrkeforhold = modellmiddel / målt middel (målt ≥ 3 m/s).\n")
    print("## Alle timer\n")
    print("| Stasjon | Spot | n | Signert feil, median (kvartiler) | abs(feil) median | andel abs(feil) > 30° | Styrkeforhold median (kvartiler) |")
    print("|---|---|---|---|---|---|---|")
    for sn, (spot, name) in STATIONS.items():
        s = stats(pairs[sn]); out[sn] = {"spot": spot, "name": name, "all": s}
        r = "–" if s["r"] is None else f"{s['r'][1]:.2f} ({s['r'][0]:.2f}–{s['r'][2]:.2f})"
        print(f"| {name} ({sn}) | {spot} | {s['n']} | {fq(s['e'])} | {fm(s['abs'])} | {100*s['gt30']/max(s['n'],1):.0f} % | {r} |")
    for key, labels, fn, title in (("sector", SECT, lambda p: sect(p["md"]), "modellens vindretning"),
                                    ("class", [c[2] for c in CLS], lambda p: cls(p["mu"]), "modellens middelvind (m/s)")):
        res = {sn: {l: stats([p for p in pairs[sn] if fn(p) == l]) for l in labels} for sn in STATIONS}
        for sn in STATIONS: out[sn][key] = res[sn]
        print(f"\n## Signert retningsfeil per {title}: median (kvartiler) [n]\n")
        print("| Stasjon | " + " | ".join(labels) + " |"); print("|---|" + "---|" * len(labels))
        for sn, (spot, name) in STATIONS.items():
            print(f"| {name} | " + " | ".join(f"{fq(res[sn][l]['e'])} [{res[sn][l]['n']}]" for l in labels) + " |")
        print(f"\n## abs(retningsfeil) median per {title} [n]\n")
        print("| Stasjon | " + " | ".join(labels) + " |"); print("|---|" + "---|" * len(labels))
        for sn, (spot, name) in STATIONS.items():
            print(f"| {name} | " + " | ".join(f"{fm(res[sn][l]['abs'])} [{res[sn][l]['n']}]" for l in labels) + " |")
        print(f"\n## Styrkeforhold (modell/målt middel) per {title}: median [n]\n")
        print("| Stasjon | " + " | ".join(labels) + " |"); print("|---|" + "---|" * len(labels))
        for sn, (spot, name) in STATIONS.items():
            print(f"| {name} | " + " | ".join((f"{res[sn][l]['r'][1]:.2f} [{res[sn][l]['nr']}]" if res[sn][l]['r'] else f"– [{res[sn][l]['nr']}]") for l in labels) + " |")

    # Stasjon mot stasjon (Unstad): hvor mye er retningen ulik mellom stasjonene selv? Gulvet for hva en stasjon kan si om spoten.
    print("\n## Unstad: stasjon mot stasjon (samme timer, begge ≥ 3 m/s), signert forskjell median (kvartiler), abs median [n]\n")
    print("| Par | Signert | abs median | n |"); print("|---|---|---|---|")
    obs = {sn: json.load(open(f"{repo}/data/wind_obs/stasjon_{sn}.json"))["hours"] for sn in ("SN85560", "SN85480", "SN86740")}
    for a, b in (("SN85560", "SN85480"), ("SN85560", "SN86740"), ("SN85480", "SN86740")):
        e = []
        for t, oa in obs[a].items():
            ob = obs[b].get(t)
            if not ob or None in (oa.get("dir"), ob.get("dir"), oa.get("speed"), ob.get("speed")): continue
            if oa["speed"] >= MIN_U and ob["speed"] >= MIN_U: e.append(wrap(oa["dir"] - ob["dir"]))
        print(f"| {STATIONS[a][1]} − {STATIONS[b][1]} | {fq(q(e))} | {fm([abs(x) for x in e])} | {len(e)} |")

    # Unstad: modellens vinkel fra facing, og samme for Bø/Leknes-feilen, i S-V-sektoren der glidesonene ligger
    print("\n## Unstad, modellretning 180–300° (S til VNV, sonen der pålands/skrått pålands/fralandskant avgjøres)\n")
    print("| Stasjon | n | Signert median (kvartiler) | abs median | abs 90-persentil |"); print("|---|---|---|---|---|")
    for sn in ("SN85560", "SN85480", "SN86740"):
        D = [p for p in pairs[sn] if p["mu"] >= MIN_U and p["ou"] >= MIN_U and 180 <= p["md"] <= 300]
        e = [wrap(p["md"] - p["od"]) for p in D]
        a = sorted(abs(x) for x in e)
        p90 = a[int(0.9 * (len(a) - 1))] if a else None
        print(f"| {STATIONS[sn][1]} | {len(e)} | {fq(q(e))} | {fm(a)} | {'–' if p90 is None else f'{p90:.0f}'} |")

    for day, h0, h1 in (("2026-12-02", 6, 14), ("2026-12-09", 8, 14)):
        print(f"\n## Unstad {day} kl. {h0:02d}–{h1:02d}Z, time for time\n")
        print("Modell: middel / retning / kast (ledetid), vinkel fra facing 294,8°. Stasjoner: middel / retning (modell − målt).\n")
        print("| Time | Modell | Fra facing | Leknes LH | Gimsøystraumen | Bø i V. III |"); print("|---|---|---|---|---|---|")
        for h in range(h0, h1 + 1):
            t = f"{day}T{h:02d}:00Z"
            m = M.get("unstad", {}).get(t)
            if not m: print(f"| {h:02d}Z | mangler | | | | |"); continue
            lead, mu, md, mg, _ = m
            cells = []
            for sn in ("SN85560", "SN85480", "SN86740"):
                o = obs[sn].get(t)
                if not o or o.get("dir") is None: cells.append("mangler"); continue
                cells.append(f"{o['speed']:.1f} / {o['dir']:.0f}° ({wrap(md - o['dir']):+.0f}°)")
            g = "–" if mg is None else f"{mg:.1f}"
            print(f"| {h:02d}Z | {mu:.1f} / {md:.0f}° / {g} ({lead:.0f} t) | {abs(wrap(md - UNSTAD_FACING)):.0f}° | " + " | ".join(cells) + " |")
    json.dump(out, open(f"{sys.argv[4]}" if len(sys.argv) > 4 else "/dev/null", "w"), default=str)


if __name__ == "__main__":
    main()
