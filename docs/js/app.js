/* Nordsurf: appens logikk (flyttet ut av index.html i designrunde 1, 09.10.2026).
   Ren visning: ALLE tall kommer fra varselet (docs/data/oversikt.json og spots/<id>.json, S2) slik fetcher/rating.py
   skrev dem - appen regner aldri stjerner eller høyder selv. Tekster i js/strings.js,
   forklaringer i js/explain.js, grafen i js/chart.js. Vanlig <script>, ikke modul -
   js/map.js bruker flere av funksjonene her (tallHtml, heightMForDisplay, openSheet ...). */
/* ---------- Oppsett ---------- */
const TZ = "Europe/Oslo";
const LOG_KEY = "nordsurf.logs.v1";
const SIZES = ["Flatt","Knehøy","Hoftehøy","Brysthøy","Hodehøy","Over hodet","Dobbelt over hodet"];
const WINDS = ["Offshore","Onshore","Rotete","Blankt"];
// Surfehøyde i meter (høyden der bølgene brekker), ikke Hs. 26.09.2026:
// Hodehøy er ny, Over hodet endret fra 2,0 til 2,4, Dobbelt over hodet er
// ny. Samme tabell i fetcher/calibrate.py - test_pipeline.py sjekker at de
// er like.
const SIZE_M = {"Flatt":0, "Knehøy":0.5, "Hoftehøy":0.9, "Brysthøy":1.3, "Hodehøy":1.8, "Over hodet":2.4, "Dobbelt over hodet":3.6};
// Samme formel som fetcher/rating.py sin breaking_height() - brukt her bare
// til BarentsWatch-punkt-sammenligningen i Logger-fanen (SIZE_M er nå
// surfehøyde, bwHeight/bwHeightNear er fortsatt Hs, så de må regnes om
// før de kan sammenlignes mot det du har logget).
function breakingHeight(h, period){
  if(h==null || period==null || h<=0) return null;
  return 0.39 * Math.pow(9.81, 0.2) * Math.pow(period * h * h, 0.4);
}
const MIN_SIZE_LOGS = 5;
const STAR_WORDS = STR.starWords;
const PICK_WORDS = STR.pickWords;
const WIND_WORD = STR.wind;
// "sidevind" inneholder allerede "vind" - "sidevind"+"vinden" ville gitt
// "sidevindvinden". De andre (fralands, pålands) har ikke "vind" i seg og
// tåler "vinden" rett på (fralandsvinden, pålandsvinden).
function windNoun(type){
  const w = WIND_WORD[type];
  if(!w) return "vinden";
  return w.endsWith("vind") ? w+"en" : w+"vinden";
}
function windLabel(h){
  // "blankt"/"nesten blankt" under 1,5/3 m/s, ellers vindtypen - se
  // fetcher/rating.py sin wind_label() (samme grenser, regnet ut server-side
  // for breakdown, men grid-cellen her trenger den uavhengig av breakdown).
  if(h.wind_speed==null) return "";
  if(h.wind_speed<1.5) return STR.windCalm;
  if(h.wind_speed<3) return STR.windNearCalm;
  return WIND_WORD[h.wind_type]||"";
}

// 05.10.2026 (Theodors rettelse, Grøtfjord kl. 11-17 - se STATUS.md): samme
// fire ord for 0 og 1 stjerne overalt - detaljside, liste, dagbrikker og
// kartets høydeplate (js/map.js, vanlig <script> i samme vindu, ikke en
// modul - bruker disse to globalt, se kommentaren øverst der). Speiler
// fetcher/rating.classify_low_rating().
const LOW_REASON_WORD = STR.lowReason;
function heightMForDisplay(h){
  // Tallet å vise ved siden av low_reason sitt ord. Flatt/Treffer ikke har
  // ikke noe pålitelig tall å vise fram. Blåst ut/Stormsjø skal vise den
  // ekte høyden i stedet for å gjemme den bak ordet alene (Theodors
  // rettelse 05.10.2026, punkt c) - men de to betyr ulike tall:
  // - blåst ut: surfehøyden hvis den er reell (nær BarentsWatch sin egen
  //   totalhøyde uansett - det er VINDEN som tok stjernene, ikke lav
  //   svellandel), ellers BarentsWatch sin totalhøyde (surfehøyden er
  //   tvunget til 0 av flat-sperren i den gamle, lav-høyde-drevne
  //   "blåst ut"-saken, se is_blown_out()).
  // - stormsjø: ALLTID BarentsWatch sin totalhøyde, aldri surfehøyden -
  //   lav svellandel betyr nettopp at surfehøyden (justert for akkurat
  //   den andelen) er et lite, misvisende tall ved siden av "Stormsjø".
  //   "mye totalhøyde" (Theodors egen begrunnelse, punkt a) er bw_height,
  //   ikke surfehøyden. Funnet av fysikk-kontrollør 05.10.2026 (en ekte
  //   stormsjø-time har ALLTID surf_height>0 - low_hs ville ellers gjort
  //   den til "flat" først, se classify_low_rating()).
  if(!h) return null;
  if(!h.low_reason) return h.surf_height;
  // svak vind uten poengtap heter «Flatt» eller «Smått» (calmWindWord) og får da heller ikke noe tall, som flat
  if(h.low_reason==="blown_out" && !h.stars && calmWindWord(h)!=null) return null;
  if(h.low_reason==="blown_out") return (h.surf_height!=null && h.surf_height>0) ? h.surf_height : h.bw_height;
  if(h.low_reason==="stormsjo") return h.bw_height!=null ? h.bw_height : h.surf_height;
  return null;
}
// Tallet heightMForDisplay() gir er totalhøyden ved spoten (BarentsWatch), ikke surfehøyden: «Stormsjø», og «Blåst ut»
// når surfehøyden er 0 (regel (c)). De timene heter tallet «SJØ», ikke «SURF», og har ikke kroppsmål (S45 2,
// svar.md 26.11.2026 kl. 13.10): 2,7 m sjø skal ikke leses som bølgene du surfer. Bare visning.
function visesSomSjo(h){
  if(!h || h._forbud || !h.low_reason || h.bw_height==null) return false;
  if(h.low_reason==="stormsjo") return true;
  if(h.low_reason==="blown_out") return !(h.surf_height!=null && h.surf_height>0) && !(!h.stars && calmWindWord(h)!=null);
  return false;
}
const $ = s => document.querySelector(s);
const nf1 = new Intl.NumberFormat("nb-NO",{maximumFractionDigits:1, minimumFractionDigits:1});
const nf0 = new Intl.NumberFormat("nb-NO",{maximumFractionDigits:0});
const fmtHour = new Intl.DateTimeFormat("nb-NO",{hour:"2-digit",timeZone:TZ});
const fmtTime = new Intl.DateTimeFormat("nb-NO",{hour:"2-digit",minute:"2-digit",timeZone:TZ});
const fmtDay = new Intl.DateTimeFormat("nb-NO",{weekday:"long",timeZone:TZ});
const fmtDayShort = new Intl.DateTimeFormat("nb-NO",{weekday:"short",timeZone:TZ});
const fmtDate = new Intl.DateTimeFormat("nb-NO",{weekday:"short",day:"numeric",month:"short",timeZone:TZ});
const dayKey = d => new Intl.DateTimeFormat("sv-SE",{timeZone:TZ}).format(d);

let DATA = null, state = {tab:"varsel", spot:null, sel:0}, logDraft = {};

