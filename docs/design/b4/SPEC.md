# Nordsurf design B 4.0 «Papir»

Godkjent av Theodor 09.11.2026 («Det ser veldig bra ut»). Laget i samtale med Claude etter fire runder med designagenter. Denne fila er fasiten for utseendet. Skissene ligger i `skjermer/` (PNG) og `kilde/` (HTML-maler). Bildene i skjermer/ og foto/ inneholder EOxCloudless-satellittbilder med lisens CC BY-NC-SA. De skal ALDRI inn i git eller docs/. Bruk dem bare som referanse.

## 1. Seks regler

1. **Papir først.** Om dagen er bakgrunnen Skum (#F2EFE8), og marineblå (#002941) er blekk: tekst, land på kartet, streker og knapper. Det mørke temaet heter **mørketid**. Det er det samme designet med marineblå bakgrunn. Appen følger systemets lys/mørk-innstilling.
2. **Korall betyr god surf, og bare det.** Korall brukes på tall fra 4 og opp, beste vindu, og svellpila når svellet er inne i vinduet og timen har 4 eller mer. Tapte poeng er aldri korall. Det brukes aldri på tekst under 24 px i dagtema, og aldri i bilder.
3. **Lyseblått (#B6DFED) er vann og data.** Det brukes på grunnvannsbåndet langs kysten på kartet og på tidevannsbåndet. Det er aldri tekstfarge. Surfehøyden (tallet og stolpene i timestripa) er blekk, ikke lyseblått.
4. **Sekundærtekst er varm grå,** ikke blå.
5. **Stor forskjell i størrelse.** Hver skjerm har ett stort tall eller navn. Etiketter er små (11–12 px). Mellomstørrelsene er tatt bort.
6. **Ingen bokser.** Det er ingen kort og ingen omrissede merkelapper, og listene på mobil har ingen streker mellom radene. Seksjoner skilles med en dobbel strek som i en tidevannstabell. Tabeller på web har tynne radlinjer.

## 2. Farger (tokens)

| Token | Dag (papir) | Mørketid |
|---|---|---|
| bg | #F2EFE8 | #002941 |
| ink (tekst, land, streker) | #002941 | #F2EFE8 |
| muted (sekundærtekst) | #5E5A51 | #B5B0A6 |
| hair (tynne linjer) | #D8D2C6 | #244D63 |
| outline (ruter, tomme felt) | #B9B2A4 | #5D6F78 |
| signal (korall) | #C05151 | #FD6E6E |
| on-signal (tall i korallrute) | #F2EFE8 | #002941 |
| god (havfargen, fyllet for 3) | #1F6E78 | #2F9BA2 |
| paa-god (tall i ruta for 3) | #F2EFE8 | #002941 |
| data/vann | #B6DFED | #B6DFED |
| tidevannsbånd, opasitet | 0,55 | 0,16 |
| kartland | #002941 | #E3D3B0 (sand) |
| stedsnavn på land | #F2EFE8 | #002941 |
| mørk time, skygge | rgba(0,41,65,.12) | rgba(0,0,0,.38) |
| skumring, skygge | rgba(0,41,65,.05) | rgba(0,0,0,.18) |
| ikke nådd stjernesegment | rgba(0,41,65,.07) | rgba(242,239,232,.10) |
| skravur (data mangler) | rgba(0,41,65,.35) | rgba(242,239,232,.35) |
| tekst/pil i mørk time | #8A8478 | #7E8A8F |
| svell utenfor vinduet (pil) | #8A8478 | #8C9AA0 |

Kontrast (WCAG): ink på bg 13,1:1. Muted på bg er 5,98:1 om dagen og 6,98:1 i mørketid. #C05151 på Skum er 4,03:1, så det holder bare for stor tekst (minst 24 px fet) og grafikk. Liten tekst i korall er ikke lov i dagtema. Havfargen på bg er 5,14:1 om dagen og 4,54:1 i mørketid, og tallet i ruta har det samme mot fyllet. Sand er aldri bakgrunn for tekst i en annen farge enn navy (10,2:1).

## 3. Skrift

- **Martian Mono** (variabel: bredde 75–112,5, vekt 100–800) brukes til tall, klokkeslett, spotnavn, etiketter og faner. Store navn og tall har font-stretch 87,5 %. Navn over 12–13 tegn får 75 %.
- **Familjen Grotesk** (400/600) brukes til setninger, overskrifter og forklaringer.
- **Vekter:** Martian 500 (etiketter) og 800 (tall, navn, titler, knapper og valgt fane). Familjen 400 og 600. 700 finnes ikke (fase 4, del 2).
- Begge har OFL-lisens og kan ligge selv i docs/fonts.

| Rolle | App | Web | Spesifikasjon |
|---|---|---|---|
| Spotnavn, hero | 60/54 | 144/124 | Martian 800, VERSALER, stretch 87,5 % |
| Stort tall (dagens tall) | 76/64 | 128/104 | Martian 800, stretch 87,5 %, tabulære tall |
| Beste vindu («10–13») | 44/40 | 64/56 | Martian 800, signal |
| Svellhøyde | 56/52 | 96/88 | Martian 800 |
| Overskrift | 30/34 | 60/64 | Familjen 600, −0,02 em, én setning per linje |
| Brødtekst / dom | 16–18/22–26 | 18/27 | Familjen 400 |
| Liste: navn | 20/22 | 26 | Martian 800, VERSALER |
| Liste: tall | 44/40 | 44/38 | Martian 800 |
| Etikett | 11/14 | 12/16 | Martian 500, VERSALER, 0,04 em, muted |
| Seksjonstittel | 12 | 12 | Martian 800, VERSALER, ink |
| Tall i rader, titler i ark (`--t-data`) | 22/24 | 24/26 | Martian 800 eller Familjen 600 |
| Setninger i rader og felt (`--t-tekst`) | 16/22 | 16/22 | Familjen 400 |
| Sekundærtekst (`--t-liten`) | 14/20 | 14/20 | Familjen 400, muted |
| Kreditt (`--t-kreditt`) | 11 | 11 | Martian 400, muted |

Høyst rundt 8 etiketter med versaler per mobilskjerm. Minste tekst er 11 px.

## 4. Avstand og seksjoner

- Avstandsskala: 4, 8, 16, 24, 40, 64. På web kommer 96 og 144 i tillegg. All luft (padding, margin, gap) er et trinn eller et navngitt unntak, se «Fase 4, del 2» i §9.
- **Seksjonsstart:** 2 px ink-strek, 3 px luft, 0,75 px ink-strek, 8–10 px luft, så tittelen (venstre) og eventuelt en kommentar i muted (høyre).
- **Lister på mobil:** ingen streker mellom radene, men 20–24 px luft.
- **Tabeller på web:** 1 px hair mellom radene.
- **Knapper:** primærknappen er massiv ink med bg-farget tekst. Sekundærknappen har 2 px ink-kant. Trykkflater er minst 44 pt.

## 5. Vurderingen på skjermen

- **Tall fra 0 til 5 i stedet for stjerneikoner** i lister, på kart og i ukeoversikter. Tallet er det samme som dagens stjerner, så ingenting i modellen endres. Ordet etter tallet hentes fra ordene appen allerede har i strings.js. Ordene i skissene (FLATT, KNAPT, SURFBART, BRA, VELDIG BRA, TA FRI) er bare plassholdere, og Theodor velger.
- **Korall fra 4 og opp:** tallet, ruta i ukeoversikten, ringen på kartet og beste vindu. Fra 0 til 3 er det ink.
- **3 har havfargen som fyll** (S49 a, svar.md 26.11.2026 kl. 20.20): #1F6E78 om dagen og #2F9BA2 i mørketid. Det gjelder ruta (`.vurd-m`: ukeradene, dagvelgeren, KL.-blokka), segmentene i timestripa, rutene i tabellen og «3» i «Neste 7 dager» på PC, og ringen på kartet. Ordet («Bra») og det store tallet alene er fortsatt ink. 1 og 2 er omriss som før, og korall er fortsatt bare 4 og 5.
- **Tapte poeng:** stiplet blekk-omriss i timestripa, bare for valgt time, og grunnen skrevet ut som tekst i KL.-blokka («−1 TIDEVANN», «−2 VIND»). Aldri korall (designrevisjonen fase 3).
- **Data mangler:** skravur.
- **Mørke timer** (sola lavere enn −6°, borgerlig skumring) får ingen vurdering på skjermen. Kolonnen skygges, piler og tall blir grå, og overskriften sier «BARE LYSE TIMER FÅR TALL». Modellen kan regne som før, dette er bare visning.
- **Ukeoversikt per spot:**
  - 7 ruter på 24 pt med tallet inni.
  - Korall fylt fra 4 og opp. Ellers 1 px outline og ink-tall, og 0 skrives i muted.
  - 12 pt ekstra luft etter dag 3, fordi dag 4–7 er usikre.
  - Dagnavn (LØ SØ MA …) står under rutene, og i dag er fet.
- **Timestripa på forsiden (web):** 13 ruter for 06–18. Korall betyr 4–5, ink 3, outline-farge fylt 1–2, tomt omriss 0 og skygge mørkt. Forklaringen står under tabellen.

## 6. Skjermene

### A. App, Hjem (`skjermer/1-app-hjem-dag.png`, `2-app-hjem-morketid.png`, kilde `kilde/B4-hjem-app.dc.html`)

1. **Topplinje (44 pt):**
   - Til venstre: «LØR 14.11 · LYS 07:45–15:10» (etikett).
   - Til høyre: «Fra Tromsø ▾». Det er utgangspunktet for kjøretid, og brukeren kan bytte det eller bruke posisjon med tillatelse.
2. **Overskrift:** to korte setninger, én per linje, laget av dataene. Den MÅ stemme med lista under. Hvis lista sier at vinden ødelegger, skal overskriften ikke si «flatt».
3. **Kart, 220 pt, kant til kant:**
   - MapLibre-kartet (PR #15) med ny stil:
     - Hav = bg.
     - Land = kartland.
     - Et grunnvannsbånd på 6–7 px i #B6DFED tegnes som linje under landfyllet.
     - Stedsnavn står på land i Martian 11, versaler, 0,2 em sperring.
   - **Spotmarkør = Vinduet-merket i liten utgave:**
     - En ring på 18 pt med 3 pt strek.
     - Åpningen (84°) peker mot midten av spotens svellvindu.
     - Ringen er korall fra 4 og opp, ellers ink.
     - Bak ringen ligger en bg-farget skive på 26 pt.
     - Etiketten er Martian 12/800, versaler, med tallet etter, og har en bg-farget glorie.
   - Markører nærmere enn 24 pt slås sammen (for eksempel «TROMVIK · GRØTFJORD 2»).
   - Lag markørene og svellkilen som ekte MapLibre-lag (symbol, line og fill), ikke som HTML-overlegg oppå kartet. Da virker de også når kartet vippes i 3D senere (privat/ideer/3d-kart.md).
   - Kreditering under kartet: «Kart: Kartverket», eller kilden som faktisk brukes.
4. **FAVORITTER** (seksjonsstart, til høyre står «REDIGER»). Hver rad:
   - Tallkolonne på 44 pt.
   - NAVN.
   - Metalinje: «REGION · KJØRETID · ORD · −N ÅRSAK».
   - Setning i Familjen 16/22, ink (ikke muted), laget av forklaringen (explain.js).
   - Valgfri OBS-linje med siste observasjon fra loggene, yngre enn 7 dager: «OBS 08:50 «Krapp og rotete …»».
   - Ukeoversikt.
   - Den første favoritten med 4 eller mer får et kornfoto på 120 pt over navnet.
5. **Fanelinje:** HJEM / UTFORSK / LOGGER i Martian 11. Den aktive fanen er fet og ink, med fylt ikon.

### B. App, spotside under Utforsk (`3-app-spot-dag.png`, `4-app-spot-morketid.png`, kilde `kilde/B4-app.dc.html`)

1. **Kornfoto, 220 pt.**
   - Tilbakeknapp på en bg-farget plate: «‹ UTFORSK», eller «‹ HJEM» når man kom fra Hjem. Navigasjonsstakken skal bevares.
   - Favorittknapp.
2. **Navneplate** i bg-farge uten kant, som overlapper bildet med 34 pt. Navnet står i 60 px.
3. **Metalinje:** «LOFOTEN · 7 T FRA TROMSØ · LØR 14.11».
4. **Dom:**
   - Til venstre: dagens tall (76 px) + ord + «I DAG».
   - Til høyre: «BEST» over vinduet i 44 px korall.
   - Under: setning i Familjen 18/26.
5. **Faktalinje:** LYS · LUFT · FØLES · VANN · OPPDATERT. Vis bare det vi har data for.
6. **KL. hh** (seksjonsstart, til høyre timens tall + ord + grunn):
   - Surfehøyden ved spoten stort: «1,4–1,8 m» + kroppsmålet («Skulder- til hodehøyt»). Fase 3: før stod svellet ute her.
   - Under står tre linjer: SVELL UTE (tall + «12 s · fra VNV 301°»), VIND (tall + «fralands · kast 7») og TIDEVANN (tall + «↑ høy 16:44»), med små piler og symboler.
7. **TIME FOR TIME** (06–18). Samme interaksjon som i dag: dra, piltaster og skjult range-input for VoiceOver.
   - Bar på 4 px over beste timer.
   - Fem segmenter per time.
   - Vindpil og styrke.
   - Tidevannskurve med spotens foretrukne bånd og stiplet korall der tidevannet koster.
   - NÅ-linje.
   - Mørke timer som i punkt 5 over.
8. **RETNING KL. hh:**
   - Skive på 168 pt med kornfoto: hele skiva på 30–35 % opasitet, og vinduets sektor i full styrke.
   - Ringen er brutt ved vinduet, og offshore-buen er markert.
   - Svellpila er korall når svellet er i vinduet.
   - Forklaring til høyre: SVELL FRA / VIND FRA / VINDU.
9. **Kilder** i ett avsnitt i muted. Sikkerheten står på egen linje over, med 44 px trykkflate.

### C. Web, spotside (`5-web-spot.png`, kilde `kilde/B4-web.dc.html`)

1. **Topp:** logo, HJEM / UTFORSK / LOGGER, søkefelt med 2 px understrek og knappen «MØRKETID».
2. **Kornfoto 420 px** med navneplate i 144 px som overlapper med 64 px.
3. **12-kolonners rutenett:**
   - Dom i kolonne 1–5.
   - KL. hh i kolonne 7–9, med svellhøyde i 96 px.
   - Skive på 300 px i kolonne 10–12.
4. **NESTE 7 DAGER:**
   - 7 kolonner med store tall (48 px), ord, årsak, beste vindu og surfehøyden ved spoten.
   - Valgt dag har en 4 px ink-strek over seg, de andre har hair.
5. **TIME FOR TIME:**
   - Tabell for 06–19 med etikettkolonne på 144 px.
   - Rader: KL / VURDERING / SURF m (tallet over en stolpe i blekk, fast skala per spot) / SVELL FRA / VIND / TIDEVANN.
   - Hold musa over en time for å velge den.
6. **SPOTTEN:**
   - Kartfigur med svellvindu, fralandssektor, svellpil og TOPP.
   - Bildetekst: «FIG. 1 · UNSTAD, NORD OPP. Flyfoto: …».
   - Ved siden av: OM SPOTTEN-liste.
7. **Bunn:** seksjonsstrek, logo, kilder og lenker.

### D. Web, forside «Beste i dag» (het «Beste nå» i skissa, `6-web-forside.png`, kilde `kilde/B4-hjem-web.dc.html`)

1. **Datolinje og overskrift** (60/64), som må stemme med tabellen.
2. **Filtre:** I DAG / I MORGEN (segmentert, aktiv er fylt ink) og regioner som tekstfaner med 3 px understrek.
3. **Hovedbilde 1296 × 440** med papirplate:
   - «01 · BEST I DAG · …», spotnavnet i 120 px, tall, ord, svell og «BEST 10–13».
   - BEST-vinduet har en håndtegnet korall-ring rundt seg. Det er det eneste håndtegnede elementet i hele produktet.
4. **BESTE NÅ:** tabell med #, SPOT (navn + region · kjøretid), I DAG (tall + ord + grunn), BEST, SVELL og 06–18.
5. **NESTE 7 DAGER, matrise uten bokser:**
   - Tall fra 4 og opp: 48 px korall.
   - Tallet 3: 30 px ink.
   - 0–2: 18 px muted.

## 7. Bilder: «Trykk» om dagen, «Lodd» i mørketid

Theodor liker kornet godt, og det skal beholdes som det er. Behandlingen er beskrevet i `foto/behandle.py` (blå) og `foto/trykk.py` (varm):

1. Gjør bildet om til gråtone.
2. Strekk mellom 1. og 99. persentil, med gamma 0,85.
3. Legg på korn FØR fargekartet: sigma 0,06–0,07. Partikkelstørrelsen er 1,6–2,5, og kornet skaleres opp bilineært. Det er dette som gir «film»-kornet.
4. Legg på fargekart (rampe):
   - Dag «Trykk»: #1F2A30 → #5C5A53 (0,35) → #B9B2A4 (0,7) → #F2EFE8. Maks 0,93.
   - Mørketid «Lodd»: #00131F → #002941 (0,3) → #B6DFED (0,9) → #F2EFE8. Maks 0,82 i header, ellers 1,0.

Øvrige regler:
- Aldri korall i bilder, og aldri tekst rett på bilder. Bruk plater.
- Skissene bruker EOxCloudless (kun ikke-kommersielt). I appen skal bildene komme fra Kartverkets skyfrie Sentinel-2-mosaikk (CC BY 4.0) eller Theodors egne bilder og dronebilder.
- Norge i bilder/Geovekst kan vises, men ikke kopieres, committes eller precaches.
- Bildetekst med fotograf og kilde står under bildet, i Martian 10–11.

## 8. Tilgjengelighet og tekst

- Farge er aldri eneste bærer av mening. Tallene står i rutene, og grunnen står som tekst.
- VoiceOver-etiketter finnes i malene: skiva, timestripa, ukeoversikten og tidevannet. Ta dem med.
- Tekst i appen er på norsk. Enheter skrives med små bokstaver (1,7 m · 12 s · 5 m/s).
- Vinden beskrives som fralands, pålands, skrått pålands eller sidevind, med de samme ordene i «Hvorfor» (S42 b, svar.md 24.11.2026 kl. 22.25).
- Ingen pseudo-presise ord («MODELL 00Z» bare under Data/Kilder).
- Overskrifter og setninger lages av dataene og skal aldri si noe som lista motsier.

## 9. Endringer etter designrevisjonen 21.11.2026

Fase 1 (24.11.2026, plan i `privat/designrevisjon-2026-11-21/PLAN.md`). Der dette avsnittet og resten av fila spriker, gjelder dette.

- **Toppbildet er kortere.** Mobil 160 px (§6B sa 220). Web 260 px (§6C sa 420), og spotnavnet på web er 96/84 (§3 sa 144/124). Dommen skal stå i første skjermbilde.
- **Under toppbildet står én linje:** «Sentinel-2 · Copernicus/Kartverket · CC BY 4.0», med lisensen som lenke (44 px trykkflate). Hele krediteringen står under Kilder nederst.
- **Fyllet for 1 og 2** er et eget token, `--lav`: #8A8478 om dagen (3,24:1 mot papiret) og #8FA0A8 i mørketid (5,57:1). Før var det outline-fargen (1,83:1). Tallet oppå fyllet er `--paa-lav`.
- **Nullene** står i muted med vekt 500 og tynn ramme (hair). Aldri strek, for strek betyr at tallet ikke vises: det mangler, eller timen er mørk (S45 5 a, se «S45» nederst).
- **Ringen rundt «Best»** på forsiden tegnes bare når dagen har 4 eller 5, i korall. Ellers ren tekst.
- **Etiketter** er 12/16 også på mobil (§3 sa 11/14), med sperring 0,02 em (§3 sa 0,04). 11 px brukes bare til kreditt.
- **Faktalinja** (LYS, LUFT, VANN) og datoene i dagvelgeren står i ink.
- **«Hvorfor»** er en tabell med etikett, verdi og virkning, og sier «poeng», ikke «stjerner».
- **Dag 8 og utover** på web-spotsiden har etiketten «UKE 2 · USIKKER» og stiplede ruter.
- **I mørketid** har toppbildene en 1 px kant i hair.
- **Desimalkommaet** i store mono-tall står i `.des`, som trekker sifrene sammen.

Fase 2 (24.11.2026, «B 4.0 ferdig på mobil»). Der dette avsnittet og resten av fila spriker, gjelder dette.

- **Topplinja på mobil-Hjem (§6A punkt 1)** har to linjer: ordmerket (21 px høyt) til venstre og «FRA TROMSØ» med en vinkel ned til høyre, og datoen og lyset på linja under. «FRA TROMSØ» åpner Innstillinger, der området velges. Startstedet kan ikke byttes der ennå.
- **Under favorittene på mobil-Hjem** står «SPOTS I <REGION>» (§6A har bare favoritter): regionene som tekstfaner med 3 px strek under den valgte, og spotene som favorittraden uten setning. Radene står etter dagens tall, så kjøretid.
- **Er dagens lys over** for spotene mobil-Hjem viser, viser radene i morgen, og over lista står én linje: «Mørkt nå. Tallene gjelder i morgen.»
- **Fanelinja (§6A punkt 5)** har fire faner: HJEM, UTFORSK, LOGGER og SØK. Den valgte er fet med 3 px blekkstrek under ordet. Ikonene er ikke fylt for den valgte.
- **Én knappefamilie (§4):** primær er massiv blekk, sekundær har 2 px blekk-kant, begge med rette hjørner og Martian i versaler. Valg av én (dag og utsnitt på Utforsk, størrelse og vind i loggarket) er brikker i samme form, og den valgte er fylt. Regioner er tekstfaner.
- **Valgt** er 3 px blekkstrek under for faner og dager, også i «Neste 7 dager» på web (§6C punkt 4 sa 4 px over). Segmentet I DAG / I MORGEN og brikkene er fortsatt fylt når de er valgt (§6D punkt 2).
- **Tilstander:** musa over toner flaten (`--hover`) eller gir 1 px strek under tekstknapper og faner. Trykk toner sterkere (`--trykk`). Den fylte knappen snus når musa er over. Fokus er én ring, 2 px blekk med 2 px luft.
- **Dagvelgeren på mobil-spotsiden (§6B)** står under krediteringslinja og over dommen, ikke under «Time for time» (§6B punkt 7). Den blir stående øverst når siden rulles, med 0,75 px blekkstrek under.
- **Listeraden** i Søk, Utforsk og lista utenfor kartet: tallet i ruta, NAVN i Martian, stedet som etikett og ordet til høyre. Ingen streker mellom radene på mobil (regel 6), 1 px hair på web.
- **Flaten over kartet** for valgt spot på Utforsk starter med seksjonsstreken og går kant til kant. Den har ingen ramme.
- **Skjemafelt** (Innstillinger, loggarket) har 2 px blekkstrek under, som søkefeltet, og ingen boks.
- **Tidevannsregelen på mobil-spotsiden:** en kort setning på egen linje under TIDEVANN-raden i KL.-blokka («Best på lav til middels vannstand»). Spots uten regel har ingen linje.
- **Ikonet** (`docs/icon.svg` og PNG-ene i `docs/icons/`) bruker tokenene #F2EFE8 og #002941.
- **Lave skjermer (under 700 px i høyden) på mobil-spotsiden:** luften mellom dom, faktalinje og KL.-blokk er 4, 8 og 16 px, og setningen under dommen er 16/22 (§3 sier 16–18/22–26). Da får dag, dom og time plass over fanelinja etter dagbytte på 360 × 640 og 390 × 663. Høyere skjermer har luften fra §6B.
- **Nedtrekkslister** tegnes av appen (44 px, 2 px strek under, vinkel i blekk), ikke med nettleserens egen form.
- **Metalinja i radene på mobil-Hjem** er «STED · FORELØPIG · KJØRETID · ORD · −N ÅRSAK» (§6A sier «REGION · KJØRETID · ORD · −N ÅRSAK»): merkene «Foreløpig» og forbudet står etter stedet, i favorittene og i regionradene. Linja brytes bare mellom leddene.
- **Regionradene på mobil-Hjem har «Nå» sist i metalinja** (S38 1 b, svar.md 24.11.2026 kl. 22.25): «STED · FORELØPIG · KJØRETID · NÅ ORD HØYDE», for eksempel «Kvaløya · ca. 45 min · Nå Smått 0,6–0,8 m». Ordet og høyden gjelder nå-timen, tallet til venstre er dagens. Er nå-timen mørk, står «Nå Mørkt» uten tall. Leddet erstatter dagens ord og «−N årsak» i regionradene. Favorittradene er som før. Viser lista i morgen («Mørkt nå. Tallene gjelder i morgen.» over lista), står dagens ord uten «Nå».

Fase 3 (25.11.2026, «riktig tall størst», godkjent av Theodor 21.11). Der dette avsnittet og resten av fila spriker, gjelder dette.

- **Det store tallet i KL.-blokka er surfehøyden ved spoten** (samme høyde som listene, regel (c) i `heightMForDisplay`), med kroppsmålet under. Et spenn («1,4–1,8») står i tre firedeler av størrelsen. Tallet står alltid på én linje, og skriften krymper når kolonnen er smal (PC 1024 til 1320 px). Er ordet Flatt eller Treffer ikke, står «–» stort og ordet under. Uten poeng vises høyden fra 0,3 m, likt i KL.-blokka, stripa og listene (`hoydeVist` i ui.js), aldri «0,0 m». I en mørk time står «–» uten tall og uten ord under (S45 5 a, se «S45» under). SVELL UTE er en rad over VIND og TIDEVANN. Mangler svellet i en time med andre tall, står raden med «–» og «Mangler data», og periode og retning når de finnes.
- **To høyder står aldri umerket:** dommen har dagen under ordet («I DAG», «I MORGEN») og KL.-blokka har «KL. 09».
- **Lister og dagkolonner viser surfehøyden ved spoten,** ikke svellet ute: favorittene og regionradene på mobil-Hjem, tabellen på PC-forsiden (kolonnen heter SURF), Søk, Utforsk (kortet og listene) og «Neste 7 dager» på PC-spotsiden. Er ordet Flatt eller Treffer ikke, står «–» der høyden skulle stått.
- **Timestripa** har surfehøyden som stolper i blekk med fast skala per spot: 0 til `max_height` (spots.json). En tynn stiplet linje i muted står ved nedre grense i `ideal_height`, med tallet utenfor timene: i margen til høyre på mobil (44 px), i etikettkolonnen på PC. Tallet dekker aldri en stolpe. Med stor tekst på mobil står det over stripa. Mangler høyden i en time, også en time med vurdering, er stolpeplassen skravert, aldri tom eller lav. Flatt og Treffer ikke har ingen stolpe, bare grunnlinja. Mørke timer har stolpen i dim. På PC står tallet over stolpen, i raden SURF m (erstatter SVELL m).
- **Tapte poeng** er stiplet blekk, bare på valgt time (§5). Teksten («BLÅST UT · −2 VIND») står på egen linje under «KL. hh».
- **Svellpila** (KL.-blokka, skiva og minikartet) er korall bare når svellet er inne i vinduet og timen har 4 eller mer. Inne i vinduet ellers: blekk. Utenfor: grå som før. Buene på minikartet følger pila.
- **Ordet etter tallet er karakteren** (Flatt, Dårlig, Ok, Bra, Veldig bra, Rått). Ved 0 er det «Ikke surfbart», bortsett fra Flatt og Smått. Årsaken (Blåst ut, Treffer ikke, Stormsjø, Grøtete) står på egen linje: i dommen, i KL.-blokka, i listeraden, på kortet i Utforsk og i dagkolonnene på PC.
- **Overskriften gir råd på dårlige dager:** har ingen favoritt 2 eller mer den første dagen, og en senere dag har det, blir overskriften «Lite å hente i dag. Unstad er best, lørdag.» Mangler tallet hos én av spotene, eller er lyset over hos én av dem, står setningene som før («Ingen surf resten av dagen.»). Dager uten noe tall (mørkt, forbud) sies også som før.
- **Søk er lik Hjem** (S44 3): er timen mørk, står «Mørkt» uten tall. På kortet i Utforsk står «–» under SURF, verken høyde eller ord.
- **Skjermleseren** får det raden i Utforsk viser: karakteren, høyden, årsaken og poengene. «Nå Flatt» i regionraden på mobil-Hjem har «–» der høyden skulle stått. «, usikkert» (lang sjø) står i Søk, Utforsk-listene og dagkolonnene på PC også.
- **Regel 3 er uendret.** Havfargen (`--god` for 3) er bare prøvd i fase 3, med skjermbilder til Theodor. Den er ikke i appen.

S45 (26.11.2026, svar.md 26.11.2026 kl. 13.10). Der dette avsnittet og fase 3 over spriker, gjelder dette.

- **«Ikke surfbart» er ordet ved 0** (1 a), med årsaken (Blåst ut, Stormsjø, Treffer ikke, Grøtete …) på linja under. «Usikkert» kan stå på årsakslinja.
- **«SJØ», ikke «SURF», når tallet er totalhøyden ved spoten** (2 a med tillegg). Regel (c) står: Stormsjø viser totalhøyden fra kystmodellen, og Blåst ut gjør det når surfehøyden er 0. I akkurat de timene heter tallet «SJØ», og det har ikke kroppsmål, så «2,7 m» ikke leses som bølgene du surfer. Etiketten åpner arket om signifikant høyde. Blåst ut med ekte surfehøyde er fortsatt «SURF» med kroppsmål. Det samme gjelder overalt tallet står:
  - KL.-blokka: «SJØ 2,7 m», ingen linje under.
  - Lister (Søk, Utforsk, lista utenfor kartet), dagkolonnene og tabellen på PC-forsiden: «sjø 2,7 m».
  - Regionraden på mobil-Hjem: «Nå Stormsjø, sjø 1,4 m». Uten høyde står bare ordet («Nå Treffer ikke»), uten strek etter.
  - Kortet i Utforsk: feltet heter «Sjø».
  - Timestripa: stolpen er et omriss, ikke fylt, og tallet over stolpen på PC er dempet. Raden over stolpene på PC heter «SJØ m» når alle dagens lyse tall er sjø, «SURF / SJØ m» når de er blandet, ellers «SURF m». Har dagen en sjø-stolpe, står «Omriss: sjøen ved spoten, ikke surfehøyden» under stripa, på mobil og PC.
  - Skjermleseren: «sjø 2,7 m».
- **Nye spots i overskriften** (3 a). En ny spot (status foreløpig, de første 14 dagene) nevnes når den har minst 2 og alle de andre er under 2. Fra før nevnes den når ingen av de andre er surfbare. En spot med merkelappen «Foreløpig» i raden (status foreløpig, eller en andel satt uten observasjon) har «(foreløpig)» bak navnet i overskriften: «Ok på Breivikeidet (foreløpig) i dag.» Hovedbildet på PC-forsiden har «Foreløpig» i linja over navnet. Er det forbud på den nye spoten den timen, løftes den ikke fram. Regelen gjelder overskriften på Hjem, mobil og PC, og hovedbildet på PC-forsiden følger samme regel, så de to aldri peker på hver sin spot. En spot med status hemmelig publiseres ikke. Som ekstra vern tas den også bort der appen leser inn spotlista.
- **Mørke timer har «–»** (5 a): KL.-blokka viser «SURF –» uten tall og uten ord under, som Hjem, Søk og Utforsk (S44 3). Streken betyr altså at tallet ikke vises, enten fordi det mangler eller fordi timen er mørk. Mangler høyden i dataene, står «Mangler data» under streken, også i en mørk time. Timestripa viser fortsatt høyden i mørke timer, som dempet stolpe (høyden er data, ikke vurdering), men tallraden på PC har «–» i mørke timer. På PC er «–» i KL.-blokka en tynn strek (40 px, vekt 500), ikke en bjelke.
- **Småvalgene** følger anbefalingene i utviklerens rapport: ordet (Flatt, Treffer ikke) i Surf-feltet på kortet i Utforsk, linja ved nedre grense i `ideal_height` uten ord, rådet i overskriften bare når første dag har under 2 og en senere dag 2 eller mer, og dempet stolpe i mørke timer.
- **Stor tekst på PC:** oppsettet med dommen i full bredde slår inn når innholdet er smalere enn 48rem (før 45rem), så det gjelder også 175 % tekst på 1360 og 1440 px. Uten `cqi` (Safari før 16) er det store tallet 40 px, opptil 48 px ved stor tekst, og et spenn 30 til 46 px.
- **Lang sjø på lave skjermer:** etiketten «LANG SJØ UTE» står øverst i raden og tallet på første linje (under 700 px høyde, fra 340 px bredde), så raden er 11 px lavere.

S38 2 a (25.11.2026): forklaringsarkene.

- **Etikettene som forklarer** (SURF, SVELL UTE, VIND og TIDEVANN i KL.-blokka, SVELL FRA, VIND FRA og VINDU ved skiva, sikkerheten og «kystmodell 100 m» i kildelinja, og sikkerheten under Data i «Om spotten» på web) er knapper som åpner forklaringsarket. Prikkete strek under ordet, 44 px høy trykkflate uten at teksten flytter seg, og den felles fokusringen. Escape lukker arket, og fokus går tilbake til etiketten. Tab og Shift+Tab blir i arket så lenge det er åpent (det gjelder også loggarket og regnestykket). Radene i KL.-blokka er minst 44 px, så trykkflatene ikke ligger oppå hverandre. Unntak: telefoner under 380 px bredde og 600 px høyde, der radene er så høye som teksten, for at KL.-blokka skal stå over fanelinja etter dagbytte.
- **Lave skjermer (under 700 px):** kroppsmålet står ved siden av det store tallet (40 px, et spenn 36 px), og teksten til høyre i radene er 14/18. Da står KL.-blokka over fanelinja etter dagbytte også på 375 × 548 (iPhone SE med verktøylinja i Safari). Under 340 px bredde er tallet 32 px (spenn 30 px), setningen under dommen og kroppsmålet 14/18, og tidevannsregelen går over hele bredden (320 × 568).
- **Stor tekst (200 %):** i smale lister (Søk, Utforsk) står ordet, høyden og årsaken under navnet.

Etter fase 3 (26.11.2026, svar.md 26.11.2026 kl. 20.20: S46 2 a, S49 a og S50 3 a).

- **Tidevannet tok de siste poengene** (S46 2 a): en time med 0 poeng der tidevannet tok mer enn energien, vinden og kappingen hver for seg, heter «Ikke surfbart» med «Feil tidevann» på linja under, uansett surfehøyde og periode. Ved likt, eller når noe annet trakk mer, følger ordet det som trekker mest som før (regelen fra 09.10.2026), så Farstadsanden med lite energi heter «For lite svell». Øverst i «Hvorfor» står tidevannslinja («Feil tidevann: Lavt vann. 0,99 m kl. 09.30, og under ca. 1,6 m er det for lite vann her (−1,75 poeng).»). Timer som var 0 også før vind og tidevann, heter «Flatt» eller «Smått» som før.
- **Havfargen for 3** (S49 a): se §2 og §5.
- **Stor tekst på mobil** (S50 3 a): når radene i KL.-blokka er smalere enn 16rem (fra ca. 155 % tekst på 430 px, 138 % på 390 px og 113 % på 320 px), står etiketten (SVELL UTE, VIND, TIDEVANN) på egen linje over tallet, så ingen ord brytes midt i. Krediteringen kan brytes etter skråstreken i «Copernicus/Kartverket».

Fase 4, PR 1 (26.11.2026, rydding som ikke synes). Ingenting på skjermen er endret: samme tall, ord, størrelser og luft som før. Dette avsnittet sier bare hvor verdiene bor.

- **Avstand (§4):** 4, 8, 16, 24, 40, 64, 96 og 144 px i padding, margin og gap er `var(--s1)` til `var(--s8)`. Verdiene utenfor skalaen (12, 6, 10, 2 px og flere) står som før og er listet i `fetcher/tokens_unntak.txt`. De får et trinn eller et navn i PR 2.
- **Skrift (§3):** `--fs-*` er borte. Størrelsene mellom trinnene heter midlertidig `--t-gml-13`, `-15`, `-16`, `-22` og `-32`, med samme verdi som før. `--fs-secondary` lever som alias til lanseringspakken er flettet.
- **Vurderingen (§5)** er klassen `.vurd` (Martian Mono 87,5 %, 800, korall fra 4), med størrelsen i `.vurd-xl` (dommen), `.vurd-l` (listene), `.vurd-m` (ruta på 24 px) og `.vurd-s` (rutene på 14 px uten tall). Forsidetallet, «Neste 7 dager» og matrisen har `.vurd`, men egen størrelse til PR 2. Kartmerkene er ikke med.
- **Enheten** («m», «m/s», «s») er `.enhet`. **Etikettstilen** står i to regler (med og uten 87,5 % bredde). Like brede tall (`tabular-nums`) står på tall, tabeller og felt, ikke på all tekst.
- **Testen** `fetcher/test_tokens.py` (kalles fra `test_docs_cache.py`) blir rød ved en ny rå verdi i padding, margin eller gap, en skriftstørrelse uten `--t-*`, en vekt utenfor 400, 500, 600 og 800, og en `var()` som aldri får verdi. Unntakslista kan bare krympe.
- **Bevis:** `tools/pikselsjekk.py` tar bilder av skjermene i ti oppsett med fast klokke og sammenlikner piksler og beregnede stiler. Lokalt verktøy, ikke i CI.

Fase 4, del 2 (27.11.2026, de synlige endringene). Ingen tall, poeng, ord eller data er endret. Der dette avsnittet og resten av fila spriker, gjelder dette. Tre av punktene er valg som venter på svar fra stedfortrederen, og er merket.

- **Luft (§4):** all padding, margin og gap er et trinn på skalaen. 5 og 6 px ble 4 eller 8, 10 og 12 ble 8 (16 i tabellrader, knapperader og paneler på PC), 14, 18 og 20 ble 16, 22 og 28 ble 24, 34 og 36 ble 40, 60 ble 64. På skjermer lavere enn 700 px er alt rundet ned.
- **Navngitte unntak** (i `:root`, låst i `fetcher/test_tokens.py`): `--ruteluft` 2 px, `--strek-luft` 3 px, `--dag4` 12 px, `--seksjon-luft` 12,75 px, `--trykk-luft` 14 px, `--trykkflate` 44 px, `--web-kant` 32 px (minste sidemarg på nettsiden) og `--vindlag-halv` 1000 px. Luft i em og rem som følger tekststørrelsen står på unntakslista (8 steder).
- **Navneplata på mobil-spotsiden** går 40 px ned over bildekanten (§6B sa 34), 24 px på lave skjermer.
- **Timestripa:** segmentene står 4 px under streken og stolpene 8 px under segmentene. Mobil er 1 px høyere, PC 2 px lavere.
- **Vekter (§3):** 700 er borte. Seksjonstitler, knapper, tekstknapper, karakterordet og tall er 800. Etiketter, årsakslinja, enheten etter et tall og faner som ikke er valgt er 500. Familjen er 400 og 600.
- **Ett pilsett:** retning er drage-pilen fra timestripa overalt (KL.-blokka, skiva, timestripa og tidevannsraden). Den peker dit svellet eller vinden går. Fylt betyr i vinduet (svell) eller fralands (vind), omriss alt annet. Tidevannet har pila opp eller ned i stedet for tegnene «↑» og «↓» (§6B punkt 6). Kartets vindstreker er en egen figur.
- **Én vinkel:** åpne, lukk, tilbake og videre er samme vinkel i fire retninger med 2 px strek (`vinkel()` i app.js). Nedtrekkslista tegner sin egen i CSS, fordi den må følge temaet.
- **Like brede tall** står på tall, tabeller og felt, ikke på `body` og `button`. Det synes bare før nettskriften er lastet.
- **Valg 2 a (venter på svar): skrift mellom trinnene.** 13, 14 og 15 px er 14 (`--t-liten`) for setninger og 12 (`--t-etikett`) for etiketter. 16 px er trinnet `--t-tekst`. 18 px er brødtekst (17 på mobil, 18 på PC). 20, 22, 24 og 28 px er `--t-data` (22 på mobil, 24 på PC). Varselets sikkerhet i kildelinja og banneret om gammelt varsel er brødtekst (17 px), aldri 14.
- **Valg 3 b (venter på svar): tallstørrelsene.** Vurderingstallet har fire størrelser: dommen (76/128), listene og «Neste 7 dager» (44, §6C punkt 4 sa 48), ruta (24 px rute, tallet 19 px) og ruta uten tall (14 px). To navngitte unntak: matrisen på PC-forsiden (18, 30 og 48 px, §6D punkt 5) og forsidetallet på PC (76 px).
- **Valg 1 a (venter på svar): ett kompass på PC-spotsiden.** Skiva står i kolonne 10 til 12. Forklaringen til skiva (svell fra, vind fra, vindu) står vannrett under dommen og knappene i kolonne 1 til 5. «Spotten»-figuren (§6C punkt 6) er borte, og «Om spotten» står alene nederst. Kolonnene ved dommen slutter høyst 64 px fra hverandre fra 1360 px bredde.
- **Testen** `fetcher/test_tokens.py`: 8 unntak for avstand (før 166), 11 for skrift (før 64), 0 for vekt (før 29) og 0 i JS (før 4). Bare trinnene og de navngitte unntakene kan brukes, og verdiene deres er låst.

Langt fram (27.11.2026, svar.md 27.11.2026 kl. 08.40; runde 2 etter fysikk-kontrolløren samme dag; runde 4 etter S54, svar.md 28.11.2026 kl. 12.55).

- **Tallet står som modellen sier.** Høyden («1,5–1,9 m»), kroppsmålet, poengene, ordet og fargen er de samme uansett hvor langt fram dagen er. Ingenting blir mindre, grått eller byttet ut.
- **Usikkerhetsspennet er et rolig tillegg fra dag 4:** «kan bli flatt til 3,1 m» (kurve A, S54 a: nedre grense er flatt fra dag 4, øvre grense vokser utover). Koden kan også vise «kan bli 1,2–2,5 m» hvis en kurve med nedre grense over 0,3 m velges senere. Aldri et tall under 0, aldri «0,2–2,4 m». Tillegget står i muted, vanlig vekt, og er aldri større enn tallet. Dag 1–3 har ikke noe tillegg. Tallene kommer fra henteren (`langt_fram` i oversikten). Kurven er foreløpig.
- **Dagen telles i hele kalenderdager i norsk tid** (runde 3): dag 1 er datoen varselet er laget, så alle timer og alle spots har samme dag på samme dato. Ukerutene og «Neste 7 dager» bruker de samme datoene.
- **Der tillegget står:** etter kroppsmålet i KL.-blokka («Kan bli flatt til 3,1 m»): på samme linje som kroppsmålet på mobil når det er plass, ellers på linja under, og alltid på egen linje på PC. Spennet med enheten brytes aldri midt i. På mobil ved stor tekst (KL.-blokka smalere enn 17,5rem: fra ca. 142 % på 430 px, 128 % på 390 px og 103 % på 320 px) er tillegget utelatt, så blokka ikke går under fanelinja. Det står også sist i dagkolonnene i «Neste 7 dager» på PC (etter vinden, så radene står på linje med dag 1–3), i skjermleserteksten til dagkolonnen, og i push-varselet etter modellens høyde.
- **Der det er utelatt:** setningen under dommen (KL.-blokka rett under har det), Utforsk (kortet og listene med en dag 4–8 valgt: raden har ikke plass til en linje til) og timestripa. Hjem, Søk og tabellen på PC-forsiden viser bare i dag og i morgen og har aldri noe tillegg.
- **Dag 8 og utover:** én linje under setningen i dommen, «Langt fram, kan endre seg», i `.sub` (muted). Én gang per dag, også på dager med «Flatt» eller «Treffer ikke» (S54 d), men ikke på dager uten vurdering (bare mørke timer, mangler data). På mobil ved stor tekst (samme grense, 17,5rem) står linja under KL.-blokka i stedet, så den ikke skyver blokka under fanelinja.
- **«Dag 4–7 er usikre»** står over «Neste 7 dager» på PC, og på mobil rett over dagrekka (S54 e), i samme etikettstil. Når treffsikkerheten er målt ærlig, kan linja si «Treffer ca. 3 av 10 ganger så langt fram».
- **Timer med «SJØ» og «Lang sjø ute»** har ikke noe tillegg. De finnes bare de første dagene.

## 10. Meldinger over innholdet: ny utgave, gammelt varsel og toast (27.11.2026)

- **«Ny utgave. Trykk for å oppdatere»** (S51 a, svar.md 27.11.2026 kl. 10.25) er én linje fast øverst i hele skjermens bredde: blekk med papirfarget tekst (`--selected` og `--on-selected`, snur i mørketid), brødskrift 15 px i vekt 600, midtstilt, minst 44 px høy. Den er en knapp og vokser med teksten (to linjer ved 200 % tekst på 320 px).
- Linja vises bare når en ny utgave av appen er hentet i bakgrunnen mens den gamle står på skjermen. Den lukkes ikke og blinker ikke, og appen lastes aldri på nytt av seg selv. Trykk laster den nye utgaven. Er loggarket åpent eller et tekstfelt endret, spør appen først.
- Linja holder av sin egen plass (`--ny-h`): innholdet, søkefeltet, dagvelgeren, toppen på nettsiden, kartet i Utforsk og arkene flytter seg like mye ned, så ingenting ligger under den og ingenting havner under fanelinja.
- **Banneret for gammelt varsel** («Varselet er N timer gammelt.») står som før øverst i innholdet på Hjem, Utforsk og spotsiden: papirflate med 4 px strek til venstre i varselfargen. Når begge gjelder, står linja øverst og banneret rett under, i innholdet.
- **Toasten** står nederst, over fanelinja, og er uendret. De to møtes ikke.
- **Runde 2 (27.11.2026, etter feiljegeren). Der punktene over spriker med dette, gjelder dette.**
  - Linja kommer ikke mens en finger eller museknapp er nede. Er siden rullet når den kommer, rulles siden like mye som linja er høy, så lesestedet står stille. Står siden på toppen, flyttes innholdet ned.
  - Trykk uten nett laster ikke: toasten sier «Du er uten nett. Prøv igjen når du er på nett.», og det som står på skjermen, står.
  - Spørsmålet før lasting kommer bare når noe faktisk er valgt eller skrevet: et loggark som bare er åpnet, spør ikke. Tekst i søkefeltet spør.
  - Med trygg sone øverst (`env(safe-area-inset-top)`) tar linja sonen selv (44 px pluss sonen). Resten flyttes bare 44 px (`--ny-plass`), og dagvelgeren står rett under linja når siden er rullet.
  - Loggarket åpner alltid fra toppen, med «Avbryt», «Spot» og «Når» synlige, med og uten linja. «Lagre økt» nås ved å rulle i arket.

