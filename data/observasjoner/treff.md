# Treffrapport: dagens app mot fasiten, alle spots

Laget av `fetcher/treffrapport.py`. Fasiten: `data/observasjoner/<spot>.json`. Varseltimene: `data/observasjoner/<spot>_timer.json` (siste lagrede kjøring før timen), ratet med dagens kode (`rating.rate()` og `backtest.prepare_spot()`). Dette er en rapport, ikke en test.

## Totalt

| spot | obs. | timer | eksakt | ±1 | per obs. eksakt | per obs. ±1 | høyde | den gang eksakt | den gang ±1 | mangler | regeltreff (sum over regler) | regel eksakt | regel ±1 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| unstad | 13 | 41 | 26/41 | 37/41 | 9/13 | 12/13 | 6/13 | 6/41 | 18/41 | 1 | – | – | – |
| breivikeidet | 4 | 7 | 7/7 | 7/7 | 4/4 | 4/4 | 6/6 | 1/7 | 2/7 | 0 | – | – | – |
| farstadsanden | 1 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | – | – | 0 | 273 | 263/273 | 265/273 |
| grotfjord | 3 | 6 | 5/6 | 5/6 | 2/3 | 2/3 | 5/6 | 5/6 | 5/6 | 0 | – | – | – |
| lenangsoyra | 1 | 2 | 2/2 | 2/2 | 1/1 | 1/1 | – | 2/2 | 2/2 | 0 | – | – | – |
| russelv | 1 | 1 | 1/1 | 1/1 | 1/1 | 1/1 | 1/1 | 0/1 | 1/1 | 2 | – | – | – |
| **alle** | 23 | 58 | 42/58 | 53/58 | 18/23 | 21/23 | 19/27 | 14/57 | 28/57 | 3 | 273 | 263/273 | 265/273 |

Prosentene står i seksjonene. «Per obs.»: en observasjon treffer når minst halvparten av timene treffer. Regeltimene (Farstadsanden) er Magnus sine regler og Nordneset, prøvd på alle lyse timer; de telles for seg, ikke i «timer».

## unstad

