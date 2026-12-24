# Nordsurf: oppgavekø

Jobb ovenfra og ned. Hopp over oppgaver merket "Venter på Theodor", og ta neste.

**Ryddet 24.12.2026 (R5, svar.md 23.12 kl. 23.40):** oppgaver som er gjort, utdatert eller erstattet, er flyttet til «Gjort, utdatert og erstattet» nederst. Hver oppgave som er igjen, har fått en linje «Rydd 24.12» med status. Selve oppgaveteksten er ikke endret. Det daglige arbeidet styres nå fra `privat/kontor/til-theodor.md`, med S-numrene der. Denne fila er den lange køen.

Åpent her etter ryddingen: K (bare «Legg inn logg» for Farstadsanden 15.10 og utrullingen videre), S5 (spots.json per region), C (Unstads energigrenser i ny skala, Farstadsanden [85,215] og «Lav prioritet»), E, I (parkert), J (WW3 i ratingen), 5c, N, O, T1 (spotene som holdes tilbake) og T2b, og «Venter på Theodor».

## K. 116 spots fra Theodors liste (15.10.2026) - NATTJOBBEN FERDIG 16.10: 0 og A merget; A2 og C STOPPET etter validering; B som PR - VENTER PÅ THEODOR (se morgenrapporten i STATUS.md)

**Rydd 24.12:** Alle PR-ene fra nattjobben er flettet: #11 og #12 (Del 0), #13 (Steinkrøssa-snittet), #14 (Del A), #16 (A2, stoppet), #15 (Del B, S3) og #18 (Del C, stoppet), #21 (S6), alle 15.–16.10.2026. Ingenting her venter lenger på Theodor. Åpent fra Del 0: «Legg inn logg» for `data/logger/farstadsanden_2026-10-15.json` (fila ligger fortsatt i data/). `FROST_CLIENT_ID` finnes nå. Utrullingen: Lofoten og Vesterålen (#22, #29), Troms (#30) og Jæren (#79) er flettet. Stad (#85) og Lista (#86) er åpne utkast, Jæren runde 2 ligger på `region/jaeren-2` uten PR.

Theodor er borte til 16.10. Jobbes i rekkefølge, uten å vente på svar der det er gitt ja på forhånd. STOPP = parker delen, skriv i STATUS.md hva som venter, gå videre til neste del som ikke avhenger av den. Fysikk-kontrollør før commit på alt som rører fysikk, ingen force-push, ingen sletting av data/logger, aldri secrets eller GitHub-innstillinger. Etter HVERT ferdige steg: STATUS.md øverst («Nattjobben 15.-16.10: ferdig / i gang / venter på Theodor», gren, PR, neste steg), commit og push. STATUS.md er fasiten.

### Del 0: svar på rapporten
1. **PR #11 (5 stjerner, «Rått») - JA, merge når CI er grønn.** Før merge, på samme gren: (a) Unstad 26.09 (test 16.1, observert 4, porten gir 5) står som kjent avvik i ROADMAP sine åpne spørsmål - neste observerte 5-dag avgjør om porten er for raus, ingen skrue uten fysisk grunn; (b) ntfy-varsel (notify.py) når varselet de neste 7 dagene har minst én time med 5 på en spot: spot, dag og tidsrom, maks ett per spot per døgn. Bare varsel, ratingen røres ikke.
2. **PR #12 (Tillegg 2) - JA etter tre rettelser** (nye skjermbilder, kontrollør, merge når CI er grønn): (a) valgt regionbrikke (standard Troms) synlig - scrolles inn eller står først; rekkefølge etter «regions» i spots.json (nord til sør), ikke alfabetet; (b) nett-tabellen viser «0,0»: mangler → «–», ekte flatt → «Flatt» i nøytral grå rute, aldri 0,0 - sjekk også Hjem-lista og spotsiden; (c) «I dag»-kolonnen etter siste lys: vis ingenting for dagen som er over, tabellen starter på neste dag med dagslys (som spotsiden etter PR #7). Kartet bare Nord-Norge er riktig til S3 (Del B).
3. **Nøklene** LOGS_REPO, LOGS_TOKEN, FROST_CLIENT_ID legger Theodor inn selv. Sjekk én gang i starten av hver økt; når de finnes: «Legg inn logg» for data/logger/farstadsanden_2026-10-15.json, og Hustadvika/Kristiansund inn i Frost-oppsettet for målt vind 15.10 kl. 12-18. Ellers: noter at det venter.
4. **Steinkrøssa-skyggepunktet** (1 400 m): snittet tas på nytt automatisk (Testlab-workflowen) første dag svellet ute er minst 1,5 m og 10 s fra innenfor vinduet. Resultat i data/bw_point_search/, ingen flytting uten Theodor.

### Grunnregler for spot-lista (Del A-C)
- Lista ligger i privat/kandidater/ (json, csv, xlsx). privat/ i .gitignore FØR alt annet; ingenting under privat/ i git - den har tekst fra andre nettsider og én hemmelig spot.
- **Den hemmelige spoten i lista skal ikke være med noe sted i repoet, i noen fil, heller ikke som id** (navnet står derfor ikke her heller). En kandidat merket «secret» i lista: med flagg, ikke bygg før Theodor har svart (16.10: hemmelig, flyttet til privat/).
- Ingen henting fra Surfline, surf-forecast, Windy eller Breakfinder (heller ikke for å sjekke). Bare egne beregninger og åpne data: Kartverket (CC BY 4.0), OSM (ODbL, kreditering), BarentsWatch, met.no, Naturbase (NLOD).
- Tekst i appen (beskrivelse, adkomst, farer) skrives av oss senere - ingen tekst fra lista publiseres.
- Ingenting fra lista publiseres i appen i natt. Ingen spot inn i spots.json i natt.

### Del A: kandidatimport (ingenting i appen endres) - PR «kandidater/import», ja på forhånd til merge når CI er grønn (test_display_only grønn, docs/ urørt)
1. tools/importer_kandidater.py → data/kandidater/kandidater.json med BARE id, name, aliases, fylke, kommune, region (forslag), pin_liste {lat, lon}, coord_confidence, hint {break_type, bottom, best_swell_dir, best_wind_dir, skill_level} merket «fra lista, ubekreftet», source_count, sources (bare URL-er), status "kandidat". IKKE description/access/hazards; forbud/vern/militært i hazards/access → vern_mistanke: true (uten teksten).
2. De 8 kjente kobles til spots.json-id (unstad-beach = unstad), røres ikke; avstand liste-pinne ↔ vår nål i rapporten.
3. Regionforslag: Finnmark, Troms, Vesterålen, Lofoten, Salten, Møre og Romsdal, Stad og Nordfjord, Karmøy, Jæren, Dalane og Lista, Sørlandet, Østlandet (godkjennes senere; inn i spots.json først når første spot i regionen bygges).
4. tools/kandidat_triage.py: land/sjø og avstand til kyst; stråler hver 5. grad opptil 40 km; åpen sektor = sammenhengende retninger med ≥ 20 km fri strekning, fasing = sirkelsnittet; avvik mot best_swell_dir (flagg > 60°). Kjøres med GSHHS f OG N50 kystkontur (eller OSM coastline), forskjellen vises. Status klar / sjekk (anslått posisjon, svak dokumentasjon, avvik > 60°, 150-300 m på land) / posisjon (> 300 m på land, > 1 km i sjøen, ingen åpen sektor) / vern (vern_mistanke eller Naturbase-treff). → data/kandidater/triage.md + triage.json. Sammenligning (Claudes kjøring, GSHHS f): 41 klar, 43 sjekk, 18 posisjon, 5 vern; fasing grotfjord 302/295, tromvik 330/330, ersfjordstranda 305/315, lenangsoyra 12/19, steinkrossa 348/45 (348 i vinduet [315,16]), unstad 292/294,8, farstadsanden 312/310.
5. Vern: Naturbase verneområder innen 2 km; navn, type, lenke til forskriften på Lovdata; restriksjoner [{type: "ferdselsforbud", fra, til, gjelder: sjø/strand/begge, kilde}] bare når det står i forskriften - aldri gjett. Bekreft/avkreft listas påstand om forbud 1.10-31.3 for pigsty, orrestranda, kvassheim, og vern/militært ved seines.
6. Rapport per region, de 18 med trolig feil posisjon øverst.

### Del A2: koordinatjakt - PR «kandidater/posisjoner», IKKE merge (Theodor går gjennom)
0. Konvensjon: mål de 8 eksisterende mot N50 (avstand til vannkanten, land/sjø, hvor på stranda) → data/kandidater/KONVENSJON.md. Beachbreak = hovedtoppen (ukjent: midt på surfbar del), pointbreak = take-off ved tuppen, reef = over revet, elveos = utenfor osen på sandbanken. Flere spots på samme strand = hvert sitt punkt.
1. Bevis per kandidat i privat/kandidater/bevis/<id>/ (aldri git): (a) Kartverket stedsnavn-API (navn + alt_names i kommunen; navn innen 3 km av typene Strand, Vik, Bukt, Odde, Nes, Tange, Skjær, Grunne, Os/Elv); (b) OSM Overpass innen 3 km: natural=beach/sand/shingle, sport=surfing, parkering (ODbL); (c) N50 kystkontur eller OSM coastline; (d) flyfoto: finnes åpen WMS/WMTS for Norge i bilder uten innlogging (les vilkårene)? Ja → GetMap i EPSG:25833 med eksakt bbox, oversikt 1,5 km og nærbilde 400 m (1024 px) med pinne, hypoteser, kystlinje og skala. Nei → si fra i STATUS, bruk a-c.
2. Hypoteser fra pinne, stedsnavn, OSM-strender, nærmeste vannkant; se flyfoto selv (sand/stein, skumlinjer, rev, os, vei/parkering, type); velg etter konvensjonen, verifiser med nytt nærbilde. Flagg: fasing mot best_swell_dir > 60°, flyttet > 500 m, to spots < 100 m.
3. Sikkerhet A (navnetreff + strand/bunntype + brytende bølger/surfbar formasjon + retning stemmer), B (to av fire), C (resten → Theodor). Ingen C til spotfabrikken. Begrunnelse maks to setninger, egne ord.
4. tools/koordinatsjekk/: lokal Python-server + MapLibre-side (samme vendor-fil som S3), flyfoto eller Kartverket topo; pinne (grå), forslag (A/B/C-farge, kan dras), stedsnavn, OSM-strand; G/U/A, piltaster, lenker til Norgeskart og Google Maps; POST → data/kandidater/posisjoner.json (satt_av, tidspunkt). Rekkefølge C, B, «posisjon»-gruppen, A. Kommandoen skrives i STATUS.
5. Valider blindt på de 8 FØR de 108 (ikke les spots.json-koordinatene før etterpå). ≥ 6 av 8 innen 100 m og ingen over 300 m → kjør de 108 i natt. Ellers STOPP A2, tabell + hypotese i STATUS, gå til Del B. De 8 i spots.json endres aldri.
6. data/kandidater/posisjoner.json (spot {lat, lon} 6 desimaler, sikkerhet, metode, flyttet_m, begrunnelse, stedsnavn_treff, satt_av, dato) + posisjoner.md. Bare JSON/MD i git. Spotfabrikken leser posisjonen herfra, aldri listepinnen.

### Del B: S3, MapLibre-kartet for hele kysten - egen gren fra main etter #12, PR, IKKE merge
- MapLibre GL JS 5.24.0 selvhostet i docs/vendor/ (si fra i PR-en om 6.x bør vurderes). Bytt BARE kartlaget bak Kart.lag (setExtent, toScreen via map.project, drawCoast); merker, klynger, lapper, kort, vind/svell som HTML/SVG over. Ingen glyph-filer.
- Visningskyst for hele Norge: Kartverket N50/N250 mot OSM land-/vannpolygoner - kvalitet langs kysten og størrelse; kildehenvisning i appen.
- PMTiles mot z/x/y-fliser; sjekk at Pages gir 206 på range (curl -r 0-99). sw.js skal ikke mellomlagre 206 feil: precache lav zoom, resten ved bruk med tak. Mål, velg, begrunn.
- Dra, klyp, rulle-/dobbelttrykk-zoom, tastatur; ingen rotasjon/tilt; maxBounds Norge, zoom ca. 4-14; klynger maks én gang per bilde (rAF); trykk på klynge zoomer inn; regionene i sør vanlige brikker uten pil når de er på kartet.
- Farger, følger systemtemaet live: lys land #F2EDE2, hav #B7D3DF, kyst #8F8268; mørk land #2A4352, hav #0A1923, kyst #56798A.
- Ytelse: 500 syntetiske spots, 390×844, 4× CPU: lasting < 2 s, panorering/zoom ≥ 50 fps, klynger < 100 ms ved timebytte (utvid test_skalering_browser.py).
- Skjermbilder i docs/design/kart/etter/ (mobil/PC, lys/mørk, hele kysten, én region, inn på en spot).

### Del C: spotfabrikken - egen gren, kontrollør før hver commit, IKKE merge
1. tools/bygg_spot.py <id> fra data/kandidater/posisjoner.json (bare A/B eller godkjent av Theodor): facing og swell_window som spots.json/check_spot.py; offshore_wind = motsatt facing ±60 med _offshore_vind «standard, ubekreftet»; havpunkt med fri linje; barentswatch_point etter snittregelen 15.10 (første punkt ut med ≥ 8 m dyp og flat Hs; rapporter hvis BarentsWatch mangler data); tidevannssone; ideal/max_height for beachbreak som Tromsø-spotene ([0.8,2.0]/3.5), point/reef tomt + flagg «Theodor må sette»; ingen local_rules. → data/kandidater/bygget/<id>.json + minikart-PNG. BarentsWatch-snitt bare i Actions (find_bw_point.yml med liste av id-er), aldri nøkler lokalt.
2. Valider på de 8 først: facing ±15°, vindusoverlapp ≥ 70 %, offshore-sektor, BW-punktets avstand. Tabell i PR og STATUS.
3. ≥ 6 av 8 innenfor → bygg Lofoten og Vesterålen i natt (bare A og status klar). Ellers STOPP C.
4. tools/godkjenn_spot.py <id> lages, KJØRES IKKE: flytter bygget spot inn med status "forelopig", region, kilde «liste 15.10 + spotfabrikken». Foreløpige hentes og rates, merkelapp «Foreløpig», ikke i «Beste økt» de første 14 dagene; ferdselsforbud → «Forbud nå» i perioden og aldri i «Beste økt» da. Bare visning.
5. Før 30 aktive spots: S6 (henter per region som matrise) + sjekk av kall per kjøring mot vilkårene (met.no, Open-Meteo, BarentsWatch). Planen for S6 skrives i ROADMAP i natt, bygges ikke.

