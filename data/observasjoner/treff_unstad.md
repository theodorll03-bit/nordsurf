# Treffrapport unstad: dagens app mot fasiten

Laget av `fetcher/treffrapport.py`. Fasiten: `data/observasjoner/unstad.json`. Varseltimene: `data/observasjoner/unstad_timer.json` (siste lagrede kjøring før timen), ratet med dagens kode. Dette er en rapport, ikke en test.

## Sammendrag

- Stjerner, eksakt (innenfor fasitens spenn): 25 av 40 (62 %) timer.
- Stjerner, ±1: 36 av 40 (90 %) timer.
- Per observasjon (minst halvparten av timene treffer): eksakt 8 av 12 (67 %), ±1 11 av 12 (92 %).
- Høyde (der den er sagt): 6 av 13 (46 %) timer innenfor spennet (± 0,3 m for «ca.»).
- Appen den gang (samme timer, der det er lagret): eksakt 5 av 40 (12 %), ±1 17 av 40 (42 %).
- Timer uten lagret kjøring (mangler, ikke telt): 1.

## Per observasjon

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

## Per time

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

## Forbehold

- Stjerner telles bare der fasiten har et spenn. 27.09 («Offshore and big») har ingen stjerner og ingen meter, og teller ikke.
- 22.11 er bare «minst 1»: ±1 er da alltid et treff.
- Høyden måles mot appens surfehøyde (Komar og Gaughan × surf_factor), ikke mot settene.
- Loggene fra det private repoet er ikke med lokalt, så surf_factor er prior eller standard, som i testlaben.
- Sept/okt-timene er fra git-historikken (inndata uten samlet sjø og vindsjø-del ute, så regelen for lang sjø kan ikke slå til der). 21.-22.11 er fra varselet 21.11 kl. 11Z (22.11 med 25 t ledetid). 2.12 er fra inndata-arkivet kl. 02Z (7-9 t ledetid). 3.-9.12 er fra «varsel»-artifacts med 0-2 t ledetid.
