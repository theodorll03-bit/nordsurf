# Stad og Lista: forarbeid (punkt 8, natta 23.–24.12.2026)

Grenen `region/stad-lista-forarbeid` (fra origin/main 0dc9c00). Ingen PR, ingen endring i `spots.json`, `rating.py` eller `docs/`.
Henteren leser ingenting av dette. Filer:
- `data/kandidater/stad-lista-utkast.json`: utkast til spots.json-oppføringer (seks spots, ikke i bruk)
- `data/kandidater/bygget/<id>.json` og `<id>.png`: spotfabrikkens bygg og minikart for hoddevik, ervik, refviksanden, havika, renna-pisserenna og osthassel
- `data/kandidater/bygget/stad-lista-gjennomgang.csv`: spotansvarligs svar
- `data/kandidater/posisjoner.json`: posisjonsforslag med `satt_av` claude-stad-lista-2026-12-24

Ingen varseltjenester er brukt (ikke Surfline, surf-forecast, Magicseaweed, Windy, surfnerd eller breakfinder). Kildene er lest 24.12.2026.

## Spottabell

Posisjonen ligger ca. 100 m ut fra vannkanten, og facing er strandnormalen fra spotfabrikken (OSM-kyst ±150 m). Vinduet er fri linje til åpent hav (150 km) over GSHHS f med 300 m kysttoleranse. Havpunktet ligger langs midten av vinduet, med 10 km åpent hav rundt. BarentsWatch-punktet er bare **foreløpig**: det er første punkt langs facing med EMODnet-dybde på minst 8 m. BarentsWatch-snittet er ikke hentet.

| Spot | id | Posisjon | facing | Vindu | Havpunkt | BW-punkt (foreløpig) | Kilde for surfing | Spotansvarlig |
|---|---|---|---|---|---|---|---|---|
| Hoddevik | hoddevik | 62.122763, 5.157319 | 308,3 | [285, 316] | 62.1962, 4.8925 (16 km) | 600 m ut, 8,5 m | Wikipedia (Hoddevika), finn.no/reise, Wavelength 2014, surf-norge.no (skolesurf) | godkjent |
| Ervik | ervik | 62.166036, 5.110241 | 328,8 | [283, 335] | 62.24, 4.9159 (13 km) | 400 m ut, 8,7 m | nordfjord.no (winter surfing Stad), finn.no/reise, Wavelength | godkjent |
| Refviksanden | refviksanden | 62.002773, 5.081364 | 0,8 | [320, 357] | 62.2131, 4.906 (25 km) | 800 m ut, 9,5 m | bare The Surf Atlas (svak) | rett: trenger en kilde til, ellers parkeres |
| Store Havika | havika | 58.066635, 6.726168 | 253,4 → ca. 215 | [196, 264] → [184, 252] | 57.9852, 6.544 (14 km) | 800 m ut, 10,2 m (søkes på nytt) | Lista Bølgerytterforening (listaspotguide.no), Statsforvalteren 2017, Ecofact 944 | rett: facing, vindu, vern-grense |
| Pisserenna (Borhaug) | renna-pisserenna | 58.099, 6.5776 (flyttet fra land) | 279,9 → ca. 230 (rev) | [147, 311] → ca. [178, 300] | 58.0337, 6.4365 | 570 m V, må være ≥ ca. 13 m | LBF, Lister Friluftsråd, Friflyt 2024 | rett: facing, vindu, BW, høyder |
| Østhassel | osthassel | 58.065465, 6.642036 | 165,5 → ca. 210 (point) | [112, 281] | 57.9787, 6.5938 (10 km) | 200 m, 8,0 m → 1 000–1 100 m, 17–22 m | LBF, Lister Friluftsråd | rett: facing, BW, høyder |

En pil (→) viser spotansvarligs foreslåtte retting. Rettingen er **ikke gjort** i byggfilene, bortsett fra at Pisserennas posisjon er flyttet. Fralandsvinden er standard (motsatt facing ±45°) og ubekreftet. Tidevann: Hoddevik, Ervik og Refviksanden får Måløy, mens Kartverket ikke ga noe tidevannssted for de tre på Lista.

### Hva kildene sier (utdrag)
- **Hoddevik.** Wikipedia: «a village and surf beach … exposed to west swells … very wind-sheltered». finn.no/reise: «en av Norges vakreste og beste surfesteder». Wavelength (2014): «the perfect right created by the harbour at the north end», med SV–V svell og østlig vind gjennom dalen. Høyre ved moloen er en egen point og er ikke tatt med (kandidaten hoddevik-right).
- **Ervik.** nordfjord.no: «The sandy beach Ervikstranda gets swells from the southwest and northwest and is where you'll find most of the waves». finn.no advarer mot strøm og vrakrester. Wavelength: kraftigere ved lavvann.
- **Refviksanden.** The Surf Atlas: «arguably the most beginner-friendly and logger-friendly wave in Norway», bedre ved høyvann over revene. Wikipedia og fjordnorway nevner ikke surfing.
- **Store Havika.** LBF: «Listas premier spot for learning to surf. It is a beach break … swell 0.5-2 meters … picks up fast as long as there is south in the swell». Klubbens nål ligger på 58.06735, 6.72810.
- **Pisserenna.** LBF: «go-to spot for full-on radical waveriding all year round … Experts only … Come 2 meter swell the break start to work … 2-4 m». Lister Friluftsråd: «Kun for viderekommende og eksperter!»
- **Østhassel.** LBF: «Good spot on bigger days of westerly directions. Starts working when swell reaches 3 meters». «Phantoms» mellom pynten og Rauna er en egen bølge og er ikke tatt med.