function compass(deg){
  if(deg==null) return "–";
  const n=["N","NNØ","NØ","ØNØ","Ø","ØSØ","SØ","SSØ","S","SSV","SV","VSV","V","VNV","NV","NNV"];
  return n[Math.round(((deg%360)+360)%360/22.5)%16];
}
function relDay(d){
  const today = dayKey(new Date()), k = dayKey(d);
  const tmr = dayKey(new Date(Date.now()+864e5));
  if(k===today) return "i dag";
  if(k===tmr) return "i morgen";
  return fmtDay.format(d);
}
function relDayShort(d){
  const r = relDay(d);
  if(r==="i dag") return r;
  return fmtDayShort.format(d).replace(/\.$/,"");
}
function cap(s){ return s.charAt(0).toUpperCase()+s.slice(1); }
function esc(s){return String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]))}
// Store mono-tall («0,7»): desimalkommaet pakkes i .des, som trekker sifrene sammen (ui.css). Bare visning.
// Et spenn («1,4–1,7», surfehøyden og settene i KL.-blokka, fase 3) har to komma: begge pakkes.
function desTall(txt){ return esc(txt).replace(/,/g, '<span class="des">,</span>'); }
// Krediteringen for kornfotoene (docs/js/spotbilder.js): under bildet står bare kortformen på én linje, hele
// henvisningen står under Kilder nederst. Lisensnavnet er lenke begge steder (CC BY 4.0 punkt 3a).
// kredTekst: linjen kan brytes etter skråstreken i «Copernicus/Kartverket», så stor tekst på smal skjerm ikke bryter midt i
// «Kartverket» (S50 3 a; feiljegeren 26.11.2026, kosmetisk a).
function kredTekst(t){ return esc(t).replace(/\//g, "/<wbr>"); }
function fotoKreditHtml(hele){
  const B = window.SPOTBILDER; if(!B) return "";
  const t = hele ? B.kredit : (B.linje || B.kort), i = B.lisens && B.lisens_url ? t.indexOf(B.lisens) : -1;
  if(i < 0) return kredTekst(t);
  return `${kredTekst(t.slice(0, i))}<a href="${esc(B.lisens_url)}" target="_blank" rel="noopener license">${esc(B.lisens)}</a>${kredTekst(t.slice(i + B.lisens.length))}`;
}


/* ---------- Rating: tallet 0-5 og ordet (punkt 2; tall i stedet for stjerneikoner fra design B 4.0) ---------- */
// Samme ord overalt (liste, detaljside, dagbrikker, kartets høydeplate).
// Farge er aldri eneste informasjon - tallet og ordet står alltid der.
// Tallene kommer fra forecast.json (rating.py, feltet `stars`) - aldri regnet her.
// STAR_PATH brukes bare av favorittknappen.
const STAR_PATH = "M12 2.8l2.7 5.6 6.1.9-4.4 4.3 1 6.1L12 16.8l-5.4 2.9 1-6.1L3.2 9.3l6.1-.9z";
function ratingClass(h){ const n = h && h.stars ? Math.min(5, h.stars) : 0; return `r-${n}`; }
// Ordet ved 0 stjerner med årsak «flat» (low_reason flat, eller 0 stjerner
// uten annen grunn), etter surfehøyden (Theodors ja 09.10.2026, to runder):
// under 0,3 m «Flatt», 0,3 til under 0,8 m «Smått», 0,8 m eller mer
// «Grøtete» (bølgene er der, men kort periode og lite energi gjør dem svake).
// Bare visningsordet - stjernene, low_reason og tallene er uendret. Blåst ut/
// Treffer ikke/Stormsjø uendret. Samme ord overalt via ratingWord().
const SMALL_SURF_MIN_M = 0.3, MUSHY_SURF_MIN_M = 0.8, MUSHY_PERIOD_MAX_S = 9;
const ZERO_WORDS = [STR.starWords[0], STR.wordSmall];   // «Flatt» < «Smått» - ordene den kompakte grafen/klyngepila slår sammen
let _hourSpot = null;
function spotOfHour(h){
  // spoten en time-post hører til (samme objekt som i DATA) - til lokale regler
  if(!_hourSpot || _hourSpot.data!==DATA){
    // oversikt-2: også nå-timene og dagenes beste time (ingen hours i oversikten)
    const m = new WeakMap(); (DATA.spots||[]).forEach(s=>{ (s.hours||[]).forEach(x=>m.set(x, s)); (s.naa||[]).forEach(x=>m.set(x, s)); (s.dager||[]).forEach(d=>{ if(d && d.h) m.set(d.h, s); }); });
    _hourSpot = {data: DATA, map: m};
  }
  return _hourSpot.map.get(h) || null;
}
// Fra 0,8 m (Theodors regel 09.10.2026, tredje runde): ordet følger det som
// faktisk trekker MEST, fra henterens egen bokføring `zero_losses` (hver
// faktor målt ALENE mot potensialet før energifaktoren - se rating.rate();
// eldre forecast.json uten feltet: faded_wind/faded_tide/local stars_lost,
// energi og kapping ukjent = 0). Bare visning, stjernene regnes ikke her:
// - periode under 9 s, eller energifaktoren er det største fradraget: «Grøtete»
//   (energigrense fra en LOKAL regel: «For lite svell», kilden nevnes)
// - vindstraffen størst: «Blåst ut»; tidevannsstraffen størst: «Feil tidevann»
// - lokale regler størst: ordet etter regelen (tidevann → «Feil tidevann»,
//   vind → «Blåst ut»), forklaringen nevner kilden
// - kappingen ved «kildene uenige» er minst like stor som det største
//   fradraget: «Usikkert» («Kildene er uenige om svellet når inn til spoten.»)
// - ingen tydelig hovedårsak (alt 0, uavgjort, eller kappingen ved usikkert
//   varsel - se rating.py sin `uncertain` - er minst like stor): «Ikke surfbart nå»
// Kilden til en lokal regel skrives slik spots.json har den (STR.localSourceText),
// aldri som en person når den ikke er det (Theodor 09.10.2026, fjerde runde).
// En delregel kan ha sin egen kilde (10.11.2026: Unstads tidevannsregel,
// local_rules.tide_source) - da brukes den for den delen, ellers source.
function localSourceText(spot, h, part){
  const sr = spot && spot.local_rules;
  const src = (part && sr && sr[part + "_source"]) || (sr && sr.source) || (h.local_rules && h.local_rules.source) || null;
  if(!src) return "Lokal regel";
  return (STR.localSourceText && STR.localSourceText[src]) || STR.localSourceFallback(src);
}
// Kilden(e) i overskriften til «Lokale regler»: har tidevannsregelen sin egen
// kilde (tide_source), står begge - linjene under er tidevann og vind.
function localSourceLabel(src, sr){
  const s = src || "lokalkunnskap";
  return sr && sr.tide_source ? STR.localSourcesBoth(s, sr.tide_source.split(",")[0].trim()) : s;
}
// Ordet når vinden tar poengene: «Blåst ut», men «For mye vind» når vinden er fralands (Theodor S15 a, 17.11.2026:
// 15 m/s fralands er ikke blåst ut). Det gjelder når fralandsvinden har tatt poeng, og når den er sterk nok til å ta
// dem selv om det ikke var noen å ta: effektiv vind fra 12 m/s, der fralandskurven i fetcher/rating.py
// (WIND_PENALTY_CURVES og effective_wind, samme tall her) runder til ett poeng (fysikk-kontrolløren 19.11.2026).
// På en spot med egen vindkurve er grensa spotens egen, se windStrong() under (Unstads kurve runder først til ett poeng ved 16 m/s).
// Svakere vind uten poengtap: se calmWindWord() under. Bare visningsordet.
const OFFSHORE_STRONG_MS = 12, GUST_FACTOR = 0.3, GUST_MAX_ADD_MS = 2;
function effectiveWind(h){
  const v = h.wind_speed, g = h.gust;
  return v==null ? null : (g!=null && g > v ? v + Math.min(GUST_MAX_ADD_MS, GUST_FACTOR * (g - v)) : v);
}
// Ukjent retning med kjent styrke (fysikk-kontrolløren 19.11.2026): henteren regner vinden som pålands, men vi vet det
// ikke. Har den tatt poeng, eller er den fra 8 m/s (BLOWN_OUT_WIND_MS i fetcher/rating.py, vindstyrken uten kast som der),
// heter det «For mye vind».
const UNKNOWN_DIR_STRONG_MS = 8, CALM_WIND_MS = 8;
// Er vinden sterk nok til å få skylda i en blåst ut-time? Effektiv vind med kast fra 12 m/s fralands og fra 8 m/s ellers.
// En spot med egen vindkurve (Unstad og Breivikeidet, wind_local i spots.json) har grensa si med i timen (wind_calm_ms):
// der er det middelvinden uansett kast mot spotens grense, og fralands den høyeste av grensa og 12 m/s (fysikk-kontrolløren
// og feiljegeren 23.11.2026). Samme regel som rating.blown_out_wind_strong() i henteren. null når vindstyrken mangler.
function windStrong(h){
  const egen = h.wind_calm_ms, fra = h.wind_type==="offshore";
  if(egen!=null) return h.wind_speed==null ? null : h.wind_speed >= (fra ? Math.max(egen, OFFSHORE_STRONG_MS) : egen);
  const eff = effectiveWind(h);
  return eff==null ? null : eff >= (fra ? OFFSHORE_STRONG_MS : CALM_WIND_MS);
}
function windLossWord(h){
  if(!h) return LOW_REASON_WORD.blown_out;
  const z = h.zero_losses, tapt = Math.max((z && z.wind)||0, h.faded_wind||0);
  if(h.wind_type==null) return h.wind_speed!=null && (tapt > 0 || h.wind_speed >= (h.wind_calm_ms!=null ? h.wind_calm_ms : UNKNOWN_DIR_STRONG_MS)) ? STR.wordTooMuchWind : LOW_REASON_WORD.blown_out;
  if(h.wind_type!=="offshore") return LOW_REASON_WORD.blown_out;
  return tapt > 0 || windStrong(h)===true ? STR.wordTooMuchWind : LOW_REASON_WORD.blown_out;
}
// Svak vind uten poengtap (Theodor S21 a, 20.11.2026, S24 a, 22.11.2026, og S26 b, 23.11.2026): timen er «blown_out» fordi
// det meste ved punktet er vindsjø (rating.is_blown_out, som under 8 m/s middelvind, eller spotens egen grense, bare ser på svellandelen), men appen skal
// ikke skylde på vinden når det ikke er svell (fysikk-kontrolløren 19.11.2026: 32 slike timer, vind 1–9 m/s fralands,
// surfehøyde 0,0). Ordet følger surfehøyden som ved 0 poeng ellers: «Flatt» under 0,3 m, «Smått» fra 0,3 m. Svak er
// effektiv vind med kast (effectiveWind, samme mål som vindkurven i rating.py) under 12 m/s fralands og under 8 m/s fra
// alle andre retninger, også ukjent (S24 a: ellers hopper ordet mellom «Flatt» og «Blåst ut» når vinden dreier; S26 b: med
// kast, som kontrolløren, så 7–8 m/s pålands med kast 12 fortsatt heter «Blåst ut»). Mangler kastet, er det middelvinden.
// En spot med egen vindkurve bruker sin egen grense på middelvinden (windStrong over): på Unstad heter en slik time «Flatt»
// helt til 14 m/s. Samme grenser som teksten i regnestykket (rating.blown_out_wind_strong). null når regelen ikke gjelder: vinden har tatt
// poeng eller er sterk (windLossWord), høyden er fra 0,8 m (da er det bølger, og de er vindsjø), eller høyden eller
// vindstyrken mangler (manglende data er aldri 0). Bare visningsordet.
function calmWindWord(h){
  if(!h || h.low_reason!=="blown_out" || h.surf_height==null || h.surf_height >= MUSHY_SURF_MIN_M) return null;
  const z = h.zero_losses, tapt = Math.max((z && z.wind)||0, h.faded_wind||0);
  if(tapt > 0 || windStrong(h)!==false) return null;
  if(h.stars) return STAR_WORDS[Math.min(5, h.stars)];
  return h.surf_height >= SMALL_SURF_MIN_M ? STR.wordSmall : STR.starWords[0];
}
// Vinden får skylda i ordet («Blåst ut» eller «For mye vind»): en blåst ut-time der vinden ikke er svak (calmWindWord).
// Samme regel som publish.wind_blamed() i henteren. Bare til å velge dagens time (betterDayHour under).
function windBlamed(h){ return !!h && h.low_reason==="blown_out" && calmWindWord(h)==null; }
// Dagens time (Theodor S26, 23.11.2026, etter feiljegeren 22.11): flest poeng, så høyest surfehøyde, som før. Ved likt
// poeng og lik høyde går en time der vinden får skylda foran en der den ikke gjør det, ellers den første. Da heter dagen
// aldri «Flatt» når en like god time samme dag heter «Blåst ut» (dagens ord lover ikke mer enn den verste av de like
// timene), og ordet for dagen og timen som vises for dagen er den samme timen. Samme regel som publish.best_hour(), som
// lager dagssammendragene (dayBest); brukes av bestOfDay og spanOfDay i spotgraf.js og dagsdom i spot.js.
// true når h er bedre enn b (b kan være null).
function betterDayHour(h, b){
  if(!b) return true;
  const st = h.stars||0, bst = b.stars||0, hh = h.surf_height||0, bhh = b.surf_height||0;
  return st > bst || (st===bst && (hh > bhh || (hh===bhh && windBlamed(h) && !windBlamed(b))));
}
// Setningen bak low_reason på forsiden og i dagslista (ui.js favSetning) når ordet ikke har egen forklaring. Svak vind
// uten poengtap (calmWindWord, S21 a, S24 a og S26 b) får ingen setning, som en flat time: «Sterk vind ødelegger bølgene» er ikke sant der.
function lowReasonNotice(h){
  if(!h || !h.low_reason || !STR.notice[h.low_reason] || calmWindWord(h)!=null) return null;
  return STR.notice[h.low_reason] + ".";
}
// S42 a: den lokale tidevannslinja fra henteren (rating.TIDE_STATE_WORD), nye og eldre ord for vannstanden
const TIDEVANN_LINJE = /^(Høyt vann|Lavt vann|Middels vann|Høyvann|Lavvann|Middels vannstand)\. (.+?)\.?$/;
// Tidevannet tok de siste poengene (S46 2 a, svar.md 26.11.2026 kl. 20.20; feiljegeren 26.11.2026, Breivikeidet 26.11 kl. 08Z:
// 2 poeng før tidevannet, 0 etter, og appen sa «Smått: Litt bølger, men for lite til ett poeng»). Regelen er smal
// (feiljegeren 27.11.2026, viktig 2): timen har 0 poeng, tidevannet tok minst ett, og tidevannstapet er større enn hvert av
// de andre tapene i zero_losses (energi, vind og kapping) og større enn faded_wind. Da er ordet «Feil tidevann» uansett
// surfehøyde og periode. Ved likt, eller når noe annet trakk mer, gjelder regelen fra 09.10.2026 som før (zeroCause(): ordet
// følger det som trekker mest), så Farstadsanden med energi 2 mot tidevann 1 heter «For lite svell» og ikke «Feil tidevann».
// Tidevannstapet er faded_tide pluss det lokale fradraget, og det lokale teller bare når en tidevannslinje faktisk trakk
// (local_rules.lines): i varsler fra før 15.10.2026 kunne zero_losses.local være den lokale vindregelen, og
// local_rules.stars_lost kunne stå på 1 i en flat time der ingenting ble tatt. Timer som var 0 også før vind og tidevann,
// har ikke tapt noe og er som før («Flatt», «Smått» osv.). Bare visningsordet.
function tideTookLast(h){
  if(!h || h.stars!==0 || !(h.low_reason==="flat" || !h.low_reason) || h.surf_height==null) return false;
  const z = h.zero_losses || null, lr = h.local_rules || null;
  const linje = !!lr && (lr.lines||[]).some(l=> /−/.test(l) && (TIDEVANN_LINJE.test(l) || /^Tidevann/.test(l)));
  const lokal = linje ? (z ? (z.local || 0) : (lr.stars_lost || 0)) : 0;
  const tv = (h.faded_tide || 0) + lokal;
  if(tv <= 0) return false;
  return tv > Math.max(h.faded_wind || 0, z ? (z.wind || 0) : 0, z ? (z.energy || 0) : 0, z ? (z.cap || 0) : 0);
}
// Setningen til «Feil tidevann»: den lokale tidevannslinja når det er den ene som trakk, ellers den vanlige forklaringen.
// S42 a: linja for den lokale tidevannsregelen starter med vannstanden («Høyt vann. Lokale sier lavt og middels vann er best
// her: −0,7 poeng.»; «Høyvann.» i varsler fra før 25.11.2026). Linja nevner kilden selv, så den står alene, med fradraget i
// parentes: ett kolon i «Feil tidevann: Høyt vann. Lokale sier … (−0,7 poeng).» (feiljegeren 25.11.2026, funn 10).
// Eldre varsler («Tidevann (høy): …») leses som før. null når linja ikke er en tidevannslinje.
function tideLineCause(line, spot, h){
  if(TIDEVANN_LINJE.test(line)) return {word: STR.wordTide, explain: line.replace(/: (−[\d,]+ poeng)\.?$/, " ($1).")};
  if(/^Tidevann/.test(line)) return {word: STR.wordTide, explain: `${localSourceText(spot, h, "tide")}: ${line.charAt(0).toLowerCase() + line.slice(1)}`};
  return null;
}
function tideCause(h){
  const lr = h.local_rules || null, spot = spotOfHour(h);
  const linjer = lr && lr.stars_lost && !h.faded_tide ? (lr.lines||[]).filter(l=> /−/.test(l)).map(l=> tideLineCause(l, spot, h)).filter(Boolean) : [];
  return linjer.length===1 ? linjer[0] : {word: STR.wordTide, explain: STR.wordExplain[STR.wordTide]};
}
function zeroCause(h){
  if(tideTookLast(h)) return tideCause(h);
  const per = h.period;
  const shortPer = per!=null && per < MUSHY_PERIOD_MAX_S;
  const mushy = {word: STR.wordMushy, explain: shortPer ? STR.mushyShort : STR.mushyLong};
  if(shortPer) return mushy;
  const lr = h.local_rules || null, src = lr && lr.source ? lr.source : null;
  const spot = spotOfHour(h);
  const localEnergy = !!(spot && spot.local_rules && spot.local_rules.min_energy_kj);
  const srcText = localSourceText(spot, h);
  const z = h.zero_losses || null;
  const c = z ? {energy: z.energy||0, wind: z.wind||0, tide: z.tide||0, local: z.local||0}
              : {energy: 0, wind: h.faded_wind||0, tide: h.faded_tide||0, local: lr ? (lr.stars_lost||0) : 0};
  const cap = z ? (z.cap||0) : 0;
  const max = Math.max(c.energy, c.wind, c.tide, c.local);
  const winners = Object.keys(c).filter(k=>c[k]===max && max > 0);
  const notNow = {word: STR.wordNotNow, explain: STR.wordExplain[STR.wordNotNow]};
  if(max===0 && cap===0) return {word: STR.wordNotNow, explain: STR.notNowLow};
  if(cap >= max) return h.sources_disagree ? {word: STR.wordUncertain, explain: STR.wordExplain[STR.wordUncertain]} : {word: STR.wordNotNow, explain: STR.notNowCap};
  if(winners.length!==1) return notNow;
  const w = winners[0];
  if(w==="energy"){
    if(localEnergy){
      const full = spot.local_rules.min_energy_kj.full, kj = h.energy_swell_kj!=null ? nf0.format(h.energy_swell_kj) : "–";
      return {word: STR.wordLittleSwell, explain: `${srcText}: ${STR.localEnergyExplain(kj, nf0.format(full))}`};
    }
    return mushy;
  }
  if(w==="wind"){ const ord = windLossWord(h); return {word: ord, explain: STR.wordExplain[ord]}; }
  if(w==="tide") return {word: STR.wordTide, explain: STR.wordExplain[STR.wordTide]};
  // lokale regler: linjene som faktisk trakk (inneholder «−»)
  const pen = (lr.lines||[]).filter(l=>/−/.test(l));
  if(pen.length!==1) return notNow;
  const line = pen[0], tv = tideLineCause(line, spot, h);   // tidevannslinja: se tideLineCause() over
  if(tv) return tv;
  if(/^Vind/.test(line)){
    // «Vind 5 m/s sidevind: strengere lokal grense …» → spoten trenger fralandsvind, nå 5 m/s sidevind
    const now = line.split(":")[0].replace(/^Vind\s*/, "").trim();
    return {word: LOW_REASON_WORD.blown_out, explain: `${srcText}: ${STR.localWindExplain(spot ? spot.name : "spoten", now)}`};
  }
  return notNow;
}
function zeroWord(h){
  // null når regelen ikke gjelder (stjerner, annen low_reason, eller tallet mangler)
  if(!h || h.stars || !(h.low_reason==="flat" || !h.low_reason) || h.surf_height==null) return null;
  if(h.surf_height >= MUSHY_SURF_MIN_M || tideTookLast(h)) return zeroCause(h).word;
  return h.surf_height >= SMALL_SURF_MIN_M ? STR.wordSmall : STR.starWords[0];
}
function ratingWord(h){
  if(!h) return "–";
  if(h._forbud) return "Surfing forbudt";   // time i en forbudsperiode (ui.js forbudKopi, Theodor 16.10.2026) - bare visning
  // 0 stjerner uten grunn OG uten surfehøyde: tallet mangler - aldri «Flatt»
  // (grunnregelen; fysikk-kontrollør 09.10.2026, 0 slike timer i dag)
  if(!(h.stars) && !h.low_reason && h.surf_height==null) return "–";
  const z = zeroWord(h); if(z!=null) return z;
  if(h.low_reason==="blown_out"){ const svak = calmWindWord(h); return svak!=null ? svak : windLossWord(h); }
  if(h.low_reason) return LOW_REASON_WORD[h.low_reason] || STAR_WORDS[0];
  return STAR_WORDS[Math.min(5, h.stars||0)];
}
// Karakteren og årsaken (designrevisjonen fase 3 punkt 5): ordet etter tallet er alltid karakteren, og årsaken
// («Blåst ut», «Treffer ikke», «Stormsjø» …) står på egen linje. Fra 1 poeng er karakteren ordet for tallet
// (STR.starWords). Ved 0 er «Flatt» og «Smått» karakteren (det er ingen bølger å snakke om). Ellers er karakteren
// «Ikke surfbart» (STR.karakter0), og ordet ratingWord() gir, er årsaken. Bare visning: tallet er det samme.
// {ord, aarsak}: aarsak er null når ordet alene sier alt.
function karakter(h){
  const w = ratingWord(h);
  if(!h || h._forbud || w==="–") return {ord: w, aarsak: null};
  const st = Math.min(5, h.stars || 0);
  if(st >= 1){ const k = STAR_WORDS[st]; return {ord: k, aarsak: w!==k ? w : null}; }
  if(w===STR.starWords[0] || w===STR.wordSmall) return {ord: w, aarsak: null};
  return {ord: STR.karakter0, aarsak: w===STR.wordNotNow ? null : w};
}
// Forklaringen bak ordet (vises øverst i «Hvorfor denne ratingen?»)
function ratingWordExplain(h){
  if(h && !h.stars && (h.low_reason==="flat" || !h.low_reason) && h.surf_height!=null && (h.surf_height >= MUSHY_SURF_MIN_M || tideTookLast(h))) return zeroCause(h).explain;
  const w = ratingWord(h); return (STR.wordExplain && STR.wordExplain[w]) || null;
}
// Vurderingen vises som tallet 0-5 (design B 4.0, SPEC §5): det samme tallet som stjernene var, bare vist som tall.
// tallHtml: tallet alene, stort (korall fra 4, ellers blekk, 0 dempet). `lost` = poeng tapt på vind eller tidevann
// (leses opp; på skjermen skriver spotsiden grunnen ut som tekst, «−1 tidevann»).
function tallHtml(n, lost, big){
  const v = Math.min(5, n||0);
  return `<span class="rtall${big?" big":""} r-${v}" role="img" aria-label="${esc(STR.starsAria(v, lost||0))}"><b>${v}</b></span>`;
}
// ruteHtml: tallet i en 24 px rute (korall fylt fra 4, ellers omriss). `cls` i stedet for tall: «miss» (data mangler,
// skravur), «mork» (mørk time, ingen vurdering) eller «forbud» - da er ruta tom og ordet ved siden av sier hvorfor.
// Seksjonsstart (SPEC §4): den doble streken, tittelen til venstre og en kommentar i dempet til høyre. Brukt av Søk,
// Logger og Innstillinger (designrevisjonen fase 2 punkt 3)
function sekHtml(tittel, sub){
  return `<div class="sek"><h2 class="h2">${esc(tittel)}</h2>${sub ? `<p class="sub">${esc(sub)}</p>` : ""}</div>`;
}
// Tom tilstand i Logger: én linje per seksjon, ikke samme setning for hver spot (fase 2 punkt 3). `deler` er én per spot:
// {navn, html} for en spot med innhold, {navn, tom} for en uten. Like tomme setninger slås sammen til én linje. Gjelder
// den alle spotene, står setningen alene. Ellers står navnene foran (høyst tre), eller antallet.
function loggSeksjon(deler){
  const ut = deler.filter(d=> d && d.html).map(d=> d.html), tomme = new Map();
  for(const d of deler){ if(d && d.tom){ if(!tomme.has(d.tom)) tomme.set(d.tom, []); tomme.get(d.tom).push(d.navn); } }
  const alle = deler.filter(Boolean).length;
  for(const [tekst, navn] of tomme){
    const foran = navn.length===alle ? "" : `<b>${esc(navn.length <= 3 ? STR.logger.noen(navn.join(", ")) : STR.logger.antall(navn.length))}</b> `;
    ut.push(`<p class="tomlinje">${foran}${esc(tekst)}</p>`);
  }
  return ut.join("");
}
// Vinkelen til venstre («tilbake»). Størrelsen styres av CSS, eller settes her i px.
function vinkel(px){ return `<svg viewBox="0 0 24 24"${px ? ` width="${px}" height="${px}"` : ""} aria-hidden="true"><path d="M15 5 L8 12 L15 19" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="square"/></svg>`; }
function ruteHtml(n, cls){
  if(cls) return `<span class="vurd vurd-m rute ${cls}" aria-hidden="true"></span>`;
  const v = Math.min(5, n||0);
  return `<span class="vurd vurd-m rute r-${v}" role="img" aria-label="${esc(STR.starsAria(v, 0))}">${v}</span>`;
}
function windArrowHtml(h){
  if(!h || h.wind_dir==null) return "";
  // pila peker dit vinden BLÅSER (fra-retning + 180), som værpiler flest
  return `<span class="wind-arrow" aria-hidden="true"><svg viewBox="0 0 24 24" style="--rot:${Math.round(h.wind_dir+180)}deg"><path d="M12 3l5 7h-3v11h-4V10H7z"/></svg></span>`;
}
// Spoten har en myk regel på vannstanden der lavere vann er bedre (local_rules.tide_level i spots.json og
// rating.tide_level_penalty(): ingen straff opp til full_below_cm, så økende mot max_at_cm). Da sies tidevannet
// «Best på lavt vann» (med gulvet når regelen har et, se tideLowBestTekst()) og ikke «tåler alt tidevann» (S28, Theodor 23.11.2026): i tidevannscella, i forklaringen og i
// tidevannskortet (Tidevann.prefTekst, som også står i «Om spotten» på PC). Bare Breivikeidet har regelen. Spots med
// tide eller tide_prefer (Farstadsanden, Unstad) og spots uten tidevannsregel viser det samme som før.
function tideLowBest(s){
  const lr = s && s.local_rules, tl = lr && lr.tide_level;
  return !!tl && tl.max_at_cm > tl.full_below_cm && tl.penalty > 0 && (lr.weight==null || lr.weight > 0);
}
// Poeng tidevannet tok (S33 c, svar.md 23.11.2026 kl. 14.00): den vanlige tidevannsregelen (faded_tide) pluss det
// spotens lokale tidevannsregel tok (local_rules.stars_lost - rating.rate(): det tallet er bare det lokale
// TIDEVANNSfradraget, den lokale vindregelen bokføres som vind). Tapet vises som tidevann («−1 tidevann») med
// stiplet poeng i blekk, ikke korall. lostAll(): alt som er tapt på vind og tidevann til sammen. Bare visning.
// Ordet for regelen. Har den et gulv (tide_level.low_full_above_cm, rating.tide_level_penalty(): fradrag under gulvet),
// sier ordet det: «Best på lavt vann, men ikke under ca. 1,6 m» (svar.md 26.11.2026 kl. 13.10; kilde: observasjon
// 26.11.2026, Theodor). Uten gulv: «Best på lavt vann» som før. Tom streng når spoten ikke har regelen.
// kort: «Best på lavt vann, over 1,6 m», til raden TIDEVANN på mobil (Tidevann.prefKort), der setningen skal stå på én linje.
function tideLowBestTekst(s, kort){
  if(!tideLowBest(s)) return "";
  const tl = s.local_rules.tide_level, gulv = tl.low_full_above_cm;
  const harGulv = gulv!=null && tl.low_max_at_cm!=null && gulv > tl.low_max_at_cm && tl.low_penalty > 0;
  return harGulv ? (kort ? STR.tideLowBestFloorKort : STR.tideLowBestFloor)((gulv / 100).toFixed(1).replace(".", ",")) : STR.tideLowBest;
}
function tideLost(h){
  if(!h) return 0;
  return (h.faded_tide || 0) + ((h.local_rules && h.local_rules.stars_lost) || 0);
}
function lostAll(h){
  if(!h) return 0;
  return Math.max(h.faded || 0, (h.faded_wind || 0) + (h.faded_tide || 0)) + ((h.local_rules && h.local_rules.stars_lost) || 0);
}
// «−1 vind», «−1 tidevann» som liste (eldre varsel uten delingen: bare «−1»)
function lostParts(h){
  if(!h) return [];
  const tv = tideLost(h);
  const ut = [h.faded_wind ? {hva: "vind", n: h.faded_wind, tekst: STR.hjem.taptVind(h.faded_wind)} : null, tv ? {hva: "tidevann", n: tv, tekst: STR.hjem.taptTide(tv)} : null].filter(Boolean);
  if(!ut.length && h.faded) ut.push({hva: "", n: h.faded, tekst: `−${h.faded}`});
  return ut;
}
// Tallet lest opp med hva som er tapt («2 av 5, 1 tapt på tidevann»), samme oppdeling og ord som timestripa
// (feiljegeren M3, 24.11.2026: dagens tall sa «1 tapt på vind eller tidevann» der stripa sa «1 tapt på tidevann»).
// Eldre varsel uten delingen: «… tapt på vind eller tidevann» som før.
function starsAriaLost(n, h){
  const p = lostParts(h).filter(x=> x.hva);
  if(!p.length) return STR.starsAria(n, lostAll(h));
  return STR.spot.timeTall(n, p.map(x=> STR.spot.timeTapt(x.n, x.hva)).join(", "));
}
// Vindstyrken som tall (S28, Theodor 23.11.2026): hele m/s som før, men på en spot med egen vindgrense (wind_calm_ms:
// Breivikeidet 8, Unstad 14 m/s middelvind) står én desimal, rundet ned, når avrundingen ellers ville vist grensa uten at
// den er nådd (7,9 og ikke 8; vinden teller først fra grensa). Samme regel som rating.wind_ms_text() i henteren.
function windMsText(h){
  const v = h.wind_speed, egen = h.wind_calm_ms;
  if(egen!=null && v < egen && Math.round(v) >= egen) return nf1.format(Math.floor(v * 10) / 10);
  return nf0.format(v);
}
function windShort(h){
  if(!h || h.wind_speed==null) return "";
  const type = windLabel(h);
  return `${windMsText(h)} m/s${type?` ${type}`:""}`;
}
function windShorter(h){
  // Kortversjon til kortene i lista (Theodor 09.10.2026, småfiks 2): "3 m/s
  // blankt", "4 m/s side-on" - så vind og kJ alltid får plass på én linje og
  // alle kort er like høye. Full tekst står i aria-label og på detaljsiden.
  if(!h || h.wind_speed==null) return "";
  const type = windLabel(h);
  const short = STR.windShort[type] || type;
  return `${windMsText(h)} m/s${short?` ${short}`:""}`;
}
function kjText(h){
  // Energien ute, samme tall som Energi-cellen i Detaljer: svellenergien når
  // svellfeltet finnes, ellers energien med totalhøyde (reserve). Mangler
  // tallet, returneres null - aldri "0 kJ". Theodors svar på PR #2
  // (09.10.2026): kJ tilbake i hovedlinja, grafens verdier, kartplata og
  // lista på PC (ikke mobil, ikke dagbrikkene).
  // Reserve (fysikk-kontrollør 09.10.2026): når svellfeltet mangler, setter
  // henteren svell = totalhøyde × fast andel (swell_model "total_fallback",
  // 22 langtidstimer i dag) - energien er da et ANSLAG og merkes "ca.",
  // aldri vist som et vanlig tall. Samme hvis bare totalenergien finnes.
  // Avrundet 0 kJ er et ekte, ørlite tall, ikke manglende - vises som "under 1 kJ".
  if(!h) return null;
  const reserve = h.swell_model==="total_fallback" || h.swell_offshore==null;
  const kj = h.swell_offshore!=null ? h.energy_swell_kj : h.energy_total_kj;
  if(kj==null) return null;
  if(kj===0) return STR.kjUnderOne;
  return `${reserve?"ca. ":""}${nf0.format(kj)} kJ`;
}
function heightRangeText(h){
  // "0,8 til 1,1 m": surfehøyde og sett. 0 stjerner: ordet alene (ikke et
  // tall som ser ut som en måling), unntatt blåst ut/stormsjø som viser den
  // ekte høyden ved siden av ordet (Theodors rettelse 05.10.2026).
  if(!h) return STR.noHeight;
  if(h.low_reason){
    const m = heightMForDisplay(h);
    return m!=null ? `${nf1.format(m)} m` : "";
  }
  if(h.surf_height==null) return STR.noHeight;
  const a = nf1.format(h.surf_height);
  const b = h.surf_height_sets!=null ? nf1.format(h.surf_height_sets) : null;
  return STR.height(a, b);
}

/* ---------- Beste vindu, kort tekst ---------- */

/* ---------- Dagbrikker: ukedag + farget prikk, ingen tall (punkt 1) ---------- */

/* ---------- Visninger ---------- */
const isDesktop = () => matchMedia("(min-width: 1024px)").matches;
function wordmarkSvg(){ return window.WORDMARK_SVG || `<svg viewBox="0 0 10 10"></svg>`; }
function sampleBanner(){
  return DATA.sample ? `<p class="banner sample"><b>${esc(STR.sample)}</b></p>` : "";
}
// ROADMAP oppgave G (overvåking av henteren): henteren kjører hver tredje
// time - er varselet eldre enn STALE_HOURS, har en kjøring feilet.
// Fotavtrykk (Theodor 10.11.2026): om natta går det 6 timer («Hent varsel» kl. 03:17-21:17 UTC, ikke kl. 00:17 -
// forecast.yml). Et varsel laget de siste 9 timene før hullet (kl. 18 og 21 UTC) tåler 3 timer til - ellers ville
// banneret stått hver natt fra kl. 03 UTC til det nye varselet kom. Grensa avhenger bare av NÅR VARSELET ER LAGET,
// ikke av klokka (kontrolløren 10.11.2026: med klokka i regelen sto banneret kl. 00:00-00:17 for et varsel fra
// kl. 18, ble borte og kom tilbake kl. 03). Vakthunden (fetcher/vakthund.py maks_alder) har sin egen regel for
// de faste sjekktidene.
const STALE_HOURS = 6;
const STALE_NIGHT_EXTRA = 3;
function staleLimitHours(gen){
  const hull = new Date(gen); hull.setUTCHours(0, 17, 0, 0);
  if(hull.getTime() <= gen) hull.setUTCDate(hull.getUTCDate() + 1);
  return STALE_HOURS + (hull.getTime() - gen <= (STALE_HOURS + STALE_NIGHT_EXTRA)*36e5 ? STALE_NIGHT_EXTRA : 0);
}
function isStale(){
  if(DATA.sample || !DATA.generated) return false;
  const gen = new Date(DATA.generated).getTime();
  return Date.now() - gen > staleLimitHours(gen)*36e5;
}
// Theodor 16.10.2026 (punkt 1c): 15.-16.10 sto henteren stille, og live-siden hadde i tillegg et varsel i eldre
// format enn appen (uten «naa»/«dager») - Utforsk og spotsiden viste bare «–» uten forklaring. Nå sier banneret fra
// på Hjem, Utforsk og spotsiden: «Varselet er N timer gammelt», eller at formatet er eldre enn appen.
function wrongFormat(){
  if(DATA.sample || !DATA.spots || !DATA.spots.length) return false;
  if(DATA.format && DATA.format !== "oversikt-2") return true;
  return !DATA.spots.some(s=> s.naa || s.dager || s.hours);   // ingenting appen kan vise
}
function staleBanner(){
  const out = [];
  if(wrongFormat()) out.push(`<p class="banner stale" role="alert"><b>${esc(STR.staleFormat)}</b> ${esc(STR.staleFormatMore)}</p>`);
  if(isStale()){
    const timer = Math.floor((Date.now() - new Date(DATA.generated).getTime()) / 36e5);
    out.push(`<p class="banner stale" role="alert"><b>${esc(STR.staleHours(timer))}.</b> ${esc(STR.staleMore)}</p>`);
  }
  return out.join("");
}
function spotImg(id){ return `img/spots/${encodeURIComponent(id)}.jpg`; }


/* ---------- Detaljside (punkt 3-6): viktigst først ---------- */
function noticeFor(h){
  // Én kort linje i vanlig språk, første som gjelder. Forklaring ved trykk.
  // Bare EKTE advarsler står øverst (Theodors tilbakemelding 09.10.2026,
  // punkt 4): gammelt varsel, kildene uenige, BarentsWatch-punktet i le,
  // usikkert, og usikkert langt frem. "Timen er jevnet ut mellom to
  // målepunkter" er ikke en advarsel - den står under Detaljer (Kilder-
  // cellen). low_reason-ordene (Blåst ut osv.) står allerede som rating-
  // ordet, og "kanten av vinduet" ligger i Retningstreff-cellen.
  if(isStale()) return {key:"notice", text: STR.notice.stale, warn:true};
  if(h.sources_disagree) return {key:"notice", text: STR.notice.disagree, warn:true};
  // "BarentsWatch-punktet ligger i le" finnes i dag BARE i henterens
  // kilderapport (fetch.bw_point_in_lee_warning(), per spot og kjøring),
  // ikke i forecast.json - ingen time/spot-felt å lese. Legges til her når
  // henteren eksporterer det (eget delsteg, krever egen fysikk-kontroll).
  if(h.uncertain) return {key:"notice", text: STR.notice.uncertain, warn:true};
  if(h.zone==="langtid") return {key:"notice", text: STR.notice.farAhead, warn:true};
  return null;
}
function tapCell(key, k, v, n){
  return `<button type="button" class="cell tap" data-explain="${key}"><div class="k">${esc(k)}</div><div class="v">${v}</div>${n?`<div class="n">${n}</div>`:""}</button>`;
}
function detailsGrid(s, h, t){
  const tide = nextTide(s,t);
  const lt = lightText(s,t);
  const tideNow = h.tide ? STR.tideNow(h.tide.rising, h.tide.state) : "–";
  const swellV = h.swell_offshore!=null ? `${nf1.format(h.swell_offshore)} m` : (h.height_offshore!=null ? `${nf1.format(h.height_offshore)} m` : "–");
  const swellN = `${esc(STR.fromDir(compass(h.dir_offshore)))}${h.dir_offshore!=null?` (${Math.round(h.dir_offshore)}°)`:""}${h.period!=null?`, ${nf0.format(h.period)} s`:""}`;
  const shareV = h.swell_model==="total_fallback" ? "–" : (h.swell_share!=null ? `${nf0.format(h.swell_share*100)} %` : "–");
  const shareN = h.swell_model==="total_fallback" ? esc(STR.totalFallback) : (h.height_offshore!=null ? esc(`av ${nf1.format(h.height_offshore)} m totalt`) : "");
  const treffV = vinduTreff(h, s);
  const dirV = treffV!=null ? `${nf0.format(treffV*100)} %` : "–";
  const dirN = h.height_source==="barentswatch" ? esc([uteDirectionText(h,s), vedSpotenDirectionText(h)].filter(Boolean).join(" ")) : esc(`${directionHitText(h, s)}${directionHitText(h, s)?" · ":""}${windowText(s)}`);
  const windN = `${esc(windLabel(h))} ${esc(STR.fromDir(compass(h.wind_dir)))}${h.gust!=null?`, ${esc(STR.gust(nf0.format(h.gust)))}`:""}${h.wind_interpolated?` · ${esc(STR.windSmoothed)}`:""}${h.wind_source==="openmeteo"?` · ${esc(STR.windGfs)}`:""}`;
  const hsN = `${esc(surfSubtext(h))}${h.bw_height_max!=null?` · ${esc(STR.bwMax(nf1.format(h.bw_height_max)))}`:""}${surfAdjustmentLine(h)?`<br>${esc(surfAdjustmentLine(h))}`:""}`;
  const confN = h.confidence!=null ? esc(STR.confidenceSub(h.confidence_source==="målt" && !andelsHoyde(h), h.day, andelsHoyde(h) && h.zone!=="langtid" ? STR.zone.reserve : (STR.zone[h.zone]||STR.zone.barentswatch))) : "";
  const water = h.water_temp!=null ? `${nf0.format(h.water_temp)} °C` : (h.zone==="langtid" ? STR.notThisFar : "–");
  const air = h.air_temp!=null ? `${nf0.format(h.air_temp)} °C` : "–";
  const cal = s.calibration || {};
  // Mangler tallet, vises "–" - aldri en standardverdi som ser ut som ekte (fysikk-kontrollør 09.10.2026).
  const trV = (cal.transfer_used ?? h.transfer); const sfV = (cal.surf_factor_used ?? h.surf_factor);
  const calV = `${trV!=null?`${nf0.format(trV*100)} %`:"–"} · ${sfV!=null?nf1.format(sfV):"–"}`;
  const calN = "transfer og surf-faktor";
  return `<div class="grid">
    ${tapCell("surf_height", STR.cell.surf, esc(surfHeadline(h)), "")}
    ${tapCell("hs", STR.cell.hs, h.height!=null?`${nf1.format(h.height)} m`:"–", hsN)}
    ${tapCell("swell", STR.cell.swell, swellV, swellN)}
    ${tapCell("energy", STR.cell.energy, kjText(h)||"–", h.swell_model==="total_fallback" ? esc(STR.kjEstimateSub) : (h.swell_offshore!=null?"svellenergi":"med totalhøyde, anslag"))}
    ${tapCell("windsea", STR.cell.share, shareV, shareN)}
    ${tapCell("direction", STR.cell.direction, dirV, dirN)}
    ${tapCell("exposure", STR.cell.exposure, h.transfer!=null?`${nf0.format(h.transfer*100)} %`:"–", STR.transferSub)}
    ${tapCell("windsea", STR.cell.windsea, h.secondary_swell_height!=null?`${nf1.format(h.secondary_swell_height)} m`:"–", h.secondary_swell_height!=null?`${esc(STR.fromDir(compass(h.secondary_swell_dir)))}${h.secondary_swell_period!=null?`, ${nf0.format(h.secondary_swell_period)} s`:""}`:"")}
    ${tapCell("period", STR.cell.period, h.period!=null?`${nf0.format(h.period)} s`:"–", h.bw_period!=null?`BarentsWatch ${nf0.format(h.bw_period)} s ved punktet`:"")}
    ${tapCell("wind", STR.cell.wind, h.wind_speed!=null?`${windMsText(h)} m/s`:"–", windN)}
    ${tapCell("tide", STR.cell.tide, esc(tideNow), `${tide?esc(STR.tideNext(tide.type, fmtTime.format(new Date(tide.time))))+". ":""}${esc(!(s.tide && s.tide.length) && tideLowBest(s) ? tideLowBestTekst(s) : STR.tidePref(s.tide))}`)}
    ${tapCell("sources", lt.k, esc(lt.v), esc(lt.n))}
    ${tapCell("sources", STR.cell.temps, esc(STR.temps(water, air)), "")}
    ${tapCell("sources", STR.cell.sources, h.height_source==="barentswatch" && !andelsHoyde(h)?"BarentsWatch":(h.zone==="langtid"?"Langtid (GFS)":"Reservemodell"), h.bw_interpolated?esc(STR.notice.interpolated):"")}
    ${tapCell("confidence", STR.cell.confidence, sikkerhetProsent(h, "–"), confN)}
    ${s.shelter_label ? tapCell("shelter", STR.cell.shelter, esc(cap(s.shelter_label)), "") : ""}
    ${tapCell("exposure", STR.cell.calibration, calV, calN)}
    ${localRulesHtml(h)}
  </div>`;
}

/* ---------- Hjelpere for Detaljer (fra før, uendret logikk) ---------- */
// 26.09.2026: surfehøyde (der bølgene brekker) er nå det man ser først -
// "height" (Hs, signifikant høyde ute) er bare forklaringen bak tallet, se
// README "Surfehøyde".
function surfHeadline(h){
  // 05.10.2026 (Theodors rettelse, Grøtfjord kl. 11-17 - se STATUS.md): ett
  // samlende felt (low_reason) i stedet for å sjekke blown_out/likely_flat
  // hver for seg - se fetcher/rating.classify_low_rating(). Viser den ekte
  // høyden ved siden av ordet for blåst ut/stormsjø (punkt c), ikke bare
  // "Trolig flatt" som før.
  if(h.low_reason){
    const m = heightMForDisplay(h);
    return m!=null ? `${ratingWord(h)} (${nf1.format(m)} m)` : ratingWord(h);
  }
  if(h.surf_height==null) return h.height!=null ? `${nf1.format(h.height)} m` : "–";
  const sets = h.surf_height_sets!=null ? `, sett ${nf1.format(h.surf_height_sets)} m` : "";
  return `${nf1.format(h.surf_height)} m${sets}`;
}
function surfSubtext(h){
  if(h.height==null) return "Ingen data";
  // 14.10.2026 (Theodors rettelse, Farstadsanden): i BarentsWatch-linja sto perioden
  // fra Open-Meteo (svellet ute) som om den var BarentsWatch sin. Nå BarentsWatch sin
  // egen bw_period - og mangler den, perioden ute med kilden merket.
  const period = h.period!=null ? `${nf0.format(h.period)} s` : "ukjent periode";
  if(h.height_source==="barentswatch"){
    const interp = h.bw_interpolated ? " (interpolert)" : "";
    const bwPeriod = h.bw_period!=null ? `periode ved punktet ${nf0.format(h.bw_period)} s` : `periode ute ${period} (Open-Meteo)`;
    // 27.09.2026 (Theodors rettelse, Unstad for lav - se STATUS.md): tallet
    // vi viser i "v" over (surfHeadline) er justert (svellandel, periode,
    // retning ved punktet) - skal ALDRI kalles "signifikant" alene, det
    // begrepet gjelder BarentsWatch sin EGNE totalhøyde (bw_height). Selve
    // justeringen vises i en egen linje, se surfAdjustmentLine().
    return h.bw_height!=null
      ? `BarentsWatch ${nf1.format(h.bw_height)} m signifikant, ${bwPeriod}${interp}`
      : `${nf1.format(h.height)} m, ${bwPeriod}, BarentsWatch${interp}`;
  }
  return `${nf1.format(h.height)} m signifikant, ${period}, anslag`;
}
function bwPeriodFactor(period){
  // Speiler rating.bw_period_factor() - bare til å avgjøre HVILKET ledd
  // (svellandel eller periode) som faktisk er det begrensende i min()
  // under, til visning. Endrer aldri noe tall selv.
  if(period==null) return 1.0;
  if(period<6) return 0.3;
  if(period<8) return 0.3+0.3*(period-6)/2;
  return 1.0;
}
// 24.11.2026 (feiljegeren, funn 4): høyden er svell ute × andelen gjennom gapet (rating.py: share_height for
// fjord-spots, gap_floor når grensa løftet), ikke kystmodellens tall. Da vises timen som anslag, ikke som målt:
// samme ord som appen alt bruker («anslag», «reservemodell», «havmodell», «Usikkert varsel»). Bare visning.
const GAP_KILDE = "svell ute gjennom gapet (anslag)";
function andelsHoyde(h){ return !!(h && (h.share_height || h.gap_floor)); }
// S37 a (svar.md 24.11.2026 kl. 10.25): prosenttallet for sikkerhet vises ikke når høyden er et anslag («–»).
// Et prosenttall der lover mer sikkerhet enn vi har. Andre timer er uendret: tallet, eller reserveordet når det mangler.
function sikkerhetProsent(h, mangler){ return andelsHoyde(h) ? "–" : h.confidence!=null ? `${h.confidence} %` : mangler; }
// S37 c: andelen som er brukt i timen, slik den står i regnestykket («andel 0,22»). Den er ikke et eget felt i de
// publiserte dataene, så den leses fra linja i regnestykket. Mangler linja, regnes den fra høyden på spoten delt på
// svellet ute (begge er avrundet, så siste siffer kan avvike). Mangler de også: null (aldri 0).
function andelBrukt(h){
  if(!andelsHoyde(h)) return null;
  const linje = (h.breakdown || []).find(x=> typeof x==="string" && x.includes("gjennom gapet, andel"));
  const m = linje && linje.match(/andel (\d+,\d+)/);
  if(m) return m[1];
  if(h.height!=null && h.swell_offshore) return (h.height / h.swell_offshore).toFixed(2).replace(".", ",");
  return null;
}
function surfAdjustmentLine(h){
  // 27.09.2026 (Theodors rettelse): egen linje for selve justeringen fra
  // BarentsWatch sin totalhøyde til den brukte høyden - bare leddene som
  // FAKTISK trekker ned (min(svellandel, periodefaktor) - bare den minste
  // av de to er den reelle årsaken, og retningen bare hvis den ikke er 1,0).
  // 16.11.2026: gap-grensa (rating.gap_floor()) - høyden er løftet, ikke justert ned.
  // 17.11.2026 (S14): ordlyden er «Løftet til 0,5 m: svell ute gjennom gapet (anslag)».
  // 24.11.2026 (feiljegeren, funn 3 og 4): høyden er andelshøyden (share_height) også når den ikke er løftet -
  // BarentsWatch etter justering viser mer, vinden har tatt gap-grensa, eller reserven under 7 s. Da står samme
  // linje uten «Løftet til», som i regnestykket fra rating.py (S32). «Løftet» leses fra den linja når den finnes.
  if(andelsHoyde(h) && h.height!=null){
    const linje = (h.breakdown || []).find(x=> typeof x==="string" && x.includes("gjennom gapet, andel"));
    const loftet = linje ? linje.startsWith("Løftet til") : !!h.gap_floor;
    return `${loftet ? "Løftet til " : ""}${nf1.format(h.height)} m: ${GAP_KILDE}`;
  }
  if(h.height_source!=="barentswatch" || h.bw_height==null || h.height==null) return "";
  // 16.11.2026: henterens egen periodefaktor når den finnes. 17.11.2026: den er 1,0
  // når nesten alt ute er svell, selv om BarentsWatch-perioden er kort
  // (rating.bw_period_factor_for(), bw_period_basis "ute") - da er det ingen justering å vise.
  const share = h.swell_share, pf = h.bw_period_factor!=null ? h.bw_period_factor : bwPeriodFactor(h.bw_period), dirfac = h.spot_direction_factor;
  const shareOk = share==null || share>=0.999, pfOk = pf>=0.999, dirOk = dirfac==null || dirfac>=0.999;
  if(shareOk && pfOk && dirOk) return "";
  const reasons = [];
  if(!shareOk && (pfOk || share<=pf)) reasons.push(`svellandel ${Math.round(share*100)} %`);
  else if(!pfOk) reasons.push("kort BarentsWatch-periode");
  if(!dirOk) reasons.push(h.spot_direction_diff!=null ? `retning ${Math.round(h.spot_direction_diff)}° skrått ved punktet` : "retning ved punktet");
  return `Etter justering ${nf1.format(h.height)} m (${reasons.join(", ")})`;
}
const SURF_HEIGHT_EXPLAINER = "Surfehøyde er høyden der bølgene brekker, regnet ut fra bølgehøyde og periode (Komar og Gaughan, 1972). Signifikant høyde er gjennomsnittet ute i vannet: langt svell reiser seg mer når det treffer grunnen.";
// 06.10.2026, Theodors oppgave (andre runde): samme tekst Theodor selv
// formulerte, ordrett - erstatter den første versjonen av denne teksten.
const ENERGY_EXPLAINER = "Energi i bølgene ute. Lang periode gir mye mer energi og kraft, selv med samme høyde.";
// ROADMAP oppgave I (skjerming), 06.10.2026 natt: statisk per spot (ikke per
// time) - hvor åpen spoten er mot havet, før noe er lært fra BarentsWatch
// eller loggene dine. Vises bare for spots der fetch.py sin resolve_shelter()
// stolte på målingen (s.shelter_label er null ellers, se der).
const SHELTER_EXPLAINER = "Hvor åpen spoten er mot havet, før noe er lært fra BarentsWatch eller loggene dine. Lang periode diffrakterer (bøyer seg) bedre rundt odder og inn fjorder enn kort periode, så skjermingen teller mindre for langt svell.";
function localRulesHtml(h){
  // 06.10.2026, Theodors oppgave (Magnus, lokal surfer - se CLAUDE.md sin
  // "Lokalkunnskap"): egen, tydelig merket celle under Detaljer - IKKE i den
  // vanlige stjerne-forklaringen (openBreakdown). Tom (ingen linjer, ingen
  // stjerner trukket) vises ikke i det hele tatt.
  const lr = h.local_rules;
  if(!lr || (!(lr.lines||[]).length && !lr.stars_lost)) return "";
  const lost = lr.stars_lost, sr = (spotOfHour(h)||{}).local_rules;
  return `<div class="cell wide"><div class="k">${esc(STR.cell.localRules)} (${esc(localSourceLabel(lr.source, sr))})</div>
      ${(lr.lines||[]).map(l=>`<div class="n">${esc(l)}</div>`).join("")}
      ${lost ? `<div class="n"><b>Trekker ${lost} poeng fra tidevann/vind-reglene.</b></div>` : ""}
    </div>`;
}
function energyText(h){
  // Samme høyde som selve "v"-tallet i cella viser (swell_offshore, ellers
  // height_offshore) - energien skal alltid matche TALLET den står ved
  // siden av, se rating.energy_kj() sin docstring for hvorfor de to kJ-
  // feltene (svell/total) kan avvike.
  const t = kjText(h);  // samme tekst og samme reserve-merking som hovedlinja
  return t ? ` · ${t}` : "";
}
function visVindu(spot){
  // Vinduet appen VISER (tekst, kompass, skive, kart). 24.11.2026 (feiljegeren, funn 2): for fjord-spots
  // (bw_tillit "fjord") er det det tegnede vinduet (swell_window_tegnet), for det er det høyden regnes fra når
  // svellet kommer gjennom gapet. Alle andre spots: swell_window som før. Bare visning.
  if(!spot) return null;
  return spot.bw_tillit==="fjord" && spot.swell_window_tegnet ? spot.swell_window_tegnet : (spot.swell_window || null);
}
function vinduTreff(h, spot){
  // Treffgraden (0-1) som vises ved siden av vinduet. For en fjord-spot med svellet i det tegnede vinduet regnes
  // den fra det tegnede vinduet, som rating.directness(): 1,0 fra 5 grader innenfor kanten, 0,667 på kanten.
  // h.directness leses der fra eksponeringen mot swell_window, som ikke kjenner gapet. Ellers h.directness.
  if(!h) return null;
  if(spot && spot.bw_tillit==="fjord" && spot.swell_window_tegnet && h.dir_offshore!=null && inSwellWindow(h.dir_offshore, spot)){
    const w = spot.swell_window_tegnet, secs = Array.isArray(w[0]) ? w : [w], d = h.dir_offshore;
    let inn = 0;
    secs.forEach(([a,b])=>{ const fra = (d - a + 360) % 360, til = (b - d + 360) % 360; if(fra <= ((b - a + 360) % 360)) inn = Math.max(inn, Math.min(fra, til)); });
    return inn >= 5 ? 1 : 0.667 + (1 - 0.667) * inn / 5;
  }
  return h.directness;
}
function windowText(spot){
  const w = visVindu(spot);
  if(!w) return "";
  const secs = Array.isArray(w[0]) ? w : [w];
  return "Vindu " + secs.map(([a,b])=>`${a}–${b}°`).join(", ");
}
function inSwellWindow(dir, spot){
  // ligger retningen (fra, 0 = nord) i spotens svellvindu? [a,b] eller [[a,b],[c,d]], med 360-overgang
  // vinduet er det appen viser (visVindu): det tegnede for fjord-spots, ellers swell_window
  const w = visVindu(spot);
  if(dir==null || !w) return null;
  const secs = Array.isArray(w[0]) ? w : [w];
  return secs.some(([a,b])=> ((dir - a + 360) % 360) <= ((b - a + 360) % 360));
}
function directionHitText(h, spot){
  // 14.10.2026 (Theodors rettelse, Farstadsanden 287° i vinduet 284–326°): tallet
  // (h.directness) er EKSPONERINGEN fra retningen (rating.exposure(): glattet
  // geometri med skygge og kant, 0-1), ikke en vindu-test - så «Utenfor vinduet»
  // sto på retninger som faktisk lå i vinduet, men nær kanten/skjermet. Nå sies
  // vinduet fra vinduet, og graden av treff fra eksponeringen. Fysikken er uendret.
  const treff = vinduTreff(h, spot);
  if(treff==null) return "";
  const inside = inSwellWindow(h.dir_offshore, spot);
  if(inside===false) return "Utenfor vinduet";
  if(treff >= 0.999) return "Innenfor vinduet";
  if(treff >= 0.667) return "I kanten av vinduet";
  return inside ? "I vinduet, men skjermet" : "Utenfor vinduet";
}
function vinduStatus(h, spot){
  // Én regel for svellvinduet på spotsiden (Spot.vinduTekst) og svellkilen på Utforsk (Kart.hitClass):
  // vinduet sies fra vinduet (inSwellWindow = rating.in_sector), graden av treff fra eksponeringen
  // (h.directness). klasse: hit | edge | skjermet | bekreftet | miss | ukjent. «ukjent» = retningen er i
  // vinduet, men treffgraden (directness) mangler - kartet tegner da verken fronter eller bom (aldri 0).
  if(!h || h.dir_offshore==null || !spot || !visVindu(spot)) return null;
  const inside = inSwellWindow(h.dir_offshore, spot);
  if(inside===false) return h.bw_confirms ? {klasse:"bekreftet", ikon:"delvis", txt:"Utenfor vinduet, men bekreftet ved spoten"} : {klasse:"miss", ikon:"nei", txt:"Utenfor vinduet"};
  const treff = vinduTreff(h, spot);
  if(treff==null) return {klasse:"ukjent", ikon:"ja", txt:"Innenfor vinduet"};
  if(treff >= 0.999) return {klasse:"hit", ikon:"ja", txt:"Innenfor vinduet"};
  if(treff >= 0.667) return {klasse:"edge", ikon:"ja", txt:"I kanten av vinduet"};
  return {klasse:"skjermet", ikon:"delvis", txt:"I vinduet, men skjermet"};
}
function offshoreShareText(h){
  if(h.swell_offshore==null || !(h.height_offshore>0)) return "";
  // 06.10.2026, Theodors rettelse (manglende svelldata, se CLAUDE.md): ingen
  // kilde hadde et ekte, utskilt svellfelt denne timen - swell_offshore er
  // et forsiktig ANSLAG fra totalhøyden (se fetch.build_spot()), ikke en
  // ekte prosent å vise som om den var målt.
  if(h.swell_model==="total_fallback") return ", av " + nf1.format(h.height_offshore) + " m totalt (svell ikke skilt ut, bruker total)";
  const pct = nf0.format(h.swell_offshore/h.height_offshore*100);
  return `, av ${nf1.format(h.height_offshore)} m totalt (${pct} %, resten vindsjø)`;
}
function uteDirectionText(h, spot){
  const hit = directionHitText(h, spot);
  if(!hit) return "";
  const deg = h.dir_offshore!=null ? Math.round(h.dir_offshore)+"°" : "";
  // skjermet i vinduet: si hvor mye som når inn, så tallet og ordet henger sammen
  const pct = hit==="I vinduet, men skjermet" ? `, ${nf0.format(vinduTreff(h, spot)*100)} % når inn` : "";
  return `Ute: ${hit.toLowerCase()}${deg?` (${deg}, ${windowText(spot).toLowerCase()}${pct})`:""}.`;
}
function vedSpotenDirectionText(h){
  if(h.height_source!=="barentswatch" || h.bw_dir==null || h.spot_direction_diff==null) return "";
  return `Ved spoten: bølgene kommer fra ${compass(h.bw_dir)}, ${h.spot_direction_diff}° skrått på stranda.`;
}
function nextTide(spot, t){
  const after = (spot.tide_events||spot.tide||[]).filter(x=>new Date(x.time) >= t);
  return after[0] || null;
}
function lightClass(x){
  const l = x.light || (x.daylight===false ? "mørkt" : "dag");
  return l==="mørkt" ? " dark" : l==="skumring" ? " dusk" : "";
}
function lightText(spot, t){
  const d = (spot.light_days||{})[dayKey(t)];
  if(!d) return {k:"Lys", v:"–", n:""};
  if(!d.start) return {k:"Lys", v:"Mørkt hele dagen", n:"Ingen brukbart lys"};
  return {k:"Brukbart lys", v:`${fmtTime.format(new Date(d.start))}–${fmtTime.format(new Date(d.end))}`,
    n: d.sun ? "Fra skumring til skumring" : "Mørketid, bare skumring"};
}

function favIconSvg(active){
  return `<svg viewBox="0 0 24 24" aria-hidden="true"><path class="${active?"fav-solid":"fav-outline"}" d="${STAR_PATH}"/></svg>`;
}
function isFavSpot(id){
  return !!(window.Auth && Auth.state.favorites && Auth.state.favorites.has(id));
}
function favBtnHtml(id, wrap){
  const active = isFavSpot(id);
  const inner = `<button type="button" class="fav-btn" data-fav="${esc(id)}" aria-pressed="${active}" aria-label="${active?"Fjern fra favoritter":"Legg til favoritter"}">${favIconSvg(active)}</button>`;
  return wrap ? `<div class="fav-btn-wrap">${inner}</div>` : inner;
}
async function toggleFavoriteUI(spotId){
  if(!window.Auth || !Auth.state.user){
    toast("Logg inn for å lagre favoritter", "Logg inn", ()=>{ Front.go("innstillinger"); });
    return;
  }
  try{ await Auth.toggleFavorite(spotId); }
  catch(e){ toast("Kunne ikke lagre favoritt: " + e.message); }
}
function wireFavButtons(){
  document.querySelectorAll(".fav-btn").forEach(b=>b.onclick=()=>toggleFavoriteUI(b.dataset.fav));
}

/* ---------- Beste vindu ---------- */
function bestWindow(spot){
  const hrs = (spot.hours||[]).filter(h => h.daylight !== false && new Date(h.t) >= new Date(Date.now()-36e5));
  if(!hrs.length) return null;
  // Timer der kildene er uenige (BarentsWatch-høyde, men trolig vindsjø
  // eller feil retning) skal ikke bli "beste time" hvis det finnes andre
  // timer uten den konflikten - bare fall tilbake til dem om ALT er usikkert.
  const clean = hrs.filter(h=>!h.sources_disagree);
  const pool = clean.length ? clean : hrs;
  const max = Math.max(...pool.map(h=>h.stars));
  if(max < 2) return {none:true};
  let start=null, end=null;
  for(const h of pool){
    const gap = end ? new Date(h.t) - new Date(end.t) : 0;
    if(h.stars===max && (!start || gap<=36e5)){ if(!start) start=h; end=h; }
    else if(start) break;
  }
  return {stars:max, start:new Date(start.t), end:new Date(new Date(end.t).getTime()+36e5),
    // ROADMAP oppgave B: sikkerhet (prosent) og sone for vinduets første time
    confidence: start.confidence, confidenceSource: start.confidence_source, zone: start.zone};
}
function toHourKey(d){ return d.toISOString().slice(0,13)+":00Z"; }
function currentHour(spot){
  const now = Date.now();
  let idx = (spot.hours||[]).findIndex(h => new Date(h.t).getTime() + 36e5 > now);
  return Math.max(0, idx);
}

/* ---------- Rapporter ---------- */
const WIND_IMPRESSION_WORD = STR.reportWind;
function reportItemHtml(r){
  const mine = !!(window.Auth && Auth.state.user && r.user_id === Auth.state.user.id);
  const name = r.profiles && r.profiles.display_name ? esc(r.profiles.display_name) : "Ukjent";
  const d = new Date(r.created_at);
  const extras = [
    r.wave_height_m!=null ? `${nf1.format(r.wave_height_m)} m` : null,
    r.wind_impression ? WIND_IMPRESSION_WORD[r.wind_impression] : null,
  ].filter(Boolean).join(" · ");
  return `<div class="report">
    <div class="report-head">
      <b>${name}</b>
      <span class="report-time">${relDay(d)} kl. ${fmtTime.format(d)}</span>
      ${mine?`<button type="button" class="report-del" data-id="${esc(r.id)}">Slett</button>`:""}
    </div>
    ${extras?`<p class="report-extras">${esc(extras)}</p>`:""}
    <p class="report-text">${esc(r.text)}</p>
  </div>`;
}
function reportFormHtml(){
  const a = window.Auth && Auth.state;
  if(!a || !a.user){
    return `<p style="color:var(--muted);padding:14px 0">Logg inn for å se og skrive rapporter.</p>`;
  }
  if(!a.profile){
    return `<p style="color:var(--muted);padding:14px 0">Sett et visningsnavn i <a href="#" id="gotoKonto">Innstillinger</a> før du kan skrive rapporter.</p>`;
  }
  return `<div class="report-form">
    <textarea id="reportText" maxlength="500" rows="3" placeholder="Hvordan var det i vannet?"></textarea>
    <div class="report-form-row">
      <label for="reportWave">Bølgehøyde</label>
      <input type="number" id="reportWave" step="0.1" min="0" max="10" placeholder="m">
      <label for="reportWind">Vind</label>
      <select id="reportWind">
        <option value="">Ikke oppgitt</option>
        <option value="offshore">${STR.reportWind.offshore}</option>
        <option value="onshore">${STR.reportWind.onshore}</option>
        <option value="side">Sidevind</option>
        <option value="stille">Stille</option>
      </select>
    </div>
    <div class="row-btns"><button class="primary" id="reportSend">Del rapport</button></div>
  </div>`;
}
async function loadReportsUI(spotId){
  const el = $("#reportsSection");
  if(!el) return;
  const a = window.Auth && Auth.state;
  if(!a || !a.ready){ el.innerHTML = `<p style="color:var(--muted);padding:14px 0">Laster…</p>`; return; }
  let listHtml = "";
  if(a.user){
    const reports = await Auth.listReports(spotId);
    listHtml = reports.length ? reports.map(reportItemHtml).join("") : `<p style="color:var(--muted);padding:14px 0">Ingen rapporter ennå.</p>`;
  }
  if($("#reportsSection") !== el) return; // spot byttet mens vi ventet
  el.innerHTML = listHtml + reportFormHtml();
  const gk = $("#gotoKonto");
  if(gk) gk.onclick = (e)=>{ e.preventDefault(); Front.go("innstillinger"); };
  const send = $("#reportSend");
  if(send) send.onclick = async ()=>{
    const text = $("#reportText").value.trim();
    if(!text) return;
    const wave = $("#reportWave").value ? parseFloat($("#reportWave").value) : null;
    const wind = $("#reportWind").value || null;
    send.disabled = true;
    try{ await Auth.postReport(spotId, text, wave, wind); await loadReportsUI(spotId); toast("Rapport delt"); }
    catch(e){ toast("Kunne ikke dele rapport: " + e.message); send.disabled = false; }
  };
  document.querySelectorAll(".report-del").forEach(b=>b.onclick=async ()=>{
    if(!confirm("Slette denne rapporten?")) return;
    try{ await Auth.deleteReport(b.dataset.id); await loadReportsUI(spotId); }
    catch(e){ toast("Kunne ikke slette: " + e.message); }
  });
}

/* ---------- Logger ---------- */
function loadLogs(){ try{ return JSON.parse(localStorage.getItem(LOG_KEY)) || []; }catch(e){ return []; } }
function saveLogs(l){ try{ localStorage.setItem(LOG_KEY, JSON.stringify(l)); return true; }catch(e){ return false; } }

// Del B (ROADMAP oppgave 4): eksponering per retning, lært fra BarentsWatch
// og blandet med den geometriske kurven fra del C - se fetcher/exposure_learn.py.
// Fargeskala 0-5 stjerner, uavhengig av rav-fargen (--star) som ellers
// betyr "stjerner" i appen - her trengs en skala, ikke en enkeltfarge.
// B 4.0: 0 i grått, 1-3 i blekk, korall fra 4 (tokenene i css/ui.css)
const STAR_SCALE = [0,1,2,3,4,5].map(n=>`var(--r${n}-tall)`);
function exposureChartSVG(spotId, curve, logs){
  if(!curve) return "";
  const W = 380, H = 130, padL = 26, padR = 8, padT = 6, plotH = 84, axisY = padT + plotH;
  const bx = i => padL + (i + 0.5) * (W - padL - padR) / 36;
  const by = v => axisY - v * plotH;
  const path = (key) => curve.map((c,i)=>c[key]!=null ? `${bx(i)},${by(c[key])}` : null).filter(Boolean);
  const geoPts = curve.map((c,i)=>`${bx(i)},${by(c.geometric)}`).join(" ");
  const langPts = path("learned_lang");
  const kortPts = path("learned_kort");
  const maxPairs = Math.max(1, ...curve.map(c=>Math.max(c.pairs_lang||0, c.pairs_kort||0)));
  const bars = curve.map((c,i)=>{
    const n = Math.max(c.pairs_lang||0, c.pairs_kort||0);
    if(!n) return "";
    const h = 14 * Math.min(1, n / maxPairs);
    const w = (W - padL - padR) / 36 - 2;
    return `<rect x="${bx(i)-w/2}" y="${H-14+ (14-h)}" width="${w}" height="${h}" fill="var(--muted)" opacity=".35"/>`;
  }).join("");
  // lang periode: hel strek og fylte prikker; kort periode: åpne prikker (form, ikke farge, skiller dem)
  const dots = (pts, apen) => pts.map(p=>`<circle cx="${p.split(",")[0]}" cy="${p.split(",")[1]}" r="2.6" fill="${apen ? "var(--bg)" : "var(--ink)"}" stroke="var(--ink)" stroke-width="1.2"/>`).join("");
  const marks = (logs||[]).filter(l=>l.spot===spotId && l.dirOffshore!=null && l.stars!=null).map(l=>{
    const i = Math.floor((l.dirOffshore % 360) / 10);
    return `<circle cx="${bx(i)}" cy="${axisY+6}" r="3" fill="${STAR_SCALE[Math.max(0,Math.min(5,l.stars))]}"><title>${l.stars} poeng</title></circle>`;
  }).join("");
  const ticks = [0,90,180,270].map(d=>{
    const i = d/10;
    return `<text x="${bx(i)}" y="${H-1}" fill="var(--muted)" text-anchor="middle">${d}°</text>`;
  }).join("");
  const yTicks = [0,0.5,1].map(v=>`<text x="${padL-4}" y="${by(v)+4}" fill="var(--muted)" text-anchor="end">${v}</text>`).join("");
  return `<svg class="expo-chart" viewBox="0 0 ${W} ${H}" data-tekst-px="12" role="img" aria-label="Eksponering per retning">
    <line x1="${padL}" y1="${axisY}" x2="${W-padR}" y2="${axisY}" stroke="var(--line)"/>
    ${bars}
    <polyline points="${geoPts}" fill="none" stroke="var(--muted)" stroke-width="1.4" stroke-dasharray="3 2"/>
    ${langPts.length>1 ? `<polyline points="${langPts.join(" ")}" fill="none" stroke="var(--ink)" stroke-width="1.8"/>` : ""}
    ${dots(langPts, false)}
    ${dots(kortPts, true)}
    ${marks}
    ${ticks}${yTicks}
  </svg>`;
}

/* ---------- Data (S2, 14.10.2026): oversikten ved åpning, én fil per spot når den åpnes ----------
   data/oversikt.json har alle spots og timene i forsidens rekkevidde med bare
   feltene forsiden leser (fetcher/publish.py). Spotarket, forklaringene og
   loggarket trenger alle feltene: ensureSpot() henter data/spots/<id>.json og
   bytter timene inn i SAMME spot-objekt (kartet og lista holder referanser
   til det). s._full === false betyr «bare oversikten ennå»; et varsel lagt
   inn helt (window.__FORECAST__, testene) har ikke feltet og regnes som fullt. */
const _spotLoads = new Map();
// En spot med status «hemmelig» skal aldri vises (CLAUDE.md). Det egentlige vernet er publiseringen
// (publish.public_forecast() tar dem bort før fila skrives). Dette er et ekstra vern ett sted, der spotlista leses inn,
// så overskrift, lister, kart og hovedbilde er like (feiljegeren 26.11.2026, runde 4 i).
function utenHemmelige(o){
  if(o && Array.isArray(o.spots)) o.spots = o.spots.filter(s=> s && s.status!=="hemmelig");
  return o;
}
async function loadOverview(){
  const o = await (await fetch("data/oversikt.json", {cache:"no-cache"})).json();
  (o.spots||[]).forEach(s=>{ s._full = false; });
  return o;
}
function spotIsFull(s){ return !!s && s._full !== false; }
function ensureSpot(id, opts){
  const reloadOk = !(opts && opts.reload === false);
  const s = DATA && (DATA.spots||[]).find(x=>x.id===id);
  if(!s) return Promise.reject(new Error(`ukjent spot ${id}`));
  if(spotIsFull(s)) return Promise.resolve(s);
  if(_spotLoads.has(id)) return _spotLoads.get(id);
  const p = (async ()=>{
    const r = await fetch(`data/spots/${encodeURIComponent(id)}.json`, {cache:"no-cache"});
    if(!r.ok) throw new Error(`detaljfila for ${id}: HTTP ${r.status}`);
    const d = await r.json();
    // samme kjøring som oversikten? Ellers ville timeindeksene pekt på andre timer. «run» er et
    // fingeravtrykk av varselet (publish.py) - to kjøringer i samme time har samme «generated»
    // oversikt-2 (Tillegg 2): oversikten har ingen timer - samme kjøring sjekkes på run/generated
    if(d.run !== DATA.run || d.generated !== DATA.generated || !d.hours || !d.hours.length){
      // et nytt varsel er publisert siden oversikten ble lastet: last siden på nytt, én gang per kjøring
      // (ikke midt i en lagring - loggarket bruker da den nye fila direkte, se forecastForLog)
      if(reloadOk){ try{ if(sessionStorage.getItem("nordsurf.reloadFor") !== String(d.run)){ sessionStorage.setItem("nordsurf.reloadFor", String(d.run)); location.reload(); } }catch(e){} }
      const err = new Error(`detaljfila for ${id} er fra en annen kjøring (${d.run}, ${d.generated}) enn oversikten (${DATA.run}, ${DATA.generated})`);
      err.newRun = true; err.detail = d;
      throw err;
    }
    // detaljfila (spot-2) har spotens hele meta (svellvindu, tidevann, lys, kalibrering ...) - oversikten bare det forsiden trenger
    for(const k of Object.keys(d)){ if(!(k in {hours:1, format:1, generated:1, run:1})) s[k] = d[k]; }
    s.hours = d.hours; s._full = true; _hourSpot = null;   // spotOfHour() bygger kartet over timene på nytt
    return s;
  })();
  _spotLoads.set(id, p);
  p.catch(()=>{ _spotLoads.delete(id); });
  return p;
}
function ensureAll(){ return Promise.all((DATA.spots||[]).map(s=>ensureSpot(s.id))); }

const hourKey = (t)=> new Date(Math.floor(t.getTime()/36e5)*36e5).toISOString().slice(0,13)+":00Z";
function forecastAt(spotId, t){
  const s = DATA.spots.find(x=>x.id===spotId); if(!s) return null;
  const key = hourKey(t);
  return (s.hours||[]).find(h=>h.t===key) || null;
}
async function forecastForLog(spotId, t){
  // S2: loggen tar med varselets tall for timen (tidevann, energi, retning ...) fra spotens detaljfil.
  // Er et nytt varsel publisert siden appen ble åpnet, brukes den nye fila - timen slås opp på
  // tidspunktet, ikke indeksen, så kjøringene blandes ikke - og siden lastes ikke på nytt midt i
  // lagringen. ok=false: fikk ikke hentet fila (uten nett) - loggen lagres uten tallene (de mangler, aldri 0).
  try{ await ensureSpot(spotId, {reload:false}); return {f: forecastAt(spotId, t), ok: true}; }
  catch(e){
    if(e.newRun && e.detail){ const key = hourKey(t); return {f: e.detail.hours.find(h=>h.t===key) || null, ok: true}; }
    console.error(e); return {f: null, ok: false};
  }
}

function renderLogs(){
  const logs = loadLogs().sort((a,b)=>b.t.localeCompare(a.t));
  const calib = loggSeksjon(DATA.spots.map(s=>{
    const withF = logs.filter(l=>l.spot===s.id && l.forecastStars!=null);
    if(!withF.length) return {navn: s.name, tom: "Ingen logger med varsel å sammenligne mot ennå."};
    const hits = withF.filter(l=>Math.abs(l.stars-l.forecastStars)<=1).length;
    const bias = withF.reduce((a,l)=>a+(l.stars-l.forecastStars),0)/withF.length;
    const dir = Math.abs(bias)<0.5 ? "Varselet ligger omtrent riktig." : bias>0 ? `Varselet undervurderer med ${nf1.format(bias)} poeng i snitt.` : `Varselet overvurderer med ${nf1.format(-bias)} poeng i snitt.`;
    return {navn: s.name, html: `<div class="calib"><div class="t">${esc(s.name)}: traff ${hits} av ${withF.length}</div><p>${dir} Treff betyr innenfor ett poeng.</p></div>`};
  }));
  // 26.09.2026: transfer (modell mot modell, reserven mot BarentsWatch -
  // læres ALDRI fra loggene lenger) og surf_factor (loggene/observasjonene
  // dine mot Komar og Gaughan sin bruddhøyde-formel) er to adskilte tall,
  // som ikke skal blandes - se README "Surfehøyde".
  const heightCal = DATA.spots.map(s=>{
    const cal = s.calibration || {};
    const transferPct = nf0.format((cal.transfer_used ?? ((s.hours||[])[0]||{}).transfer ?? 0.6) * 100);
    const transferSrcTxt = cal.transfer_source==="eksponering" ? `Lært fra eksponeringen per retning (del B, ${cal.exposure_buckets_learned_lang} bøtter)`
      : cal.transfer_source==="barentswatch" ? `Lært fra BarentsWatch (${cal.bw_pairs} par over ${cal.bw_days} døgn)`
      : cal.transfer_source==="spots.json" ? `Satt i spots.json${s.andel_forelopig ? ` · ${STR.forelopig.toLowerCase()}` : ""}`
      : cal.transfer_source==="logs" ? "Lært fra loggene dine"
      : cal.transfer_source==="skjerming" ? "Geometrisk startverdi fra skjerming (ROADMAP oppgave I), ikke lært ennå"
      : "Standardverdi";
    const surfFactor = cal.surf_factor_used ?? 1.0;
    const surfLogs = cal.surf_factor_logs ?? 0;
    const surfSrcTxt = cal.surf_factor_source==="logs"
      ? `Lært fra ${surfLogs} logger/observasjoner du har lagt inn`
      : cal.surf_factor_source==="prior"
      ? `Startverdi${cal.surf_factor_prior_n!=null?` fra ${cal.surf_factor_prior_n} observasjoner`:""} (ikke lært fra logger ennå: ${Math.max(0,MIN_SIZE_LOGS-surfLogs)} til med størrelse og retning rett inn så overstyrer det)`
      : `Standardverdi (${Math.max(0,MIN_SIZE_LOGS-surfLogs)} til med størrelse og retning rett inn før den læres automatisk)`;
    return `<div class="calib"><div class="t">${esc(s.name)}</div>
      <p><b>Transfer ${transferPct} %</b>: hvor mye av svellet ute som når stranda ved direkte treff, modell mot modell (reservemodellen mot BarentsWatch). ${transferSrcTxt}.</p>
      <p><b>Surf-faktor ${nf1.format(surfFactor)}</b>: hvor godt Komar og Gaughan sin bruddhøyde-formel stemmer med det du faktisk ser her. ${surfSrcTxt}.</p></div>`;
  }).join("");
  // Del B (ROADMAP oppgave 4): eksponering lært fra BarentsWatch, per
  // 10-graders bøtte, blandet med den geometriske kurven fra del C. Grå
  // stiplet linje er geometrien alene (uendret), blå er lært for lang
  // periode (10 s og over), oransje prikker lært for kort periode - se
  // fetcher/exposure_learn.py sin modul-docstring for hele metoden.
  const exposureCal = loggSeksjon(DATA.spots.map(s=>{
    const cal = s.calibration || {};
    const curve = cal.exposure_curve;
    if(!curve){
      return {navn: s.name, tom: "Ingen geometrisk eksponeringsdata bygget ennå (fetcher/exposure_baseline.py må kjøres manuelt)."};
    }
    const pairs = cal.exposure_pairs ?? 0;
    const bucketsLang = cal.exposure_buckets_learned_lang ?? 0;
    const bucketsKort = cal.exposure_buckets_learned_kort ?? 0;
    const sugg = (cal.exposure_override_suggestions || []).map(o=>
      `<div class="sugg">Retning ${o.from}-${o.to}°: lært eksponering (${nf1.format(o.learned_max)}) ligger allerede under taket (${nf1.format(o.cap)}) i spots.json. Vurder å fjerne exposure_override for denne sektoren: fjernes aldri automatisk.</div>`
    ).join("");
    return {navn: s.name, html: `<div class="calib"><div class="t">${esc(s.name)}: ${pairs} par, ${bucketsLang} bøtter lært (lang periode), ${bucketsKort} (kort)</div>
      <p>Eksponering per retning: hvor mye av svellet ute som når spoten. Stiplet grå: geometrien alene (del C). Blå linje/prikker: lært for lang periode. Oransje prikker: lært for kort periode. Prikkene langs bunnen er dine egne logger, farget etter poeng.</p>
      ${cal.exposure_learned_mode==="skygge" ? `<p class="muted">Skyggemodus (14.10.2026): den lærte kurven vises, men er ikke koblet inn i ratingen ennå: ratingen bruker geometrien alene. Kobles inn når testlabens variant «laert_eksponering» treffer observasjonene minst like godt og de viktigste retningene har nok par (ROADMAP oppgave O, krever Theodors ja).${cal.exposure_transfer_shadow!=null ? ` Transfer lært fra referansebøttene: ${nf0.format(cal.exposure_transfer_shadow*100)} % (i bruk: ${cal.transfer_used!=null ? nf0.format(cal.transfer_used*100) + " %" : "–"}).` : ""}</p>` : ""}
      ${exposureChartSVG(s.id, curve, logs)}
      <div class="expo-legend">
        <span><i style="background:var(--muted);opacity:.6"></i>Geometri</span>
        <span><i style="background:var(--ink)"></i>Lært, lang periode</span>
        <span><i style="background:var(--bg);box-shadow:inset 0 0 0 1.5px var(--ink)"></i>Lært, kort periode</span>
      </div>
      ${sugg}</div>`};
  }));
  // Hvilket BarentsWatch-punkt (250 m, brukt i varselet, eller 150 m, det
  // opprinnelige) som faktisk ligger nærmest det du har logget. Bytter
  // ALDRI punkt selv - bare til orientering.
  const bwCompare = loggSeksjon(DATA.spots.map(s=>{
    const withSize = logs.filter(l=>l.spot===s.id && l.size && SIZE_M[l.size]!=null);
    if(withSize.length < MIN_SIZE_LOGS){
      const left = MIN_SIZE_LOGS - withSize.length;
      return {navn: s.name, tom: `Trenger ${left} økt${left===1?"":"er"} til med størrelse valgt for å sammenligne BarentsWatch-punktene.`};
    }
    const withBoth = withSize.filter(l=>l.bwHeight!=null && l.bwHeightNear!=null && l.forecastPeriod!=null);
    if(!withBoth.length){
      return {navn: s.name, tom: `Ingen av de ${withSize.length} øktene med størrelse har data fra begge punktene ennå.`};
    }
    const avg = arr => arr.reduce((a,b)=>a+b,0)/arr.length;
    const dev250 = avg(withBoth.map(l=>Math.abs(SIZE_M[l.size]-breakingHeight(l.bwHeight,l.forecastPeriod))));
    const dev150 = avg(withBoth.map(l=>Math.abs(SIZE_M[l.size]-breakingHeight(l.bwHeightNear,l.forecastPeriod))));
    const better = dev250<=dev150 ? "250 m" : "150 m";
    return {navn: s.name, html: `<div class="calib"><div class="t">${esc(s.name)}: ${better}-punktet ligger nærmest det du har logget</div>
      <p>Snittavvik fra ${withBoth.length} økter: 250 m-punktet ${nf1.format(dev250)} m, 150 m-punktet ${nf1.format(dev150)} m. Varselet bruker fortsatt 250 m-punktet: bytt manuelt i spots.json om du vil.</p></div>`};
  }));
  // Hvor ofte timer der kildene var uenige (BarentsWatch-høyde, men trolig
  // vindsjø eller feil retning ved spoten - kappet til maks 1 stjerne)
  // faktisk ble logget som surfbare. Mange treff her tyder på at regelen
  // er for streng.
  const disagreeStats = loggSeksjon(DATA.spots.map(s=>{
    const flagged = logs.filter(l=>l.spot===s.id && l.sourcesDisagree);
    if(!flagged.length){
      return {navn: s.name, tom: "Ingen økter logget når kildene var uenige ennå."};
    }
    const surfable = flagged.filter(l=>l.stars>=2).length;
    return {navn: s.name, html: `<div class="calib"><div class="t">${esc(s.name)}: ${surfable} av ${flagged.length} var surfbare likevel</div>
      <p>Gjelder økter logget mens BarentsWatch-høyden trolig var mest vindsjø eller ikke traff stranda. Mange treff her betyr at regelen kanskje er for streng.</p></div>`};
  }));
  // 06.10.2026, Theodors oppgave (Magnus, lokal surfer - se CLAUDE.md
  // "Lokalkunnskap"): foreslå å myke opp en lokal regel når minst 3 gode
  // logger (3 stjerner eller mer) BRYTER den samme regelen - det er et tegn
  // på at terskelen er strengere enn det du faktisk opplever. Samme mønster
  // som disagreeStats over (og exposure_override_suggestions): bare et
  // forslag, ENDRER ALDRI spots.json sin local_rules selv. Eldre logger uten
  // tideState/energyTotalKj telles bare ikke med (samme mønster som
  // dirOffshore - "figuren viser dem bare ikke").
  const LOCAL_RULE_SUGGEST_MIN = 3;
  const localRuleStats = DATA.spots.filter(s=>s.local_rules).map(s=>{
    const lr = s.local_rules, good = logs.filter(l=>l.spot===s.id && l.stars>=3);
    const items = [];
    const zero = lr.min_energy_kj && lr.min_energy_kj.zero;
    if(zero!=null){
      // 06.10.2026, andre runde: energy_factor() sammenlignes nå mot
      // SVELLenergien (energySwellKj), ikke totalhøyden - rettet her også
      // (var energyTotalKj, samme feil som selve regelen hadde).
      const broke = good.filter(l=>l.energySwellKj!=null && l.energySwellKj < zero);
      if(broke.length >= LOCAL_RULE_SUGGEST_MIN){
        items.push(`<div class="sugg">${broke.length} gode økter (3+ poeng) hadde under ${nf0.format(zero)} kJ svellenergi: under "zero"-grensen i den lokale energiregelen. Vurder å senke den. Endres aldri automatisk.</div>`);
      }
    }
    if(lr.tide_prefer && lr.tide_penalty_high!=null){
      const broke = good.filter(l=>l.tideState!=null && !lr.tide_prefer.includes(l.tideState));
      if(broke.length >= LOCAL_RULE_SUGGEST_MIN){
        items.push(`<div class="sugg">${broke.length} gode økter (3+ poeng) var utenfor tidevannet den lokale regelen favoriserer (${lr.tide_prefer.join("/")}) . Vurder å myke opp tidevanns-straffen. Endres aldri automatisk.</div>`);
      }
    }
    if(!items.length) return "";
    return `<div class="calib"><div class="t">${esc(s.name)}: lokale regler (${esc(localSourceLabel(lr.source, lr))})</div>${items.join("")}</div>`;
  }).join("");
  // 06.10.2026, Theodors oppgave (andre runde, punkt 2e): foreslå
  // energy_factor() sine grenser PER SPOT ut fra loggene dine, for ALLE
  // spots (ikke bare de med local_rules fra før) - når en spot har minst
  // ENERGY_LEARN_MIN_LOGS logger med kjent svellenergi, finn energien der
  // loggene går fra flatt/dårlig (0-1 stjerner) til surfbart (2+): "zero" =
  // beste dårlige økt, "full" = dårligste gode økt. Bare et forslag, viser
  // dagens faktiske grenser (standard eller en egen regel) ved siden av -
  // ENDRER ALDRI spots.json selv, samme mønster som alle andre forslag her.
  const ENERGY_LEARN_MIN_LOGS = 8;
  const energyLearnStats = DATA.spots.map(s=>{
    const withE = logs.filter(l=>l.spot===s.id && l.energySwellKj!=null);
    if(withE.length < ENERGY_LEARN_MIN_LOGS) return "";
    const bad = withE.filter(l=>l.stars<=1).map(l=>l.energySwellKj);
    const good = withE.filter(l=>l.stars>=2).map(l=>l.energySwellKj);
    if(!bad.length || !good.length) return "";
    const zero = Math.max(...bad), full = Math.min(...good);
    if(zero >= full) return "";  // ingen tydelig overgang å foreslå - dårlig og god energi overlapper
    const lr = s.local_rules && s.local_rules.min_energy_kj ? s.local_rules.min_energy_kj : null;
    const curTxt = lr ? `${esc(s.name)} sin egen regel (full ${nf0.format(lr.full)}, zero ${nf0.format(lr.zero)})`
                       : `standardgrensene (full 2000, zero 500)`;
    return `<div class="calib"><div class="t">${esc(s.name)}: energiterskel fra ${withE.length} logger</div>
      <p>Dårligste gode økt (2+ poeng): ${nf0.format(full)} kJ svellenergi. Beste dårlige økt (0-1 poeng): ${nf0.format(zero)} kJ. Dagens grenser er ${curTxt}. Vurder full ~${nf0.format(full)}, zero ~${nf0.format(zero)}. Endres aldri automatisk.</p></div>`;
  }).join("");
  // ROADMAP oppgave B: treffprosent per antall dager frem, per spot - målt
  // av henteren selv (eldre varsel mot nyeste varsel og mot loggene dine),
  // startverdier ("anslag") til det finnes minst 30 sammenligninger.
  const accuracyStats = DATA.spots.map(s=>{
    const acc = (s.calibration||{}).accuracy;
    if(!acc) return "";
    const measured = acc.filter(a=>a.source==="målt").length;
    const cells = acc.map(a=>`<span class="acc${a.source==="målt"?" malt":""}" title="${a.day} dager frem: ${a.pct} % (${a.source}, ${a.n} sammenligninger)">${a.day}d ${a.pct}%</span>`).join("");
    return `<div class="calib"><div class="t">${esc(s.name)}: ${measured} av 16 dager frem er målt</div>
      <p>Sannsynlighet for treff innenfor ett poeng, per antall dager frem. Uthevet = målt fra dine logger og henterens egne sammenligninger (minst 30), ellers startverdi.</p>
      <div class="accrow">${cells}</div></div>`;
  }).join("");
  const rows = logs.map(l=>{
    const s = DATA.spots.find(x=>x.id===l.spot); const d = new Date(l.t);
    const extra = [l.size, STR.logWind[l.wind] || l.wind].filter(Boolean).join(", ");
    const fc = l.forecastStars!=null ? `Varsel: ${l.forecastStars}` : "Uten varsel";
    const obs = l.type==="observed" ? `Observert${l.source?` (${esc(l.source)})`:""}. ` : "";
    return `<div class="logrow"><span><b>${esc(s?s.name:l.spot)}</b> ${ruteHtml(l.stars)}</span>
      <button class="del" data-id="${l.id}" aria-label="Slett økt ${fmtDate.format(d)}">Slett</button>
      <span class="m">${obs}${fmtDate.format(d)} kl. ${fmtTime.format(d)}. ${fc}${extra?`. ${esc(extra)}`:""}</span></div>`;
  }).join("");
  $("#detailPane").innerHTML = `<header class="top"><h1 class="t-overskrift">Logger</h1><p class="sub">Hver logg gjør varselet ærligere.</p></header>
    ${sekHtml("Treffsikkerhet")}${calib}
    ${sekHtml("Bølgehøyde")}${heightCal}
    ${sekHtml("Eksponering per retning")}${exposureCal}
    ${sekHtml("BarentsWatch-punkt")}${bwCompare}
    ${sekHtml("Uenige kilder")}${disagreeStats}
    ${accuracyStats ? `${sekHtml("Treffsikkerhet per dager frem")}${accuracyStats}` : ""}
    ${localRuleStats ? `${sekHtml("Forslag til lokale regler")}${localRuleStats}` : ""}
    ${energyLearnStats ? `${sekHtml("Forslag til energiterskler")}${energyLearnStats}` : ""}
    ${sekHtml("Økter")}
    <div class="list">${rows || `<p class="tomlinje">Ingen økter ennå. Åpne en spot og trykk Logg økt etter neste tur.</p>`}</div>
    <div class="row-btns"><button type="button" class="knapp2" id="newLog">Logg økt</button></div>`;
  document.querySelectorAll(".del").forEach(b=>b.onclick=()=>{
    const all = loadLogs(); const removed = all.find(l=>l.id===b.dataset.id);
    saveLogs(all.filter(l=>l.id!==b.dataset.id)); markDeleted(b.dataset.id); renderLogs(); syncLogs();
    toast("Økt slettet", "Angre", ()=>{ unmarkDeleted(removed.id); saveLogs([...loadLogs(), removed]); renderLogs(); syncLogs(); });
  });
  $("#newLog").onclick = ()=>openSheet();
}

/* ---------- Synk til privat GitHub-repo ---------- */
const SYNC_KEY = "nordsurf.sync.v1", DEL_KEY = "nordsurf.deleted.v1";
function loadSync(){ try{ return JSON.parse(localStorage.getItem(SYNC_KEY)) || {}; }catch(e){ return {}; } }
function saveSync(s){ try{ localStorage.setItem(SYNC_KEY, JSON.stringify(s)); }catch(e){} }
function loadDeleted(){ try{ return JSON.parse(localStorage.getItem(DEL_KEY)) || []; }catch(e){ return []; } }
function markDeleted(id){ try{ localStorage.setItem(DEL_KEY, JSON.stringify([...new Set([...loadDeleted(), id])])); }catch(e){} }
function unmarkDeleted(id){ try{ localStorage.setItem(DEL_KEY, JSON.stringify(loadDeleted().filter(x=>x!==id))); }catch(e){} }
const b64 = s => btoa(unescape(encodeURIComponent(s)));
const unb64 = s => decodeURIComponent(escape(atob(s.replace(/\n/g,""))));
let syncing = false;
async function syncLogs(manual){
  const cfg = loadSync();
  if(!cfg.repo || !cfg.token){ if(manual) toast("Legg inn repo og nøkkel først"); return; }
  if(syncing) return; syncing = true;
  const url = `https://api.github.com/repos/${cfg.repo}/contents/logs.json`;
  const headers = {Authorization:`Bearer ${cfg.token}`, Accept:"application/vnd.github+json"};
  try{
    let remote = {logs:[], deleted:[]}, sha;
    const r = await fetch(url,{headers, cache:"no-store"});
    if(r.ok){ const j = await r.json(); sha = j.sha; remote = JSON.parse(unb64(j.content)); }
    else if(r.status!==404) throw new Error(r.status===401?"Nøkkelen er ugyldig eller utløpt":`GitHub svarte ${r.status}`);
    const deleted = [...new Set([...(remote.deleted||[]), ...loadDeleted()])];
    const byId = {};
    [...(remote.logs||[]), ...loadLogs()].forEach(l=>byId[l.id]=l);
    const merged = Object.values(byId).filter(l=>!deleted.includes(l.id));
    const body = JSON.stringify({logs:merged, deleted}, null, 1);
    const put = await fetch(url,{method:"PUT", headers, body: JSON.stringify({message:"Oppdater logger", content:b64(body), ...(sha?{sha}:{})})});
    if(!put.ok) throw new Error(put.status===409?"Konflikt, prøv igjen":`Lagring feilet (${put.status})`);
    saveLogs(merged);
    saveSync({...cfg, last:new Date().toISOString(), error:null});
    if(manual) toast(`Synket ${merged.length} økter`);
  }catch(e){
    saveSync({...cfg, error:e.message});
    if(manual) toast(`Synk feilet: ${e.message}`);
  }finally{
    syncing = false;
    Front.refresh();
  }
}

function accountSectionHtml(){
  const a = window.Auth && window.Auth.state;
  if(!a || !a.ready){
    return `${sekHtml("Konto")}<div class="form"><p>Kobler til...</p></div>`;
  }
  if(!a.user){
    return `${sekHtml("Konto")}
      <div class="form">
        <p>Logg inn for å lagre favoritter og skrive kommentarer på spots.</p>
        <label for="authEmail">E-post</label>
        <input type="email" id="authEmail" placeholder="deg@eksempel.no" autocapitalize="off" autocorrect="off" spellcheck="false" autocomplete="email">
        <p id="authMsg" style="color:var(--muted);display:none"></p>
        <div class="row-btns"><button class="primary" id="authSend">Send innloggingslenke</button></div>
      </div>`;
  }
  const name = a.profile ? a.profile.display_name : "";
  return `${sekHtml("Konto")}
    <div class="form">
      <p>Innlogget som ${esc(a.user.email)}.</p>
      <label for="authName">Visningsnavn</label>
      <input type="text" id="authName" maxlength="30" placeholder="Kari" value="${esc(name)}">
      <div class="row-btns"><button class="primary" id="authSaveName">Lagre navn</button></div>
      <div class="row-btns"><button class="ghost" id="authLogout">Logg ut</button></div>
      <div class="row-btns"><button class="ghost" id="authDelete">Slett konto</button></div>
    </div>`;
}
function wireAccountSection(){
  const a = window.Auth && window.Auth.state;
  if(!a || !a.ready) return;
  if(!a.user){
    const send = $("#authSend");
    if(send) send.onclick = async ()=>{
      const email = $("#authEmail").value.trim();
      const msg = $("#authMsg");
      if(!email){ return; }
      send.disabled = true;
      try{
        await Auth.sendLoginLink(email);
        msg.textContent = "Sjekk e-posten din for innloggingslenke.";
        $("#authEmail").defaultValue = $("#authEmail").value;   // lenken er sendt: feltet er ikke lenger ulagret (NyUtgave.ulagret())
        msg.style.display = "block";
      }catch(e){
        msg.textContent = "Kunne ikke sende lenke: " + e.message;
        msg.style.display = "block";
      }finally{ send.disabled = false; }
    };
    return;
  }
  const saveBtn = $("#authSaveName");
  if(saveBtn) saveBtn.onclick = async ()=>{
    const name = $("#authName").value.trim();
    if(!name) return;
    saveBtn.disabled = true;
    try{ await Auth.saveDisplayName(name); toast("Navn lagret"); }
    catch(e){ toast("Kunne ikke lagre navn: " + e.message); }
    finally{ saveBtn.disabled = false; }
  };
  const logoutBtn = $("#authLogout");
  if(logoutBtn) logoutBtn.onclick = ()=>Auth.signOut();
  const delBtn = $("#authDelete");
  if(delBtn) delBtn.onclick = async ()=>{
    if(!confirm("Slette kontoen din? Dette kan ikke angres.")) return;
    delBtn.disabled = true;
    try{ await Auth.deleteAccount(); toast("Kontoen er slettet"); }
    catch(e){ toast("Sletting feilet: " + e.message); delBtn.disabled = false; }
  };
}
window.addEventListener("authchange", ()=>{
  if(!DATA || !window.Front) return; // ikke lastet ferdig ennå
  Front.refresh();
});

function renderSettings(){
  const cfg = loadSync(), n = DATA.notify || {};
  const status = cfg.error ? `Siste synk feilet: ${esc(cfg.error)}`
    : cfg.last ? `Sist synket ${relDay(new Date(cfg.last))} kl. ${fmtTime.format(new Date(cfg.last))}` : "Ikke synket ennå";
  $("#detailPane").innerHTML = `<header class="top"><h1 class="t-overskrift">Innstillinger</h1></header>
    ${accountSectionHtml()}
    ${sekHtml("Område")}
    <div class="form">
      <p>Hjem viser «Beste økt» og «Spots i …» for dette området når du ikke har favoritter.</p>
      <label for="omrade">Område</label><select id="omrade">${(Front.helpers.regions()).map(r=>`<option value="${esc(r)}"${r===Front.helpers.chosenRegion() ? " selected" : ""}>${esc(r)}</option>`).join("")}</select>
    </div>
    ${sekHtml("Varsler")}
    <div class="form">
      <p>Du får varsel når en spot får <b>${n.min_stars??3} poeng eller mer</b> i brukbart lys, inntil <b>${n.hours_ahead??36} timer</b> frem. ${n.spots&&n.spots.length?`Gjelder ${n.spots.map(esc).join(", ")}.`:"Gjelder alle spots."}</p>
      <p>Varslene kommer i ntfy-appen. Grensen endres i notify.json.</p>
    </div>
    ${sekHtml("Sikkerhetskopi av logger")}
    <div class="form">
      <p>Loggene lagres i et privat GitHub-repo. Da mister du dem ikke, og varselet lærer av dem automatisk.</p>
      <label for="syncRepo">Repo</label><input type="text" id="syncRepo" placeholder="brukernavn/nordsurf-logger" value="${esc(cfg.repo||"")}" autocapitalize="off" autocorrect="off" spellcheck="false">
      <label for="syncToken">Tilgangsnøkkel</label><input type="password" id="syncToken" placeholder="github_pat_..." value="${esc(cfg.token||"")}" autocomplete="off">
      <p>${status}</p>
      <div class="row-btns"><button class="primary" id="saveSync">Lagre og synk</button></div>
    </div>
    ${sekHtml("Eksport")}
    <div class="form"><p>${loadLogs().length} økter på denne telefonen.</p>
      <div class="row-btns"><button class="ghost" id="export">Eksporter logger</button></div></div>`;
  const om = $("#omrade"); if(om) om.onchange = ()=>{ Front.helpers.setRegion(om.value); toast(`Område: ${om.value}`); };
  $("#saveSync").onclick = ()=>{
    saveSync({...loadSync(), repo:$("#syncRepo").value.trim(), token:$("#syncToken").value.trim(), error:null});
    syncLogs(true);
  };
  $("#export").onclick = ()=>{
    const blob = new Blob([JSON.stringify(loadLogs(),null,2)],{type:"application/json"});
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "nordsurf-logger.json"; a.click();
  };
  wireAccountSection();
}

/* ---------- Loggeark ---------- */
function updateLogTimeText(){
  // Norsk, 24-timers visning av valgt tidspunkt under feltet - selve
  // <input type="datetime-local"> følger nettleserens språk, ikke sidens
  // lang="nb", så dette er garantien for norsk format (punkt 6, 09.10.2026).
  // Formateres i ENHETENS tidssone (samme som feltet og som lagringen
  // tolker verdien i), ikke Europe/Oslo - ellers viser teksten en annen
  // time enn feltet utenfor norsk tid (fysikk-kontrollør 09.10.2026).
  const el = $("#logTimeText"); if(!el) return;
  const v = $("#logTime").value; const d = v ? new Date(v) : null;
  el.textContent = d && !isNaN(d) ? cap(new Intl.DateTimeFormat("nb-NO",{weekday:"long",day:"numeric",month:"long",hour:"2-digit",minute:"2-digit",hour12:false}).format(d)) : "";
}
function localInputValue(d){
  const p = new Intl.DateTimeFormat("sv-SE",{timeZone:TZ,year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit"}).format(d);
  return p.replace(" ","T");
}
function openSheet(spotId, time){
  // ROADMAP oppgave F: kalt uten argumenter fra verktøylinjens "Logg økt"
  // (nåværende spot/nå, som før) - kalt MED fra kartets trykk-og-hold
  // (map.js) og fra "Logg fra bilde" (bildets foreslåtte tidspunkt).
  logDraft = {spot: spotId || (Front.state.spotId || DATA.spots[0].id), stars:null, size:null, wind:null, type:"own", source:null};
  $("#logSpot").innerHTML = DATA.spots.map(s=>`<option value="${s.id}"${s.id===logDraft.spot?" selected":""}>${esc(s.name)}</option>`).join("");
  $("#logTime").value = localInputValue(time || new Date());
  $("#logTime").defaultValue = $("#logTime").value;   // NyUtgave.ulagret(): tiden teller som endret først når brukeren flytter den
  $("#logTime").oninput = updateLogTimeText;  // følger også tid endret for hånd
  updateLogTimeText();
  $("#starPick").innerHTML = [0,1,2,3,4,5].map(n=>`<button aria-pressed="false" data-n="${n}"><b>${n}</b>${PICK_WORDS[n]}</button>`).join("");
  document.querySelector('[data-group="size"]').innerHTML = SIZES.map(v=>`<button aria-pressed="false">${v}</button>`).join("");
  document.querySelector('[data-group="wind"]').innerHTML = WINDS.map(v=>`<button aria-pressed="false" data-v="${v}">${STR.logWind[v] || v}</button>`).join("");
  // Type: egen økt eller observert (sett selv, eller via en pålitelig kilde
  // uten å surfe). Eksklusivt valg (alltid ett av de to), ikke en valgfri
  // av/på-brikke som størrelse/vind - derfor egen håndtering under, ikke
  // den generiske .chips-logikken (chips-en har klassen "excl" for det).
  document.querySelector('[data-group="type"]').innerHTML = ["Egen økt","Observert"].map((v,i)=>`<button aria-pressed="${i===0}">${v}</button>`).join("");
  $("#sourceField").hidden = true;
  $("#logSource").value = "";
  document.querySelector('[data-group="type"]').querySelectorAll("button").forEach((b,i)=>b.onclick=()=>{
    document.querySelector('[data-group="type"]').querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed","false"));
    b.setAttribute("aria-pressed","true");
    logDraft.type = i===0 ? "own" : "observed";
    $("#sourceField").hidden = logDraft.type !== "observed";
  });
  $("#saveLog").disabled = true;
  $("#starPick").querySelectorAll("button").forEach(b=>b.onclick=()=>{
    $("#starPick").querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed","false"));
    b.setAttribute("aria-pressed","true"); logDraft.stars = +b.dataset.n; $("#saveLog").disabled = false;
  });
  document.querySelectorAll(".chips:not(.excl)").forEach(g=>g.querySelectorAll("button").forEach(b=>b.onclick=()=>{
    const on = b.getAttribute("aria-pressed")==="true";
    g.querySelectorAll("button").forEach(x=>x.setAttribute("aria-pressed","false"));
    b.setAttribute("aria-pressed", on ? "false" : "true");
    logDraft[g.dataset.group] = on ? null : (b.dataset.v || b.textContent);
  }));
  $("#sheet").classList.add("open"); $("#scrim").classList.add("open"); $("#sheet").setAttribute("aria-hidden","false");
  // Arket åpner alltid fra toppen: fokus på første poengknapp skal ikke rulle «Avbryt», «Spot» og «Når» ut av syne på lave
  // skjermer (feiljegeren 27.11.2026: 375×548 åpnet rullet 270 px med linja for ny utgave, 24 px uten)
  $("#sheet").scrollTop = 0;
  setTimeout(()=>{ $("#starPick button").focus({preventScroll:true}); $("#sheet").scrollTop = 0; }, 50);
}
window.openSheet = openSheet;
function closeSheet(){
  $("#sheet").classList.remove("open"); $("#scrim").classList.remove("open"); $("#sheet").setAttribute("aria-hidden","true");
}
$("#cancelLog").onclick = closeSheet; $("#scrim").onclick = closeSheet;
document.addEventListener("keydown", e=>{ if(e.key==="Escape"){ closeSheet(); closeBreakdown(); } });

/* ---------- "Logg fra bilde" (ROADMAP oppgave F) ----------
   Bildet lastes ALDRI opp eller lagres noe sted - bare lest i minnet her
   (ArrayBuffer) for å finne et tidspunkt, så kastes referansen (selve
   input-elementets value nullstilles etter bruk). Bare loggen (tall, ikke
   bildet) lagres, akkurat som en vanlig økt. */
function parseExifDate(buf){
  // EXIF sitt DateTimeOriginal (helst) eller DateTime, fra JPEG sin APP1-
  // seksjon. Returnerer en lokal Date, eller null (ikke JPEG, ingen EXIF,
  // eller feltet mangler - svært vanlig for skjermbilder, som sjelden har
  // EXIF i det hele tatt).
  try{
    const view = new DataView(buf);
    if(view.getUint16(0) !== 0xFFD8) return null;
    let offset = 2;
    while(offset + 4 <= view.byteLength){
      if(view.getUint8(offset) !== 0xFF) break;
      const marker = view.getUint8(offset+1);
      if(marker === 0xD8 || marker === 0x01 || (marker >= 0xD0 && marker <= 0xD9)){ offset += 2; continue; }
      const segLen = view.getUint16(offset+2);
      if(marker === 0xE1 && view.getUint32(offset+4) === 0x45786966 && view.getUint16(offset+8) === 0){
        const d = parseExifTiff(view, offset+10);
        if(d) return d;
      }
      if(marker === 0xDA) break; // start of scan - EXIF kommer alltid før dette
      offset += 2 + segLen;
    }
  }catch(e){}
  return null;
}
function parseExifTiff(view, tiffStart){
  const little = view.getUint16(tiffStart) === 0x4949;
  const g16 = o => view.getUint16(o, little), g32 = o => view.getUint32(o, little);
  function readIFD(ifdOffset){
    const n = g16(ifdOffset), tags = {};
    for(let i=0;i<n;i++){
      const e = ifdOffset + 2 + i*12;
      tags[g16(e)] = {count: g32(e+4), valueOffset: e+8};
    }
    return tags;
  }
  function readAscii(entry){
    let start = entry.valueOffset;
    if(entry.count > 4) start = tiffStart + g32(entry.valueOffset);
    let s = "";
    for(let i=0;i<entry.count-1;i++) s += String.fromCharCode(view.getUint8(start+i));
    return s;
  }
  const ifd0 = readIFD(tiffStart + g32(tiffStart+4));
  let s = null;
  if(ifd0[0x8769]){
    const exifIfd = readIFD(tiffStart + g32(ifd0[0x8769].valueOffset));
    s = (exifIfd[0x9003] && readAscii(exifIfd[0x9003])) || (exifIfd[0x9004] && readAscii(exifIfd[0x9004])) || null;
  }
  if(!s && ifd0[0x0132]) s = readAscii(ifd0[0x0132]);
  if(!s) return null;
  const m = s.match(/^(\d{4}):(\d{2}):(\d{2}) (\d{2}):(\d{2}):(\d{2})/);
  if(!m) return null;
  const d = new Date(+m[1], +m[2]-1, +m[3], +m[4], +m[5], +m[6]);
  return isNaN(d.getTime()) ? null : d;
}
function parseFilenameDate(name){
  // Reserve når EXIF mangler: vanlige filnavn-mønstre fra telefon-kameraer
  // og skjermbilder (f.eks. IMG_20261006_143022.jpg, Screenshot_2026-10-06-
  // 14-30-22.png, 2026-10-06 14.30.22.jpg).
  const m = name.match(/(\d{4})-?(\d{2})-?(\d{2})[ _T-](\d{2})[.:-]?(\d{2})[.:-]?(\d{2})/);
  if(!m) return null;
  const d = new Date(+m[1], +m[2]-1, +m[3], +m[4], +m[5], +m[6]);
  return isNaN(d.getTime()) ? null : d;
}
$("#logFromPhotoBtn").onclick = ()=>$("#logPhotoInput").click();
$("#logPhotoInput").onchange = async ()=>{
  const input = $("#logPhotoInput");
  const file = input.files && input.files[0];
  if(!file) return;
  let when = null;
  try{
    const buf = await file.arrayBuffer();
    when = parseExifDate(buf);
  }catch(e){}
  if(!when) when = parseFilenameDate(file.name);
  if(!when) when = new Date(file.lastModified);
  input.value = ""; // bildet er ferdig lest - ingen referanse beholdes
  if(!$("#sheet").classList.contains("open")) openSheet(null, when);
  else $("#logTime").value = localInputValue(when);
  updateLogTimeText();
  toast(STR.toast.photoDate(`${relDay(when)} kl. ${fmtTime.format(when)}`));
  const typeBtns = document.querySelector('[data-group="type"]').querySelectorAll("button");
  if(typeBtns[1]) typeBtns[1].click(); // "Observert"
  $("#logSource").value = "Bilde";
};

/* ---------- Forklaring av ratingen ---------- */
// Regnestykket skrives av henteren (rating.py) med «stjerner». Appen sier poeng (design B 4.0), så ordet byttes her
// i visningen. Tallene røres ikke.
// Desimaltall med punktum («faktor 0.65») vises med komma. Klokkeslett og datoer røres ikke: et tall som kan leses som
// dag.måned («17.11», «5.10») eller står etter «kl.» eller i et tidsrom («kl. 08.02», «09.30-09.50Z»), og alt med flere punktum («17.11.2026»), står som det er.
// Regelen lar heller et desimaltall stå med punktum enn å endre en dato.
function breakdownKomma(tekst){
  // (?<!\d[-–]) og (?!Z): andre halvdel av et tidsrom («kl. 09.30-09.50Z») er også et klokkeslett
  return String(tekst).replace(/(kl\.\s*)?(?<![\d.,])(?<!\d[-–])(\d+)\.(\d+)(?![\d.]|Z)/g, (alt, kl, a, b)=>{
    const dato = b.length===2 && +b >= 1 && +b <= 12 && a.length <= 2 && +a >= 1 && +a <= 31;
    return kl || dato ? alt : `${a},${b}`;
  });
}
function breakdownOrd(line){ return breakdownKomma(String(line).replace(/stjerner?/g, STR.poeng).replace(/Stjerner?/g, cap(STR.poeng))); }
// «Hvorfor» som en liten tabell: etikett, verdi og virkning. Linja deles ved «: » (virkningen står etter) og ved det
// første tallet utenfor parentes (verdien starter der). En lang parentes i etiketten («Bruddhøyde (Hb, Komar og
// Gaughan 1972) 0,7 m») flyttes bak verdien, så etiketten blir kort. Uten verdi står resten i verdikolonnen.
function breakdownDeler(line){
  const l = breakdownOrd(line), k = l.indexOf(": "), lead = k < 0 ? l : l.slice(0, k), eff = k < 0 ? "" : l.slice(k + 2);
  let m = -1, dybde = 0;
  for(let i = 0; i < lead.length; i++){
    const c = lead[i];
    if(c==="(") dybde++; else if(c===")") dybde = Math.max(0, dybde - 1);
    else if(!dybde && /\d/.test(c)){ m = i > 0 && /[−-]/.test(lead[i - 1]) && (i < 2 || lead[i - 2]===" ") ? i - 1 : i; break; }
  }
  if(m===0 && k >= 0){
    // linja starter med tallet («0,1 m: svell ute 0,8 m gjennom gapet, andel 0,12. Anslag, ikke kystmodellens tall»):
    // det er høyden på spoten, så den får det ordet som etikett (STR.cell.hs), tallet er verdien og resten forklaringen
    return {etikett: STR.cell.hs, verdi: lead.trim(), virkning: eff};
  }
  // S42 a (svar.md 24.11.2026 kl. 22.25): «Høyt vann. Lokale sier lavt og middels vann er best her: −0,7 poeng.» I tabellen
  // er vannstanden verdien og resten virkningen, under etiketten «Tidevann» som de andre tidevannslinjene.
  const tv = l.match(TIDEVANN_LINJE);
  if(tv) return {etikett: STR.spot.tidevann, verdi: tv[1], virkning: tv[2]};
  if(m <= 0){
    // ingen tallverdi foran kolon: «Tidevann (høy): …» har verdien i parentesen, ellers står resten i verdikolonnen.
    // En hel setning uten kolon («Bølgene ved spoten går ut fra land. …») er ikke en etikett: den får hele bredden
    const p0 = k < 0 ? null : lead.trim().match(/^(.*?)\s*\(([^()]+)\)$/);
    if(p0) return {etikett: p0[1], verdi: p0[2], virkning: eff};
    return k < 0 ? {etikett: "", verdi: lead.trim(), virkning: "", hel: true} : {etikett: lead.trim(), verdi: eff, virkning: ""};
  }
  let etikett = lead.slice(0, m).trim(), verdi = lead.slice(m).trim();
  const par = etikett.match(/^(.*?)\s*(\([^()]{13,}\))$/);
  if(par){ etikett = par[1]; verdi = `${verdi} ${par[2]}`; }
  return {etikett, verdi, virkning: eff};
}
function breakdownTabellHtml(lines){
  return `<dl class="hv-tab">${lines.map((line, i)=>{
    const d = breakdownDeler(line);
    if(d.hel) return `<div class="hel"><dt>${esc(d.verdi)}</dt></div>`;
    return `<div${i===lines.length-1 ? ' class="total"' : ""}><dt class="etikett">${esc(d.etikett)}</dt><dd class="hv-v${d.virkning ? "" : " bred"}">${esc(d.verdi)}</dd>${d.virkning ? `<dd class="hv-e">${esc(d.virkning)}</dd>` : ""}</div>`;
  }).join("")}</dl>`;
}
function breakdownRowHtml(line, isTotal){
  line = breakdownOrd(line);
  const idx = line.indexOf(": ");
  if(idx<0) return `<div class="row${isTotal?" total":""}"><span class="lead">${esc(line)}</span></div>`;
  return `<div class="row${isTotal?" total":""}"><span class="lead">${esc(line.slice(0,idx))}</span><span class="eff">${esc(line.slice(idx+2))}</span></div>`;
}
function openBreakdown(h){
  if(!h.breakdown || !h.breakdown.length) return;
  const ex = ratingWordExplain(h);
  $("#bdBody").innerHTML = (ex ? `<p class="bd-note"><b>${esc(ratingWord(h))}</b>: ${esc(ex)}</p>` : "") + h.breakdown.map((line,i)=>breakdownRowHtml(line, i===h.breakdown.length-1)).join("");
  $("#bdSheet").classList.add("open"); $("#bdScrim").classList.add("open"); $("#bdSheet").setAttribute("aria-hidden","false");
}
function closeBreakdown(){
  $("#bdSheet").classList.remove("open"); $("#bdScrim").classList.remove("open"); $("#bdSheet").setAttribute("aria-hidden","true");
}
$("#bdClose").onclick = closeBreakdown; $("#bdScrim").onclick = closeBreakdown;
$("#saveLog").onclick = async ()=>{
  const spot = $("#logSpot").value;
  const t = new Date($("#logTime").value);
  const {f, ok: full} = await forecastForLog(spot, t);   // S2: varselets tall for timen fra spotens detaljfil
  const entry = {id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()), spot, t: t.toISOString(),
    stars: logDraft.stars, size: logDraft.size, wind: logDraft.wind,
    // Egen økt eller observert (sett selv/pålitelig kilde uten å surfe) -
    // teller likt i surf_factor/bias/tidevann, vises ulikt i Økter-lista.
    type: logDraft.type, source: logDraft.type==="observed" ? ($("#logSource").value.trim() || null) : null,
    forecastStars: f ? f.stars : null, forecastFaded: f ? f.faded : null,
    forecastHeight: f ? f.height : null, swellOffshore: f ? f.swell_offshore : null,
    // Perioden ute (Open-Meteo) på loggtidspunktet - trengs sammen med
    // forecastHeight for å regne ut Hb (surf_factor-læringen).
    forecastPeriod: f ? f.period : null,
    directness: f ? f.directness : null,
    // Retningen svellet ute kom fra på loggtidspunktet - til eksponerings-
    // figuren i Logger-fanen (del B, ROADMAP oppgave 4), som merker loggene
    // dine på retningen de gjelder for. Eldre logger mangler dette feltet -
    // figuren viser dem bare ikke.
    dirOffshore: f ? f.dir_offshore : null,
    // BarentsWatch 250 m (brukt i varselet) og 150 m (bare sammenligning),
    // slik de sto på tidspunktet du logget - se "hvilket punkt treffer best"
    // i Logger-fanen.
    bwHeight: f ? f.bw_height : null, bwHeightNear: f ? f.bw_height_near : null,
    // 14.10.2026: skyggepunktet (Theodors nål, Farstadsanden) - til å sammenligne observasjonene mot senere
    bwHeightShadow: f ? (f.bw_height_shadow ?? null) : null,
    // Hvor mye av BarentsWatch-høyden som er reelt svell og hvor godt det
    // traff stranda, slik at Logger-fanen kan vise om sources_disagree-
    // regelen er for streng eller for snill.
    swellShare: f ? f.swell_share : null, spotDirectionFactor: f ? f.spot_direction_factor : null,
    bwPeriod: f ? f.bw_period : null, bwDir: f ? f.bw_dir : null,
    sourcesDisagree: f ? !!f.sources_disagree : false,
    // 06.10.2026, Theodors oppgave: tidevannstilstand og totalenergi slik de
    // sto på loggtidspunktet - trengs for å sjekke loggene dine mot myke
    // lokale regler (local_rules, se CLAUDE.md "Lokalkunnskap") i etterkant,
    // se localRuleSuggestions() i Logger-fanen. Eldre logger mangler dette
    // feltet - forslaget hopper da bare over dem, samme mønster som
    // dirOffshore over.
    // 06.10.2026, andre runde: energy_factor() bruker nå SVELLenergien
    // (energySwellKj), ikke totalhøyden - lagrer begge (totalen vises andre
    // steder, f.eks. "Svell ute"-cella når svell_offshore mangler).
    tideState: f && f.tide ? f.tide.state : null, energyTotalKj: f ? f.energy_total_kj : null,
    energySwellKj: f ? f.energy_swell_kj : null};
  const ok = saveLogs([...loadLogs(), entry]);
  closeSheet();
  toast(!ok ? "Kunne ikke lagre. Sjekk at nettleseren tillater lagring." : full ? "Økt logget" : "Økt logget: uten varselets tall for timen (fikk ikke hentet dem)");
  syncLogs();
  Front.refresh();
};

let toastTimer;
function toast(msg, action, fn, duration){
  const el = $("#toast"); el.innerHTML = esc(msg);
  if(action){ el.style.pointerEvents="auto"; const b=document.createElement("button"); b.className="link"; b.style.color="inherit"; b.style.textDecoration="underline"; b.textContent=action; b.onclick=()=>{fn(); el.classList.remove("show");}; el.append(" ", b); }
  else el.style.pointerEvents="none";
  el.classList.add("show"); clearTimeout(toastTimer); toastTimer = setTimeout(()=>el.classList.remove("show"), duration||4000);
}



/* ---------- Oppstart ---------- */
async function start(){
  // Kart først (09.10.2026): forsiden er kartet (js/kart.js + js/front.js).
  // app.js er biblioteket: loggarket, logger, innstillinger, breakdown,
  // forklaringer, Detaljer-rutenettet og formateringen.
  const wm = $("#wordmark"); if(wm) wm.innerHTML = wordmarkSvg();
  try{
    DATA = utenHemmelige(window.__FORECAST__ || await loadOverview());
    if(!DATA.spots || !DATA.spots.length) throw new Error("tom");
    const gen = new Date(DATA.generated);
    $("#updated").textContent = DATA.sample ? STR.exampleSub : STR.updated(relDay(gen), fmtTime.format(gen));
    await Front.start(DATA);
    syncLogs();
    recordWitness();
    maybeShowWitnessPrompt();
  }catch(e){
    console.error(e);
    // HIG 12: «Fikk ikke hentet varselet» med «Prøv igjen» (index.html #feil)
    $("#loading").hidden = true;
    const f = $("#feil"); if(f) f.hidden = false; else { $("#loading").textContent = STR.noData; $("#loading").hidden = false; }
  }
}
// start() kalles fra js/front.js når kartmotoren er lastet (kart først, 09.10.2026).
/* ---------- «Ny utgave» (S51 a, svar.md 27.11.2026 kl. 10.25) ----------
   sw.js leverer skallet fra cache først, så en installert app åpner med den GAMLE utgaven første gang etter en
   publisering, mens varseldata alltid er ferske. Den nye service workeren installeres i bakgrunnen og tar over
   (skipWaiting + clients.claim i sw.js): da kommer «controllerchange» hit. Hadde siden en service worker da den ble
   åpnet, er det en ny utgave, og linja øverst vises. Første installasjon (ingen fra før) gir ingen linje.
   Siden lastes ALDRI på nytt av seg selv: bare et trykk på linja gjør det, og er loggarket åpent eller et felt
   endret, spør den først. Linja står utenfor visningene (index.html), så den tegnes ikke på nytt med varselet. */
const NyUtgave = (()=>{
  let vist = false, venter = false, pekere = 0;
  const knapp = ()=> $("#nyUtgaveKnapp");
  // høyden reserveres i CSS (--ny-h): innholdet, de faste toppene og arkene flyttes ned, ingenting havner under linja
  function hoyde(){ const k = knapp(); document.documentElement.style.setProperty("--ny-h", (k && !k.hidden ? k.getBoundingClientRect().height : 0) + "px"); }
  // Linja skal ikke komme midt i et trykk (feiljegeren 27.11.2026, viktig 4): er en finger eller museknapp nede, venter den
  // til den er sluppet og trykket har landet.
  addEventListener("pointerdown", ()=>{ pekere++; }, true);
  const slipp = ()=>{ pekere = Math.max(0, pekere - 1); if(venter && !pekere) setTimeout(()=>{ if(venter && !pekere){ venter = false; vis(); } }, 350); };
  addEventListener("pointerup", slipp, true); addEventListener("pointercancel", slipp, true);
  function vis(){
    const k = knapp(); if(vist || !k) return;
    if(pekere){ venter = true; return; }
    vist = true;
    // Er siden rullet, skal lesestedet stå stille: mål et element midt på skjermen før og etter, og rull like mye som det
    // flyttet seg (0 i en nettleser som holder stedet selv). På toppen av siden får innholdet flytte seg ned.
    const rullet = window.scrollY > 0, anker = rullet ? document.elementFromPoint(innerWidth / 2, innerHeight / 2) : null;
    const y0 = anker ? anker.getBoundingClientRect().top : 0;
    k.textContent = STR.nyUtgave.linje; k.hidden = false; k.onclick = trykk; hoyde();
    if(anker && anker.isConnected){ const dy = anker.getBoundingClientRect().top - y0; if(dy) window.scrollBy(0, dy); }
    if(window.ResizeObserver) new ResizeObserver(hoyde).observe(k); else addEventListener("resize", hoyde);
  }
  // Ulagret arbeid: et loggark der noe er valgt eller endret, eller et synlig felt (rapport, navn, e-post, synk, søk) med
  // annen tekst enn den som sto der. Et loggark som bare er åpnet, er ikke ulagret.
  function ulagret(){
    if($("#sheet").classList.contains("open")){
      const d = logDraft || {};
      if(d.stars != null || d.size || d.wind || d.type !== "own" || $("#logSource").value || $("#logSpot").value !== d.spot
        || $("#logTime").value !== $("#logTime").defaultValue) return true;
    }
    return [...document.querySelectorAll("textarea, input")].some(el=>
      !/^(range|file|checkbox|radio|hidden|button|submit)$/.test(el.type) && el.value !== el.defaultValue
      && !el.closest("[hidden]") && !el.closest(".sheet"));
  }
  function trykk(){
    // Uten nett lastes ingenting: det som står på skjermen, skal stå (feiljegeren 27.11.2026, viktig 2)
    if(navigator.onLine === false){ toast(STR.nyUtgave.utenNett, null, null, 6000); return; }
    if(ulagret() && !confirm(STR.nyUtgave.ulagret)) return;
    location.reload();
  }
  return {vis, ulagret};
})();
// Service workeren: bare på https (og i nettlesertesten for dette, som setter __NORDSURF_SW_TEST__ på localhost)
if("serviceWorker" in navigator && (location.protocol==="https:" || window.__NORDSURF_SW_TEST__) && !window.__FORECAST__){
  const sw = navigator.serviceWorker;
  // Den første «controllerchange» etter en førstegangsinstallasjon er ikke en ny utgave: siden hadde ingen service worker,
  // og det fantes ingen aktiv fra før. Alle senere bytter i samme økt er det (feiljegeren 27.11.2026, viktig 3a). En hardt
  // omlastet side (uten kontroll, men med aktiv service worker fra før) hopper ikke over noe.
  let reg = null, sistSjekket = Date.now(), hoppOver = false;
  sw.addEventListener("controllerchange", ()=>{ if(hoppOver){ hoppOver = false; return; } NyUtgave.vis(); });
  sw.getRegistration().catch(()=>null).then(r=>{ hoppOver = !sw.controller && !(r && r.active); return sw.register("sw.js"); })
    .then(r=>{ reg = r; }).catch(()=>{});
  // Nettleseren ser bare etter ny sw.js når siden lastes. En app som hentes fram fra bakgrunnen, eller en fane som står
  // framme i timevis, laster ikke: se etter når appen blir synlig igjen og ellers hver halvtime mens den er synlig.
  // Aldri oftere enn hver halvtime. Uten nett feiler update() stille.
  const HALVTIME = 30*60e3;
  const seEtter = ()=>{
    if(document.visibilityState !== "visible" || !reg || Date.now() - sistSjekket < HALVTIME) return;
    sistSjekket = Date.now(); reg.update().catch(()=>{});
  };
  document.addEventListener("visibilitychange", seEtter);
  setInterval(seEtter, HALVTIME + 5e3);
}

/* ---------- "Var du der?" (ROADMAP oppgave F) ----------
   Appen er statisk og har ingen egen historikk-API - s.hours fra
   forecast.json inneholder ALDRI timer før "nå" på hente-tidspunktet (se
   fetch.py sin build_spot(), loopen starter alltid på now). Derfor bygges
   en LITEN, egen "vitne"-logg i localStorage, fylt på hver gang appen
   laster et nytt varsel og en favoritt sin nåværende time er ny - en
   TILNÆRMING (fanger bare vinduer som skjedde mens appen faktisk var åpnet
   en gang nær tidspunktet), ikke en fullstendig historikk. */
const WITNESS_KEY = "nordsurf.witness.v1";
const WITNESS_ASKED_KEY = "nordsurf.witnessAsked.v1";
const WITNESS_MIN_STARS = 3;
const WITNESS_MAX_AGE_H = 30; // hvor lenge et vitnet godt vindu fortsatt kan spørres om
function loadWitness(){ try{ return JSON.parse(localStorage.getItem(WITNESS_KEY)) || []; }catch(e){ return []; } }
function loadWitnessAsked(){ try{ return JSON.parse(localStorage.getItem(WITNESS_ASKED_KEY)) || []; }catch(e){ return []; } }
function recordWitness(){
  if(!DATA || !DATA.spots) return;
  const favs = (window.Auth && Auth.state && Auth.state.favorites) || new Set();
  if(!favs.size) return;
  const w = loadWitness();
  const seen = new Set(w.map(x=>x.spot+"|"+x.t));
  let changed = false;
  for(const s of DATA.spots){
    if(!favs.has(s.id)) continue;
    // Bare timer som allerede har startet (nåværende time og evt. én til som
    // fortsatt henger med fra forrige kjøring) - aldri fremtidige anslag.
    for(const h of (s.hours||s.naa||[]).slice(0,2)){
      if(new Date(h.t).getTime() > Date.now()) continue;
      const key = s.id+"|"+h.t;
      if(seen.has(key)) continue;
      seen.add(key); changed = true;
      w.push({spot:s.id, t:h.t, stars:h.stars, daylight: h.daylight!==false});
    }
  }
  const cutoff = Date.now() - WITNESS_MAX_AGE_H*3600e3;
  const pruned = w.filter(x=>new Date(x.t).getTime() >= cutoff);
  if(changed || pruned.length!==w.length) try{ localStorage.setItem(WITNESS_KEY, JSON.stringify(pruned)); }catch(e){}
}
function pendingWitness(){
  const askedSet = new Set(loadWitnessAsked());
  const cand = loadWitness().filter(x=>x.stars>=WITNESS_MIN_STARS && x.daylight && !askedSet.has(x.spot+"|"+x.t));
  if(!cand.length) return null;
  cand.sort((a,b)=>b.t.localeCompare(a.t));
  return cand[0];
}
function markWitnessAsked(entry){
  try{
    const asked = loadWitnessAsked();
    asked.push(entry.spot+"|"+entry.t);
    localStorage.setItem(WITNESS_ASKED_KEY, JSON.stringify(asked.slice(-200)));
  }catch(e){}
}
function maybeShowWitnessPrompt(){
  const entry = pendingWitness();
  if(!entry) return;
  const spot = DATA.spots.find(s=>s.id===entry.spot);
  if(!spot) return;
  const when = new Date(entry.t);
  $("#witnessSub").textContent = `${spot.name}, ${relDay(when)} kl. ${fmtHour.format(when)}: varselet viste ${entry.stars} av 5 poeng.`;
  $("#witnessPick").innerHTML = PICK_WORDS.map((w,n)=>`<button data-n="${n}"><b>${n}</b>${w}</button>`).join("");
  $("#witnessPick").querySelectorAll("button").forEach(b=>b.onclick=async ()=>{
    const stars = +b.dataset.n;
    const {f, ok: full} = await forecastForLog(entry.spot, when);   // S2: varselets tall for timen fra detaljfila
    const log = {id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()), spot: entry.spot, t: when.toISOString(),
      stars, size: null, wind: null, type: "observed", source: "Var du der?",
      forecastStars: entry.stars, forecastFaded: f ? f.faded : null, forecastHeight: f ? f.height : null,
      swellOffshore: f ? f.swell_offshore : null, forecastPeriod: f ? f.period : null, directness: f ? f.directness : null,
      dirOffshore: f ? f.dir_offshore : null, bwHeight: f ? f.bw_height : null, bwHeightNear: f ? f.bw_height_near : null, bwHeightShadow: f ? (f.bw_height_shadow ?? null) : null,
      swellShare: f ? f.swell_share : null, spotDirectionFactor: f ? f.spot_direction_factor : null,
      bwPeriod: f ? f.bw_period : null, bwDir: f ? f.bw_dir : null, sourcesDisagree: f ? !!f.sources_disagree : false,
      tideState: f && f.tide ? f.tide.state : null, energyTotalKj: f ? f.energy_total_kj : null, energySwellKj: f ? f.energy_swell_kj : null};
    saveLogs([...loadLogs(), log]);
    markWitnessAsked(entry);
    closeWitness();
    toast(full ? "Takk! Lagret som økt." : "Takk! Lagret som økt: uten varselets tall for timen (fikk ikke hentet dem).");
    syncLogs();
    Front.refresh();
  });
  $("#witnessSheet").classList.add("open"); $("#witnessScrim").classList.add("open"); $("#witnessSheet").setAttribute("aria-hidden","false");
}
function closeWitness(){
  $("#witnessSheet").classList.remove("open"); $("#witnessScrim").classList.remove("open"); $("#witnessSheet").setAttribute("aria-hidden","true");
}
$("#witnessSkip").onclick = ()=>{ const e = pendingWitness(); if(e) markWitnessAsked(e); closeWitness(); };
$("#witnessScrim").onclick = closeWitness;