### Utrulling (senere, én region per PR, Theodors ja mellom hver)
Lofoten og Vesterålen → Møre og Romsdal og Stad → Finnmark → Troms (resten) → Rogaland (når vernet er avklart) → Dalane og Lista → Sørlandet → Østlandet. Per region: BarentsWatch og WW3 4 km dekker punktene, Kartverket har tidevann. Østlandet: vurder om vindbølgemodellen holder før noe bygges.

### Når ferdig eller stoppet
Morgenrapport øverst i STATUS.md: merget, PR-er som venter (lenke + én linje), hva som stoppet og hvorfor, og tre åpne spørsmål: regionnavnene, den hemmelige Jæren-kandidaten, og om forbudsspotene skal vises med «Forbud nå» eller skjules helt.

## S. Skalering til mange spots (Theodor, 09.10.2026) - PLAN godkjent av Theodor 10.10.2026 med svar under; S1 FERDIG, S2 FERDIG og i drift 14.10.2026 (PR #6), neste er S3

**Rydd 24.12:** S1 og S2 er gjort. Tillegg 2 er flettet (PR #12, 15.10.2026). S3 er flettet (PR #15, 16.10.2026). S4 er i praksis gjort i design B 4.0 (Hjem med favoritter, søk og «Beste»). S5 er delvis gjort: `status` og `regions` står i spots.json, men spots.json er fortsatt én fil og ikke delt per region. S6 er flettet (PR #21, 16.10.2026).

Målet: flere hundre spots langs hele norskekysten, samme rating (urørt), samme kilder. Appen og henteren er i dag bygget for 8. Tallene under er målt 09.10.2026 (forecast.json kl. 21Z, Actions-kjøring nr. 147, måleworkflowen «Mål skalering», kjøring 1). Fysikk-kontrollør 09.10.2026: fire antakelser rettet før commit (Open-Meteo er to HTTP-kall per havpunkt; deling bare på API-ets eget rutenettpunkt per modell, ikke egen 0,25°-avrunding; kortere tidsavbrudd må måles først fordi et feilet GFS-kall endrer svellmodellen for dag 1-9; detaljfila er de 53 feltene appen faktisk leser, `breakdown` inkludert) - se STATUS.md. Rating, spots.json og henterens tall er ikke rørt - `fetcher/measure_scale.py` og `.github/workflows/measure_scale.yml` er bare måleverktøy.

### 1. Dagens grenser, og hvor det går i stykker

**Filstørrelse.** forecast.json er 3 354 KiB rå / 159 KiB gzip for 8 spots × 200 timer = 419 KiB rå / 19,8 KiB gzip per spot (2,1 KB per time, 67 felt, av dem 562 byte `breakdown`-tekst). GitHub Pages leverer gzip, så det er gzip-tallet mobilen laster - men nettleseren må parse hele rå-filen (3,4 MB i dag) før første visning.

| Spots | forecast.json i dag-format, rå | gzip (det mobilen laster) | Første parse på mobil |
|---|---|---|---|
| 8 (i dag) | 3,4 MB | 159 KiB | ok |
| 100 | 41 MB | 2,0 MB | 1-3 s på en middels telefon, 4G: ca. 2 s |
| 300 | 123 MB | 5,8 MB | **går i stykker**: over GitHub sin 100 MB-grense per fil i git |
| 500 | 205 MB | 9,7 MB | - |
| 1000 | 409 MB | 19,4 MB | - |

Grensene: (a) GitHub nekter filer over 100 MB - nås ved ca. 240 spots i dagens format; (b) git-historikken: henteren committer forecast.json 8 ganger i døgnet (i dag 3,4 MB × 8 = 27 MB rå per døgn, pakket mindre, men JSON med nye tall delta-komprimerer dårlig) - med 100 spots blir det ca. 330 MB rå per døgn inn i historikken, og repoet passerer GitHub sin anbefalte 1 GB på dager; (c) mobil: alt over ca. 1 MB gzip ved åpning er for tregt. Dagens ene fil tåler altså ikke engang 100 spots uten at historikken flyttes ut av git (se punkt 4 og 5).

Andre filer som vokser per spot og per kjøring: `data/forecast_archive/` 5,6 KiB per spot per kjøring (500 spots: 22 MB per døgn i git - må ut av git), `data/bw_calibration.json` 1,9 KB per spot, `data/forecast_accuracy.json` 0,4 KB per spot, `spots.json` 3 KB per spot (mest kommentarer).

**Kall per kilde.** Per spot per kjøring i dag: met.no 3 (hav spot, hav ute, vind), Open-Meteo 3 (`openmeteo_marine()` gjør TO HTTP-kall per havpunkt - GFS Wave og standardmodellen (sources.py:324/329) - pluss GFS-vind langtid; +2 for spots med `offshore_longrange`), BarentsWatch 2 (250 m, og 150 m som er RESERVEN når 250 m-punktet er tomt, fetch.py:532), Kartverket 1 = 9-11 HTTP-kall per spot, alle sekvensielt (`fetch.py` sin for-løkke, `sources._get` med 4 forsøk og pauser 4/10/20 s ved 429/5xx/tidsavbrudd). Per kjøring i dag: met.no 24, Open-Meteo 28, BarentsWatch 16 (+1 token), Kartverket 8, pluss GitHub (logger), ntfy og WW3 på thredds (budsjett 120 s). Open-Meteo teller i tillegg lange forespørsler (vi ber om 16 dager) som mer enn ett kall mot kvoten - bekreft vektingen mot Open-Meteo sin egen side før tallene under regnes som endelige.

| Spots | met.no per kjøring / døgn | Open-Meteo per kjøring / døgn | BarentsWatch per kjøring / døgn | Kartverket per kjøring / døgn |
|---|---|---|---|---|
| 8 | 24 / 192 | 28 / 224 | 16 / 128 | 8 / 64 |
| 100 | 300 / 2 400 | 350 / 2 800 | 200 / 1 600 | 100 / 800 |
| 300 | 900 / 7 200 | 1 050 / 8 400 | 600 / 4 800 | 300 / 2 400 |
| 500 | 1 500 / 12 000 | 1 750 / **14 000** | 1 000 / 8 000 | 500 / 4 000 |
| 1000 | 3 000 / 24 000 | 3 500 / **28 000** | 2 000 / 16 000 | 1 000 / 8 000 |

Kildenes vilkår (sjekket 09.10.2026):
- **Open-Meteo** (gratis, ikke-kommersiell): under 10 000 kall per døgn, 5 000 per time, 600 per minutt; misbruk blokkeres uten varsel. **Går i stykker ved ca. 350 spots** i dagens opplegg (8 400/døgn ved 300, 14 000 ved 500) - og tidligere hvis 16-dagers forespørsler vektes som flere kall. Og 600/min betyr at parallelle jobber MÅ dele én takt (maks 10 kall/s samlet). Kilde: open-meteo.com/en/terms.
- **met.no** (api.met.no): ingen tallfestet grense i vilkårene - «identifiser deg, unngå unødvendig trafikk, ikke overbelast»; 429 ved brudd, uformell terskel ca. 20 kall/s; krav om User-Agent med kontakt (har vi), cache til `Expires`, ikke mer enn 4 desimaler i koordinatene, spre planlagte kall tilfeldig i tid. 1 500 kall per kjøring er greit hvis de spres over minutter, ikke sekunder. Kilde: api.met.no/doc/TermsOfService.
- **BarentsWatch** (bølgevarsel): NLOD-lisens, gratis med registrert klient (har vi), ingen formelle krav til last, men kreditering i appen er et krav («data via BarentsWatch»). Kilde: barentswatch.no/en/articles/api-terms-and-conditions.
- **Kartverket** (vannstand/tidevann): ingen dokumentert grense funnet; CC BY 4.0 på dataene; spørsmål til tidevann@kartverket.no. Posisjonsoppslag beregnes fra tidevannssoner - spots i samme sone får samme svar, så kallene kan deles (punkt 5).

**Kjøretid.** Henteren bruker i dag 11-18 minutter per kjøring for 8 spots (siste 12 kjøringer: 10:53-18:10, snitt ca. 13 min), altså 80-135 s per spot - men mesteparten er ikke per spot: WW3-annenmeningen har 120 s budsjett, treffsikkerhetsmålingen leser arkivet, og `_get` sine pauser slår inn når en kilde svarer 429/tidsavbrudd (sett i praksis for Open-Meteo). Rene regnedeler er små: `test_pipeline.py` kjører hele henteren uten nett på 2 s for 8 spots. MÅLT PER KALL (måleworkflowen «Mål skalering», kjøring 1, 09.10.2026 kl. 21:47-22:02 UTC):

| Kilde | Kall per spot | Snitt svartid | Maks | Svar |
|---|---|---|---|---|
| met.no hav (spot) | 1 | 0,65 s | 0,74 s | 15 KB |
| met.no hav (ute) | 1 | 0,54 s | 0,67 s | 15 KB |
| met.no vind | 1 | 0,56 s | 0,66 s | 8 KB |
| Open-Meteo svell (ute) | 1 | **45,7 s** | 105,5 s | 86 KB |
| Open-Meteo GFS-vind | 1 | **25,2 s** | 49,8 s | 35 KB |
| Open-Meteo svell (langtid-reserve) | 0-1 | **77,9 s** | 154,7 s | 86 KB |
| Kartverket tidevann | 1 | 0,79 s | 0,83 s | 4 KB |
| BarentsWatch (250 m) | 1 | 0,60 s | 1,20 s | 3 KB |
| BarentsWatch (150 m) | 1 | 0,46 s | 0,47 s | 3 KB |

Sum sekvensielt: **751 s for 8 spots = 94 s per spot**, hvorav ca. 90 s er Open-Meteo. Når Open-Meteo svarer, svarer det på 0,6-1,1 s; men i 9 av 18 funksjonskall (hvert «svell (ute)»-kall er to HTTP-kall, GFS Wave + standardmodell, så det er 9 av 28 HTTP-kall som hang, hvilke av de to vet målingen ikke) svarte det ikke før `TIMEOUT` (45 s), og `_get` ventet 4/10/20 s før nye forsøk (49,8 s = ett tidsavbrudd + 4 s pause + ett svar; 105 s = to tidsavbrudd; 155 s = tre). Ingen 429, ingen feil - kallene henger bare, fra GitHub sine delte IP-adresser. Det er forklaringen på dagens 11-18 min, ikke antall spots. Alle andre kilder til sammen: **4,1 s per spot** (met.no 1,75 s, Kartverket 0,8 s, BarentsWatch 1,1 s). Den parallelle delen av målingen rakk ikke å kjøre innenfor budsjettet på 15 min (måleworkflowen endte med tidsavbrudd, exit 124), fordi den sekvensielle delen alene tok 12,5 min - må kjøres på nytt med Open-Meteo skilt ut, se rekkefølgen under. Regnedelene: `test_pipeline.py` kjører hele henteren uten nett på 2 s for 8 spots (ca. 0,25 s per spot), så regning er ikke flaskehalsen.

Med dagens sekvensielle løkke: 500 spots × 94 s = **13 timer** - **går i stykker** mot GitHub Actions sin grense på 6 timer per jobb (ved ca. 230 spots), og mot kjøringen hver tredje time (ved ca. 115 spots). Selv med et friskt Open-Meteo (1,7 s per spot, 5,8 s totalt per spot) tar 500 spots sekvensielt 48 minutter, 100 spots 10 minutter - for tregt uten parallellisering. Actions-grenser (docs.github.com/en/actions/reference/limits): 6 t per jobb, 256 jobber per matrise, 20 samtidige jobber på gratisplanen, 2 000 minutter per måned for PRIVATE repo (vi bruker allerede ca. 3 000-4 000 min/måned - det går bare fordi repoet er offentlig, der standard-runnere er gratis; repoet MÅ forbli offentlig, eller planen må om).

**Strakstiltak uavhengig av skalering (foreslås - rører ikke ratingen når det gjøres riktig, men MÅ måles først, se under):** Open-Meteo-hengingen koster 9 av dagens 13 minutter. Forslag: delt tidsavbrudd for Open-Meteo (`timeout=(5, 20)`: 5 s på oppkobling, 20 s på svar) med samme fire forsøk, og først etter at måleworkflowen (kjørt på nytt med Open-Meteo for seg) har vist hvor ofte ETT kall vs. alle fire forsøk feiler med kortere frist - for feiler GFS-kallet helt, faller dag 10-16 bort og dag 1-9 kommer fra standardmodellen i stedet (`primary = {}`), som endrer `swell_model` og høyden (lovlig etter grunnregelen, mangler blir None, men varselet endres). Kilderapporten må da si «GFS Wave feilet» per punkt. Gjenbruk av svar mellom spots BARE på identiske koordinater eller på rutenettpunktet Open-Meteo selv returnerer (`latitude`/`longitude` i svaret), per modell - IKKE på egen avrunding til 0,25°: standardmodellen har finere rutenett enn GFS Wave, og marine-API-et velger nærmeste sjøpunkt selv, så to spots i samme 0,25°-celle kan få ulikt standardsvell og ulikt skaleringsforhold i `ratio_blend_correction()`. Dette er også første byggesteg i punkt 5.

### 2. Kart: MapLibre GL JS

- **Bibliotek:** MapLibre GL JS **5.24.0** (siste i 5-serien, april 2026) fra cdnjs (`cdnjs.cloudflare.com/ajax/libs/maplibre-gl/5.24.0/maplibre-gl.js` + `.css`, samme versjonsmønster som 5.x-sidene der; må bekreftes ved bygging - cdnjs er ikke nåbar fra skyøkten) eller jsDelivr (`cdn.jsdelivr.net/npm/maplibre-gl@5.24.0/dist/`). IKKE 6.0.0 (juli 2026): bare ESM-modul og WebGL2 - ingen enkel `<script>`-fil, og eldre telefoner faller ut. Ca. 800 KB JS minifisert (ca. 230 KB gzip) - lastes én gang og precaches i sw.js, men hashen må da ikke inkludere en 800 KB fil fra nett; CDN-filen legges i `SHELL` med fast URL. Dette er en ny ekstern tjeneste i produksjon (CDN) - **krever Theodors ja** (fontene ble selvhostet av samme grunn; alternativ: legg 5.24.0 i `docs/vendor/` selvhostet, 800 KB i repoet, ingen CDN).
- **Egen mørk stil** (style.json i docs/): hav #0A1822, land #15252E med strek #3B5866, samme tokens som i dag; rutenett som eget lag; ingen etiketter fra kartleverandør - navnene er våre spots.
- **Kystlinje for hele Norge** som vektorkilde. Tre alternativer, i rekkefølge: (a) én GeoJSON-fil med Norges landpolygoner fra GSHHS full oppløsning, forenklet (Douglas-Peucker ca. 50 m), anslag 1-2 MB rå / 300-500 KB gzip, i precache - holder til zoom ca. 10 (1 km-detaljer); over det tynnes den synlig, så zoom begrenses til 11; (b) PMTiles (vektorfliser i én fil, HTTP range requests) laget fra Kartverket N250 kystkontur (CC BY 4.0) - skarpt til zoom 14, men GitHub Pages sin støtte for range requests må bekreftes først; (c) Kartverket sine rasterfliser (cache.kartverket.no) som valgfritt lag over vår stil ved zoom over 11 - ekstern tjeneste, krever ja. Anbefaling: (a) nå, (b) senere.
- **Klynging:** MapLibre sin innebygde `cluster: true` på GeoJSON-kilden med `clusterProperties: {best: ["max", ["get","stars"]], favs: ["+", ["get","fav"]]}` - klyngen tegnes som sirkel i ratingfargen for beste rating, med antall; trykk zoomer inn (`getClusterExpansionZoom`). Klyngeradius ca. 44 px (trykkflate).
- **Lapper:** symbol-lag med `text-field` navn + høyde/ord, `text-optional: true` (MapLibre sin kollisjonshåndtering fjerner lappen når det ikke er plass, prikken står), `symbol-sort-key` = −(fav×10 + stjerner) så favoritter og beste rating vinner plassen, favoritter med `text-allow-overlap: true` (alltid synlig). Dette ERSTATTER `layoutPills`/søket i kart.js og de tre faste utsnittene (Troms/Lofoten/Alle) - startutsnitt blir «der du er» eller favorittene, ellers hele kysten.
- **Vind og svell som eget lag oppå:** vindlaget (150 streker, CSS-rotasjon) er allerede uavhengig av kartet og beholdes som HTML-lag over canvasen; svellkilen og bølgefrontene tegnes i et SVG-lag som følger valgt spot via `map.project()` på hver `move`/`zoom` (samme formler som i dag). Alternativ senere: MapLibre `CustomLayerInterface` (WebGL) for vind over hele kartet.
- Kantpiler bare for favoritter (dagens `placeEdges`, begrenset til `fav`).
- Tilgjengelighet som i dag: klynger og spots er også knapper i et skjult DOM-lag for skjermleser/tastatur (MapLibre sine symboler er ikke fokuserbare).

### 3. Forside og liste

- Forsiden viser tre korte lister i stedet for alle spots: **Beste nå** (topp 5 etter stjerner i dagslys de neste 48 t, hele landet eller valgt område), **Nær meg** (Geolocation API ved trykk, aldri automatisk; sortert etter avstand, 10 nærmeste; uten posisjon: velg område), **Favoritter** (fra localStorage/Supabase som i dag). «Beste neste 48 timer»-kortet blir «Beste nå».
- **Søk** (navn, område, region - klientside over oversiktsfila, 500 spots er ingenting) og **filter** (område/region, minste rating, bare favoritter).
- **Lista tegner bare det som synes:** faste radhøyder (60 px) + enkel vindusteknikk (render radene i synlig område ± 10, `IntersectionObserver`/scroll-posisjon) - 500 rader blir 25 DOM-noder. Minigrafen per rad (48 søyler) tegnes først når raden er synlig.
- Kantpiler bare for favoritter.

### 4. Data: én oversiktsfil + én detaljfil per spot

- `docs/data/oversikt.json`: per spot `{id, n (navn), a (område), r (region), lat, lon, fav-uavhengig, now: {stars, word, h}, d: [beste stjerner per dag, 16], bw_until}` - **164 byte rå per spot**; 500 spots = 80 KiB rå, ca. 25-30 KiB gzip (anslag; gzip av ekte, ulike spots - ikke målt på 500 ekte). Lastes ved åpning, precaches ikke (nettverk først, cache som reserve).
- `docs/data/spots/<id>.json`: dagens timer med nøyaktig de 53 feltene appen leser i dag (grep av `h.`-feltene i docs/js mot forecast.json: 14 av 67 felt leses aldri - `blown_out`, `breaking_height`, `bw_dir_raw`, `bw_file_source`, `bw_height_near`, `bw_source`, `dir_spot`, `energy_period_source`, `height_spot_model`, `likely_flat`, `spot_direction_offshore`, `spot_direction_overridden`, `swell_peak_period`, `turn` - de beholdes i henterens eget arkiv, ikke i appfila), uten `_`-kommentarer: **340 KiB rå / 16,9 KiB gzip per spot** med `breakdown`-teksten (trengs i «Hvorfor denne ratingen?»), 255 KiB rå / 13,2 KiB gzip uten. Hentes først når spoten åpnes (ca. 17 KiB gzip, 50-200 ms på 4G). 500 filer = ca. 8,5 MB gzip på disk i Pages, aldri lastet samlet. Slanking under 53 felt krever at appen endres samtidig - ikke i denne planen. Feltlista legges i henteren (én konstant) med en test som sjekker at hvert felt docs/js leser finnes i detaljfila, så ord og forklaringer aldri forsvinner stille.
- **500 spots samlet:** oversikt ca. 30 KiB gzip ved åpning + 17 KiB per åpnet spot, mot 9,7 MB gzip i dag-formatet. Kartet trenger bare oversiktsfila.
- Lista og kartet trenger ingen detaljfil; minigrafen i lista (48 søyler) kommer fra et lite `h48`-felt i oversikten (48 × 1 byte stjerner = ca. 60 byte gzip per spot) - 500 spots: +30 KiB. Alternativ: hent detaljfila først når raden er synlig.
- Henteren skriver filene atomisk (alle eller ingen) og `oversikt.json` sist, slik at appen aldri ser en halv kjøring.

### 5. Henteren: parallell, samlekall, gjenbruk

- **Matrise i GitHub Actions:** én jobb per region (f.eks. 12 regioner: Østfold/Vestfold, Sørlandet, Jæren, Vestlandet sør, Vestlandet nord, Møre, Trøndelag, Helgeland, Salten/Lofoten, Vesterålen, Troms, Finnmark) med `strategy.matrix`, hver jobb henter sine spots med 4-6 tråder innenfor kildenes takt, og laster opp region-resultatet som artifact; en samlejobb (`needs: fetch`) slår sammen, regner treffsikkerhet, skriver oversikt + detaljfiler og publiserer. 12 jobber under 20 samtidige. Hvis Open-Meteo sin 600/min skal holdes, hentes GFS Wave/GFS-vind i ÉN forjobb for alle unike rutenettceller (sekvensielt, 3 kall/s) før matrisen, og deles som artifact.
- **Samlekall:** Open-Meteo tar flere punkter i ett kall (`latitude=…,…&longitude=…,…`) - sparer HTTP-tid, men vilkårene teller trolig hvert punkt som ett kall mot døgngrensen (må bekreftes mot Open-Meteo før det regnes inn). met.no, BarentsWatch og Kartverket har ikke samlekall.
- **Gjenbruk når spots deler modellpunkt - bare der det er fysisk det samme punktet:** Open-Meteo: deles per modell på rutenettpunktet API-et returnerer i svaret (GFS Wave 0,25°, ca. 28 × 10 km her - i dag ligger 8 havpunkt i 7 slike celler; standardmodellen er finere og deles sjeldnere), aldri på egen avrunding; med 500 spots langs en 2 500 km kyst anslagsvis 150-250 unike GFS-punkt og 300-450 standardpunkt (må telles mot den faktiske spot-lista). met.no hav (ute): oppløsningen bak Oceanforecast er IKKE bekreftet (STATUS.md sier det selv) - deles bare på identiske koordinater (4 desimaler, som vilkårene krever) til den er bekreftet; met.no vind er 1 km (lite deling). Havpunktene må uansett ligge i åpent hav innenfor vinduet per spot - deling er aldri en grunn til å flytte et havpunkt. Kartverket: deles bare på referansestedet API-et returnerer, eller identisk posisjon - IKKE på «30 km langs kysten», fase og amplitude skifter over kort avstand ved fjordmunninger og sund (Ullsfjorden mot ytterkysten, Saltstraumen), og tidevannet inngår i `faded_tide`/local_rules; anslag 100-200 kall for 500 spots. BarentsWatch: 250 m-punktet er per spot (ingen deling); 150 m-punktet er RESERVEN når 250 m-punktet er tomt - beholdes for de 8 spotsene som finnes, og for nye spots velges per spot om reserven trengs (uten den gir et tomt 250 m-punkt «mangler», lovlig etter grunnregelen, men teksten må si det) - 1-2 kall per spot.
- **Respekt for vilkår:** én takt per kilde på tvers av jobber (Open-Meteo ≤ 3/s samlet, met.no ≤ 5/s samlet, BarentsWatch ≤ 5/s, Kartverket ≤ 2/s), tilfeldig startforskyvning per jobb (met.no ber om det), `If-Modified-Since`/`Expires` for met.no, User-Agent med kontakt (har vi), kreditering av BarentsWatch/met.no/Kartverket/Open-Meteo i appen (BarentsWatch og CC BY krever det).
- **Forventet for 500 spots per kjøring:** met.no ca. 1 400 kall (500 vind + ca. 900 hav, lite deling før oppløsningen er bekreftet), Open-Meteo ca. 800 (ca. 200 GFS Wave-punkt + ca. 400 standardmodell-punkt + ca. 200 GFS-vind-punkt) = ca. 6 400/døgn ved 8 kjøringer - under 10 000, men marginen er tynn, og tynnere hvis 16-dagers forespørsler vektes som flere kall: reserve er å hente dag 10-16 (GFS Wave/GFS-vind) hver 6. time i stedet for hver 3. (halverer de to GFS-kallene: ca. 4 800/døgn); BarentsWatch 500-1 000; Kartverket 100-200. Sum ca. 2 800-3 400 kall per kjøring. Tid (regnet fra målte svartider): forjobb Open-Meteo ca. 800 kall à 1 s med 4 tråder, delt tidsavbrudd (5 s/20 s) og nye forsøk = 4-6 min (henger den som i dag, blir det 10-15 min - derfor eget budsjett og egen jobb, og den tryggeste reserven er forrige kjørings svar per punkt, merket i kilderapporten); matrisen: ca. 2 300 kall (met.no, BarentsWatch, Kartverket) à 0,5-0,8 s fordelt på 12 jobber med 4 tråder, holdt under 10 kall/s samlet = ca. 4 min; samlejobb 2-3 min; oppsett ca. 1 min per jobb = anslått **10-14 min veggtid** for 500 spots, mot 11-18 min for 8 i dag. Actions-minutter: 13 jobber × ca. 4 min × 8 kjøringer × 30 dager = ca. 12 500 min/måned - gratis bare i offentlig repo.
- **Ut av git:** forecast_archive (22 MB/døgn ved 500 spots) og selve varselfilene committes ikke lenger - publiseres via `actions/deploy-pages` fra en artifact (Pages uten git-historikk), arkivet lagres som Actions-artifact med 30 dagers levetid eller i en egen `data`-gren som overskrives (force-push). Dette endrer hvordan siden publiseres - **krever Theodors ja**. Loggene (LOGS_REPO) er uberørt.
- WW3-annenmeningen (thredds) og treffsikkerhetsmålingen begrenses til kalibrerte spots (status, punkt 6), ikke alle 500.

### 6. spots.json: format som tåler hundrevis

- Én fil per region: `spots/<region>.json` (f.eks. `spots/troms.json`), hver med `{"region": "Troms", "spots": [...]}`; `spots.json` i rota blir en indeks (`{"regions": ["ostfold", …]}`) så henterens matrise og appen leser samme liste. Kommentarfeltene (`_vindu`, `_havpunkt`, …, i dag 2/3 av filen) flyttes til `spots/notes/<id>.md` - de er dokumentasjon, ikke konfigurasjon.
- Nye felt per spot: `region` (matrise-nøkkel), `area` (finnes), `status`: `kalibrert` (har observasjoner/kalibrering - vises med full tillit, får WW3-annenmening og treffsikkerhet), `forelopig` (lagt inn fra kart/kjennskap, ingen observasjon - vises med merkelapp «foreløpig» i appen; REN VISNING, rører ikke `confidence`, stjerner eller ord - skal merkelappen noen gang påvirke sikkerheten i prosent, krever det Theodors ja), `hemmelig` (vises ikke i offentlige lister/kart - men siden er statisk og offentlig, så ekte hemmelighold krever at hemmelige spots ligger i det private loggrepoet og hentes med innlogging (Supabase-auth finnes); i første omgang betyr `hemmelig` bare «utelatt fra oversiktsfila»). `source` (hvem la den inn, dato). Rating-feltene (facing, swell_window, offshore, barentswatch_point, exposure_override, local_rules …) er uendret.
- Validering: `fetcher/test_spots.py` (nytt) sjekker at alle id-er er unike, at havpunkt har fri linje (check_spot.py), at region finnes, og at `status` er en av de tre.
- Hvordan 500 spots faktisk skal legges inn (kilde: Theodors liste, surfeklubbenes spotlister, lokale surfere) er en egen oppgave; henteren og appen må tåle at det kommer gradvis.

### 7. Ytelsestest

- `docs/design/skalering/test500.html` med 500 oppdiktede spots langs kysten (fra kystlinja: hvert 5. km, tilfeldig rating per time) og `fetcher/test_scale_browser.py` (Playwright, mobil 390×844 med CPU-struping 4×): mål at kartet laster på under 2 s, at panorering/zoom holder minst 50 fps (requestAnimationFrame-avstander), at klyngene oppdateres på under 100 ms ved timebytte, og at vind- og svellanimasjonene går jevnt (ingen bilder over 33 ms i 5 s). Samme tidsgrenser som de andre nettlesertestene.

### Theodors svar (10.10.2026) og rekkefølgen - én oppgave av gangen, egen PR/commit etter CLAUDE.md

1. MapLibre: SELVHOSTET i `docs/vendor/`, fast versjon 5.24.0, i sw.js sin precache så kartet virker uten nett.
2. Kystlinje til visning: IKKE GSHHS - Kartverkets kystlinje (N250, eller N50 hvis størrelsen tåler det) eller OpenStreetMap sine vannpolygoner; finn ut hva som gir best kvalitet for Norge, sjekk lisensen, legg riktig kildehenvisning i appen. Lagres som vektorfliser i én PMTiles-fil; bekreft at GitHub Pages støtter range requests før valget låses. Fysikken (exposure_baseline, check_spot) beholder GSHHS inntil videre.
3. Publisering via Pages-artifact i stedet for å committe forecast.json: JA. Men `data/` (kalibrering, forecast_archive, bw_calibration, exposure, benchmarks) skal fortsatt lagres varig i git (eller på en egen datagren) og aldri gå tapt mellom kjøringer - S2 må vise hvordan læringen fortsatt får sine data.
4. Spots per region med status (kalibrert, foreløpig, hemmelig): JA.
5. Hemmelig: en statisk, offentlig side kan ikke holde noe hemmelig. `status: hemmelig` betyr at spoten ikke publiseres i det hele tatt, verken i oversikt eller detaljfiler, før appen har innlogging og server. Står i CLAUDE.md.

- **S1. Open-Meteo - FERDIG 10.10.2026 (commit 5387aa8, se STATUS.md):** delt frist (5 s oppkobling/20 s svar) og korte pauser, samlekall for alle punkt før spot-løkka, mellomlager delt mellom spots. Før: 10 min 49 s hentesteg (11-18 min per kjøring). Etter: 52 s, 3 Open-Meteo-kall i stedet for 28, GFS-timer per spot uendret (sum 1 187 mot 1 179).
- **S2. Publisering via Pages-artifact og delte datafiler:** én oversiktsfil og én detaljfil per spot; appen laster oversikten ved åpning og detaljfila når en spot åpnes; `data/` varig i git eller egen datagren. **FERDIG og i drift 14.10.2026 (PR #6, se STATUS.md):** `fetcher/publish.py`, `publiser.yml`, læringsdataene committes til main som før. NB for S4: oversikten har timene forsiden leser i 9 døgn (svarlinja og avspillingen fra 13.10 trenger dem) - 626 KiB rå for 8 spots; ved hundrevis av spots må forsiden bruke dagsoppsummering i stedet (punkt 4 under).
- **Tillegg 2 (15.10.2026, gren `skalering/oversikt`, PR åpen):** oversikt-2 (nå-time + dagssammendrag, regioner fra spots.json), app mot sammendrag, klynger/lapper/regionbrikker, 100-spot-test. Kartlaget ligger bak `Kart.lag` - S3 bytter laget.
- **S3. MapLibre-kart** med den mørke stilen fra dagens design, klynger med antall og beste rating, lapper bare der det er plass og alltid for favoritter, vind og svell som eget lag oppå.
  - *Senere (Theodor 16.10.2026):* finere kyst rundt spotene - f.eks. egne fliser med høy zoom (z13-16) innen 5 km fra hver spot. Til da er maks zoom i Utforsk 12, det detaljflisene faktisk har detaljer for (tools/lag_kartfliser.py, forenklet til en halv piksel på z12).
- **S4. Forside:** Beste nå, Nær meg, Favoritter, søk og filter.
- **S5. spots.json per region med status.**
- **S6. Parallell henter per region (matrise) - VENTER: ikke før det er minst 30 spots.**
  **Plan (skrevet 16.10.2026, nattjobben K del C.5 - IKKE bygget; bygges før spot nr. 30 blir aktiv):**
  1. *Kallregnskap først* - `tools/kallregnskap.py` (nytt) teller kall per kjøring og døgn per kilde ut fra spots.json (aktive spots, havpunkt og deling på API-ets eget rutenettpunkt, `offshore_longrange`, BarentsWatch-punkt/-near/-skygge, tidevannssted) og sammenligner med vilkårene: Open-Meteo under 10 000/døgn, 5 000/time, 600/min (samlekall teller hvert punkt; 16-dagers og mange variabler kan vektes som flere kall - les vektingen på open-meteo.com før tallet regnes som endelig); met.no uten tall, men «ikke overbelast», spre kall, maks 4 desimaler, cache til Expires, ca. 20/s som uformell grense; BarentsWatch uten formelle grenser, kreditering kreves; Kartverket uten dokumentert grense. Testen feiler hvis et anslag passerer 50 % av en kjent grense. Grovt anslag i dag (8 spots per kjøring): met.no 24, Open-Meteo 3 samlekall (ca. 25 vektede punkt), BarentsWatch ca. 24 (punkt, near, skygge), Kartverket 8. Ved 30 spots: met.no ca. 90, Open-Meteo ca. 90-180 vektet (ca. 700-1 450/døgn), BarentsWatch ca. 90, Kartverket ca. 30 - godt innenfor; Open-Meteo blir første grense ved ca. 150-300 spots.
  2. *Matrise per region* i forecast.yml: én forjobb henter Open-Meteo for alle unike rutenettpunkt (samlekall, én takt), og deler svaret som artifact; `strategy.matrix.region` fra spots.json sin `regions` henter met.no, BarentsWatch og Kartverket for sine spots (4 tråder, én takt per kilde på tvers av jobber: met.no ≤ 5/s, BarentsWatch ≤ 5/s, Kartverket ≤ 2/s, tilfeldig startforskyvning); en samlejobb slår sammen, kalibrerer, skriver treffsikkerhet og publiserer (publish.py/publiser.yml som i dag). `fail-fast: false` - en region som feiler gir «mangler» for sine spots (grunnregelen), ikke en stoppet kjøring; samlejobben sier det i kilderapporten.
  3. *Deling* bare på identiske punkt eller API-ets eget rutenettpunkt (som S1) - aldri egen avrunding. Tidevann deles på Kartverkets referansested (spotfabrikken lagrer det allerede, `tidevann.code`).
  4. *Test:* test_pipeline kjører henteren uten nett for 2 regioner + samlejobben og sjekker at resultatet er byte for byte det samme som én sekvensiell kjøring (rating urørt).
  5. *Ja fra Theodor* før det bygges: endrer hvordan forecast.yml kjører (flere jobber, flere Actions-minutter - gratis bare i offentlig repo).

### Rekkefølge slik den sto i planen (erstattet av lista over)

1. Ja/nei til: MapLibre fra CDN eller selvhostet; kystlinje-alternativ (a); publisering via Pages-artifact i stedet for git-commits; spots per region med `status`; «hemmelig» = utelatt fra oversikten i første omgang.
2. Måleworkflowen kjøres på nytt med Open-Meteo for seg (ett HTTP-kall per rad, kort og lang frist, parallelt 4/8 tråder) før punkt 5 bygges - tallene for Open-Meteo over er anslag fra funksjonskall, ikke per HTTP-kall.
3. Data og hentere først (punkt 4, 5, 6) med de 8 spotsene - appen får oversikt + detaljfiler, ingenting synlig endres. test_display_only skal passere (rating urørt).
4. Kart med MapLibre, klynging, lapper (punkt 2) - egen gren, PR med skjermbilder, ikke merge før ja.
5. Forside/liste (punkt 3).
6. Ytelsestest med 500 oppdiktede spots (punkt 7) - før noen ekte spot nr. 9 legges inn.
7. Første region med ekte, foreløpige spots (f.eks. Lofoten/Vesterålen), så resten.

## C. Ny visuell design - designrunde 1 og «kart først» MERGET til main 09.10.2026; «oversikt» (svarlinje, rolig kart, ukeoversikt, tidspille - Theodor 13.10.2026; runde 2 med regionliste, to bokstaver per dag og kantpiler langs kanten 14.10.2026) MERGET til main 14.10.2026 (PR #4)

**Rydd 24.12:** Hele designsporet er flettet: #2, #3, #4, #7 (Ny struktur), #9 (Farstadsanden 15.10), #10 (skyggemodus for BarentsWatch-punktene), og design B 4.0 erstattet det (T3). Åpent her: Unstads energigrenser i ny skala (×1,56), spørsmålet om Farstadsandens sektor [85,200] → [85,215] (spots.json har fortsatt [85,200]) og de to punktene under «Lav prioritet». `test_design_browser.py`, som nevnes under «Lav prioritet», finnes ikke lenger.
Se STATUS.md «Designrunde 1» og docs/design/runde-1/ (skjermbilder før/etter, ordmerkevarianter, designgjennomgang). Bare visning - `fetcher/test_display_only.py` beviser at ratingfilene, spots.json og forecast.json er like main.
Mål: appen skal se ut og føles som en ordentlig surfeapp: mer farge, tydelige grafer, rask å lese. Inspirert av Surfline sitt oppsett, men ikke kopi av deres logo, navn eller grafiske profil.
1. Fargeskala for rating, brukt overalt (stjerner, ringen på skiva, kartmerker, søyler, dagbrikker): 0 grå, 1 rød-oransje, 2 gul, 3 grønn, 4 turkis, 5 blå eller lilla. Tokens for lys og mørk modus, sjekket kontrast. Farge aldri eneste bærer av informasjon - tall eller stjerner alltid ved siden av.
2. Forsiden (lista): hvert spot som et kort med fargestripe for dagens beste rating, surfehøyde ("1,2 til 1,6 m"), kJ, vind med pil og type, og en mini-graf for de neste dagene.
3. Detaljsiden, ovenfra og ned: (a) overskrift med nåværende rating i farge, surfehøyde og ett ord; (b) surfehøyde-graf over 16 dager (søyler per time de første 7 dagene, per dag etterpå, farget etter rating, sett-høyde som tynnere søyle over, langtidsdager skravert/blekere, trykk velger tidspunkt); (c) svell (hovedsvell og vindsjø hver for seg, retning som pil, høyde, periode, kJ); (d) vind (piler farget etter type, styrke, kast); (e) tidevann (kurve over dagen, flo/fjære, nåtid); (f) lys (dag/skumring/mørke som bakgrunn i grafene); (g) lokale regler og kalibrering lenger ned.
4. Kartet: merkene farget etter rating, skiva beholdes med ringen i ratingfargen.
5. Lys og mørk modus, mobil først, iOS-kjent navigasjon, minst 44 pt trykkflater, prefers-reduced-motion.
6. Lite grafbibliotek fra cdnjs (fast versjon) eller egen SVG, ingen bundler.
**Vis designplan med skjermbilder av forsiden, detaljsiden og kartet, i lys og mørk modus, FØR bygging.** Ferdig når Theodor har sagt ja og alt er bygget og testet.

**Ny struktur (Theodor 14./15.10.2026, gren `design/spotside`, PR åpen - se STATUS.md):** søk først, Utforsk, spotside - BYGGET, venter på Theodors blikk på skjermbildene før merge.
- Etter merge: Innstillinger «Utseende: System / Lys / Mørk» (HIG 1). Spotens egne energigrenser (local_rules.min_energy_kj) som merker på energistolpen - KREVER at Unstad sine 400/200 regnes om til ny skala (×1,56, se CLAUDE.md) og Theodors ja; ordet bruker universelle 500/2 000/10 000 kJ inntil da (fysikk-kontrollør 15.10.2026).

**Skyggemodus for BarentsWatch-punktene (Theodor 15.10.2026, 14 dager fra merge):** henteren rater hver time også med snittregelens punkt (`barentswatch_point_shadow`, spots.json) - `surf_height_shadow`/`stars_shadow` i forecast.json og arkivet; `tools/skygge_rapport.py` (ukentlig i Testlab) sammenligner gammelt og nytt punkt med logger og benchmarks etter hvert som de kommer. **Unstad: HYPOTESE (Theodor 15.10): surf_factor_prior 1,45 ble satt mens punktet lå i brytesonen og kompenserer for det - skyggeverdien regnes både med og uten prioren (`surf_height_shadow_noprior`). Fysikk-kontrollør: forholdet mellom punktene er tilstandsavhengig (brytesone bare på store dager; små dager gir forhold ca. 1), så hypotesen kan bare stemme for store dager - rapporten deler i små/store dager og kan avkrefte den. Når Unstad flyttes, avgjør dataene om prioren fjernes samtidig (Theodors plan) eller beholdes for små dager.** Ingen spot flyttes før Theodor sier ja for akkurat den spoten (krever ja).

**Farstadsanden 15.10.2026 (gren `fiks/farstad-vind`, PR åpen - se STATUS.md):**
- Vindmålinger for Farstadsanden: legg Hustadvika og Kristiansund (Frost-kilder må verifiseres mot stasjonslista) i wind_obs.STATIONS, så målt vind finnes for neste observasjon. Theodor bestemmer: sektoren [85,200] → [85,215]? (vinden 15.10 kl. 17 var 211° og ga sjøsprøyt bakover - 4★ krever at den regnes som offshore; offshore_strict alene endrer ingenting kl. 17). 5★ er i praksis uoppnåelig med dagens height_score/int(5·score) - toppen er 4 (stjernegrenser, krever ja). Punktet 900 m trenger én uavhengig logg til (en mindre dag) før surf_factor kan stoles på.
- BarentsWatch-punktene for de andre sju spotene: snittet 15.10 (data/bw_point_search/snitt_2026-10-15.md) viser brytesone-mistanke ved dagens avstander for alle - Theodor bestemmer per spot. Krever Theodors ja.

**Lav prioritet (fra PR #4, Theodor 14.10.2026):**
- «Neste mulighet» ved manglende data 4 til 6 dager frem (mer presist: fra 72 timer til glidebryterens ende, ca. 7 dager): svarlinja sier ikke fra om timer uten tall der før dagen den viser - forbeholdet «Noen timer mangler data» dekker bare de første 72 timene (`windowGaps()` i front.js). Samme svake «neste»-påstand gjelder «Neste gode økt» for timer uten tall før svarets time.
- Test for at i dag-ringen i ukeoversikten (og «i dag»/«nå») flytter seg ved midnatt: testen dekker timeskifte (punkt 13 i `test_design_browser.py`, `currentHour` byttes), men ikke datoskifte. En `currentHour`-overstyring holder IKKE (ukedagene og ringen leser `new Date()`, og sideklokka står fast i testen) - flytt sideklokka over midnatt (`page.clock.set_fixed_time(...)` + `visibilitychange`); `currentHour` følger klokka av seg selv.

## E. Sjekk BarentsWatch-punktene for alle spots - KJØRT 06.10.2026 og 06.10.2026 (ny, fersk kjøring), ingen flytting foreslått, venter fortsatt på en svelldag for prosent-metoden

**Rydd 24.12:** Fortsatt åpen. Dype punkter og strålefølging (PR #80 og #83) er nye verktøy for samme spørsmål.
Utvid workflowen "Finn BarentsWatch-punkt" til alle spots: 150, 250, 500 og 1000 m ut i retning facing, og facing ± 20 grader, pluss dagens punkter. Sammenlign med totalhøyde ute. Flagg spots der dagens punkt gir under 25 prosent av totalhøyden ute på dager der svellet ute kommer inn i vinduet. Foreslå nye punkter med lenker. Ikke endre uten Theodors ja. Theodors presisering: kandidater over 100 % avvises ikke, merkes "høy, sjekk"; for spots med observasjoner (Unstad, Grøtfjord, Lenangsøyra) velges punktet som passer observasjonene best. **Status:** workflow utvidet og kjørt (`gh`), `fetcher/bw_point_report.py` leser resultatet. Observasjons-metoden kan ikke rangere kandidater (sirkulær, se STATUS.md), men viser at Unstad sitt 05.10-avvik ikke er et punktproblem; Grøtfjord/Lenangsøyra holder flate dager flate, Farstadsanden sitt nye punkt gir 52 % av totalhøyden ute (le-problemet ser løst ut). Ingen kandidat "høy, sjekk". Prosent-metoden fikk nesten ingen svell i vinduene denne perioden - **kjør workflowen på nytt en dag med svell i vinduene** (Farstadsanden først). **Oppfølging 06.10.2026 (Nordneset-saken):** en fersk kjøring viste at ALLE kandidatpunkter (150-1000 m) gir 0,6-1,8 m for Farstadsanden sine retninger 330-356 grader, uansett avstand - et BarentsWatch-MODELLHULL (ser ikke Nordneset sin skygge i det hele tatt), ikke noe en punktflytting kan løse. Se "HASTER: Nordneset"-avsnittet i STATUS.md.

## I. Skjerming: hvor langt inn i en bukt ligger spoten - PARKERT 07.10.2026 (Theodors avgjørelse), IKKE merget

**Rydd 24.12:** Parkert som før. `lokal/uferdig` finnes fortsatt på origin.
Geometrien (`lokal/uferdig`, algebra-feilen rettet) og de ekte BarentsWatch-kalibreringsparene **rangerer spotene MOTSATT av hverandre**: geometrien sier Grøtfjord/Ersfjordstranda/Tromvik er blant de MEST åpne (høydefaktor 0,80-0,85), mens BarentsWatch sine egne, målte par sier de er de MEST skjermede (lært transfer 0,09-0,30 - lavest av alle åtte spots). Lenangsøyra og Unstad stemmer bedre (hhv. 0,55/0,764 og 0,57/1,0). Så lenge geometrien og den ekte målingen peker motsatt vei for tre av seks spots, har ikke modellen noe å stå på - en startverdi som er feil vei er verre enn ingen startverdi. Se STATUS.md "Oppgave I" for tallene og fysikk-kontrollørens fulle vurdering.

**Skjerming læres i stedet fra data, som før:** transfer fra BarentsWatch sine egne par (`calibrate.bw_transfer()`, krever minst 40 par over minst 3 døgn) og surf_factor fra loggene dine (`calibrate.learn()`) - begge allerede i drift, ingen endring trengs. Reservemodellen bruker `DEFAULT_TRANSFER` (0,6) som startverdi for alle spots til nok BarentsWatch-par er samlet inn, akkurat som før oppgave I startet.

Gren `lokal/uferdig` ligger urørt (IKKE merget, IKKE slettet) - alt arbeidet er der hvis BarentsWatch sine par en gang samler seg i SAMME rekkefølge som geometrien (verdt å sjekke igjen når en spot som Grøtfjord har fått flere enn de 3-11 parene den har i dag), eller hvis en annen geometrisk metode (f.eks. forankret i swell_window i stedet for facing, eller en som ikke overlapper med del C sin eksponeringskurve - se fysikk-kontrollørens punkt A) gir en rangering som faktisk stemmer med målingene.

Opprinnelig oppgavetekst (for referanse, ikke lenger i arbeid):
Grøtfjord ligger flere km inne i en bukt med smal åpning, Unstad rett ut mot havet. BarentsWatch tar hensyn til dette de første ca. 60 timene, men reservemodellen bruker samme startverdi for transfer (0,6) for alle spots til en egen verdi er lært. Gi hver spot en startverdi ut fra geometrien.
1. Beregn for hver spot (offline, GSHHS, samme regler som check_spot.py - 300 m kysttoleranse, 150 m klaring): (a) avstand til åpent hav d_open - gå ut i retning facing (og facing ± 20, bruk kortest) til hele halvsirkelen (180°) sentrert på facing har fri linje; (b) åpning ved spoten - andel av halvsirkelen med fri linje fra spoten selv; (c) bredde på åpningen B ved punktet i a, vinkelrett på facing; (d) andel energi gjennom åpningen f = B / (B + 2 × d_open × tan(20°)), høydefaktor = √f.
2. Periode straffer kort mer enn langt: skjermingsfaktor = 1 − (1 − høydefaktor) × p(T), p(T) = 1,0 ved 8 s eller kortere, 0,6 ved 14 s eller lengre, lineært imellom.
3. transfer_prior = DEFAULT_TRANSFER × skjermingsfaktor, normalisert så en åpen spot (Unstad) får ca. 1,0. Bare reservemodellen, bare når transfer ikke er lært. Rekkefølge: lært fra logger > lært fra BarentsWatch > transfer i spots.json > transfer_prior fra skjerming > DEFAULT_TRANSFER.
4. Lagre per spot i data/shelter.json med sjekksum (koordinater, vindu, facing) som exposure_baseline.json. Kilderapporten varsler ved sjekksum-avvik.
5. Tabell i STATUS.md for alle spots: d_open, åpning, B, f, høydefaktor, skjermingsfaktor ved 8/14 s, lært BarentsWatch-transfer der den finnes. Forventet rekkefølge åpen til skjermet: Unstad/Farstadsanden åpne, Grøtfjord/Tromvik/Ersfjordstranda i midten, Lenangsøyra mest skjermet (~40 km inn). Si fra ved avvik og hvorfor. Der BarentsWatch-transfer er lært: sammenlign med skjermingsfaktoren - henger de ikke sammen, foreslå justering, ikke endre uten Theodors ja.
6. Visning: detaljsiden "Skjerming: åpen / delvis skjermet / skjermet", forklaring ved trykk (del av D) - hva det betyr, tallene for spoten, at langt svell bøyer seg bedre inn.
7. Tester: rett kyst gir f nær 1; smal dyp bukt gir lav f; kort periode straffes mer enn lang; rekkefølgen for transfer i punkt 3; alle faste observasjoner holder (særlig Grøtfjord 24-26.09 og Unstad).
8. Stoppregelen gjelder for endringer i reservetimene. Vis stjernetabell før og etter for alle spots.

Etter hver oppgave (A-I): oppdater STATUS.md, kjør fysikk-kontrollør (for A og B), commit og push.

## J. met.no sin bølgemodell som kilde for svell langs kysten - OMDØPT 07.10.2026: WAM800 lagt ned, retter seg nå mot WAVEWATCH III 4 km (PLAN FØRST)

**Rydd 24.12:** Delvis gjort: WW3 hentes ved hver kjøring siden PR #77 (10.12.2026), men kobles ikke inn i ratingen. Høydemodellen for Unstad ligger som prototype på `proto/unstad-ww3-hoyde`, med bryteren av.
WAM800 (opprinnelig mål) er offisielt lagt ned - bekreftet direkte mot thredds.met.no: står under "Discontinued" → "Waves", "Production ends Oct. 1. 2025", stemmer med filenes egen "Last Modified" (siste filer 2025-10-07/08). Gren `natt/wam800` (utforskingen, J.1-J.3 for WAM800) ligger urørt, ikke bygget videre på.

**Ny retning (Theodors oppfølging samme dag): met.no sin WAVEWATCH III 4 km regionale modell** - aktiv drift (siste fil samme morgen), dekker hele norskekysten med god margin, deler svell og vindsjø i egne partisjoner (bekreftet fra variablenes `standard_name`), og bruker ALLEREDE "fra"-retningskonvensjon (ingen +180 nødvendig, enklere enn WAM800/BarentsWatch). Punktsøk for alle åtte spots og en første sammenligning (Unstad/Grøtfjord/Farstadsanden mot BarentsWatch og GFS Wave) er gjort - se STATUS.md for tallene og en ærlig, ikke-konkludert lesning (WW3 sin svellhøyde er gjennomgående høyere enn begge de andre kildene for alle tre; retningen stemmer bedre med BarentsWatch enn GFS Wave for to av tre, omvendt for den tredje). **Ingenting koblet inn i ratingen.** Verktøy: `fetcher/ww3_explore.py` (nytt, bare `requests`, OPeNDAP-tekstgrensesnitt). Neste steg, ikke gjort: sammenligning mot de navngitte observasjonsdagene (krever at WW3 sin "Archive Files"-katalog dekker datoene - ikke sjekket ennå), og et forslag til hvordan den skal brukes (samme type plan som WAM800 hadde: a-d i tidligere versjon av denne oppgaven). Vent på Theodors ja før noe av dette bygges videre.
Bakgrunn: BarentsWatch (ST-wave, 100 m, laget for farleder) gir bare total bølgehøyde og snittretning for svell og vindsjø sammen. I skjermede områder dominerer vindsjøen, så ekte svell forsvinner i tallet. Vi har sett det ved Lenangsøyra (vindsjø som så ut som bølger), Unstad (konsekvent for lav) og Farstadsanden (blind for Nordneset). Met.no anbefalte selv i en rapport fra 2017 å kalibrere BarentsWatch mot WAM800 og bruke WAM800 direkte der oppløsningen er god nok.
WAM800 (MyWave WAM, 800 m) dekker kysten og deler bølgene i svell og vindsjø med egen høyde, periode og retning.

1. Finn datasettene på thredds.met.no (katalogen for WAM800 / MyWave 800 m), hvilke regioner som dekker hver spot, variabelnavn for total, svell og vindsjø (høyde, periode, retning, og retningskonvensjon), horisont og hvor ofte de oppdateres. Hent bare punktene vi trenger (OPeNDAP eller tilsvarende), ikke hele filer.
2. For hver spot: velg nærmeste vått rutepunkt som ligger åpent foran spoten (typisk 1 til 2 km ut i retning facing, ikke inne i le). Vis koordinater og avstand.
3. Hent WAM800 for alle spots og vis en tabell for neste 48 timer: svell (høyde, periode, retning), vindsjø, total, sammenlignet med BarentsWatch ved spoten og Open-Meteo/GFS svell ute.
4. Hvis det finnes arkivdata for datoene med observasjoner: sammenlign kildene mot observasjonene (Unstad 26.09, 27.09, 28.09, 05.10, Grøtfjord 24. til 26.09, Lenangsøyra 26.09). Hvilken kilde forklarer observasjonene best?
5. Foreslå hvordan WAM800 skal brukes, f.eks.:
   a. Svellretning og periode fra WAM800 i stedet for GFS når WAM800 finnes (bedre oppløsning nær kysten), også for vindu, eksponering og "kildene er uenige".
   b. Svellandel ved kysten fra WAM800 i stedet for anslaget fra Open-Meteo ute.
   c. Svellhøyde fra WAM800 direkte for åpne spots (Unstad, Farstadsanden), og BarentsWatch fortsatt for skjermede spots der 800 m er for grovt.
   d. Hvilken kilde som brukes per spot kan bestemmes av treffsikkerhetsmålingen over tid.
6. Vis planen og tabellene, og vent på ja før noe kobles inn i ratingen. Legg WAM800 i kilderapporten.

## 5. Test source/fileSource-hypotesen med data

**Rydd 24.12:** Fortsatt åpen (punkt c).
a/b: FERDIG - se STATUS.md. c (vente på konsekvent avvik i en ekte Actions-kjøring og stoppe for ja hvis funnet): venter fortsatt på nok ekte data.

## N. Unstad: flytt BarentsWatch-punktet til 250m@315 og fjern surf_factor_prior i samme commit - VENTER PÅ SVELLDAG (Theodor enig 07.10.2026)

**Rydd 24.12:** Fortsatt åpen. Unstad har fortsatt `surf_factor_prior` 1,45 og det gamle punktet i spots.json. T2b (10.11) og S89 og S114 (fasiten 24.12) tar opp samme spørsmål.
Testlaben (07.10.2026) viste at Unstads under-rating sitter i Hs ved dagens BarentsWatch-punkt, ikke i GFS. Punktsøket (data/bw_point_search/result.json, 07.10) viste at punktet 250 m fra pinnen mot 315 grader (68,270809, 13,576481) har forhold 1,55 mot dagens punkt, og surfehøyden UTEN prior der treffer september-observasjonene (26.09: 2,37 mot 2,4; 27.09: 1,31-1,46 mot 1,55) - det samme prioren 1,45 gjør i dag, med en fysisk begrunnelse i stedet for en konstant. Men forholdet er målt på 16 timer uten svell i vinduet og varierer 1,11-1,81. **Gjør:** på neste dag med ekte svell inn i vinduet (12 s eller mer, innenfor [253,335]): trigg "Finn BarentsWatch-punkt" (gh workflow run find_bw_point.yml), les forholdet for 250m@315 på nytt. Stemmer 1,4-1,6 også da: foreslå å flytte `barentswatch_point` til 250m@315 OG fjerne `surf_factor_prior` i SAMME commit, med testlaben (faste observasjoner + alle logger) som dommer, og vis Theodor tabellen før/etter. 05.10 er IKKE et punktproblem (ingen kandidat nær 2,4 m) - den hører til vind-/svellandel-saken under. Se STATUS.md "Unstad, oppgave E uten surf_factor_prior".

## O. Lært eksponering (del B) inn i ratingen - SKYGGEMODUS siden 14.10.2026, VENTER PÅ THEODOR (kriteriene under)

**Rydd 24.12:** Fortsatt åpen. `fetch.EXPOSURE_LEARNED_IN_RATING` er False på main.
Bakgrunn (14.10.2026): `data/exposure.json` (del B: eksponering per retning lært fra BarentsWatch-par, se `fetcher/exposure_learn.py`) hadde aldri vært lagret i git - hver kjøring startet tom, så læringen var i praksis aldri aktiv. Theodors ja 14.10.2026: fila lagres fra nå av (`forecast.yml`), men læringen skal IKKE påvirke ratingen ennå (`fetch.EXPOSURE_LEARNED_IN_RATING = False`):
1. Eksponeringen fra læringen regnes ut i skyggemodus og vises ved siden av geometrien i kilderapporten (Actions-sammendraget, «Eksponering lært fra BarentsWatch (del B)») per spot og retning med antall par og døgn, og i Logger-fanen. Transferen normaliseringen gir, vises også («transfer lært»), men brukes ikke.
2. Testlaben har varianten `laert_eksponering` (del B koblet inn) som sammenlignes med grunnlinja (`data/backtest/latest.md`, «Merknader» sier hvor mange bøtter som er lært per spot).
3. **Kobles inn i ratingen når** (a) testlaben viser at `laert_eksponering` treffer observasjonene minst like godt som grunnlinja - på de uavhengige sakene, og uten at noen fast observasjon ryker - og (b) de viktigste retningene per spot (bøttene i svellvinduet) har nok par: minst 6 par over 2 døgn per bøtte, og minst 3 lærte referansebøtter så normaliseringen er mulig. **Krever Theodors ja** (CLAUDE.md). Det tekniske er én bryter.
4. Par fra retninger med en nær, bred hindring (`rating.blocked_by_near_obstacle`, Nordneset-saken) holdes utenfor læringen (test 3b i `test_exposure_learn.py`), og antallet utelatte vises i kilderapporten.

## T. Økt 09.11.2026: status, alle spots i Nord-Norge, lokalkunnskap og nytt design - T0 FERDIG (rapport øverst i STATUS.md), T1-T3 venter

**Rydd 24.12:** T0 er gjort (09.11). T1: Lofoten og Vesterålen (#22, #29) og Troms (#30, Bøvær) er flettet. Seines (Salten) og Berlevåg-Sandfjorden og Persfjord (Finnmark) er også live, selv om utkastene #31 og #32 ble lukket. De spotene som holdes tilbake (G-frame m.fl.) ligger fortsatt på `region/lofoten-vesteralen`. T2: T2c er flettet (#35). T2a er rapportert, og T2b venter på en vestsvell (se CLAUDE.md, «Lokalkunnskap»). T3: design B 4.0 er live (#36 og fasene #54, #57, #59, #61 og #76).

Økt etter lang pause (Theodor, 09.11.2026). Fire deler, i denne rekkefølgen, én oppgave av gangen:
- T0 status og opprydding. T1 alle spots i Nord-Norge. T2 lokalkunnskap fra Lofoten Surfsenter. T3 nytt design (B 4.0 «Papir»).
- Reglene i CLAUDE.md gjelder fullt ut, også «Krever Theodors ja», fysikk-kontrolløren før hver commit og tidsgrenser på alle kommandoer.

### Faste regler for hele økta (i tillegg til CLAUDE.md)

**Hemmeligheter og GitHub**
- Aldri skriv ut, logg eller commit hemmeligheter eller tokens. Ikke be meg lime tokens inn i chatten. Jeg legger dem inn selv i GitHub og i appen.
- Ingen force-push og ingen omskriving av historikk.
- Ingen endringer i GitHub-innstillinger: repo, Pages, Actions, hemmeligheter, kontoer eller tilganger.
- Ikke slett data, logger eller kalibreringsfiler.

**Lite fotavtrykk på GitHub**
Kontoen har nylig vært suspendert og er gjenåpnet. Derfor:
- Samle commits.
- Én PR per region.
- Ingen nye repoer.
- Ikke kjør workflows unødvendig, for eksempel provehent på hver push.
- Ingen masseoperasjoner mot GitHub-API-et.

**Data og kilder**
- Ingen skraping av Surfline, surf-forecast, Windy eller Breakfinder. Ikke skrap Lofoten Surfsenters Instagram heller. Det de har sagt, gir jeg deg her.
- Spots med status `hemmelig` publiseres aldri, verken i docs/, i oversiktsfila, på kartet eller i PR-tekster. privat/ og hemmelige spots (id, navn, koordinater) skal aldri i git.
- Open-Meteo er gratisversjonen og bare for ikke-kommersiell bruk (under 10 000 kall per døgn, 5 000 per time og 600 per minutt). Hold deg godt under.
- Norge i bilder/Geovekst kan vises, men ikke kopieres, committes eller precaches.

**Ingen nye tjenester**
Ingen nye kontoer, tjenester eller kostnader uten mitt ja.

### T0. Status og opprydding (rapport først, ingen store endringer)

1. **Git:**
   - Kjør `git fetch --all`, og vis hvilken gren du står på.
   - På `region/lofoten-vesteralen` ligger én commit som ikke er pushet (00166ff). Push den til samme gren.
   - Sjekk om andre grener har upushede commits, og list dem.
2. **GitHub-konto:**
   - Kjør `gh auth status`, og vis bare kontonavnet, aldri tokenet. Sjekk også `git config user.name/user.email` i repoet.
   - Repoet eies av **theodorll03-bit**, og den kontoen skal brukes. Jeg har to GitHub-brukere aktive på maskinen nå. Er gh eller git logget inn på en annen konto enn theodorll03-bit: STOPP og si fra. Ikke logg inn eller ut og ikke bytt konto selv.
3. **Åpne PR-er og grener:**
   - Lag en tabell over alle åpne PR-er. Jeg husker #15 MapLibre, #16, #17 sw.js, #18 spotfabrikken, #20 vakthund, #21 S6, #22 Lofoten og Vesterålen, skalering/oversikt og design/runde-1, men sjekk selv.
   - For hver PR: hva den gjør, om CI er grønn, om den er utdatert mot main, og hva du anbefaler (merge / oppdater / lukk), med én linje begrunnelse.
   - Ikke merge noe som krever mitt ja.
4. **Drift:**
   - Har «Hent varsel» og publiseringen kjørt grønt de siste dagene, og viser live-siden et ferskt varsel?
   - Rett ren drift etter regelen «Driftsrettelser uten ja» i CLAUDE.md.
5. **Hemmeligheter:**
   - Kjør `gh secret list` og vis bare navnene. Finnes LOGS_REPO, LOGS_TOKEN og FROST_CLIENT_ID nå? Si hva som mangler.
6. **Rapport:**
   - Skriv rapporten øverst i STATUS.md og vis den i terminalen.
   - Gå videre til T1 hvis ingenting er ødelagt.

### T1. Alle spots i Nord-Norge (Theodor 09.11.2026)

Mål: alle kandidatene i Nord-Norge bygget og klare for gjennomgang. Det gjelder regionene Lofoten (18), Vesterålen (9), Troms (9, inkludert de som allerede er i appen), Finnmark (5) og Salten (4) i data/kandidater/kandidater.json. Hvis noen kandidater i Helgeland/Nordland mangler region, ta dem med og si fra.

Følg det som allerede er bestemt:
- ROADMAP K (Del C spotfabrikken og utrullingen: én region per PR, mitt ja mellom hver)
- data/kandidater/KONVENSJON.md
- vern- og forbudssjekken
- BarentsWatch-punkt med kjent dybde
- facing og svellvindu fra kystlinjen
- regelen om at manglende data aldri er 0

Fordelingen av ansvar (endret 10.11.2026): subagenten **spotansvarlig** går gjennom posisjonene og den bygde geometrien (fram til 10.11 gjorde Claude i chatten dette, fullmakt fra 16.10.2026). **Jeg** sier ja eller nei til å merge hver region.

Rekkefølge:
1. **Lofoten og Vesterålen (#22):**
   - Gjør ferdig gjennomgangspakken med alt som er nytt siden 16.10. Det gjelder også spotene som holdes tilbake (enabled false: G-frame, unstad-left/-right, soppelplassen, eggum-ost-steinstrand), med hvorfor og hva som skal til.
   - Sjekk at **Flakstad** (Flakstadsanden ved Ramberg/Flakstad, se docs/data/spots/ramberg.json og kandidatlista) er med som egen spot med eget BarentsWatch-punkt. Den trengs i T2.
2. **Troms:** resten av kandidatene, egen gren `region/troms`.
3. **Finnmark:** egen gren `region/finnmark`.
4. **Salten:** egen gren `region/salten`.

For hver region, før du stopper:
- **Bygg** med spotfabrikken. Kontrolløren skal gå gjennom før hver commit.
- **Gjennomgangspakke** i `data/kandidater/bygget/<region>.md`, med tabell per spot:
  - id og navn
  - lat/lon og hvor posisjonen kommer fra
  - facing, svellvindu og offshore_wind
  - BarentsWatch-punkt med avstand, dybde og retning
  - eksponering
  - tidevannssted
  - vern/forbud
  - sikkerhet (A/B/C)
  - hva du er usikker på
- **Bilder:** minikart-PNG per spot og ett oversiktsbilde for regionen.
- **Kallbudsjett:** hvor mange Open-Meteo- og BarentsWatch-kall per døgn hele appen bruker med den nye regionen. STATUS sier at Open-Meteo må tempobegrenses før ca. 80 spots, så løs det FØR vi passerer, og vis tallene.
- **PR som utkast**, ikke merge.
- **Stopp og skriv til meg:** «Send data/kandidater/bygget/<region>.md og bildene til Claude for gjennomgang.» Bygg gjerne neste region mens jeg venter, men aldri merge.

### T2. Lokalkunnskap fra Lofoten Surfsenter (Theodor 09.11.2026)

Jeg snakket med folkene som driver Lofoten Surfsenter. Det er en navngitt kilde etter mønsteret i CLAUDE.md («Lokalkunnskap»), og vekten bør være høy. Legg punktene inn der med kilde og dato. De sa tre ting:

**a) Vind:** «Surfline tar alltid ned ratingen for vinden på Unstad, men det er som oftest offshore der, og offshore er bra på Unstad.»
- Kontroller modellen vår: offshore_wind [70, 232] og WIND_PENALTY_CURVES["offshore"] = (10,0), (14,1), (18,2).
- Lag en tabell for Unstad de siste 30 dagene fra data/forecast_archive. Den skal vise timer med fralandsvind, effektiv vind, straff og hvor ofte vi trakk ned under 10 m/s.
- Ingen endring hvis modellen gjør det riktig. Finner du en feil, rett den etter reglene og vis før/etter.

**b) Størrelse:** «Unstad er nesten alltid større enn Flakstad.» En annen app viste dem med samme rating, og det er feil.
- Sammenlign surfehøyde og vurdering for Unstad og Flakstad time for time over arkivet og backtesten.
- Rapporter:
  - andelen timer der Unstad er større, lik og mindre
  - typisk forhold i surfehøyde
- Er de for like: finn årsaken. Det kan være samme havpunkt eller BarentsWatch-punkt, samme transfer eller eksponering, eller surf_factor.
- Foreslå en rettelse. Det kan være egne punkter, eksponering eller en lavere størrelsesfaktor for Flakstad som `local_rules` med kilden «Lofoten Surfsenter, 09.11.2026».
- Dette henger sammen med ROADMAP N (Unstads BarentsWatch-punkt). Unstad ble undervurdert fordi BarentsWatch-punktet viste for lav høyde.
- Vis før/etter-tabell og STOPP for mitt ja (svellvinduer, punkter og facing krever ja).

**c) Tidevann:** «Lofoten er best på lavvann.»
- Start med Unstad: `local_rules.tide_prefer` med lav (og eventuelt middels, avhengig av hvordan tide.py deler inn), kilde «Lofoten Surfsenter, 09.11.2026» og en myk straff etter samme mønster som Farstadsanden.
- Sjekk alle de faste observasjonene for Unstad (26.09 kl. 14:45, 27.09 morgen, 28.09 ca. kl. 13, 05.10). Hvilket tidevann var det da? Var noen gode økter på høyvann, så skal regelen være myk, og du skal si fra.
- Vis før/etter for de neste 48 timene og 14 dager tilbake, og STOPP for ja hvis noen time flytter seg 2 eller mer.
- Spør meg om regelen skal gjelde flere Lofoten-spots. Jeg vet ikke ennå om det gjelder alle eller mest Unstad.

### T3. Nytt design: B 4.0 «Papir» (godkjent av meg 09.11.2026)

Start T3 når T1-pakkene for Lofoten/Vesterålen og Troms ligger klare og T2 er rapportert. Bruk egen gren `design/b4`, PR, og ikke merge før jeg har sett skjermbilder.

**Fasit:** `privat/design-b4/SPEC.md`. Les hele. Ved siden av ligger:
- `privat/design-b4/skjermer/`: seks PNG-er av appen (Hjem og spotside, dag og mørketid) og nettsiden (spotside og forside)
- `privat/design-b4/kilde/`: HTML-malene skissene er laget fra (et lite malspråk med {{ }} og sc-for/sc-if; les dem som referanse for mål, farger, tekst og logikk, ikke kopier rammeverket)
- `privat/design-b4/foto/`: bildebehandlingen

Satellittbildene i skissene har ikke-kommersiell lisens og skal ALDRI inn i git eller docs/. Kopier SPEC.md (bare teksten) til `docs/design/b4/SPEC.md` etter samme mønster som de andre designrundene.

Delsteg, med commit, skjermbilder (mobil og PC, dag og mørketid) og kontrollør per steg:
1. **Fundament:**
   - Fargetokens for dag og mørketid som CSS-variabler.
   - Følg systemets lys/mørk.
   - Martian Mono (variabel bredde og vekt) og Familjen Grotesk selvhostet i docs/fonts.
   - Skriftskala, avstandsskala og seksjonsstreken.
   - Fjern lyseblått som tekstfarge overalt.
2. **Vurderingen på skjermen:**
   - Tall fra 0 til 5 i lister, kart og ukeoversikter. Korall bare fra 4.
   - Ord fra strings.js. Spør meg hvis noen ord mangler, ikke finn på.
   - Mørke timer uten vurdering på skjermen (borgerlig skumring, sola under −6°, regnet med sun.py). Ingen endring i modellen.
3. **Hjem:**
   - Topplinje med LYS og «Fra Tromsø ▾», og overskrift laget av dataene.
   - Kompakt kart (220 pt) i ny stil.
   - FAVORITTER med kjøretid, setning, OBS-linje fra loggene (under 7 dager gammel) og ukeoversikt med tall i rutene.
   - Kornfoto på første favoritt med 4 eller mer.
   - Kjøretid: start med en enkel tabell eller beregning fra Tromsø uten ny tjeneste, og spør før du tar inn en rute-API.
4. **Spotsiden (Utforsk):** etter SPEC 6B. Behold dagens timestripe-interaksjon og VoiceOver-etiketter. Tilbakeknappen følger stakken (Hjem eller Utforsk).
5. **Utforsk-lista og kartet:**
   - MapLibre-stil etter SPEC 6A: blekk-land på papir, sand om natta, grunnvannsbånd og Vinduet-markører med åpning mot svellvinduet.
   - Klynger som før.
6. **Nettsiden (1024 px og bredere):** spotside og forside etter SPEC 6C og 6D.
7. **Bilder:**
   - Lag et lite verktøy i tools/ som lager Trykk- (dag) og Lodd-varianter (mørketid) med samme korn som `privat/design-b4/foto/behandle.py` og `trykk.py`.
   - Kilden skal være lovlig: Kartverkets skyfrie Sentinel-2-mosaikk (CC BY 4.0) eller mine egne bilder.
   - Spør før du henter fra en ny tjeneste.
   - Bildene skal ha kreditering under.

Kjør `python fetcher/update_sw_cache.py` før hver commit som rører docs/, sammen med alle testene og nettlesertestene.

## Venter på Theodor
- **Kjent avvik, «Rått»-porten (PR #11, Theodors ja 15.10.2026):** Unstad 26.09 (test 16.1) ble observert til 4 stjerner, men rekonstruksjonen oppfyller alle vilkårene i five_star_swell_gate/five_star_losses og får 5. Står som åpent spørsmål: neste observerte 5-dag (logg eller «Observert») avgjør om porten er for raus. Ingen skrue uten fysisk grunn. ntfy sender et «Rått»-varsel (notify.five_star_alerts, maks ett per spot per døgn, 7 dager frem) så Theodor eller lokale kan sjekke og logge. **Rydd 24.12:** Fortsatt åpen. Ingen observert 5-dag er ført inn siden.
- **Lært eksponering (del B) inn i ratingen** - se oppgave O: skyggemodus til testlaben og antall par oppfyller kriteriene, og Theodor sier ja.
- Steinkrøssa: BarentsWatch-retningen ved punktet avviker ofte 30-60 grader fra facing (rimelig for en spot der svellet bøyer seg rundt en odde, ikke en feilmåling) - trenger observasjon for å bekrefte ratingen stemmer når retningsfaktoren overstyres der. **Rydd 24.12:** Fortsatt åpen. Ingen observasjon fra Steinkrøssa ennå.
- Tromvik: offshorevinden (105-195) er utledet fra facing, ikke bekreftet lokalt eller fra satellittbilde ennå. **Rydd 24.12:** Fortsatt åpen. spots.json har fortsatt [105,195].
- Grøtfjord: om exposure_override kan fjernes, når del B har lært noe. **Rydd 24.12:** Fortsatt åpen. Grøtfjord har fortsatt `exposure_override`, og del B er i skyggemodus (O).
- Ersfjordstranda: fri sektor (300 m kysttoleranse) er [288, 320], men swell_window er satt til [294, 320] - 6 grader smalere i underkant enn det som faktisk har fri linje til åpent hav. Mulig forslag: utvid vinduet til 288. Ikke gjort - krever Theodors ja (se oppgave 8 i STATUS.md). **Rydd 24.12:** Delvis besvart: facing er 290° og fralandsvinden 65–155° siden S47 b (svar.md 26.11.2026 kl. 20.20, PR #60, flettet 27.11). Vinduet er fortsatt [294, 320], så facing ligger nå 4° utenfor vestkanten. Spørsmålet om å utvide til 288 er fortsatt åpent.

### Besvart (flyttet hit 24.12.2026, R5)

- **Unstad, tredje gang - trigger nådd (05.10.2026, se STATUS.md):** vinden appen beregner (met.no) stemmer ikke med observasjonene TRE ganger nå (26.09: video viste offshore, appen sa sidevind; 27.09: video viste nesten vindstille, appen beregnet 5-8 m/s side-onshore; 05.10 kl. 09-12: Instagram-observasjon "offshore-sprøyt", appen beregnet 9-10 m/s SIDEVIND fra ca. 200-206 grader, ca. 90 grader fra offshore-sektorens senter). Samme dag viste surfehøyden (1,0-1,1 m, "middels") også for lavt mot observasjonen ("over hodet", ca. 2,4 m) - mulig fjerde runde med samme mønster som `surf_factor_prior` ble satt for (26-27.09), eller et eget problem. IKKE lagt til som fast observasjon ennå (stjernene er 0, ikke de minst 3 observasjonen viste). **Theodors forslag `offshore_wind` [70,215]: sjekket mot alle fem observasjoner, dekker IKKE alle fire problemtimene (46,5-84,5 grader fra ny senterposisjon, over 45-gradersgrensen for "offshore") - bare 28.09 (allerede riktig) havner innenfor. Ingen endring gjort, se STATUS.md punkt 14 for full tabell og et alternativt senter (~187 grader) som ville dekket alle ti enkelttimer.** Venter på Theodors neste steg. **Rydd 24.12, besvart:** fralandssektoren ble utvidet til [70,232] (står i CLAUDE.md, «Konvensjoner»). Vinden på Unstad ble siden lagt om flere ganger: egen vindkurve S29 a (PR #49, 23.11), ny vindkurve og krapp sjø (PR #65, 07.12, svar.md 05.12 kl. 14.15), fralandsvind tar ingenting under 14 m/s (PR #69, 08.12) og den myke nordkanten (PR #81, 18.12).
- Farstadsanden (lagt til 05.10.2026 med foreløpige verdier, se STATUS.md og spots.json): offshore_wind [85,175] skal bekreftes av lokal surfer. **06.10.2026: Theodor flyttet pinnen ~200 m nordvest** (mistanke: gamle pinnen lå innerst i en bukt, forklarer trolig den implausible BarentsWatch-høyden under) og ga nye verdier for spot/swell_window [284,326]/facing (310)/havpunkt/barentswatch_point (valgt manuelt i BarentsWatch sitt kart, rettet én gang samme dag) - alt uavhengig bekreftet (check_spot.py, geodesiberegninger, GSHHS, Open-Meteo), se STATUS.md. **Fortsatt uavklart: ekte BarentsWatch-tall for det nye punktet ikke hentet (ingen nøkler/gh lokalt) - venter på at Theodor trigger workflowen "Finn BarentsWatch-punkt" (grid for Unstad og Farstadsanden, 150/250/500 m-punktene for Farstadsanden inkludert), så et punkt kan velges med ekte tall.** **Rydd 24.12, besvart:** punktet ble valgt fra snittet 15.10.2026 utenfor brytesonen, og sektoren ble [85,200] med observasjonen 15.10 (PR #9, flettet 15.10). Magnus sine lokale regler gjelder (CLAUDE.md). Fortsatt åpent: ingen lokal surfer har bekreftet sektoren, og spørsmålet om [85,215] står under oppgave C.

## Gjort, utdatert og erstattet (flyttet hit 24.12.2026, R5)

Teksten under hver overskrift er uendret fra før ryddingen. Linja «Rydd 24.12» under overskriften er ny og sier hva som er gjort, med PR eller commit.

### 0. Grøtfjord "Flatt" med 2 166 kJ ute (Theodor, 07.10.2026) - FERDIG, begge punkter på main

**Rydd 24.12:** Gjort. Begge punktene ligger på main siden 07.10.2026 (`rating.classify_low_rating()`, test 23).
Grøtfjord om ca. 10 dager: svell ute 2,3 m, 15 s, 2166 kJ, fra 271 grader (15 grader utenfor vinduet, bak Tromvik-halvøya), offshore 5 m/s. Appen viser "Flatt", 0,1 m.
1. Ordet er feil: med 2166 kJ og 2,3 m svell ute er det ikke flatt. Når årsaken til lav høyde er retningen (svell ute utenfor vinduet med lav eksponering), og energien ute er høy, skal ordet være "Treffer ikke", ikke "Flatt". "Flatt" bare når energien ute også er lav. Rett i klassifiseringen og test. **FERDIG (main): `rating.classify_low_rating()`, test 23, 144 av 1608 timer i dagens varsel bytter ord (0 stjerner endret).**
2. Diffraksjonsdempingen (ekstra demping av Hb når rå eksponering er 0) skal avhenge av perioden: langt svell bøyer seg bedre rundt land. Bruk samme p(T)-kurve som skjermingen i oppgave I (full demping ved 8 s eller kortere, 60 prosent av dempingen ved 14 s eller lengre). Kontroller at Grøtfjord 24. og 25.09 (kortere periode) fortsatt gir 0 stjerner, og vis hva denne timen blir. **FERDIG (main, via gren `natt/diffraksjon`): fysikk-kontrollør godkjent, stoppregelen slo ikke inn (8 av 1 608 timer opp, ingen 2+ innen 48 t), denne timen uendret (flat-sperren først). Kontrollørens spørsmål om Grøtfjord 279-284° står i STATUS.md.**
3. Stoppregelen gjelder: Grøtfjord har faste observasjoner med kortere periode, så dette er ikke samme tilfelle. Legg endringen i punkt 2 på egen gren med tabell og anbefaling hvis den slår inn. Punkt 1 kan gå på main.

### A. Energi (kJ) på alle spots, og myke lokale regler for Farstadsanden - FERDIG, Theodor sa ja - committet (se STATUS.md)

**Rydd 24.12:** Gjort 06.–07.10.2026 på main.
Energi = ρ g² H² T² / (16π), ρ = 1025, g = 9,81, altså ca. 1,96 × H² × T² kJ. Samme mål som surf-forecast. Kontroll for Farstad: 2,4 m 11 s = 1427, 3 m 11 s = 1981, 3 m 14 s = 3500, 4 m 15 s = 7400, 5,5 m 16 s = 14396, innenfor 5 prosent. Regn fra svell ute og svellperiode. Vis også energien med totalhøyde ute. Vis kJ for alle spots, i lista, på detaljsiden og i timestripa. Farstadsanden: myke lokale regler fra Magnus med "klype salt" (weight 0,7): energi full fra 3000 kJ, gradvis ned til 1500 kJ; høyvann koster 1 stjerne; offshore_strict. Loggene kan foreslå å myke opp reglene, aldri automatisk. Ferdig når: testene for formel og regler passerer, og kJ vises overalt.

### B. Langtidsvarsel 16 dager med sikkerhet i prosent - FERDIG, Theodor sa ja (committet sammen med Nordneset-fiksen)

**Rydd 24.12:** Gjort 06.10.2026 på main.
Svell: Open-Meteo GFS Wave med forecast_days 16. Vind: met.no så langt den rekker, deretter Open-Meteo GFS-vind. Merk kilden. Tre soner: BarentsWatch til bw_until, reservemodell til dag 7, langtid dag 8 til 16 (3- eller 6-timers verdier hvis forecast.json blir for stor). Sikkerhet i prosent per dag, ikke kapping av stjerner. Startverdier (sannsynlighet for treff innenfor én stjerne): dag 1: 90, dag 2: 85, dag 3: 80, dag 4: 70, dag 5: 65, dag 6 og 7: 55, dag 8 til 10: 40, dag 11 til 16: 30. Merket "anslag". Mål treffsikkerheten selv: arkiver varselet hver kjøring (data/forecast_archive/, små filer), sammenlign med varselet laget under 6 timer før og med loggene. Når en spot har minst 30 sammenligninger for et antall dager frem, bruk målt prosent ("målt"). Varsler bare for timer med sikkerhet 70 prosent eller mer. Logger-fanen: treffprosent per antall dager frem per spot. Ferdig når: Farstadsanden fredag 16. og lørdag 17. oktober vises med sikkerhet, og testene for soner, prosent og varsler passerer.

### D. Trykk for forklaring - BYGGET i designrunde 1 (gren `design/runde-1`, PR åpen, ikke merget)

**Rydd 24.12:** Overskriften er utdatert: `design/runde-1` ble flettet 09.10.2026 (PR #2). Forklaringsarket ble videreført i design B 4.0 (PR #36 og etter).
Alle tall og begreper skal kunne trykkes: surfehøyde, sett, signifikant høyde, svell ute, vindsjø, periode, kJ, retningstreff, eksponering, vindtype, tidevann, sikkerhet, stjerner, kilder (BarentsWatch, anslag, langtid). Trykk åpner et ark nederfra med: (a) hva det betyr, kort og enkelt, med et eksempel; (b) tallene for akkurat denne spoten og timen; (c) hvordan det er regnet ut (samme kjede som breakdown), og hvilke kilder. Fjern de små "i"-ikonene der arket erstatter dem. Ett felles forklaringsbibliotek (én fil med tekstene), så samme forklaring brukes overalt. Skjermleservennlig, fungerer med tastatur. Bygges sammen med C.

### F. Enklere logging - FERDIG (06.10.2026 natt), committet til main

**Rydd 24.12:** Gjort 06.10.2026.
Etter hvert gode vindu (3 stjerner eller mer i dagslys) for en favoritt: et "Var du der?"-spørsmål neste gang Theodor åpner appen, med ett trykk for flatt, dårlig, ok, bra og rått. "Logg fra bilde": velg et skjermbilde, appen foreslår tidspunkt (fra bildets metadata eller filnavn), og Theodor velger spot, stjerner og størrelse. Lagres som Observert med kilde. Bildet lagres ikke, bare loggen. Logg rett fra kartet: trykk og hold på skiva for å logge for den spoten og tiden.

### G. Overvåking av henteren - FERDIG (skyøkt 07.10.2026), committet til main

**Rydd 24.12:** Gjort 07.10.2026. Vakthunden kom i tillegg 16.10.2026 (PR #20).
Appen viser "Varselet er ikke oppdatert siden ..." øverst på lista og detaljsiden når forecast.json er over 6 timer gammel. Workflowen sender ntfy-varsel (curl, uavhengig av Python) hvis kjøringen feiler, og `fetch.health_check()` sender ett driftsvarsel per problem (en kilde mangler for alle spots, for få timer, ugyldige tall), høyst én gang per døgn per problem. Helsesjekk-rader i kilderapporten. Se STATUS.md.
Appen: vis tydelig advarsel øverst hvis forecast.json er mer enn 6 timer gammel ("Varselet er ikke oppdatert siden kl. X"). Workflowen: send ntfy-varsel til Theodor hvis henteren feiler, eller hvis en kilde (BarentsWatch, met.no, Open-Meteo, Kartverket) mangler for alle spots i en kjøring. En enkel helsesjekk i kilderapporten: alle spots har data, ingen tomme eller ugyldige tall, horisont som forventet.

### H. Mørketid i praksis - FERDIG (skyøkt 07.10.2026), committet til main

**Rydd 24.12:** Gjort 07.10.2026.
Lys for 15.11/21.12/15.01 for alle spots tabellført i STATUS.md (4-6 t skumring midt på dagen selv 21.12, aldri "mørkt hele dagen"). Beste vindu, dagbrikker og varsler bruker skumringstimene riktig. Rettet: timestripa skilte ikke skumring fra mørkt visuelt (nytt `--dusk`-token i begge moduser). Ny test (test_pipeline 12).
Kjør lysberegningen for alle spots for 15. november, 21. desember og 15. januar. Vis brukbart lys per dag og sjekk at timestripa, dagbrikkene, beste vindu og varsler oppfører seg riktig når det bare er skumring. Rett det som ikke fungerer.

### K. Mindre info i appen, mer ved trykk - BYGGET i designrunde 1 (gren `design/runde-1`, PR åpen, ikke merget)

**Rydd 24.12:** Overskriften er utdatert: `design/runde-1` ble flettet 09.10.2026 (PR #2), og appen er siden laget på nytt i B 4.0 (T3).
Appen viser for mye på en gang. Standard skal være enkelt, og detaljer skal komme når man trykker.
1. Lista: per spot bare navn, rating (farge og stjerner), surfehøyde, og vind som pil med type. Ingenting mer.
2. Detaljsiden, øverst: stjerner med ett ord ("Bra", "Blåst ut", "Treffer ikke"), surfehøyde, periode og vind. Så timestripa eller grafen.
3. Alt annet (svell ute, svellandel, energi, retningstreff, eksponering, tidevann, lys, vann og luft, kilder, lokale regler, sikkerhet) samles under én seksjon "Detaljer" som er lukket som standard og åpnes ved trykk.
4. Hvert tall eller begrep åpner forklaring ved trykk (oppgave D), med tallene for spoten og hvordan det er regnet ut.
5. Kartet: merke med farge og stjerner. Skiva og høydeplata som i dag, men høydeplata bare med surfehøyde og periode. Mer ved trykk.
6. Advarsler (kildene er uenige, BarentsWatch i le, gammel data) vises som én kort linje øverst, med forklaring ved trykk.
7. Bygges sammen med oppgave C (design) og D. Vis skjermbilder i mobilvisning før og etter.

### L. Testlab for treffsikkerhet (Theodor, skyøkt 07.10.2026) - BYGGET på gren `sky/testlab`, IKKE merget

**Rydd 24.12:** Overskriften er utdatert: testlaben er på main (`2183ec8`, 07.10.2026). `backtest.yml` kjører ukentlig og skriver «Testlab: ny kjøring»-commits.
`fetcher/backtest.py` re-rater alle tidspunkter med observasjoner (faste observasjoner fra CLAUDE.md, logger når LOGS_REPO finnes, benchmarks fra data/benchmarks.json) med varianter av ratingen, og skriver én tabell per variant pluss en samlet tabell til data/backtest/ (ukentlig workflow `.github/workflows/backtest.yml`, mandag 05:41 UTC, pluss manuelt). Varianter: grunnlinje, WW3-svell i stedet for GFS (uten surf_factor_prior for Unstad), energi med toppperiode (WW3 ptp1 eller gjennomsnitt × 1,25), begge WW3-svellene (beste teller), og vind rettet med målinger (oppgave M). WW3-arkivet (`fetcher/ww3_archive.py`, data/ww3/archive/) vokser hver uke. Leser og rapporterer bare - endrer aldri spots.json eller ratingen. Resultat og anbefaling: se STATUS.md ("Skyøkt (dag) 07.10.2026").

### M. Vindmålinger fra KystVær/Kystdatahuset i skyggemodus (Theodor, skyøkt 07.10.2026) - HOPPET OVER, ingen åpen kilde funnet

**Rydd 24.12:** Erstattet: Frost fra met.no brukes i stedet (`fetcher/wind_obs.py`, `c6ebfec` 07.10.2026). `FROST_CLIENT_ID` finnes nå, og «Vindmålinger (Frost): ny henting» committes på main. KystVær er ikke tatt opp igjen.
Fire sonderingsrunder i GitHub Actions (`fetcher/kystvaer_probe.py`, resultat i data/wind_obs/probe.md): Kystdatahuset sitt Open API (142 ruter) har ingen vær-/vindruter (bare AIS, skip, seilaser, ankring, los m.m.), KystVær-datasettet ligger bak en JS-portal uten lesbart endepunkt, og met.no Frost krever registrert client-id (ny konto = krever Theodors ja). Strukturen står klar (variant `vind_korr` i testlaben, filformat data/wind_obs/obs_*.json) hvis en kilde dukker opp. Kandidat-stasjoner per spot (ikke verifisert) i STATUS.md.

### 1. Unstad for lav høyde - FERDIG, Theodor sa ja

**Rydd 24.12:** Gjort (04.10.2026).
Fire observasjoner (26.09 kl. 14:45, 27.09 morgen, 28.09 kl. 13/"Safe to say it's firing") viste at Unstad rates for lavt, av to ulike årsaker. Først: retningsfaktor-fiksen (ja, også for Steinkrøssa - 51 grader skrått er normalt der svellet bøyer seg rundt en odde) og `surf_factor_prior`/`ideal_height`-justering i stedet for å senke `ideal_height` (ville skjult årsaken). Deretter (28.09): `sources_disagree` kappet stjernene når svellet ute var rett under 0,667 i eksponering, selv når BarentsWatch ved SPOTEN selv bekreftet treff - ny `bw_confirms` (retning innenfor 30 grader av facing OG høyde minst 0,35 m uten retningsfaktor) overstyrer nå det også. Fysikk-kontrollør fant en reell feil under review (overstyringen slo inn på `exposure()` sin "ukjent retning"-nøytralverdi 0,7 når `dir_offshore` manglet) - rettet, ny regresjonstest 9.3c. Stjernetabell viste 9 timer opp på Unstad (seks med 3 stjerner) i dagens live varsel - samme mønster som observasjonen, Theodors ja. Samtidig lagt til unntak i CLAUDE.md sin 2-stjerners stoppregel (retning som matcher faste observasjoner) og automatisk cache-versjonering for docs/sw.js (var ikke bumpet siden 26.09, ni commits). Se STATUS.md.

### 2. Vinden forsvinner fra onsdag kl. 12 - FERDIG

**Rydd 24.12:** Gjort.
met.no Locationforecast gir timesdata bare de første ca. 60 timene, deretter hver 6. time. Rettet med interpolering (`sources.weather_interpolate()`). Se STATUS.md.

### 3. Vindpila på spot-skiva ser rotete ut - FERDIG

**Rydd 24.12:** Gjort. Skiva er senere byttet ut i design B 4.0.
Den gikk tvers gjennom hele skiva, stakk ut på én side, og pilhodet havnet under ratingringen. Rettet: vindpil (vindvimpel) utenfor ratingringen, vindanimasjon klippet til skiva og lagt lavt i z-rekkefølgen, etikett (vindstyrke+type) låst til fire trygge hjørnesoner (ringens radius er for nær skivas egen kant til at en etikett kan følge vindretningen kontinuerlig uten enten å overlappe ringen eller stikke langt utenfor - målt empirisk). Tre runder fysikk-kontrollør: struktur/geometri, pilrotasjon som lekket inn i etiketten + "vind mangler" kunne kollidere med svellets retningsetikett, og et gjenstående smalt kollisjonsvindu i den fiksen. Alle rettet og empirisk re-verifisert. Merget til main. Se STATUS.md.

### 4. Grøtfjord: skill "blåst ut" fra ekte flatt - FERDIG

**Rydd 24.12:** Gjort (05.10.2026).
Oppfølging 05.10.2026: fire-delt grunn for 0/1 stjerne (Flatt/Blåst ut/Stormsjø/Treffer ikke), samme ord overalt i appen, vind-dominans fanges nå uavhengig av flat-sperren. Se STATUS.md.

### 6. Rett exposure_baseline.py (del C) - FERDIG

**Rydd 24.12:** Gjort.
Se STATUS.md.

### 7. Koble del C inn i ratingen - FERDIG

**Rydd 24.12:** Gjort.
Se STATUS.md.

### 8. Kysttoleranse i check_spot.py (oppfølging av Steinkrøssa-funnet i oppgave 7) - FERDIG, RAPPORT

**Rydd 24.12:** Gjort.
Ingen swell_window endret. Se STATUS.md.

### 9. Del B: eksponering lært fra BarentsWatch - FERDIG

**Rydd 24.12:** Gjort, men lært eksponering står fortsatt i skyggemodus (oppgave O er åpen).
Se STATUS.md.

### 10. Unstad: hvor ligger BarentsWatch sitt rutepunkt?

**Rydd 24.12:** Utdatert: oppgaven var «sannsynligvis unødvendig» alt da, og punktspørsmålet for Unstad lever videre i oppgave N og i strålefølgingen (S98, PR #80).
Trigg diagnose-workflowen (gh workflow run) hvis mulig, les ut punktet BarentsWatch valgte for Unstad, og regn avstand og retning fra punktet vi ba om. Bare rapporter, ikke flytt. Sannsynligvis unødvendig nå - oppgave 1 sin `surf_factor_prior`/`ideal_height`-justering løste Unstad (se STATUS.md).