### Utelatt
- **Ingen surfekilde funnet:** Eltvika, Drage, Seljesanden, Lista fyr/Vestre Hauge, Bausje, Brekne og Kråkenesvika. Seljesanden har heller ingen fri linje til åpent hav i GSHHS.
- **Flatvann ifølge LBF:** Kviljo/Kviljosanden («no waves reach shore»), Nesheim, Husebysanden og Bispen.
- **Vetvika (Bremanger):** bare turistkilder, og stedet nås bare til fots eller med båt.
- **hoddevik-right (moloen):** point, venter til Hoddevik selv er på plass.

## Verneområder og ferdsel
Treffene er slått opp i Naturbase for de nye posisjonene. Forskriftene er lest på Lovdata.
- **Stad marine verneområde** (forskrift 2024-12-20-3357) dekker sjøen ved Hoddevik og Ervik (0 m). Forskriften har ingen bestemmelser om surfing, ingen ferdselsforbud og ingen perioder. § 4 g unntar ferdsel med båt. Statsforvalteren svarte i høringen (2022): «surfing kan halde fram ved marint vern i området». Dekkjene naturreservat (myr, på land) ligger 634 m fra Ervik, og Høgfjellet (sjøfugl) 1 328 m unna. Høgfjellet-forskriften (1993-05-28-457) er ikke lest. Refvikvatnet naturreservat ligger 1 316 m fra Refviksanden, og den forskriften er heller ikke lest.
- **Lista har ingen sesongordning som Jæren.** Forskriftene nevner ikke brett, men fuglefredningsområdene forbyr «unødig forstyrrelse». Statsforvalterens forvaltningsplan tolker det slik at vind- og brettsport ikke er tillatt i fuglefredningsområdene, hele året. Planen ble godkjent i 2021 og åpnet for bølgesurfing og SUP i **østre del av Havika** (Ecofact 944, 2023, s. 33).
  - **Store Havika:** posisjonen ligger inne i Havika fuglefredningsområdes polygon (1987-08-28-724, 0 m), antatt i den tillatte østre delen. Grenselinjen er **ikke verifisert**, fordi sonekartet ikke ble lest (prep.statsforvalteren.no krever innlogging). Kviljo-fredningsområdet ligger 285 m unna.
  - **Pisserenna:** Listastrendene landskapsvernområde ligger 30 m unna og har bare forbud mot inngrep og motorferdsel. Lister Friluftsråd lister spoten som tillatt.
  - **Østhassel:** Listastrendene ligger 0 m unna og Fuglevika fuglefredningsområde (1987-08-28-726) 364 m unna. Forvaltningsplanen har en trasé gjennom Fuglevika ut til Østhasselneset.

## Spotansvarlig
Spotansvarlig er kjørt med instruksen i `.claude/agents/spotansvarlig.md`, som en generell agent fordi agenttypen ikke var registrert i økta. Svaret står i `bygget/stad-lista-gjennomgang.csv`. Kort fortalt:
- **Godkjent (forbehold om flyfoto):** Hoddevik og Ervik.
- **Rett:** de fire andre.
  - Pisserenna sto på land. Det er rettet, og spoten er bygget på nytt.
  - Facing går mot kildene for Havika, Østhassel og Pisserenna.
  - Vinduene må strammes etter OSM-skjær for Havika og Pisserenna.
  - BarentsWatch-punktene for store-dag-spotene ligger i brytesonen.
  - Refviksanden trenger en kilde til.
- **GFS-noder:** Hoddevik, Ervik og Refviksanden deler GFS-node (62,25, 5,0), og de tre på Lista deler (58,0, 6,5). Det har en fysisk grunn, og spotene får ikke like tall.

## Gjenstår før S3 (bygging)
1. Sjekke alle nålene på norgeskart eller flyfoto.
2. Gjøre spotansvarligs rettinger for havika, renna-pisserenna og osthassel: facing, vindu og høyder for rev og point (Theodor setter dem).
3. Hente BarentsWatch-snittet (find_bw_point.yml) og velge punktet etter regelen fra 15.10, med dypere krav for Pisserenna og Østhassel. Det er ikke gjort, fordi det krever API-nøkkelen.
4. Verifisere grensa i Havika mot Statsforvalterens sonekart, og lese forskriftene for Høgfjellet og Refvikvatnet.
5. Finne en kilde til for Refviksanden eller parkere den. Avgjøre om Østhassel (bare fra 3 m) er verdt en spot.
6. Kallbudsjett, fysikk-kontrolløren, skjermbilder og spotansvarlig på nytt, som for Jæren.
