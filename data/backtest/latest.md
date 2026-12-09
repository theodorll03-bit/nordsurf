# Testlab for treffsikkerhet - 2026-12-09 14:59 UTC

Saker: 15 (15 faste observasjoner, 0 logger, 0 benchmarks). WW3-arkiv: 6503 spot-timer. Vindmålinger: 0 spot-timer.

## Forbehold: faste observasjoner er justeringsgrunnlag, ikke en uavhengig test

De 15 faste observasjonene (CLAUDE.md) er de samme sakene dagens rating er JUSTERT mot - surf_factor_prior for Unstad, offshore-sektoren, Nordneset-regelen og Unstads energiterskler ble satt for at nettopp disse skulle stemme. At grunnlinja holder alle sier derfor lite om nye dager; det sier bare at ingenting er ødelagt. Bare UAVHENGIGE saker (logger som er skrevet etter justeringene, og benchmarks) kan vise om en variant treffer bedre på nye dager. Uavhengige saker i denne kjøringen: 0 - INGEN, så tabellen 'Uavhengige saker' er tom og ingen variant kan vinne eller tape ennå.

## Uavhengige saker (logger og benchmarks) - det som teller for nye dager

| Variant | Evaluert | Faste obs. holder | Surfehøyde-feil (m, snitt) | Treff ±1 stjerne | Stjerneavvik (snitt, fortegn) | Benchmark-avvik (stjerner / m / kJ) | Grunnlinje på SAMME saker (holder / feil m / treff ±1) |
|---|---|---|---|---|---|---|---|
| grunnlinje | 0 | – | – | – | – | – | – |
| ww3_svell | 0 | – | – | – | – | – | – |
| energi_tp | 0 | – | – | – | – | – | – |
| energi_ww3 | 0 | – | – | – | – | – | – |
| ww3_begge | 0 | – | – | – | – | – | – |
| vind_korr | 0 | – | – | – | – | – | – |
| laert_eksponering | 0 | – | – | – | – | – | – |

## Faste observasjoner (justeringsgrunnlag - skal holde, beviser ingenting nytt)

| Variant | Evaluert | Faste obs. holder | Surfehøyde-feil (m, snitt) | Treff ±1 stjerne | Stjerneavvik (snitt, fortegn) | Benchmark-avvik (stjerner / m / kJ) | Grunnlinje på SAMME saker (holder / feil m / treff ±1) |
|---|---|---|---|---|---|---|---|
| grunnlinje | 15 | 15/15 | 0,05 (n=9) | 8/8 (100 %) | -0,38 (n=8) | – / – / – (n=0) | 15/15 / 0,05 / 8/8 |
| ww3_svell | 10 | 5/10 (ryker: unstad_2609, unstad_2809_12, unstad_2809_13, unstad_2809_14, unstad_2809_15) | 0,34 (n=5) | 4/8 (50 %) | -1,50 (n=8) | – / – / – (n=0) | 10/10 / 0,07 / 8/8 |
| energi_tp | 15 | 15/15 | 0,05 (n=9) | 8/8 (100 %) | -0,38 (n=8) | – / – / – (n=0) | 15/15 / 0,05 / 8/8 |
| energi_ww3 | 10 | 10/10 | 0,07 (n=5) | 8/8 (100 %) | -0,38 (n=8) | – / – / – (n=0) | 10/10 / 0,07 / 8/8 |
| ww3_begge | 10 | 5/10 (ryker: unstad_2609, unstad_2809_12, unstad_2809_13, unstad_2809_14, unstad_2809_15) | 0,34 (n=5) | 4/8 (50 %) | -1,50 (n=8) | – / – / – (n=0) | 10/10 / 0,07 / 8/8 |
| vind_korr | 0 | – | – | – | – | – | – |
| laert_eksponering | 15 | 15/15 | 0,05 (n=9) | 8/8 (100 %) | -0,38 (n=8) | – / – / – (n=0) | 15/15 / 0,05 / 8/8 |

