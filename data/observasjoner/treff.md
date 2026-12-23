# Treffrapport: dagens app mot fasiten, alle spots

Laget av `fetcher/treffrapport.py`. Fasiten: `data/observasjoner/<spot>.json`. Varseltimene: `data/observasjoner/<spot>_timer.json`, ratet med dagens kode (`rating.rate()` og `backtest.prepare_spot()`). Dette er en rapport, ikke en test.

**Før timen = da kjøringen var ferdig** (S80 2 a, 13.12.2026). Hovedtallene bruker bare data som fantes før timen startet: kjøringen må ha vært ferdig (`ferdig_utc`) før timen, og felt hentet senere (`ettertid_felt`) tas bort. Tallene med data hentet i ettertid (kjøringens timemerke <= timen og alle felt, slik rapporten var før 13.12) står under.

## Totalt, før timen

| spot | obs. | timer | eksakt | ±1 | per obs. eksakt | per obs. ±1 | høyde | den gang eksakt | den gang ±1 | mangler | regeltreff (sum over regler) | regel eksakt | regel ±1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unstad | 18 | 50 | 29/50 | 44/50 | 11/18 | 16/18 | 6/12 | 12/50 | 27/50 | 2 | – | – | – |
| breivikeidet | 4 | 7 | 7/7 | 7/7 | 4/4 | 4/4 | 6/6 | 1/7 | 2/7 | 0 | – | – | – |
| farstadsanden | 2 | 2 | 0/2 | 1/2 | 0/2 | 1/2 | 0/1 | 0/2 | 0/2 | 0 | 270 | 261/270 | 263/270 |
| grotfjord | 3 | 6 | 5/6 | 5/6 | 2/3 | 2/3 | 5/6 | 5/6 | 5/6 | 0 | – | – | – |
| lenangsoyra | 1 | 2 | 2/2 | 2/2 | 1/1 | 1/1 | – | 2/2 | 2/2 | 0 | – | – | – |
| russelv | 0 | 0 | – | – | – | – | – | – | – | 3 | – | – | – |
| **alle** | 28 | 67 | 43/67 | 59/67 | 18/28 | 24/28 | 17/25 | 20/67 | 36/67 | 5 | 270 | 261/270 | 263/270 |

## Totalt, med data hentet i ettertid

| spot | obs. | timer | eksakt | ±1 | per obs. eksakt | per obs. ±1 | høyde | den gang eksakt | den gang ±1 | mangler | regeltreff (sum over regler) | regel eksakt | regel ±1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unstad | 18 | 51 | 32/51 | 47/51 | 12/18 | 17/18 | 6/13 | 12/51 | 28/51 | 1 | – | – | – |
| breivikeidet | 4 | 7 | 7/7 | 7/7 | 4/4 | 4/4 | 6/6 | 1/7 | 2/7 | 0 | – | – | – |
| farstadsanden | 2 | 2 | 1/2 | 1/2 | 1/2 | 1/2 | 1/1 | 0/1 | 0/1 | 0 | 273 | 263/273 | 265/273 |
| grotfjord | 3 | 6 | 5/6 | 5/6 | 2/3 | 2/3 | 5/6 | 5/6 | 5/6 | 0 | – | – | – |
| lenangsoyra | 1 | 2 | 2/2 | 2/2 | 1/1 | 1/1 | – | 2/2 | 2/2 | 0 | – | – | – |
| russelv | 1 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 | 2 | – | – | – |
| **alle** | 29 | 69 | 48/69 | 63/69 | 21/29 | 26/29 | 19/27 | 20/68 | 38/68 | 3 | 273 | 263/273 | 265/273 |

Prosentene står i seksjonene. «Per obs.»: en observasjon treffer når minst halvparten av timene treffer. Regeltimene (Farstadsanden) er Magnus sine regler og Nordneset, prøvd på alle lyse timer; de telles for seg, ikke i «timer».

## unstad