Fasiten: `data/observasjoner/unstad.json`. Varseltimene: `data/observasjoner/unstad_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 26 av 41 (63 %) timer.
- Stjerner, ±1: 37 av 41 (90 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 9 av 13 (69 %), ±1 12 av 13 (92 %).
- Høyde (der den er sagt): 6 av 13 (46 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 6 av 41 (15 %), ±1 18 av 41 (44 %).
- Timer uten lagret kjøring (mangler, ikke telt): 1.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26 | Over hodet, sett nær dobbelt over hodet, tønner, fralands. 4 stjerner  | 4 | ca. 2,4 m | 26.09 12, 13 | 4 4 | 2,45 2,43 | 2/2 | 2/2 | 2/2 | 3 3 |
| 2026-09-27 | «Update! Offshore and big» | – | – | 27.09 06, 07, 08 | 3 3 3 | 1,48 1,35 1,26 | – | – | – | 1 0 0 |
| 2026-09-28-morgen | «Decent morning». Rene linjer, brysthøyt til hodehøyt, ca. 3 stjerner. | 3 | 1,3-1,8 m | 28.09 05, 06, 07, 08 | 3 3 3 3 | 1,45 1,50 1,42 1,40 | 4/4 | 4/4 | 4/4 | 1 0 0 0 |
| 2026-10-03 | «Safe to say it's firing». Lange, rene linjer, fralands-sprøyt, 4-5 st | 4-5 | – | 03.10 09, 10, 11, 12 | 3 3 3 3 | 1,23 1,24 1,26 1,23 | 0/4 | 4/4 | – | 1 1 1 1 |
| 2026-10-05 | Over hodet. «5/10 var jo veldig bra.. Eller ihvertfall 4 på størrelse? | 4-5 | ca. 2,4 m | 05.10 07, 08, 09, 10 | 1 2 2 2 | 1,01 1,03 0,99 1,13 | 0/4 | 0/4 | 0/4 | 0 0 0 0 |
| 2026-11-21 | Litt under hodehøyt og rent. | 3 | 1,3-1,8 m | 21.11 11, 12, 13 | 3 2 3 | 1,15 1,02 1,14 | 2/3 | 3/3 | 0/3 | 0 0 0 |
| 2026-11-22 | Surfbart, linjer over hele bukta, minst én surfer. | minst 1 | – | 22.11 12, 13 | 0 mangler | 0,00 | 0/1 | 1/1 | – | 0 |
| 2026-12-02 | «Ikke ekstremt bra». Theodor: 3 var riktig. | 3 | – | 02.12 09, 10, 11 | 3 3 3 | 1,73 1,78 1,28 | 3/3 | 3/3 | – | 3 3 3 |
| 2026-12-03 | «Ganske blåst ut og ødelagt.» | 0-1 | – | 03.12 08, 09, 10, 11, 12, 13 | 0 1 1 1 2 2 | 1,17 1,16 1,03 2,33 2,00 1,63 | 4/6 | 6/6 | – | 1 3 3 3 3 3 |
| 2026-12-05 | Blåst ut. | 0-1 | – | 05.12 08, 09, 10, 11, 12, 13 | 1 1 1 1 1 1 | 1,16 1,17 1,17 1,18 1,18 1,16 | 6/6 | 6/6 | – | 2 2 2 3 3 2 |
| 2026-12-06 | «Unstad i dag er blåst ut og ødelagt.» Hvitt, uryddig vann, ingen linj | 0-1 | – | 06.12 08, 09 | 0 0 | 1,17 1,64 | 2/2 | 2/2 | – | 2 3 |
| 2026-12-07 | Blåst ut. | 0-1 | – | 07.12 10, 11 | 0 0 | 0,98 0,93 | 2/2 | 2/2 | – | 0 2 |
| 2026-12-09 | Ganske greit, rene linjer som lukker seg. Theodor: 1 stjerne kl. 10-12 | 1 | – | 09.12 10, 11, 12 | 0 0 0 | 0,00 0,00 0,64 | 0/3 | 3/3 | – | 0 0 0 |
| ref-surfline-2026-12-09 (modell, aldri fasit) | «Poor» | – | 1,2-1,8 m | 09.12 14 | 0 | 0,00 | – | – | 0/1 | 0 |
| 2026-12-10 | «Update, it's coocking». Lang, ren linje, ingen skumtopper (fralands), | 3 | – | 10.12 09 | 3 | 1,24 | 1/1 | 1/1 | – | 3 |

### Per time

| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26T12:00Z | 2026-09-26 | 2026-09-26T12:00Z | 0 | 4 | 2,45 | – | nei | ja | ja | ja (0,05) | 3 |
| 2026-09-26T13:00Z | 2026-09-26 | 2026-09-26T12:00Z | 1 | 4 | 2,43 | – | nei | ja | ja | ja (0,03) | 3 |
| 2026-09-27T06:00Z | 2026-09-27 | 2026-09-27T06:00Z | 0 | 3 | 1,48 | – | nei | – | – | – | 1 |
| 2026-09-27T07:00Z | 2026-09-27 | 2026-09-27T06:00Z | 1 | 3 | 1,35 | – | nei | – | – | – | 0 |
| 2026-09-27T08:00Z | 2026-09-27 | 2026-09-27T06:00Z | 2 | 3 | 1,26 | – | nei | – | – | – | 0 |
| 2026-09-28T05:00Z | 2026-09-28-morgen | 2026-09-28T03:00Z | 2 | 3 | 1,45 | – | nei | ja | ja | ja (0,00) | 1 |
| 2026-09-28T06:00Z | 2026-09-28-morgen | 2026-09-28T06:00Z | 0 | 3 | 1,50 | – | nei | ja | ja | ja (0,00) | 0 |
| 2026-09-28T07:00Z | 2026-09-28-morgen | 2026-09-28T06:00Z | 1 | 3 | 1,42 | – | nei | ja | ja | ja (0,00) | 0 |
| 2026-09-28T08:00Z | 2026-09-28-morgen | 2026-09-28T06:00Z | 2 | 3 | 1,40 | – | nei | ja | ja | ja (0,00) | 0 |
| 2026-10-03T09:00Z | 2026-10-03 | 2026-10-03T09:00Z | 0 | 3 | 1,23 | – | nei | nei | ja | – | 1 |
| 2026-10-03T10:00Z | 2026-10-03 | 2026-10-03T09:00Z | 1 | 3 | 1,24 | – | nei | nei | ja | – | 1 |
| 2026-10-03T11:00Z | 2026-10-03 | 2026-10-03T09:00Z | 2 | 3 | 1,26 | – | nei | nei | ja | – | 1 |
| 2026-10-03T12:00Z | 2026-10-03 | 2026-10-03T09:00Z | 3 | 3 | 1,23 | – | nei | nei | ja | – | 1 |
| 2026-10-05T07:00Z | 2026-10-05 | 2026-10-05T06:00Z | 1 | 1 | 1,01 | – | ja | nei | nei | nei (-1,39) | 0 |
| 2026-10-05T08:00Z | 2026-10-05 | 2026-10-05T06:00Z | 2 | 2 | 1,03 | – | nei | nei | nei | nei (-1,37) | 0 |
| 2026-10-05T09:00Z | 2026-10-05 | 2026-10-05T09:00Z | 0 | 2 | 0,99 | – | nei | nei | nei | nei (-1,41) | 0 |
| 2026-10-05T10:00Z | 2026-10-05 | 2026-10-05T09:00Z | 1 | 2 | 1,13 | – | nei | nei | nei | nei (-1,27) | 0 |
| 2026-11-21T11:00Z | 2026-11-21 | 2026-11-21T11:00Z | 0 | 3 | 1,15 | – | ja | ja | ja | nei (-0,15) | 0 |
| 2026-11-21T12:00Z | 2026-11-21 | 2026-11-21T11:00Z | 1 | 2 | 1,02 | – | ja | nei | ja | nei (-0,28) | 0 |
| 2026-11-21T13:00Z | 2026-11-21 | 2026-11-21T11:00Z | 2 | 3 | 1,14 | – | ja | ja | ja | nei (-0,16) | 0 |
| 2026-11-22T12:00Z | 2026-11-22 | 2026-11-21T11:00Z | 25 | 0 | 0,00 | blown_out | ja | nei | ja | – | 0 |
| 2026-11-22T13:00Z | 2026-11-22 | mangler | – | – | – | – | – | – | – | – | – |
| 2026-12-02T09:00Z | 2026-12-02 | 2026-12-02T02:00Z | 7 | 3 | 1,73 | – | ja | ja | ja | – | 3 |
| 2026-12-02T10:00Z | 2026-12-02 | 2026-12-02T02:00Z | 8 | 3 | 1,78 | – | ja | ja | ja | – | 3 |
| 2026-12-02T11:00Z | 2026-12-02 | 2026-12-02T02:00Z | 9 | 3 | 1,28 | – | nei | ja | ja | – | 3 |
| 2026-12-03T08:00Z | 2026-12-03 | 2026-12-03T08:00Z | 0 | 0 | 1,17 | blown_out | ja | ja | ja | – | 1 |
| 2026-12-03T09:00Z | 2026-12-03 | 2026-12-03T08:00Z | 1 | 1 | 1,16 | stormsjo | ja | ja | ja | – | 3 |
| 2026-12-03T10:00Z | 2026-12-03 | 2026-12-03T08:00Z | 2 | 1 | 1,03 | stormsjo | ja | ja | ja | – | 3 |
| 2026-12-03T11:00Z | 2026-12-03 | 2026-12-03T11:00Z | 0 | 1 | 2,33 | blown_out | ja | ja | ja | – | 3 |
| 2026-12-03T12:00Z | 2026-12-03 | 2026-12-03T11:00Z | 1 | 2 | 2,00 | – | ja | nei | ja | – | 3 |
| 2026-12-03T13:00Z | 2026-12-03 | 2026-12-03T11:00Z | 2 | 2 | 1,63 | – | nei | nei | ja | – | 3 |
| 2026-12-05T08:00Z | 2026-12-05 | 2026-12-05T08:00Z | 0 | 1 | 1,16 | stormsjo | ja | ja | ja | – | 2 |
| 2026-12-05T09:00Z | 2026-12-05 | 2026-12-05T08:00Z | 1 | 1 | 1,17 | stormsjo | ja | ja | ja | – | 2 |
| 2026-12-05T10:00Z | 2026-12-05 | 2026-12-05T08:00Z | 2 | 1 | 1,17 | stormsjo | ja | ja | ja | – | 2 |
| 2026-12-05T11:00Z | 2026-12-05 | 2026-12-05T11:00Z | 0 | 1 | 1,18 | stormsjo | ja | ja | ja | – | 3 |
| 2026-12-05T12:00Z | 2026-12-05 | 2026-12-05T11:00Z | 1 | 1 | 1,18 | stormsjo | ja | ja | ja | – | 3 |
| 2026-12-05T13:00Z | 2026-12-05 | 2026-12-05T11:00Z | 2 | 1 | 1,16 | stormsjo | ja | ja | ja | – | 2 |
| 2026-12-06T08:00Z | 2026-12-06 | 2026-12-06T08:00Z | 0 | 0 | 1,17 | blown_out | ja | ja | ja | – | 2 |
| 2026-12-06T09:00Z | 2026-12-06 | 2026-12-06T08:00Z | 1 | 0 | 1,64 | blown_out | ja | ja | ja | – | 3 |
| 2026-12-07T10:00Z | 2026-12-07 | 2026-12-07T08:00Z | 2 | 0 | 0,98 | blown_out | ja | ja | ja | – | 0 |
| 2026-12-07T11:00Z | 2026-12-07 | 2026-12-07T11:00Z | 0 | 0 | 0,93 | blown_out | ja | ja | ja | – | 2 |
| 2026-12-09T10:00Z | 2026-12-09 | 2026-12-09T09:00Z | 1 | 0 | 0,00 | blown_out | ja | nei | ja | – | 0 |
| 2026-12-09T11:00Z | 2026-12-09 | 2026-12-09T11:00Z | 0 | 0 | 0,00 | blown_out | ja | nei | ja | – | 0 |
| 2026-12-09T12:00Z | 2026-12-09 | 2026-12-09T11:00Z | 1 | 0 | 0,64 | stormsjo | ja | nei | ja | – | 0 |
| 2026-12-09T14:00Z | ref-surfline-2026-12-09 | 2026-12-09T14:00Z | 0 | 0 | 0,00 | blown_out | ja | – | – | nei (-1,20) | 0 |
| 2026-12-10T09:00Z | 2026-12-10 | 2026-12-10T02:00Z | 7 | 3 | 1,24 | – | nei | ja | ja | – | 3 |

### Forbehold

- 27.09 («Offshore and big») har ingen stjerner og ingen meter, og teller ikke. 22.11 er bare «minst 1»: ±1 er da alltid et treff.
- Sept/okt-timene er fra git-historikken (inndata uten samlet sjø og vindsjø-del ute, så regelen for lang sjø kan ikke slå til der). 21.-22.11 er fra varselet 21.11 kl. 11Z (22.11 med 25 t ledetid). 2.12 er fra inndata-arkivet kl. 02Z (7-9 t ledetid). 3.-9.12 er fra «varsel»-artifacts med 0-2 t ledetid. 10.12 kl. 09Z er fra inndata-arkivet kl. 02Z (7 t ledetid, den siste lagrede kjøringen med inndata før timen). 10.12 har ingen høyde (None): storyen kan ikke måles.

## breivikeidet

Fasiten: `data/observasjoner/breivikeidet.json`. Varseltimene: `data/observasjoner/breivikeidet_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 7 av 7 (100 %) timer.
- Stjerner, ±1: 7 av 7 (100 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 4 av 4 (100 %), ±1 4 av 4 (100 %).
- Høyde (der den er sagt): 6 av 6 (100 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 1 av 7 (14 %), ±1 2 av 7 (29 %).
- Timer uten lagret kjøring (mangler, ikke telt): 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-17 | Hoftehøyt og rent på sandbanken, bratte bølger, middels kraft, vindsti | minst 2 | 0,5-0,9 m | 17.11 08, 09 | 2 2 | 0,79 0,79 | 2/2 | 2/2 | 2/2 | 0 0 |
| 2026-11-22 | «Litt samme som tirsdag. Rene fine bølger. Litt mindre kanskje. Og def | minst 2 | 0,4-0,8 m | 22.11 08, 09, 10 | 2 2 2 | 0,76 0,77 0,76 | 3/3 | 3/3 | 3/3 | 0 0 0 |
| 2026-11-26-08 | Ikke surfbart før 10-10.30 norsk tid pga. lavvann. Høyst 1 poeng, mål  | 0-1 | – | 26.11 08 | 0 | 0,64 | 1/1 | 1/1 | – | 2 |
| 2026-11-26-10 | «Litt dårligere enn de to andre gangene.» «Mellom 1 og 2 stjerner i da | 1-2 | 0,4-0,8 m | 26.11 10 | 2 | 0,60 | 1/1 | 1/1 | 1/1 | 2 |

### Per time

| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-17T08:00Z | 2026-11-17 | 2026-11-16T18:00Z | 14 | 2 | 0,79 | – | ja | ja | ja | ja (0,00) | 0 |
| 2026-11-17T09:00Z | 2026-11-17 | 2026-11-16T18:00Z | 15 | 2 | 0,79 | – | ja | ja | ja | ja (0,00) | 0 |
| 2026-11-22T08:00Z | 2026-11-22 | 2026-11-21T11:00Z | 21 | 2 | 0,76 | – | ja | ja | ja | ja (0,00) | 0 |
| 2026-11-22T09:00Z | 2026-11-22 | 2026-11-21T11:00Z | 22 | 2 | 0,77 | – | ja | ja | ja | ja (0,00) | 0 |
| 2026-11-22T10:00Z | 2026-11-22 | 2026-11-21T11:00Z | 23 | 2 | 0,76 | – | ja | ja | ja | ja (0,00) | 0 |
| 2026-11-26T08:00Z | 2026-11-26-08 | 2026-11-25T23:00Z | 9 | 0 | 0,64 | – | ja | ja | ja | – | 2 |
| 2026-11-26T10:00Z | 2026-11-26-10 | 2026-11-25T23:00Z | 11 | 2 | 0,60 | – | ja | ja | ja | ja (0,00) | 2 |

### Forbehold

- Timene er testenes (34, 36 og 46): publiserte varsler 16.11 kl. 18Z, 21.11 kl. 11Z og 25.11 kl. 23Z, med 9-23 t ledetid. Ingen lagret kjøring er nærmere timen. Høydespennene er de som står i CLAUDE.md.

## farstadsanden

Fasiten: `data/observasjoner/farstadsanden.json`. Varseltimene: `data/observasjoner/farstadsanden_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 1 av 1 (100 %) timer.
- Stjerner, ±1: 1 av 1 (100 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 1 av 1 (100 %), ±1 1 av 1 (100 %).
- Høyde (der den er sagt): 1 av 1 (100 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt –, ±1 –.
- Timer uten lagret kjøring (mangler, ikke telt): 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15 | Store, rene bølger med tydelige linjer som lukker seg i tuber, 6-8 sur | 4-5 | ca. 2,0-3,0 m | 15.10 15 | 4 | 2,53 | 1/1 | 1/1 | 1/1 | – |

### Per time

| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15T15:00Z | 2026-10-15 | 2026-10-15T15:00Z | 0 | 4 | 2,53 | – | nei | ja | ja | ja (0,00) | – |

### Fasit-regler

Hver regel er prøvd på alle regeltimene (lyse timer, høyst 24 t ledetid), unntatt timer som har en egen observasjon (observasjonen slår regelen). «Timer» er timene der betingelsen slår til.

| regel | kilde | fasit ★ | prøvd | timer | eksakt | ±1 | app den gang eksakt | app nå ★ (antall) |
|---|---|---|---|---|---|---|---|---|
| nordneset | Theodor på kartet 06.10.2026 (fast observasjon i C | 0-1 | 234 | 39 | 39 av 39 (100 %) | 39 av 39 (100 %) | 39 av 39 (100 %) | 0:39 |
| ↳ grunn «treffer_ikke» | | | | | 26 av 39 (67 %) | | | |
| magnus-bomtur | Magnus, lokal surfer (Molde), 06.10.2026 (local_ru | 0-1 | 234 | 234 | 224 av 234 (96 %) | 226 av 234 (97 %) | 230 av 234 (98 %) | 0:224 2:2 3:5 4:3 |
| magnus-bra | Magnus, lokal surfer (Molde), 06.10.2026 | minst 3 | 234 | 0 | – | – | – | – |

Bom mot regelen «magnus-bomtur» (10 timer):

| time (UTC) | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | svell ute ° | tidevann | energi kJ | vind | yr m | ±1 | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-15T10:00Z | 2026-10-14T19:00Z | 15 | 3 | 1,20 | – | 287 | høy | 28361 | side | 3,4 | nei | 1 |
| 2026-10-15T11:00Z | 2026-10-14T19:00Z | 16 | 4 | 1,35 | – | 293 | høy | 26196 | side | 4,1 | nei | 0 |
| 2026-10-15T12:00Z | 2026-10-14T19:00Z | 17 | 4 | 1,47 | – | 294 | høy | 24324 | side | 4,6 | nei | 1 |
| 2026-10-15T13:00Z | 2026-10-14T19:00Z | 18 | 4 | 1,31 | – | 294 | høy | 22839 | side | 5,0 | nei | 1 |
| 2026-10-15T14:00Z | 2026-10-14T19:00Z | 19 | 3 | 1,19 | – | 293 | høy | 20820 | side | 5,2 | nei | 1 |
| 2026-10-15T16:00Z | 2026-10-14T19:00Z | 21 | 3 | 1,08 | – | 291 | lav | 18076 | side | 5,3 | nei | 1 |
| 2026-11-28T11:00Z | 2026-11-28T11:00Z | 0 | 3 | 1,04 | – | 284 | høy | 3167 | offshore | 2,4 | nei | 3 |
| 2026-11-28T12:00Z | 2026-11-28T11:00Z | 1 | 3 | 1,09 | – | 284 | høy | 3026 | offshore | 2,4 | nei | 3 |
| 2026-11-28T13:00Z | 2026-11-28T11:00Z | 2 | 2 | 1,09 | – | 284 | høy | 2871 | offshore | 2,4 | ja | 2 |
| 2026-11-28T14:00Z | 2026-11-28T11:00Z | 3 | 2 | 1,09 | – | 285 | høy | 2704 | offshore | 2,4 | ja | 2 |

### Forbehold

- 15.10 kl. 15Z (17:20-17:50 norsk tid) er fra kjøringen 15.10 kl. 15Z med det nye BarentsWatch-punktet (test 27).
- Regeltimene: git-historikken 05.-14.10 (det gamle punktet i brytesonen), inndata-arkivet og «varsel»-artifacts 25.11-9.12. Alle lyse timer med høyst 24 t ledetid. Magnus sine regler er lest som «bomtur» = 0-1 og «bra» = minst 3 stjerner.

## grotfjord

Fasiten: `data/observasjoner/grotfjord.json`. Varseltimene: `data/observasjoner/grotfjord_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 5 av 6 (83 %) timer.
- Stjerner, ±1: 5 av 6 (83 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 2 av 3 (67 %), ±1 2 av 3 (67 %).
- Høyde (der den er sagt): 5 av 6 (83 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 5 av 6 (83 %), ±1 5 av 6 (83 %).
- Timer uten lagret kjøring (mangler, ikke telt): 0. Rekonstruerte timer (vist, ikke telt): 1.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-24 | Helt flatt. met.no 1,9 m, BarentsWatch 0,3 m, Windy 1,7 m fra ca. 267  | 0 | 0,0 m | 24.09 09, 12 | 0r 3 | 0,10 1,60 | 0/1 | 0/1 | 0/1 | 2 |
| 2026-09-25 | Helt flatt, svell ute fra ca. 313 grader (3 grader utenfor vinduet). | 0 | 0,0 m | 25.09 10, 12 | 0 0 | 0,00 0,00 | 2/2 | 2/2 | 2/2 | 0 0 |
| 2026-09-26 | Helt flatt. | 0 | 0,0 m | 26.09 10, 12, 15 | 0 0 0 | 0,00 0,00 0,00 | 3/3 | 3/3 | 3/3 | 0 0 0 |

### Per time

| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-24T09:00Z | 2026-09-24 | rekonstruert (ikke telt) | – | 0 | 0,10 | flat | ja | ja | ja | nei (0,10) | – |
| 2026-09-24T12:00Z | 2026-09-24 | 2026-09-24T12:00Z | 0 | 3 | 1,60 | – | nei | nei | nei | nei (1,60) | 2 |
| 2026-09-25T10:00Z | 2026-09-25 | 2026-09-25T09:00Z | 1 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |
| 2026-09-25T12:00Z | 2026-09-25 | 2026-09-25T12:00Z | 0 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |
| 2026-09-26T10:00Z | 2026-09-26 | 2026-09-26T10:00Z | 0 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |
| 2026-09-26T12:00Z | 2026-09-26 | 2026-09-26T12:00Z | 0 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |
| 2026-09-26T15:00Z | 2026-09-26 | 2026-09-26T15:00Z | 0 | 0 | 0,00 | flat | nei | ja | ja | ja (0,00) | 0 |

### Forbehold

- Klokkeslettene er ikke sagt; timene er de testene og kildesammenligningen i STATUS.md bruker. «Helt flatt» er 0 stjerner og 0 m.
- 24.09 kl. 09Z er testens rekonstruksjon fra Windy (første kjøring er kl. 11Z): vist, men ikke telt.
- Timene er fra git-historikken (0-1 t ledetid). Kjøringer før 27.09 kl. 12Z har fått bw_dir + 180.

## lenangsoyra

Fasiten: `data/observasjoner/lenangsoyra.json`. Varseltimene: `data/observasjoner/lenangsoyra_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 2 av 2 (100 %) timer.
- Stjerner, ±1: 2 av 2 (100 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 1 av 1 (100 %), ±1 1 av 1 (100 %).
- Høyde (der den er sagt): – timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 2 av 2 (100 %), ±1 2 av 2 (100 %).
- Timer uten lagret kjøring (mangler, ikke telt): 0.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26 | Ikke surfbart. Mest vindsjø, bølgene i Ullsfjorden kom fra vest. | 0-1 | – | 26.09 10, 12 | 0 0 | 0,00 0,00 | 2/2 | 2/2 | – | 0 0 |

### Per time

| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-09-26T10:00Z | 2026-09-26 | 2026-09-26T10:00Z | 0 | 0 | 0,00 | flat | nei | ja | ja | – | 0 |
| 2026-09-26T12:00Z | 2026-09-26 | 2026-09-26T12:00Z | 0 | 0 | 0,00 | flat | nei | ja | ja | – | 0 |

### Forbehold

- Klokkeslettet er ikke sagt; timene er de STATUS.md bruker. «Ikke surfbart» er 0-1 stjerner. Timene er fra git-historikken.

## russelv

Fasiten: `data/observasjoner/russelv.json`. Varseltimene: `data/observasjoner/russelv_timer.json`.

### Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 1 av 1 (100 %) timer.
- Stjerner, ±1: 1 av 1 (100 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 1 av 1 (100 %), ±1 1 av 1 (100 %).
- Høyde (der den er sagt): 1 av 1 (100 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 0 av 1 (0 %), ±1 1 av 1 (100 %).
- Timer uten lagret kjøring (mangler, ikke telt): 2.

### Per observasjon

| id | sagt | fasit ★ | fasit høyde | timer (UTC) | app nå ★ | app nå surfehøyde m | eksakt | ±1 | høyde | app den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-16 | Surfbart, rene sett rundt 1 m, fralandsvind (ca. 106 grader). Skal gi  | 1-2 | ca. 1,0 m | 16.11 09, 10, 11 | mangler mangler 1 | 0,85 | 1/1 | 1/1 | 1/1 | 0 |

### Per time

| time (UTC) | obs | kjøring | ledetid t | app nå ★ | surfehøyde m | grunn | usikker | eksakt | ±1 | høyde (avvik m) | den gang ★ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-16T09:00Z | 2026-11-16 | mangler | – | – | – | – | – | – | – | – | – |
| 2026-11-16T10:00Z | 2026-11-16 | mangler | – | – | – | – | – | – | – | – | – |
| 2026-11-16T11:00Z | 2026-11-16 | 2026-11-16T11:00Z | 0 | 1 | 0,85 | – | ja | ja | ja | ja (-0,15) | 0 |

### Forbehold

- Observert kl. 09-10Z, men første lagrede kjøring er 16.11 kl. 11Z (publisert varsel). Kl. 11Z er med, som i test 31.
- Stjernene 1-2 er målet i svar.md. «Sett rundt 1 m» er målt mot surfehøyden (ca., ± toleransen).

## Felles forbehold

- Høyden måles mot appens surfehøyde (Komar og Gaughan × surf_factor), ikke mot settene.
- Loggene fra det private repoet er ikke med lokalt, så surf_factor er prior eller standard, som i testlaben.
- En time uten lagret kjøring er «mangler» og telles verken som treff eller bom (aldri 0).