Ikke evaluert per variant: grunnlinje 0, ww3_svell 5, energi_tp 0, energi_ww3 5, ww3_begge 5, vind_korr 15, laert_eksponering 0

## grunnlinje - Dagens rating, uendret

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|
| Grøtfjord 24.09 (met.no 1,9 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Grøtfjord 24.09 (BarentsWatch 0,3 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Grøtfjord 24.09 kl. 09 (Windy 1,7 m fra 267°) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,10 | flat | ja | 0,10 | – |
| Grøtfjord 25.09 (3° utenfor vinduet) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | treffer_ikke | ja | 0,00 | – |
| Grøtfjord 26.09 (BarentsWatch 0,33 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Lenangsøyra 26.09 - ikke surfbart (vindsjø på tvers) | stars_max=1 | 0 | 0,00 | blown_out | ja | – | – |
| Unstad 26.09 kl. 14:45 - over hodet, 4 stjerner | stars_min=3, surf_m=2.4, size_m=2.4, stars_obs=4 | 4 | 2,42 |  | ja | 0,02 | ja |
| Unstad 27.09 kl. 06 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 | 1,48 |  | ja | 0,07 | ja |
| Unstad 27.09 kl. 07 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 | 1,34 |  | ja | 0,21 | ja |
| Unstad 27.09 kl. 08 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 4 | 1,49 |  | ja | 0,06 | ja |
| Unstad 28.09 kl. 12 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,21 |  | ja | – | ja |
| Unstad 28.09 kl. 13 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,17 |  | ja | – | ja |
| Unstad 28.09 kl. 14 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,15 |  | ja | – | ja |
| Unstad 28.09 kl. 15 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,11 |  | ja | – | ja |
| Farstadsanden, svell fra 338° over Nordneset - treffer ikke | stars_max=1, low_reason=treffer_ikke | 0 | 1,28 | treffer_ikke | ja | – | – |

## ww3_svell - WW3-svell (phs1/pdir1/ptp1) i stedet for GFS, uten surf_factor_prior for Unstad

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|
| Grøtfjord 26.09 (BarentsWatch 0,33 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Lenangsøyra 26.09 - ikke surfbart (vindsjø på tvers) | stars_max=1 | 0 | 0,00 | treffer_ikke | ja | – | – |
| Unstad 26.09 kl. 14:45 - over hodet, 4 stjerner | stars_min=3, surf_m=2.4, size_m=2.4, stars_obs=4 | 4 | 1,67 |  | NEI | 0,73 | ja |
| Unstad 27.09 kl. 06 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 4 | 1,36 |  | ja | 0,19 | ja |
| Unstad 27.09 kl. 07 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 | 1,23 |  | ja | 0,32 | ja |
| Unstad 27.09 kl. 08 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 | 1,09 |  | ja | 0,46 | ja |
| Unstad 28.09 kl. 12 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 0 | 0,00 |  | NEI | – | nei |
| Unstad 28.09 kl. 13 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 0 | 0,00 |  | NEI | – | nei |
| Unstad 28.09 kl. 14 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 1 | 0,75 |  | NEI | – | nei |
| Unstad 28.09 kl. 15 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 2 | 0,83 |  | NEI | – | nei |

## energi_tp - Energi med toppperiode anslått som gjennomsnitt × 1.25 (GFS for alt)

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|
| Grøtfjord 24.09 (met.no 1,9 m) - helt flatt | stars_max=0, size_m=0.0 | 0 (Tp-faktor 1.25) | 0,00 | flat | ja | 0,00 | – |
| Grøtfjord 24.09 (BarentsWatch 0,3 m) - helt flatt | stars_max=0, size_m=0.0 | 0 (Tp-faktor 1.25) | 0,00 | flat | ja | 0,00 | – |
| Grøtfjord 24.09 kl. 09 (Windy 1,7 m fra 267°) - helt flatt | stars_max=0, size_m=0.0 | 0 (Tp-faktor 1.25) | 0,10 | flat | ja | 0,10 | – |
| Grøtfjord 25.09 (3° utenfor vinduet) - helt flatt | stars_max=0, size_m=0.0 | 0 (Tp-faktor 1.25) | 0,00 | treffer_ikke | ja | 0,00 | – |
| Grøtfjord 26.09 (BarentsWatch 0,33 m) - helt flatt | stars_max=0, size_m=0.0 | 0 (Tp-faktor 1.25) | 0,00 | flat | ja | 0,00 | – |
| Lenangsøyra 26.09 - ikke surfbart (vindsjø på tvers) | stars_max=1 | 0 (Tp-faktor 1.25) | 0,00 | blown_out | ja | – | – |
| Unstad 26.09 kl. 14:45 - over hodet, 4 stjerner | stars_min=3, surf_m=2.4, size_m=2.4, stars_obs=4 | 4 (Tp-faktor 1.25) | 2,42 |  | ja | 0,02 | ja |
| Unstad 27.09 kl. 06 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 (Tp-faktor 1.25) | 1,48 |  | ja | 0,07 | ja |
| Unstad 27.09 kl. 07 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 (Tp-faktor 1.25) | 1,34 |  | ja | 0,21 | ja |
| Unstad 27.09 kl. 08 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 4 (Tp-faktor 1.25) | 1,49 |  | ja | 0,06 | ja |
| Unstad 28.09 kl. 12 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (Tp-faktor 1.25) | 1,21 |  | ja | – | ja |
| Unstad 28.09 kl. 13 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (Tp-faktor 1.25) | 1,17 |  | ja | – | ja |
| Unstad 28.09 kl. 14 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (Tp-faktor 1.25) | 1,15 |  | ja | – | ja |
| Unstad 28.09 kl. 15 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (Tp-faktor 1.25) | 1,11 |  | ja | – | ja |
| Farstadsanden, svell fra 338° over Nordneset - treffer ikke | stars_max=1, low_reason=treffer_ikke | 0 (Tp-faktor 1.25) | 1,28 | treffer_ikke | ja | – | – |

## energi_ww3 - Energi fra WW3 (svell phs1/ptp1, total hs/tp - høyde og periode fra samme modell), ellers som i dag

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|
| Grøtfjord 26.09 (BarentsWatch 0,33 m) - helt flatt | stars_max=0, size_m=0.0 | 0 (WW3-energi av 2.69 m/15.91 s) | 0,00 | flat | ja | 0,00 | – |
| Lenangsøyra 26.09 - ikke surfbart (vindsjø på tvers) | stars_max=1 | 0 (WW3-energi av 1.48 m/17.51 s) | 0,00 | blown_out | ja | – | – |
| Unstad 26.09 kl. 14:45 - over hodet, 4 stjerner | stars_min=3, surf_m=2.4, size_m=2.4, stars_obs=4 | 4 (WW3-energi av 3.43 m/15.65 s) | 2,42 |  | ja | 0,02 | ja |
| Unstad 27.09 kl. 06 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 (WW3-energi av 2.7 m/13.13 s) | 1,48 |  | ja | 0,07 | ja |
| Unstad 27.09 kl. 07 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 (WW3-energi av 2.61 m/13.05 s) | 1,34 |  | ja | 0,21 | ja |
| Unstad 27.09 kl. 08 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 4 (WW3-energi av 2.5 m/12.94 s) | 1,49 |  | ja | 0,06 | ja |
| Unstad 28.09 kl. 12 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (WW3-energi av 2.54 m/11.42 s) | 1,21 |  | ja | – | ja |
| Unstad 28.09 kl. 13 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (WW3-energi av 2.58 m/12.15 s) | 1,17 |  | ja | – | ja |
| Unstad 28.09 kl. 14 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (WW3-energi av 3.15 m/12.02 s) | 1,15 |  | ja | – | ja |
| Unstad 28.09 kl. 15 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 (WW3-energi av 3.65 m/11.9 s) | 1,11 |  | ja | – | ja |

## ww3_begge - Begge WW3-svellene hver for seg mot vindu/eksponering, beste teller (uten prior)

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|
| Grøtfjord 26.09 (BarentsWatch 0,33 m) - helt flatt | stars_max=0, size_m=0.0 | 0 (partisjon 1) | 0,00 | flat | ja | 0,00 | – |
| Lenangsøyra 26.09 - ikke surfbart (vindsjø på tvers) | stars_max=1 | 0 (partisjon 1) | 0,00 | treffer_ikke | ja | – | – |
| Unstad 26.09 kl. 14:45 - over hodet, 4 stjerner | stars_min=3, surf_m=2.4, size_m=2.4, stars_obs=4 | 4 (partisjon 1) | 1,67 |  | NEI | 0,73 | ja |
| Unstad 27.09 kl. 06 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 4 (partisjon 1) | 1,36 |  | ja | 0,19 | ja |
| Unstad 27.09 kl. 07 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 (partisjon 1) | 1,23 |  | ja | 0,32 | ja |
| Unstad 27.09 kl. 08 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 (partisjon 1) | 1,09 |  | ja | 0,46 | ja |
| Unstad 28.09 kl. 12 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 0 (partisjon 1) | 0,00 |  | NEI | – | nei |
| Unstad 28.09 kl. 13 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 0 (partisjon 1) | 0,00 |  | NEI | – | nei |
| Unstad 28.09 kl. 14 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 1 (partisjon 1) | 0,75 |  | NEI | – | nei |
| Unstad 28.09 kl. 15 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 2 (partisjon 1) | 0,83 |  | NEI | – | nei |

## vind_korr - met.no-vind erstattet med målt vind fra nærmeste KystVær-stasjon (oppgave 2e)

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|

## laert_eksponering - Lært eksponering (del B, data/exposure.json) og dens transfer koblet inn i ratingen - ellers som i dag (produksjonen: skyggemodus)

| Sak | Forventet | Stjerner | Surfehøyde | Ord | Holder | Feil (m) | ±1 |
|---|---|---|---|---|---|---|---|
| Grøtfjord 24.09 (met.no 1,9 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Grøtfjord 24.09 (BarentsWatch 0,3 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Grøtfjord 24.09 kl. 09 (Windy 1,7 m fra 267°) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,10 | flat | ja | 0,10 | – |
| Grøtfjord 25.09 (3° utenfor vinduet) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | treffer_ikke | ja | 0,00 | – |
| Grøtfjord 26.09 (BarentsWatch 0,33 m) - helt flatt | stars_max=0, size_m=0.0 | 0 | 0,00 | flat | ja | 0,00 | – |
| Lenangsøyra 26.09 - ikke surfbart (vindsjø på tvers) | stars_max=1 | 0 | 0,00 | blown_out | ja | – | – |
| Unstad 26.09 kl. 14:45 - over hodet, 4 stjerner | stars_min=3, surf_m=2.4, size_m=2.4, stars_obs=4 | 4 | 2,42 |  | ja | 0,02 | ja |
| Unstad 27.09 kl. 06 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 | 1,48 |  | ja | 0,07 | ja |
| Unstad 27.09 kl. 07 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 3 | 1,34 |  | ja | 0,21 | ja |
| Unstad 27.09 kl. 08 - brysthøyt til hodehøyt, ca. 3 stjerner | stars_min=2, size_m=1.55, stars_obs=3 | 4 | 1,49 |  | ja | 0,06 | ja |
| Unstad 28.09 kl. 12 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,21 |  | ja | – | ja |
| Unstad 28.09 kl. 13 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,17 |  | ja | – | ja |
| Unstad 28.09 kl. 14 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,15 |  | ja | – | ja |
| Unstad 28.09 kl. 15 - 'firing', 4-5 stjerner | stars_min=3, stars_obs=[4, 5] | 3 | 1,11 |  | ja | – | ja |
| Farstadsanden, svell fra 338° over Nordneset - treffer ikke | stars_max=1, low_reason=treffer_ikke | 0 | 1,28 | treffer_ikke | ja | – | – |

## Merknader

- Faste observasjoner har inndata rekonstruert fra ekte kjøringer (samme som test_rating.py). Logger bruker inndataene loggen selv lagret (uten vind/tidevann - merket [delvis]).
- Varianter som trenger WW3 eller vindmålinger for en time uten data hopper over saken (telles under 'Ikke evaluert'). Sammenlign bare varianter på samme saker.
- Saker merket retningsbundet (Grøtfjord 25.09 '3° utenfor vinduet', Farstadsanden 338° over Nordneset) tester en geometriregel for ÉN bestemt inndata-retning; variantene som bytter retningen mot WW3 hopper over dem (en annen modells retning gjør forventningen meningsløs, ikke feil). Syntetiske saker (tenkte inndata, Farstadsanden 338°) hoppes over av ALLE varianter som henter eksterne data for klokkeslettet.
- ww3_svell/ww3_begge tester TRE ting samtidig: WW3 i stedet for GFS, WW3 sin TOPPPERIODE (ptp1) der ratingen ellers bruker gjennomsnittsperioden (Komar og Gaughan, period_score, p(T)), og uten surf_factor_prior. Transfer-kalibreringen (reservemodellen) er lært mot GFS-skalaen og brukes urørt på WW3-svellet.
- Observerte stjerner kan være et intervall ('4-5'): treff ±1 og stjerneavviket måles mot nærmeste ende. Stjerneavviket har fortegn (negativt = appen rater lavere enn observert).
- Kolonnen 'Grunnlinje på SAMME saker' er dagens rating regnet på nøyaktig de sakene varianten evaluerte - sammenlign den, ikke grunnlinjeraden øverst, når varianten hopper over saker.
- Dekning: WW3-arkivet ('fersk', 48 t) og inndata-bildet (72 t) tas bare ukentlig - logger/benchmarks i dagene imellom får 'ikke evaluert' i variantene som trenger dem.
- Benchmarks: fyll data/benchmarks.json (format i fila) med tall fra surf-forecast/Surfline; inndataene for timen hentes fra data/backtest/inputs/ (skrives av workflowen hver uke og kan kjøres oftere).
- laert_eksponering: del B kjører i SKYGGEMODUS i produksjonen (Theodor 14.10.2026) - varianten viser hva ratingen ville blitt med læringen koblet inn. Lærte bøtter lang/kort (par) per spot: grotfjord 0/0 (57 par), tromvik 0/0 (112 par), ersfjordstranda 0/0 (136 par), russelv 0/0 (165 par), lenangsoyra 0/0 (162 par), steinkrossa 0/5 (77 par), unstad 0/0 (199 par), farstadsanden 0/0 (38 par), bleik 0/0 (113 par), bunes 0/0 (85 par), ducks 0/0 (138 par), eggum 0/0 (110 par), haukland 0/0 (183 par), horseid 0/0 (149 par), hoyvika 0/0 (145 par), kvalnes 0/0 (184 par), kvalvika 0/0 (173 par), skagsanden 0/0 (185 par), stave 0/0 (124 par), the-frog 0/0 (163 par), utakleiv 0/0 (175 par), vikten 0/0 (195 par), bovaer 0/0 (149 par), berlevag-sandfjorden 0/0 (37 par), persfjord 0/0 (113 par), seines 0/0 (20 par), breivikeidet 0/0 (136 par). Uten lærte bøtter er varianten identisk med grunnlinja.
- Testlaben endrer aldri spots.json eller ratingen.