Fasiten: `data/observasjoner/unstad.json`. Varseltimene: `data/observasjoner/unstad_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 29 av 50 (58 %) timer.
- Stjerner, ±1: 44 av 50 (88 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 11 av 18 (61 %), ±1 16 av 18 (89 %).
- Høyde (der den er sagt): 6 av 12 (50 %) timer innenfor spennet (± 0,3 m for «ca.»). Høyde fra bilde (anslag, telles for seg): 0 av 2 (0 %).
- Appen den gang (samme timer, der det er lagret): eksakt 12 av 50 (24 %), ±1 27 av 50 (54 %).
- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): 2. Timer der kjøringen med timemerket ikke var ferdig før timen, og en tidligere kjøring er brukt: 13.
- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt 32 av 51 (63 %), ±1 47 av 51 (92 %), høyde 6 av 13 (46 %), mangler 1.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26 | Over hodet, sett nær dobbelt over hodet, tønner, fralands. 4 stjerner  | 4 | ca. 2,4 m | 26.09 12, 13 | 4 4 | 2,39 2,43 | 2/2 | 2/2 | 2/2 | 2 3 |
| 2026-09-27 | «Update! Offshore and big» | – | – | 27.09 06, 07, 08 | 4 3 3 | 1,49 1,35 1,26 | – | – | – | 0 0 0 |
| 2026-09-28-morgen | «Decent morning». Rene linjer, brysthøyt til hodehøyt, ca. 3 stjerner. | 3 | 1,3-1,8 m | 28.09 05, 06, 07, 08 | 3 3 3 3 | 1,45 1,50 1,42 1,40 | 4/4 | 4/4 | 4/4 | 1 0 0 0 |
| 2026-10-03 | «Safe to say it's firing». Lange, rene linjer, fralands-sprøyt, 4-5 st | 4-5 | – | 03.10 09, 10, 11, 12 | 3 3 3 3 | 1,23 1,24 1,26 1,23 | 0/4 | 4/4 | – | 1 1 1 1 |
| 2026-10-05 | Over hodet. «5/10 var jo veldig bra.. Eller ihvertfall 4 på størrelse? | 4-5 | ca. 2,4 m | 05.10 07, 08, 09, 10 | 1 2 2 2 | 1,01 1,03 0,99 1,13 | 0/4 | 0/4 | 0/4 | 0 0 0 0 |
| 2026-11-21 | Litt under hodehøyt og rent. | 3 | 1,3-1,8 m | 21.11 11, 12, 13 | mangler 0 0 | 0,00 0,00 | 0/2 | 0/2 | 0/2 | 0 0 |
| 2026-11-22 | Surfbart, linjer over hele bukta, minst én surfer. | minst 1 | – | 22.11 12, 13 | 0 mangler | 0,00 | 0/1 | 1/1 | – | 0 |
| 2026-12-02 | «Ikke ekstremt bra». Theodor: 3 var riktig. | 3 | – | 02.12 09, 10, 11 | 3 3 3 | 1,73 1,78 1,28 | 3/3 | 3/3 | – | 3 3 3 |
| 2026-12-03 | «Ganske blåst ut og ødelagt.» | 0-1 | – | 03.12 08, 09, 10, 11, 12, 13 | 0 1 1 2 2 2 | 1,12 1,16 1,03 2,33 2,00 1,63 | 3/6 | 6/6 | – | 1 3 3 3 3 3 |
| 2026-12-05 | Blåst ut. | 0-1 | – | 05.12 08, 09, 10, 11, 12, 13 | 1 1 1 1 1 1 | 1,18 1,17 1,17 1,18 1,18 1,16 | 6/6 | 6/6 | – | 2 2 2 3 3 2 |
| 2026-12-06 | «Unstad i dag er blåst ut og ødelagt.» Hvitt, uryddig vann, ingen linj | 0-1 | – | 06.12 08, 09 | 0 0 | 1,16 1,64 | 2/2 | 2/2 | – | 2 3 |
| 2026-12-07 | Blåst ut. | 0-1 | – | 07.12 10, 11 | 0 0 | 0,98 0,93 | 2/2 | 2/2 | – | 0 2 |
| 2026-12-09 | Ganske greit, rene linjer som lukker seg. Theodor: 1 stjerne kl. 10-12 | 1 | – | 09.12 10, 11, 12 | 0 0 0 | 0,00 0,00 0,64 | 0/3 | 3/3 | – | 0 0 0 |
| ref-surfline-2026-12-09 (modell, aldri fasit) | «Poor» | – | 1,2-1,8 m | 09.12 14 | 3 | 1,92 | – | – | 0/1 | 3 |
| 2026-12-10 | «Update, it's coocking». Lang, ren linje, ingen skumtopper (fralands), | 3 | – | 10.12 09 | 3 | 1,24 | 1/1 | 1/1 | – | 3 |
| 2026-12-10-story-2 | «Wooops». Én surfer står på bølgen, og én sitter på brettet ved siden  | – | – | 10.12 klokkeslett ukjent (ingen timer) |  | – | – | – | – | – |
| 2026-12-11 | «Morning report». Små bølger som bryter, én surfer rir en liten bølge  | 1 | 0,5-0,8 m | 11.12 08, 09 | 0 0 | 0,00 0,00 | 0/2 | 2/2 | – | 0 0 |
| 2026-12-12 | «Good morning». Lange linjer, én bølge bryter til høyre ved steinene.  | 3 | – | 12.12 07, 08 | 4 4 | 1,80 1,74 | 0/2 | 2/2 | – | 4 4 |
| 2026-12-13 | «Another beautiful morning». Små, rene linjer langs stranda, fralands. | 1 | – | 13.12 08, 09 | 1 1 | 1,27 1,18 | 2/2 | 2/2 | – | 1 1 |
| 2026-12-15 | «Morning report», filmet fra bilen. Linjer ute og bølger som brekker p | – | – | 15.12 08, 09 | 4 4 | 1,79 1,90 | – | – | – | 4 4 |
| 2026-12-16 | «Wipeout award». Store, hule bølger; en surfer faller fra toppen av le | 4 | – | 16.12 11, 12 | 4 4 | 1,93 1,86 | 2/2 | 2/2 | – | 4 4 |
| 2026-12-18 | «Veeeery windy. Shop closed, give us a shout if you need anything, see | 0 | – | 18.12 10, 11 | 0 0 | 0,74 0,69 | 2/2 | 2/2 | – | 0 0 |

### Per time

Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid (kjøringen med timemerket, alle felt), der de er ulike.

| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26T12:00Z | 2026-09-26 | 2026-09-26T10:00Z (tidligere kjøring) | 09-26 11:01 | 2 | 4 | 2,39 | – | nei | ja | ja | ja (-0,01) | 2 |  |
| 2026-09-26T13:00Z | 2026-09-26 | 2026-09-26T12:00Z | 09-26 12:08 | 1 | 4 | 2,43 | – | nei | ja | ja | ja (0,03) | 3 |  |
| 2026-09-27T06:00Z | 2026-09-27 | 2026-09-27T03:00Z (tidligere kjøring) | 09-27 03:37 | 3 | 4 | 1,49 | – | nei | – | – | – | 0 | 3 |
| 2026-09-27T07:00Z | 2026-09-27 | 2026-09-27T06:00Z | 09-27 06:43 | 1 | 3 | 1,35 | – | nei | – | – | – | 0 |  |
| 2026-09-27T08:00Z | 2026-09-27 | 2026-09-27T06:00Z | 09-27 06:43 | 2 | 3 | 1,26 | – | nei | – | – | – | 0 |  |
| 2026-09-28T05:00Z | 2026-09-28-morgen | 2026-09-28T03:00Z | 09-28 03:43 | 2 | 3 | 1,45 | – | nei | ja | ja | ja (0,00) | 1 |  |
| 2026-09-28T06:00Z | 2026-09-28-morgen | 2026-09-28T03:00Z (tidligere kjøring) | 09-28 03:43 | 3 | 3 | 1,50 | – | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-09-28T07:00Z | 2026-09-28-morgen | 2026-09-28T06:00Z | 09-28 06:49 | 1 | 3 | 1,42 | – | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-09-28T08:00Z | 2026-09-28-morgen | 2026-09-28T06:00Z | 09-28 06:49 | 2 | 3 | 1,40 | – | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-10-03T09:00Z | 2026-10-03 | 2026-10-03T06:00Z (tidligere kjøring) | 10-03 06:57 | 3 | 3 | 1,23 | – | nei | nei | ja | – | 1 |  |
| 2026-10-03T10:00Z | 2026-10-03 | 2026-10-03T09:00Z | 10-03 09:41 | 1 | 3 | 1,24 | – | nei | nei | ja | – | 1 |  |
| 2026-10-03T11:00Z | 2026-10-03 | 2026-10-03T09:00Z | 10-03 09:41 | 2 | 3 | 1,26 | – | nei | nei | ja | – | 1 |  |
| 2026-10-03T12:00Z | 2026-10-03 | 2026-10-03T09:00Z | 10-03 09:41 | 3 | 3 | 1,23 | – | nei | nei | ja | – | 1 |  |
| 2026-10-05T07:00Z | 2026-10-05 | 2026-10-05T06:00Z | 10-05 06:53 | 1 | 1 | 1,01 | – | ja | nei | nei | nei (-1,39) | 0 |  |
| 2026-10-05T08:00Z | 2026-10-05 | 2026-10-05T06:00Z | 10-05 06:53 | 2 | 2 | 1,03 | – | nei | nei | nei | nei (-1,37) | 0 |  |
| 2026-10-05T09:00Z | 2026-10-05 | 2026-10-05T06:00Z (tidligere kjøring) | 10-05 06:53 | 3 | 2 | 0,99 | – | nei | nei | nei | nei (-1,41) | 0 |  |
| 2026-10-05T10:00Z | 2026-10-05 | 2026-10-05T09:00Z | 10-05 09:45 | 1 | 2 | 1,13 | – | nei | nei | nei | nei (-1,27) | 0 |  |
| 2026-11-21T11:00Z | 2026-11-21 | mangler | – | – | – | – | – | – | – | – | – | – | 3 |
| 2026-11-21T12:00Z | 2026-11-21 | 2026-11-21T11:00Z (uten felt hentet i ettertid) | 11-21 11:08 | 1 | 0 | 0,00 | flat | nei | nei | nei | nei (-1,30) | 0 | 2 |
| 2026-11-21T13:00Z | 2026-11-21 | 2026-11-21T11:00Z (uten felt hentet i ettertid) | 11-21 11:08 | 2 | 0 | 0,00 | flat | nei | nei | nei | nei (-1,30) | 0 | 3 |
| 2026-11-22T12:00Z | 2026-11-22 | 2026-11-21T11:00Z (uten felt hentet i ettertid) | 11-21 11:08 | 25 | 0 | 0,00 | blown_out | ja | nei | ja | – | 0 |  |
| 2026-11-22T13:00Z | 2026-11-22 | mangler | – | – | – | – | – | – | – | – | – | – | mangler |
| 2026-12-02T09:00Z | 2026-12-02 | 2026-12-02T02:00Z | 12-02 02:38 | 7 | 3 | 1,73 | – | ja | ja | ja | – | 3 |  |
| 2026-12-02T10:00Z | 2026-12-02 | 2026-12-02T02:00Z | 12-02 02:38 | 8 | 3 | 1,78 | – | ja | ja | ja | – | 3 |  |
| 2026-12-02T11:00Z | 2026-12-02 | 2026-12-02T02:00Z | 12-02 02:38 | 9 | 3 | 1,28 | – | nei | ja | ja | – | 3 |  |
| 2026-12-03T08:00Z | 2026-12-03 | 2026-12-03T05:00Z (tidligere kjøring) | 12-03 05:20 | 3 | 0 | 1,12 | blown_out | ja | ja | ja | – | 1 |  |
| 2026-12-03T09:00Z | 2026-12-03 | 2026-12-03T08:00Z | 12-03 08:23 | 1 | 1 | 1,16 | stormsjo | ja | ja | ja | – | 3 |  |
| 2026-12-03T10:00Z | 2026-12-03 | 2026-12-03T08:00Z | 12-03 08:23 | 2 | 1 | 1,03 | stormsjo | ja | ja | ja | – | 3 |  |
| 2026-12-03T11:00Z | 2026-12-03 | 2026-12-03T08:00Z (tidligere kjøring) | 12-03 08:23 | 3 | 2 | 2,33 | – | ja | nei | ja | – | 3 | 1 |
| 2026-12-03T12:00Z | 2026-12-03 | 2026-12-03T11:00Z | 12-03 11:20 | 1 | 2 | 2,00 | – | ja | nei | ja | – | 3 |  |
| 2026-12-03T13:00Z | 2026-12-03 | 2026-12-03T11:00Z | 12-03 11:20 | 2 | 2 | 1,63 | – | nei | nei | ja | – | 3 |  |
| 2026-12-05T08:00Z | 2026-12-05 | 2026-12-05T05:00Z (tidligere kjøring) | 12-05 05:19 | 3 | 1 | 1,18 | stormsjo | ja | ja | ja | – | 2 |  |
| 2026-12-05T09:00Z | 2026-12-05 | 2026-12-05T08:00Z | 12-05 08:20 | 1 | 1 | 1,17 | stormsjo | ja | ja | ja | – | 2 |  |
| 2026-12-05T10:00Z | 2026-12-05 | 2026-12-05T08:00Z | 12-05 08:20 | 2 | 1 | 1,17 | stormsjo | ja | ja | ja | – | 2 |  |
| 2026-12-05T11:00Z | 2026-12-05 | 2026-12-05T08:00Z (tidligere kjøring) | 12-05 08:20 | 3 | 1 | 1,18 | stormsjo | ja | ja | ja | – | 3 |  |
| 2026-12-05T12:00Z | 2026-12-05 | 2026-12-05T11:00Z (tidligere kjøring) | 12-05 11:20 | 1 | 1 | 1,18 | stormsjo | ja | ja | ja | – | 3 |  |
| 2026-12-05T13:00Z | 2026-12-05 | 2026-12-05T11:00Z | 12-05 12:02 | 2 | 1 | 1,16 | stormsjo | ja | ja | ja | – | 2 |  |
| 2026-12-06T08:00Z | 2026-12-06 | 2026-12-06T05:00Z (tidligere kjøring) | 12-06 05:19 | 3 | 0 | 1,16 | blown_out | ja | ja | ja | – | 2 |  |
| 2026-12-06T09:00Z | 2026-12-06 | 2026-12-06T08:00Z | 12-06 08:20 | 1 | 0 | 1,64 | blown_out | ja | ja | ja | – | 3 |  |
| 2026-12-07T10:00Z | 2026-12-07 | 2026-12-07T08:00Z | 12-07 08:19 | 2 | 0 | 0,98 | blown_out | ja | ja | ja | – | 0 |  |
| 2026-12-07T11:00Z | 2026-12-07 | 2026-12-07T08:00Z (tidligere kjøring) | 12-07 08:19 | 3 | 0 | 0,93 | blown_out | ja | ja | ja | – | 2 |  |
| 2026-12-09T10:00Z | 2026-12-09 | 2026-12-09T09:00Z | 12-09 09:39 | 1 | 0 | 0,00 | blown_out | ja | nei | ja | – | 0 |  |
| 2026-12-09T11:00Z | 2026-12-09 | 2026-12-09T09:00Z (tidligere kjøring) | 12-09 09:39 | 2 | 0 | 0,00 | blown_out | ja | nei | ja | – | 0 |  |
| 2026-12-09T12:00Z | 2026-12-09 | 2026-12-09T11:00Z | 12-09 11:19 | 1 | 0 | 0,64 | stormsjo | ja | nei | ja | – | 0 |  |
| 2026-12-09T14:00Z | ref-surfline-2026-12-09 | 2026-12-09T11:00Z (tidligere kjøring) | 12-09 11:19 | 3 | 3 | 1,92 | – | ja | – | – | nei (0,12) | 3 | 0 |
| 2026-12-10T09:00Z | 2026-12-10 | 2026-12-10T02:00Z | 12-10 02:20 | 7 | 3 | 1,24 | – | nei | ja | ja | – | 3 |  |
| 2026-12-11T08:00Z | 2026-12-11 | 2026-12-11T02:00Z | 12-11 02:19 | 6 | 0 | 0,00 | flat | nei | nei | ja | fra bilde: nei (-0,50) | 0 |  |
| 2026-12-11T09:00Z | 2026-12-11 | 2026-12-11T02:00Z | 12-11 02:19 | 7 | 0 | 0,00 | flat | nei | nei | ja | fra bilde: nei (-0,50) | 0 |  |
| 2026-12-12T07:00Z | 2026-12-12 | 2026-12-12T02:00Z | 12-12 02:19 | 5 | 4 | 1,80 | – | nei | nei | ja | – | 4 |  |
| 2026-12-12T08:00Z | 2026-12-12 | 2026-12-12T02:00Z | 12-12 02:19 | 6 | 4 | 1,74 | – | nei | nei | ja | – | 4 |  |
| 2026-12-13T08:00Z | 2026-12-13 | 2026-12-13T02:00Z | 12-13 02:23 | 6 | 1 | 1,27 | – | nei | ja | ja | – | 1 |  |
| 2026-12-13T09:00Z | 2026-12-13 | 2026-12-13T02:00Z | 12-13 02:23 | 7 | 1 | 1,18 | – | nei | ja | ja | – | 1 |  |
| 2026-12-15T08:00Z | 2026-12-15 | 2026-12-15T02:00Z | 12-15 02:19 | 6 | 4 | 1,79 | – | nei | – | – | – | 4 |  |
| 2026-12-15T09:00Z | 2026-12-15 | 2026-12-15T02:00Z | 12-15 02:19 | 7 | 4 | 1,90 | – | nei | – | – | – | 4 |  |
| 2026-12-16T11:00Z | 2026-12-16 | 2026-12-16T02:00Z | 12-16 02:19 | 9 | 4 | 1,93 | – | nei | ja | ja | – | 4 |  |
| 2026-12-16T12:00Z | 2026-12-16 | 2026-12-16T02:00Z | 12-16 02:19 | 10 | 4 | 1,86 | – | nei | ja | ja | – | 4 |  |
| 2026-12-18T10:00Z | 2026-12-18 | 2026-12-18T02:00Z | 12-18 02:19 | 8 | 0 | 0,74 | stormsjo | ja | ja | ja | – | 0 |  |
| 2026-12-18T11:00Z | 2026-12-18 | 2026-12-18T02:00Z | 12-18 02:19 | 9 | 0 | 0,69 | stormsjo | ja | ja | ja | – | 0 |  |

### Flatt eller surfbart per kilde (R2)

Flat-sperra slik koden har den: Hs ved spoten × flat_hs_factor (1,591) under 0,35 m, altså 0,220 m ved spoten, uavrundet. Fasit flatt: høyeste stjerne 0 eller «flatt» i det som ble sagt (0-1 og «ikke surfbart» regnes som surfbart). WW3 før timen: utstedt + 6 t før timen.

| kilde | før timen | med data hentet i ettertid | bom før timen |
|---|---|---|---|
| BarentsWatch | 41 av 50 (82 %) | 44 av 51 (86 %) | 11-21 12, 11-21 13, 11-22 12, 12-09 10, 12-09 11, 12-11 08, 12-11 09, 12-18 10, 12-18 11 |
| GFS | 40 av 50 (80 %) | 40 av 51 (78 %) | 11-21 12, 11-21 13, 11-22 12, 12-09 10, 12-09 11, 12-09 12, 12-11 08, 12-11 09, 12-18 10, 12-18 11 |
| WW3 | 42 av 49 (86 %) | 43 av 51 (84 %) | 11-21 12, 11-21 13, 11-22 12, 12-11 08, 12-11 09, 12-18 10, 12-18 11 |

### Forbehold

- 27.09 («Offshore and big») har ingen stjerner og ingen meter, og teller ikke. 22.11 er bare «minst 1»: ±1 er da alltid et treff.
- Sept/okt-timene er fra git-historikken (inndata uten samlet sjø og vindsjø-del ute, så regelen for lang sjø kan ikke slå til der). 21.-22.11 er fra varselet 21.11 kl. 11Z (22.11 med 25 t ledetid). 2.12 er fra inndata-arkivet kl. 02Z (7-9 t ledetid). 3.-9.12 er fra «varsel»-artifacts med 0-2 t ledetid. 10.-13.12 er fra inndata-arkivet kl. 02Z (5-7 t ledetid, den siste lokale kjøringen med inndata før timen; senere kjøringer finnes bare som artifacts). 10.12, 12.12 og 13.12 har ingen høyde (None): storyene kan ikke måles. 11.12 har 0,5-0,8 m fra bilde (telles for seg) og er merket nordsvell (S74).
- Før timen: 21.11 kl. 11Z er «mangler», fordi varselet kl. 11Z ble lagret kl. 11.08Z og ingen tidligere kjøring er lagret. 21.-22.11 er regnet uten samlet sjø og vindsjø ute (hentet fra Open-Meteo 24.11). Sept/okt og 3.-9.12 med ledetid 0 bruker kjøringen før (ferdig før timen).
- Story 2 fra 10.12 («Wooops») har ukjent klokkeslett og ingen timer, så den teller ikke. Flatehøyden fra bildet (2,0-6,5 m, to målinger som er uenige) står i posten, men er ikke surfehøyde og telles aldri.

## breivikeidet

Fasiten: `data/observasjoner/breivikeidet.json`. Varseltimene: `data/observasjoner/breivikeidet_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 7 av 7 (100 %) timer.
- Stjerner, ±1: 7 av 7 (100 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 4 av 4 (100 %), ±1 4 av 4 (100 %).
- Høyde (der den er sagt): 6 av 6 (100 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 1 av 7 (14 %), ±1 2 av 7 (29 %).
- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): 0.
- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt 7 av 7 (100 %), ±1 7 av 7 (100 %), høyde 6 av 6 (100 %), mangler 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-17 | Hoftehøyt og rent på sandbanken, bratte bølger, middels kraft, vindsti | minst 2 | 0,5-0,9 m | 17.11 08, 09 | 2 2 | 0,79 0,79 | 2/2 | 2/2 | 2/2 | 0 0 |
| 2026-11-22 | «Litt samme som tirsdag. Rene fine bølger. Litt mindre kanskje. Og def | minst 2 | 0,4-0,8 m | 22.11 08, 09, 10 | 2 2 2 | 0,76 0,77 0,76 | 3/3 | 3/3 | 3/3 | 0 0 0 |
| 2026-11-26-08 | Ikke surfbart før 10-10.30 norsk tid pga. lavvann. Høyst 1 poeng, mål  | 0-1 | – | 26.11 08 | 0 | 0,64 | 1/1 | 1/1 | – | 2 |
| 2026-11-26-10 | «Litt dårligere enn de to andre gangene.» «Mellom 1 og 2 stjerner i da | 1-2 | 0,4-0,8 m | 26.11 10 | 2 | 0,60 | 1/1 | 1/1 | 1/1 | 2 |

### Per time

Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid (kjøringen med timemerket, alle felt), der de er ulike.

| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-17T08:00Z | 2026-11-17 | 2026-11-16T18:00Z | 11-16 18:25 | 14 | 2 | 0,79 | – | ja | ja | ja | ja (0,00) | 0 |  |
| 2026-11-17T09:00Z | 2026-11-17 | 2026-11-16T18:00Z | 11-16 18:25 | 15 | 2 | 0,79 | – | ja | ja | ja | ja (0,00) | 0 |  |
| 2026-11-22T08:00Z | 2026-11-22 | 2026-11-21T11:00Z | 11-21 11:08 | 21 | 2 | 0,76 | – | ja | ja | ja | ja (0,00) | 0 |  |
| 2026-11-22T09:00Z | 2026-11-22 | 2026-11-21T11:00Z | 11-21 11:08 | 22 | 2 | 0,77 | – | ja | ja | ja | ja (0,00) | 0 |  |
| 2026-11-22T10:00Z | 2026-11-22 | 2026-11-21T11:00Z | 11-21 11:08 | 23 | 2 | 0,76 | – | ja | ja | ja | ja (0,00) | 0 |  |
| 2026-11-26T08:00Z | 2026-11-26-08 | 2026-11-25T23:00Z | 11-25 23:41 | 9 | 0 | 0,64 | – | ja | ja | ja | – | 2 |  |
| 2026-11-26T10:00Z | 2026-11-26-10 | 2026-11-25T23:00Z | 11-25 23:41 | 11 | 2 | 0,60 | – | ja | ja | ja | ja (0,00) | 2 |  |

### Flatt eller surfbart per kilde (R2)

Flat-sperra slik koden har den: Hs ved spoten × flat_hs_factor (1,000) under 0,35 m, altså 0,350 m ved spoten, uavrundet. Fasit flatt: høyeste stjerne 0 eller «flatt» i det som ble sagt (0-1 og «ikke surfbart» regnes som surfbart). WW3 før timen: utstedt + 6 t før timen.

| kilde | før timen | med data hentet i ettertid | bom før timen |
|---|---|---|---|
| BarentsWatch | 7 av 7 (100 %) | 7 av 7 (100 %) | – |
| GFS | 7 av 7 (100 %) | 7 av 7 (100 %) | – |
| WW3 | 6 av 7 (86 %) | 6 av 7 (86 %) | 11-22 08 |

### Forbehold

- Timene er testenes (34, 36 og 46): publiserte varsler 16.11 kl. 18Z, 21.11 kl. 11Z og 25.11 kl. 23Z, med 9-23 t ledetid. Ingen lagret kjøring er nærmere timen. Høydespennene er de som står i CLAUDE.md.

## farstadsanden

Fasiten: `data/observasjoner/farstadsanden.json`. Varseltimene: `data/observasjoner/farstadsanden_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 0 av 2 (0 %) timer.
- Stjerner, ±1: 1 av 2 (50 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 0 av 2 (0 %), ±1 1 av 2 (50 %).
- Høyde (der den er sagt): 0 av 1 (0 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 0 av 2 (0 %), ±1 0 av 2 (0 %).
- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): 0. Timer der kjøringen med timemerket ikke var ferdig før timen, og en tidligere kjøring er brukt: 1.
- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt 1 av 2 (50 %), ±1 1 av 2 (50 %), høyde 1 av 1 (100 %), mangler 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15 | Store, rene bølger med tydelige linjer som lukker seg i tuber, 6-8 sur | 4-5 | ca. 2,0-3,0 m | 15.10 15 | 3 | 1,10 | 0/1 | 1/1 | 0/1 | 1 |
| 2026-12-21 | «flatt nå. Eller pittelite». Ingen bilde. | 0 | – | 21.12 14 | 2 | 1,61 | 0/1 | 0/1 | – | 2 |

### Per time

Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid (kjøringen med timemerket, alle felt), der de er ulike.

| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15T15:00Z | 2026-10-15 | 2026-10-14T19:00Z (tidligere kjøring) | 10-14 19:00 | 20 | 3 | 1,10 | – | nei | nei | ja | nei (-0,90) | 1 | 4 |
| 2026-12-21T14:00Z | 2026-12-21 | 2026-12-21T11:00Z | 12-21 13:34 | 3 | 2 | 1,61 | – | nei | nei | nei | – | 2 |  |

### Flatt eller surfbart per kilde (R2)

Flat-sperra slik koden har den: Hs ved spoten × flat_hs_factor (1,000) under 0,35 m, altså 0,350 m ved spoten, uavrundet. Fasit flatt: høyeste stjerne 0 eller «flatt» i det som ble sagt (0-1 og «ikke surfbart» regnes som surfbart). WW3 før timen: utstedt + 6 t før timen.

| kilde | før timen | med data hentet i ettertid | bom før timen |
|---|---|---|---|
| BarentsWatch | 1 av 2 (50 %) | 1 av 2 (50 %) | 12-21 14 |
| GFS | 1 av 2 (50 %) | 1 av 2 (50 %) | 12-21 14 |
| WW3 | 1 av 2 (50 %) | 1 av 2 (50 %) | 12-21 14 |

### Fasit-regler

Hver regel er prøvd på alle regeltimene (lyse timer, høyst 24 t ledetid), unntatt timer som har en egen observasjon (observasjonen slår regelen). «Timer» er timene der betingelsen slår til.

| regel | kilde | fasit ★ | prøvd | timer | eksakt | ±1 | app den gang eksakt | app nå ★ (antall) |
|---|---|---|---|---|---|---|---|---|
| nordneset | Theodor på kartet 06.10.2026 (fast observasjon i C | 0-1 | 231 | 39 | 39 av 39 (100 %) | 39 av 39 (100 %) | 39 av 39 (100 %) | 0:39 |
| ↳ grunn «treffer_ikke» | | | | | 25 av 39 (64 %) | | | |
| magnus-bomtur | Magnus, lokal surfer (Molde), 06.10.2026 (local_ru | 0-1 | 231 | 231 | 222 av 231 (96 %) | 224 av 231 (97 %) | 228 av 231 (99 %) | 0:222 2:2 3:4 4:3 |
| magnus-bra | Magnus, lokal surfer (Molde), 06.10.2026 | minst 3 | 231 | 0 | – | – | – | – |

Bom mot regelen «magnus-bomtur» (9 timer):

| time (UTC) | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | svell ute ° | tidevann | energi kJ | vind | yr m | ±1 | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15T10:00Z | 2026-10-14T19:00Z | 15 | 3 | 1,20 | – | 287 | høy | 28361 | side | 3,4 | nei | 1 |
| 2026-10-15T11:00Z | 2026-10-14T19:00Z | 16 | 4 | 1,35 | – | 293 | høy | 26196 | side | 4,1 | nei | 0 |
| 2026-10-15T12:00Z | 2026-10-14T19:00Z | 17 | 4 | 1,47 | – | 294 | høy | 24324 | side | 4,6 | nei | 1 |
| 2026-10-15T13:00Z | 2026-10-14T19:00Z | 18 | 4 | 1,31 | – | 294 | høy | 22839 | side | 5,0 | nei | 1 |
| 2026-10-15T14:00Z | 2026-10-14T19:00Z | 19 | 3 | 1,19 | – | 293 | høy | 20820 | side | 5,2 | nei | 1 |
| 2026-10-15T16:00Z | 2026-10-14T19:00Z | 21 | 3 | 1,08 | – | 291 | lav | 18076 | side | 5,3 | nei | 1 |
| 2026-11-28T12:00Z | 2026-11-28T11:00Z | 1 | 3 | 1,09 | – | 284 | høy | 3026 | offshore | 2,4 | nei | 3 |
| 2026-11-28T13:00Z | 2026-11-28T11:00Z | 2 | 2 | 1,09 | – | 284 | høy | 2871 | offshore | 2,4 | ja | 2 |
| 2026-11-28T14:00Z | 2026-11-28T11:00Z | 3 | 2 | 1,09 | – | 285 | høy | 2704 | offshore | 2,4 | ja | 2 |

### Forbehold

- 15.10 kl. 15Z (17:20-17:50 norsk tid) er fra kjøringen 15.10 kl. 15Z med det nye BarentsWatch-punktet (test 27).
- Regeltimene: git-historikken 05.-14.10 (det gamle punktet i brytesonen), inndata-arkivet og «varsel»-artifacts 25.11-9.12. Alle lyse timer med høyst 24 t ledetid. Magnus sine regler er lest som «bomtur» = 0-1 og «bra» = minst 3 stjerner.
- Før timen: kjøringen 15.10 kl. 15Z ble lagret 15.54Z, etter observasjonen (15.20-15.50Z). Siste kjøring ferdig før timen er 14.10 kl. 19Z (git-historikken, det gamle BarentsWatch-punktet, 20 t ledetid), og den gir 3 stjerner mot 4-5. Regeltimene med ledetid 0 bruker kjøringen før, innenfor 24 t.

## grotfjord

Fasiten: `data/observasjoner/grotfjord.json`. Varseltimene: `data/observasjoner/grotfjord_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 5 av 6 (83 %) timer.
- Stjerner, ±1: 5 av 6 (83 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 2 av 3 (67 %), ±1 2 av 3 (67 %).
- Høyde (der den er sagt): 5 av 6 (83 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 5 av 6 (83 %), ±1 5 av 6 (83 %).
- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): 0. Rekonstruerte timer (vist, ikke telt): 1. Timer der kjøringen med timemerket ikke var ferdig før timen, og en tidligere kjøring er brukt: 5.
- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt 5 av 6 (83 %), ±1 5 av 6 (83 %), høyde 5 av 6 (83 %), mangler 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-24 | Helt flatt. met.no 1,9 m, BarentsWatch 0,3 m, Windy 1,7 m fra ca. 267  | 0 | 0,0 m | 24.09 09, 12 | 0r 3 | 0,10 1,59 | 0/1 | 0/1 | 0/1 | 2 |
| 2026-09-25 | Helt flatt, svell ute fra ca. 313 grader (3 grader utenfor vinduet). | 0 | 0,0 m | 25.09 10, 12 | 0 0 | 0,00 0,00 | 2/2 | 2/2 | 2/2 | 0 0 |
| 2026-09-26 | Helt flatt. | 0 | 0,0 m | 26.09 10, 12, 15 | 0 0 0 | 0,00 0,00 0,00 | 3/3 | 3/3 | 3/3 | 0 0 0 |

### Per time

Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid (kjøringen med timemerket, alle felt), der de er ulike.

| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-24T09:00Z | 2026-09-24 | rekonstruert (ikke telt) | – | – | 0 | 0,10 | flat | ja | ja | ja | nei (0,10) | – |  |
| 2026-09-24T12:00Z | 2026-09-24 | 2026-09-24T11:00Z (tidligere kjøring) | 09-24 11:43 | 1 | 3 | 1,59 | – | nei | nei | nei | nei (1,59) | 2 |  |
| 2026-09-25T10:00Z | 2026-09-25 | 2026-09-25T09:00Z | 09-25 09:35 | 1 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-09-25T12:00Z | 2026-09-25 | 2026-09-25T09:00Z (tidligere kjøring) | 09-25 09:35 | 3 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-09-26T10:00Z | 2026-09-26 | 2026-09-26T06:00Z (tidligere kjøring) | 09-26 06:41 | 4 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-09-26T12:00Z | 2026-09-26 | 2026-09-26T10:00Z (tidligere kjøring) | 09-26 11:01 | 2 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |  |
| 2026-09-26T15:00Z | 2026-09-26 | 2026-09-26T12:00Z (tidligere kjøring) | 09-26 12:41 | 3 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |  |

### Flatt eller surfbart per kilde (R2)

Flat-sperra slik koden har den: Hs ved spoten × flat_hs_factor (1,000) under 0,35 m, altså 0,350 m ved spoten, uavrundet. Fasit flatt: høyeste stjerne 0 eller «flatt» i det som ble sagt (0-1 og «ikke surfbart» regnes som surfbart). WW3 før timen: utstedt + 6 t før timen.

| kilde | før timen | med data hentet i ettertid | bom før timen |
|---|---|---|---|
| BarentsWatch | 5 av 5 (100 %) | 5 av 5 (100 %) | – |
| GFS | 5 av 6 (83 %) | 5 av 6 (83 %) | 09-24 12 |
| WW3 | 6 av 6 (100 %) | 6 av 6 (100 %) | – |

### Forbehold

- Klokkeslettene er ikke sagt; timene er de testene og kildesammenligningen i STATUS.md bruker. «Helt flatt» er 0 stjerner og 0 m.
- 24.09 kl. 09Z er testens rekonstruksjon fra Windy (første kjøring er kl. 11Z): vist, men ikke telt.
- Timene er fra git-historikken (0-1 t ledetid). Kjøringer før 27.09 kl. 12Z har fått bw_dir + 180.
- Før timen: fem timer med ledetid 0 bruker kjøringen før (ferdig 35-61 min inn i timen). Stjernene er de samme.

## lenangsoyra

Fasiten: `data/observasjoner/lenangsoyra.json`. Varseltimene: `data/observasjoner/lenangsoyra_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 2 av 2 (100 %) timer.
- Stjerner, ±1: 2 av 2 (100 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 1 av 1 (100 %), ±1 1 av 1 (100 %).
- Høyde (der den er sagt): – timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 2 av 2 (100 %), ±1 2 av 2 (100 %).
- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): 0. Timer der kjøringen med timemerket ikke var ferdig før timen, og en tidligere kjøring er brukt: 2.
- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt 2 av 2 (100 %), ±1 2 av 2 (100 %), høyde –, mangler 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26 | Ikke surfbart. Mest vindsjø, bølgene i Ullsfjorden kom fra vest. | 0-1 | – | 26.09 10, 12 | 0 0 | 0,00 0,00 | 2/2 | 2/2 | – | 0 0 |

### Per time

Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid (kjøringen med timemerket, alle felt), der de er ulike.

| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26T10:00Z | 2026-09-26 | 2026-09-26T06:00Z (tidligere kjøring) | 09-26 06:41 | 4 | 0 | 0,00 | flat | nei | ja | ja | – | 0 |  |
| 2026-09-26T12:00Z | 2026-09-26 | 2026-09-26T10:00Z (tidligere kjøring) | 09-26 11:01 | 2 | 0 | 0,00 | flat | nei | ja | ja | – | 0 |  |

### Flatt eller surfbart per kilde (R2)

Flat-sperra slik koden har den: Hs ved spoten × flat_hs_factor (1,000) under 0,35 m, altså 0,350 m ved spoten, uavrundet. Fasit flatt: høyeste stjerne 0 eller «flatt» i det som ble sagt (0-1 og «ikke surfbart» regnes som surfbart). WW3 før timen: utstedt + 6 t før timen.

| kilde | før timen | med data hentet i ettertid | bom før timen |
|---|---|---|---|
| BarentsWatch | 0 av 2 (0 %) | 0 av 2 (0 %) | 09-26 10, 09-26 12 |
| GFS | 0 av 2 (0 %) | 0 av 2 (0 %) | 09-26 10, 09-26 12 |
| WW3 | 0 av 2 (0 %) | 0 av 2 (0 %) | 09-26 10, 09-26 12 |

### Forbehold

- Klokkeslettet er ikke sagt; timene er de STATUS.md bruker. «Ikke surfbart» er 0-1 stjerner. Timene er fra git-historikken.
- R2: «ikke surfbart» med 0-1 stjerner regnes som surfbart i R2-definisjonen (høyeste stjerne 0 eller «flatt»), så alle kildene står med bom her. Det er definisjonen, ikke kildene.
- Før timen: kjøringene kl. 10Z og 12Z ble ferdige 11.01Z og 12.41Z, så timene bruker kjøringene kl. 06Z og 10Z.

## russelv

Fasiten: `data/observasjoner/russelv.json`. Varseltimene: `data/observasjoner/russelv_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): – timer.
- Stjerner, ±1: – timer.
- Per observasjon (minst halvparten av timene treffer): eksakt –, ±1 –.
- Høyde (der den er sagt): – timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt –, ±1 –.
- Timer uten lagret kjøring som var ferdig før timen (mangler, ikke telt): 3.
- **Med data hentet i ettertid** (timemerket <= timen og alle felt, som før 13.12): eksakt 1 av 1 (100 %), ±1 1 av 1 (100 %), høyde 1 av 1 (100 %), mangler 2.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-16 | Surfbart, rene sett rundt 1 m, fralandsvind (ca. 106 grader). Skal gi  | 1-2 | ca. 1,0 m | 16.11 09, 10, 11 | mangler mangler mangler | – | – | – | – | – |

### Per time

Kjøringen er den siste som var ferdig før timen startet. «Ettertid ★» er stjernene med data hentet i ettertid (kjøringen med timemerket, alle felt), der de er ulike.

| time (UTC) | obs | kjøring | ferdig (UTC) | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ | ettertid ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-16T09:00Z | 2026-11-16 | mangler | – | – | – | – | – | – | – | – | – | – | mangler |
| 2026-11-16T10:00Z | 2026-11-16 | mangler | – | – | – | – | – | – | – | – | – | – | mangler |
| 2026-11-16T11:00Z | 2026-11-16 | mangler | – | – | – | – | – | – | – | – | – | – | 1 |

### Forbehold

- Observert kl. 09-10Z, men første lagrede kjøring er 16.11 kl. 11Z (publisert varsel). Kl. 11Z er med, som i test 31.
- Stjernene 1-2 er målet i svar.md. «Sett rundt 1 m» er målt mot surfehøyden (ca., ± toleransen).
- Før timen: varselet kl. 11Z ble lagret 11.25Z, og ingen tidligere kjøring er lagret lokalt. Alle tre timene er da «mangler».

## Felles forbehold

- Høyden måles mot appens surfehøyde (Komar og Gaughan × surf_factor), ikke mot settene.
- Loggene fra det private repoet er ikke med lokalt, så surf_factor er prior eller standard, som i testlaben.
- En time uten lagret kjøring som var ferdig før timen er «mangler» og telles verken som treff eller bom (aldri 0).
- WW3 (R2): fila for utstedelsen T regnes som ferdig T + 6 t. I `data/ww3/runs` kom den tidligst T + 5 t 20 min.
- Ferdig-tidene er commit-tiden (git-historikken, inndata-arkivet, `data/forecast_archive`) eller tiden artifacten ble laget. Commit-tiden kan ligge litt etter at kjøringen var ferdig, så regelen er heller for streng enn for slapp.
