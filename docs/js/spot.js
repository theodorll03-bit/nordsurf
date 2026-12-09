/* Nordsurf: spotsiden (Theodor 14.10.2026, punkt 4 + HIG 9; design B 4.0 fra 16.11.2026).

   Mobil (SPEC §6B): renderMobil() - kornfoto, dom, time, timestripe og retningsskive.
   Nettsiden fra 1024 px (SPEC §6C, B4 steg 6): renderWeb() - samme deler i et 12-kolonners rutenett, med
   «Neste 7 dager», timestripa som tabell, flyfotoet («Spotten», 07.12.2026) og «Om spotten».

   Ren visning: ingen tall regnes - alt kommer fra spots/<id>.json. Tekstene
   som tolker tall (kroppshøyde, energiord, sikkerhetsord, innenfor/utenfor
   vinduet) står her og er gjennomgått av fysikk-kontrolløren. Grunnregelen:
   tall som mangler vises som «–», aldri 0. */
(function(){
  const $ = (s, r)=> (r||document).querySelector(s);
  const $$ = (s, r)=> [...(r||document).querySelectorAll(s)];
  const fmtDato = new Intl.DateTimeFormat("nb-NO", {weekday:"long", day:"numeric", month:"long", timeZone:TZ});
  const fmtWd = new Intl.DateTimeFormat("nb-NO", {weekday:"long", timeZone:TZ});
  let H = null;   // hjelpere fra ui.js (nowIdx, usable, mork, known, stars, dkOf, heightText, regionOf, close, isDesktop)

  /* ---------- tekster som tolker tall ---------- */
  function visHoyde(h){
    // Theodors regel (c) 05.10.2026 (app.js heightMForDisplay): «Blåst ut» viser surfehøyden hvis
    // den er reell, ellers BarentsWatch sin totalhøyde; «Stormsjø» ALLTID totalhøyden; Flatt/Treffer
    // ikke har ikke noe pålitelig tall. Settene (1,27 × Hb) hører bare til surfehøyden.
    if(!h || h._forbud) return null;   // forbudsperiode: ingen høyde (Theodor 16.10.2026)
    const v = heightMForDisplay(h);
    if(v==null) return null;
    const sets = (!h.low_reason || (h.low_reason==="blown_out" && h.surf_height!=null && h.surf_height > 0)) && h.surf_height_sets!=null ? h.surf_height_sets : null;
    return {a: v, b: sets};
  }
  function kroppshoyde(h){
    // midtpunktet mellom høyden som vises og settene (Theodors tabell 14.10.2026). Er tallet totalhøyden ved spoten
    // (Stormsjø, og Blåst ut når surfehøyden er 0), er det sjøen og ikke bølgene du surfer: ikke noe kroppsmål (S45 2)
    const v = visHoyde(h);
    if(!v || visesSomSjo(h)) return null;
    const m = v.b!=null ? (v.a + v.b) / 2 : v.a;
    if(m < 0.3) return "Nesten flatt";
    if(m < 0.6) return "Ankel- til knehøyt";
    if(m < 0.9) return "Kne- til hoftehøyt";
    if(m < 1.2) return "Hofte- til brysthøyt";
    if(m < 1.5) return "Bryst- til skulderhøyt";
    if(m < 1.8) return "Skulder- til hodehøyt";
    if(m < 2.4) return "Hodehøyt og litt over";
    if(m < 3.4) return "Godt over hodet";
    return "Over dobbel hodehøyde";
  }
  // Energiordet beskriver SVELLET ute, ikke spotens behov: universelle grenser 500 / 2 000 / 10 000 kJ
  // (fysikk-kontrollør 15.10.2026: local_rules.min_energy_kj er spotens krav i rating.energy_factor(),
  // og Unstad sine 400/200 er i gammel skala - de passer ikke som ord på tallet. Spotens egne grenser
  // på stolpen venter til de er regnet om, se ROADMAP).
  const ENERGI_GRENSER = [500, 2000, 10000];
  function energiGrenser(){ return ENERGI_GRENSER; }
  function energiOrd(kj){
    if(kj==null) return null;
    if(kj < ENERGI_GRENSER[0]) return "Svakt";
    if(kj < ENERGI_GRENSER[1]) return "Middels kraft";
    if(kj < ENERGI_GRENSER[2]) return "Kraftig";
    return "Svært kraftig";
  }
  // Vinduet sies fra vinduet (inSwellWindow = rating.in_sector), graden av treff fra eksponeringen
  // (h.directness, som i directionHitText i app.js) - en hake alene ville motsagt «Treffer ikke»
  // for svell i vinduet men skjermet, og et kryss alene 2-3 stjerner bekreftet ved spoten.
  // (regelen bor i app.js vinduStatus - samme funksjon tegner svellkilen på Utforsk)
  function vinduTekst(h, s){
    const v = vinduStatus(h, s);
    return v ? {ikon: v.ikon, txt: v.txt} : null;
  }
  function sikkerhet(h, s){
    if(!h) return "–";
    const c = h.confidence;
    // 24.11.2026 (feiljegeren, funn 4): høyden er svell ute × andelen gjennom gapet (andelsHoyde() i app.js), ikke
    // kystmodellens tall. Da står «Usikkert varsel» (når rating.py har merket timen usikker) og «havmodell».
    const andel = andelsHoyde(h);
    // S40: en time regnet med lang sjø er et anslag (rating.py merker den usikker). Da står «Usikkert varsel», aldri «Høy sikkerhet».
    const ord = (andel || h.long_sea) && h.uncertain ? STR.notice.uncertain : c==null ? null : c >= 80 ? "Høy sikkerhet" : c >= 55 ? "Middels sikkerhet" : "Lav sikkerhet";
    // Teksten følger bw_tillit (Theodor 07.12.2026, svar.md kl. 14.40, punkt 3 e). På en fjord-spot (Breivikeidet, Russelv,
    // Lenangsøyra) er høyden svellet ute × andelen når svellet kommer gjennom gapet (andelsHoyde: share_height/gap_floor fra
    // rating.py), og da står «havmodell × andel». Ellers (svellet utenfor det tegnede vinduet, eller under 7 s) er fjord-spoten
    // en vanlig kyst-spot i rating.py, og høyden ER kystmodellens tall (fysikk-kontrolløren 07.12.2026). Da sier teksten det,
    // og hvorfor andelen ikke er brukt, så «kystmodell 100 m» aldri står alene på en fjord-spot. Ordlyden er
    // enkel for vanlige folk (svar.md 08.12.2026 kl. 09.30, S59 3).
    // Grunnen følger rating.fjord_share_height()/gap_swell_in_window() (fysikk-kontrolløren 08.12.2026): utenfor vinduet
    // bare når retningen er kjent og mer enn 2° (GAP_EDGE_DEG) utenfor det tegnede vinduet; inne i vinduet med periode
    // under 7 s (GAP_MIN_PERIOD_S) sier den det; mangler retning, svell eller periode, påstås ingen grunn.
    const fjord = !!(s && s.bw_tillit==="fjord");
    const fjordGrunn = ()=>{
      const d = h.dir_offshore, w = visVindu(s);
      if(d==null || h.swell_offshore==null || h.swell_model==="total_fallback" || !w) return "andelen er ikke brukt";
      const secs = Array.isArray(w[0]) ? w : [w];
      const avst = Math.min(...secs.map(([a, b])=> ((d - a + 360) % 360) <= ((b - a + 360) % 360) ? 0
        : Math.min(Math.abs(((d - a + 540) % 360) - 180), Math.abs(((d - b + 540) % 360) - 180))));
      if(avst > 2) return "svellet er utenfor vinduet";
      if(h.period!=null && h.period < 7) return "perioden er under 7 s";
      return "andelen er ikke brukt";
    };
    const sone = andel && h.zone!=="langtid" ? (fjord ? "havmodell × andel" : "havmodell") : h.zone==="barentswatch" ? (fjord ? `kystmodell 100 m (${fjordGrunn()})` : "kystmodell 100 m") : h.zone==="reserve" ? "havmodell" : h.zone==="langtid" ? "langtidsmodell" : null;
    return [ord, sone].filter(Boolean).join(" · ") || "–";
  }

  /* ---------- tidevann (bare visning: cosinus mellom to hendelser) ---------- */
  function tideLevel(events, t){
    const ms = t.getTime(); let prev = null, next = null;
    for(const e of events){ const em = new Date(e.time).getTime(); if(em <= ms) prev = e; else { next = e; break; } }
    if(!prev || !next || prev.cm==null || next.cm==null || prev.type===next.type) return null;
    const t0 = new Date(prev.time).getTime(), t1 = new Date(next.time).getTime();
    const f = (1 - Math.cos(Math.PI * (ms - t0) / (t1 - t0))) / 2;
    return {cm: prev.cm + (next.cm - prev.cm) * f, rising: next.cm > prev.cm, next};
  }
  function tzOffsetMs(d){
    // Europe/Oslo sin forskyvning for et tidspunkt (sommertid slutter 25.10) - via Intl, ingen egne tabeller
    const p = new Intl.DateTimeFormat("en-US", {timeZone:TZ, hour12:false, year:"numeric", month:"2-digit", day:"2-digit", hour:"2-digit", minute:"2-digit"}).formatToParts(d);
    const g = (k)=> +p.find(x=>x.type===k).value;
    const local = Date.UTC(g("year"), g("month")-1, g("day"), g("hour") % 24, g("minute"));
    return local - d.getTime();
  }

  /* ---------- «Spotten» på nettsiden: flyfoto med vinduet, fralandssektoren, toppen og målestokk (Theodor 07.12.2026,
     svar.md kl. 14.40, punkt 2: «ja, bildet er bedre»). Bildet er Kartverkets Sentinel-2-mosaikk 2025 (CC BY 4.0), samme
     kilde som toppbildet (tools/spotbilder.py, varianten «kart»: 300 x 200 px av det rå utsnittet, 7,075 m per piksel,
     spoten i midten, nord opp, lagret som 720 x 480). Ingen andre bildekilder (docs/img/spots/README.md). Kompasset uten
     kystlinje er borte.
     Strekene er SVG over bildet; teksten står på plater i papirfarge (SPEC §7: aldri tekst rett på bilder).
     Ren visning: vinduet, fralandssektoren og facing er spotens egne tall (visVindu, offshore_wind, facing). ---------- */
  const FF = {w: 720, h: 480, m: 300 * 7.075 / 720};   // m per bildepunkt: 2 122,5 m over 720 punkter
  const FF_SKALA = 500;   // målestokken
  function ffPt(deg, r){ const a = deg * Math.PI / 180; return [FF.w / 2 + r * Math.sin(a), FF.h / 2 - r * Math.cos(a)]; }
  const ff1 = (v)=> Math.round(v * 10) / 10;
  const ffSek = (w)=> !w ? [] : Array.isArray(w[0]) ? w : [w];
  const ffMidt = ([a, b])=> (a + ((b - a + 360) % 360) / 2) % 360;
  function ffKile([a, b], r){
    const span = (b - a + 360) % 360, p1 = ffPt(a, r), p2 = ffPt(b, r);
    return `M${FF.w / 2},${FF.h / 2}L${ff1(p1[0])},${ff1(p1[1])}A${r},${r} 0 ${span > 180 ? 1 : 0} 1 ${ff1(p2[0])},${ff1(p2[1])}Z`;
  }
  function ffBue([a, b], r){
    const span = (b - a + 360) % 360 || 360, p1 = ffPt(a, r), p2 = ffPt(b, r);
    return `M${ff1(p1[0])},${ff1(p1[1])}A${r},${r} 0 ${span > 180 ? 1 : 0} 1 ${ff1(p2[0])},${ff1(p2[1])}`;
  }
  function ffPil(fra, til, kl){
    // linje og spiss, med en glorie i papirfarge under (.u) så den synes på både lyst og mørkt bilde
    const dx = til[0] - fra[0], dy = til[1] - fra[1], L = Math.hypot(dx, dy) || 1, ux = dx / L, uy = dy / L;
    const hx = til[0] - ux * 16, hy = til[1] - uy * 16, px = -uy * 8, py = ux * 8;
    const linje = `x1="${ff1(fra[0])}" y1="${ff1(fra[1])}" x2="${ff1(hx)}" y2="${ff1(hy)}"`, spiss = `d="M${ff1(til[0])},${ff1(til[1])}L${ff1(hx + px)},${ff1(hy + py)}L${ff1(hx - px)},${ff1(hy - py)}Z"`;
    return `<g class="${kl}"><line class="u" ${linje}/><path class="u" ${spiss}/><line ${linje}/><path ${spiss}/></g>`;
  }
  const harFlyfoto = (s)=> !!(window.Skive && Skive.harBilde(s.id));
  function flyfotoHtml(s, h){
    if(!harFlyfoto(s)) return "";
    const id = encodeURIComponent(s.id), vind = ffSek(visVindu(s)), fra = ffSek(s.offshore_wind);
    const svell = h && h.dir_offshore!=null ? h.dir_offshore : null;   // som skiva: pila står også i mørke timer, aldri korall der (fire)
    const inne = svell!=null && vind.length ? inSwellWindow(svell, s) : false;
    const grad = (w)=> w.map(([a, b])=> `${a}–${b}°`).join(", ");
    // platene: midt i den bredeste delen av vinduet, midt på fralandsbuen, og «Topp» på tvers av facing (langs stranda)
    const plate = (x, y, tekst, kl)=> `<span class="ff-plate${kl ? " " + kl : ""}" style="left:${ff1(Math.min(88, Math.max(12, x / FF.w * 100)))}%;top:${ff1(Math.min(92, Math.max(8, y / FF.h * 100)))}%">${esc(tekst)}</span>`;
    const bredest = vind.slice().sort((x, y)=> ((y[1] - y[0] + 360) % 360) - ((x[1] - x[0] + 360) % 360))[0];
    const fraBred = fra.slice().sort((x, y)=> ((y[1] - y[0] + 360) % 360) - ((x[1] - x[0] + 360) % 360))[0];
    const plater = [
      bredest ? plate(...ffPt(ffMidt(bredest), 150), `${STR.web.ff.vindu} ${grad(vind)}`) : "",
      fraBred ? plate(...ffPt(ffMidt(fraBred), 122), `${STR.web.ff.fralands} ${grad(fra)}`) : "",
      s.facing!=null ? plate(...ffPt((s.facing + 90) % 360, 44), STR.web.ff.topp, "topp") : "",
      plate(FF.w - 24 - FF_SKALA / FF.m / 2, FF.h - 46, `${FF_SKALA} m`, "skala"),
    ].join("");
    const sx = FF.w - 24 - FF_SKALA / FF.m, sy = FF.h - 24;
    const svg = `<svg class="ff-svg" viewBox="0 0 ${FF.w} ${FF.h}" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
        ${vind.map(w=> `<path class="ff-vindu" d="${ffKile(w, 200)}"/>`).join("")}
        ${fra.map(w=> `<path class="ff-fra u" d="${ffBue(w, 84)}"/><path class="ff-fra" d="${ffBue(w, 84)}"/>`).join("")}
        ${s.facing!=null ? (()=>{ const a = ffPt(s.facing, 12), b = ffPt(s.facing, 200); const l = `x1="${ff1(a[0])}" y1="${ff1(a[1])}" x2="${ff1(b[0])}" y2="${ff1(b[1])}"`; return `<g class="ff-facing"><line class="u" ${l}/><line ${l}/></g>`; })() : ""}
        ${svell!=null ? ffPil(ffPt(svell, 228), ffPt(svell, 22), "ff-svell" + (inne ? (fire(h) ? " hoy" : "") : " miss")) : ""}
        <circle class="ff-topp u" cx="${FF.w / 2}" cy="${FF.h / 2}" r="7"/><circle class="ff-topp" cx="${FF.w / 2}" cy="${FF.h / 2}" r="7"/><circle class="ff-prikk" cx="${FF.w / 2}" cy="${FF.h / 2}" r="2.5"/>
        <path class="ff-skala u" d="M${ff1(sx)},${sy - 6}V${sy}H${FF.w - 24}V${sy - 6}"/><path class="ff-skala" d="M${ff1(sx)},${sy - 6}V${sy}H${FF.w - 24}V${sy - 6}"/>
      </svg>`;
    const aria = STR.web.ff.aria(s.name, vind.length ? grad(vind) : null, fra.length ? grad(fra) : null,
      s.facing!=null ? `${compass(s.facing)} ${Math.round(s.facing)}°` : null, svell!=null ? `${compass(svell)} ${Math.round(svell)}°` : null, inne, FF_SKALA, !!(h && h.long_sea));
    const km = (v)=> nf1.format(Math.round(v / 100) / 10);
    return `<figure class="spw-fig ff" id="flyfoto"><div class="ff-bilde" role="img" aria-label="${esc(aria)}">
        <img class="ff-b trykk" src="img/spots/${id}-trykk-kart.jpg" alt="" loading="lazy" decoding="async"><img class="ff-b lodd" src="img/spots/${id}-lodd-kart.jpg" alt="" loading="lazy" decoding="async">
        ${svg}${plater}</div>
      <figcaption class="kredit">${esc(STR.web.ff.fig(s.name, km(FF.w * FF.m), km(FF.h * FF.m)))}</figcaption></figure>`;
  }
  function hvorforHtml(h){
    if(!h || !h.breakdown) return "";
    const ex = ratingWordExplain(h);
    return `<details class="hvorfor" id="hvorfor"><summary aria-expanded="false">Hvorfor denne vurderingen?${vinkel(16, "ned", "chev")}</summary>
      <div class="body">${ex ? `<p class="bd-note"><b>${esc(ratingWord(h))}</b>: ${esc(ex)}</p>` : ""}${breakdownTabellHtml(h.breakdown)}</div></details>`;
  }

  /* ---------- mobil (design B 4.0, SPEC §6B) ---------- */
  // Rekkefølge: kornfoto med tilbake- og favorittknapp, navn, metalinje, dagvelgeren (står fast øverst når siden rulles,
  // designrevisjonen fase 2 punkt 4), dagens dom, faktalinje, valgt time (svell stort, så surf, vind og tidevann),
  // time for time, retningsskiva, «Hvorfor», logg og kilder.
  // Ren visning som resten av fila. Nettsiden (renderWeb, lenger ned) bruker de samme delene.
  const midtPaa = (key)=> new Date(key + "T11:00:00Z");
  // Krediteringen under bildet: kortformen på én linje, med lisensnavnet som lenke (fotoKreditHtml i app.js).
  // Hele henvisningen står under Kilder nederst (mobil: siste avsnitt, nettsiden: bunnen).
  const kreditHtml = ()=> fotoKreditHtml(false);
  const lengsteOrd = (navn)=> Math.max(...String(navn).split(/[\s-]+/).map(o=> o.length), 1);
  const ukedagKort = (at)=> ukedag2(at);   // S63: to bokstaver, som ukestripa på Hjem
  const stegAv = (s, idxs)=> idxs.length >= 2 && (Date.parse(s.hours[idxs[1]].t) - Date.parse(s.hours[idxs[0]].t)) >= 2 * 36e5 ? 6 : 1;
  function valgMobil(s, S){
    // dagen og timen siden viser. Åpnet på «nå» (S.idx null): i dag og timen nå så lenge den er lys, ellers
    // dagens beste time - og i morgen når det er under to lyse timer igjen (SpotGraf.defaultDay, Theodor 15.10).
    const n = H.nowIdx(s), idag = dayKey(new Date());
    const std = SpotGraf.defaultDay(s, n, H);   // setter også hjelperne SpotGraf.days() og bestOfDay() bruker
    const dager = SpotGraf.days(s);
    let idx = S.idx!=null && s.hours.length ? Math.max(0, Math.min(s.hours.length - 1, S.idx)) : null;
    const key = idx!=null ? H.dkOf(s.hours[idx].t) : (std || idag);
    let d = dager.find(x=> x.key===key);
    if(!d){   // dagen står ikke i rekka: i dag etter at lyset er over
      const idxs = []; s.hours.forEach((h, i)=>{ if(H.dkOf(h.t)===key) idxs.push(i); });
      d = {key, idxs, step: stegAv(s, idxs)};
    }
    if(idx==null && d.idxs.length) idx = key===idag && d.idxs.includes(n) && H.usable(s.hours[n]) ? n : SpotGraf.bestOfDay(s, d);
    return {n, dager: dager.some(x=> x.key===d.key) ? dager : [d, ...dager], d, idx};
  }
  function dagsdom(s, d){
    // Dagens tall. Så lenge dagen står i dagssammendragene er det samme tall som Hjem og ukeoversikten viser
    // (H.dayBest). Lenger ut leses det av dagens timer med samme regel som publish.best_hour() og day_summary():
    // beste lyse time, «miss» når tall eller lys mangler, «dark» når hele dagen er mørk.
    if((s.dager || []).some(x=> x.d===d.key)) return H.dayBest(s, d.key);
    const tom = (cls)=> ({cls, st: null, h: null, t: null});
    if(H.forbudInfo && H.forbudInfo(s, Date.parse(d.key + "T12:00:00Z"))) return tom("forbud");
    let best = null, miss = false, lys = false, ukjent = false;
    for(const i of d.idxs){
      const h = s.hours[i];
      if(H.mork(h)) continue;
      if(!H.usable(h)){ ukjent = true; if(!H.known(h) || H.stars(h) >= 1) miss = true; continue; }
      lys = true;
      if(!H.known(h)){ miss = true; continue; }
      // samme regel som publish.best_hour() og bestOfDay: ved likt tall og lik høyde går en time der vinden får skylda først (S26)
      if(!best || betterDayHour(h, s.hours[best.i])) best = {i, st: H.stars(h)};
    }
    if(!(best && best.st >= 1)){
      if(miss || (!lys && ukjent)) return tom("miss");
      if(!lys) return tom("dark");
    }
    if(!best) return tom("miss");
    // vinduet: timene på rad rundt den beste med samme tall
    const k = d.idxs.indexOf(best.i); let a = k, z = k;
    const lik = (j)=>{ const h = s.hours[d.idxs[j]]; return H.usable(h) && H.known(h) && H.stars(h)===best.st; };
    while(a > 0 && lik(a - 1)) a--;
    while(z < d.idxs.length - 1 && lik(z + 1)) z++;
    const h = s.hours[best.i];
    return {cls: `r-${Math.min(5, best.st)}`, st: best.st, h, t: h.t, start: s.hours[d.idxs[a]].t, slutt: s.hours[d.idxs[z]].t};
  }
  function besteSett(s, d, b){
    // timene i dagens beste vindu (streken over kolonnene i timestripa); ingen når dagen ikke har surf,
    // og ingen når vinduet er over - samme regel som «Best» i dommen (domHtml)
    if(b.st==null || b.st < 1 || !b.start || !H.fsApent(b)) return new Set();
    const a = Date.parse(b.start), z = Date.parse(b.slutt || b.start);
    return new Set(d.idxs.filter(i=>{ const ms = Date.parse(s.hours[i].t); return ms >= a && ms <= z; }));
  }
  // ordet etter tallet er karakteren (fase 3 punkt 5); årsaken («Blåst ut») står på egen linje (domGrunn)
  const domOrd = (b)=> b.cls==="forbud" ? STR.hjem.forbud : b.cls==="dark" ? STR.hjem.morktOrd : b.cls==="over" ? STR.hjem.over : b.cls==="miss" ? STR.hjem.mangler : karakter(b.h).ord;
  const domGrunn = (b)=> b.h && b.st!=null ? karakter(b.h).aarsak : null;
  function domHtml(s, d, b, mobil){
    const n = b.st!=null ? Math.min(5, b.st) : null;
    // beste vindu som klokkeslett; dager med seks timer mellom varslene har bare tidspunktet
    // et vindu som er over, er ikke et råd (fysikk-kontrolløren 19.11.2026) - samme regel som favorittradene og forsiden
    const vindu = n!=null && n >= 1 && H.fsApent(b) ? (d.step===1 ? H.vinduKl(b.start, b.slutt).join("–") : fmtHour.format(new Date(b.h.t))) : null;
    const setn = H.favSetning(s, b, true);
    // dag 8 og utover: én rolig linje per dag, under dommen (svar.md 27.11.2026 kl. 08.40). Alle dager med en vurdering,
    // også «Flatt» og «Treffer ikke» (S54 d, svar.md 28.11.2026 kl. 12.55: begge veier er like usikre). Ikke på dager uten
    // vurdering (bare mørke timer, mangler data). På mobil står linja i en egen boks (langtFramHtml), se under.
    const langt = !mobil ? langtFram(b, n) : null;
    return `<div class="dom r-${n!=null ? n : 0}">
        <div class="dom-v">${n!=null ? `<span class="vurd vurd-xl t-tall" role="img" aria-label="${esc(starsAriaLost(n, b.h))}">${n}</span>` : ""}<span class="dom-ord"><b>${esc(domOrd(b) + (n!=null ? H.usikkertTillegg(b.h) : ""))}</b>${domGrunn(b) ? `<span class="dom-grunn">${esc(domGrunn(b))}</span>` : ""}<span class="etikett">${esc(relDay(midtPaa(d.key)))}</span></span></div>
        ${vindu ? `<div class="dom-h"><span class="etikett">${esc(STR.spot.best)}</span><span class="t-vindu">${esc(vindu)}</span></div>` : ""}
      </div>${setn ? `<p class="dom-setn">${esc(setn)}</p>` : ""}${langt ? `<p class="sub dom-langt">${esc(langt)}</p>` : ""}`;
  }
  const langtFram = (b, n)=> n!=null && b.h && H.langtFramLinje ? H.langtFramLinje(b.h) : null;
  // Mobil: linja står under dommen når det er plass, og under KL.-blokka ved stor tekst (boksen smalere enn 17,5rem, som
  // tillegget «Kan bli …» i ui.css). Den samme linja står da to steder i HTML-en, men bare én synes, og den andre er
  // display:none (også for skjermleseren). Før (feiljegeren 27.11.2026) skjøv linja KL.-blokka 19-34 px under fanelinja
  // ved 130-150 % tekst. hvor: "i-dom" eller "etter".
  function langtFramHtml(b, n, hvor){
    const t = langtFram(b, n);
    return t ? `<div class="lf-boks ${hvor}"><p class="sub dom-langt">${esc(t)}</p></div>` : "";
  }
  function faktaHtml(s, h, t){
    const f = faktaDeler(s, h, t);
    return f.length ? `<p class="fakta-linje">${f.map(x=> `<span>${esc(x)}</span>`).join("")}</p>` : "";
  }
  function faktaDeler(s, h, t){
    // bare det vi har data for (SPEC §6B punkt 5)
    const f = [], ld = (s.light_days || {})[dayKey(t)];
    if(ld) f.push(ld.start ? `${STR.spot.lys} ${fmtTime.format(new Date(ld.start))}–${fmtTime.format(new Date(ld.end))}` : STR.lightNone);
    if(h && h.air_temp!=null) f.push(`${STR.spot.luft} ${nf0.format(h.air_temp)}°`);
    if(h && h.water_temp!=null) f.push(`${STR.spot.vann} ${nf0.format(h.water_temp)}°`);
    if(DATA.generated){ const g = new Date(DATA.generated); f.push(`${STR.spot.oppdatert} ${dayKey(g)===dayKey(new Date()) ? "" : relDay(g) + " "}${fmtTime.format(g)}`); }
    return f;
  }
  const PIL = (cls, deg, inni)=> `<svg class="ik ${cls}" viewBox="0 0 24 24" width="14" height="14" aria-hidden="true"${deg!=null ? ` style="transform:rotate(${Math.round(deg)}deg)"` : ""}>${inni}</svg>`;
  // svell og vind er drage-pilen fra timestripa (ett pilsett, fase 4 del 2): fylt i vinduet og ved fralandsvind
  const IK_TIDE = `<path d="M2 18 C8 18 10 6 22 6" fill="none" stroke="currentColor" stroke-width="2"/><circle class="pk" cx="9.75" cy="12" r="3.5" stroke="currentColor" stroke-width="2"/>`;
  const IK_SURF = `<path d="M2 18 C7 18 8 7 14 7 C18.5 7 18.5 12.5 15 13.5" fill="none" stroke="currentColor" stroke-width="2.4"/>`;
  // S38 2 a: etikettene i KL.-blokka, skiva og kildelinja åpner forklaringsarket (explain.js). Trykkflaten er 44 px høy
  // uten å flytte teksten (ui.css .forklar), og fokusringen er den felles ringen.
  const forklar = (key, inni)=> `<button type="button" class="forklar" data-explain="${key}" aria-haspopup="dialog"><span class="fk">${inni}</span></button>`;
  // svellpila er korall bare når timen har 4 eller mer (designrevisjon fase 3 punkt 4): KL.-blokka, skiva og flyfotoet
  const fire = (h)=> !!h && !h._forbud && H.known(h) && !H.mork(h) && H.stars(h) >= 4;
  function timeDomHtml(s, h, t){
    // timens tall og karakter til høyre i seksjonsstarten (fase 3 punkt 5). Årsaken og tapte poeng («Blåst ut · −2 vind»)
    // står på egen linje under (timeGrunnHtml). Tallet står i ruta fra ukeoversikten: korall er aldri liten tekst, ruta
    // bærer fargen fra 4.
    if((h && h._forbud) || (H.forbudInfo && H.forbudInfo(s, t.getTime()))) return `<p class="sub">${esc(STR.hjem.forbud)}</p>`;
    if(!h || !H.known(h)) return `<p class="sub">${esc(STR.hjem.mangler)}</p>`;
    if(H.mork(h)) return `<p class="sub">${esc(STR.lightOnly)}</p>`;
    const st = Math.min(5, H.stars(h));
    return `<p class="sub tdom r-${st}"><span class="vurd vurd-m rute r-${st}" role="img" aria-label="${esc(starsAriaLost(st, h))}">${st}</span><span class="to">${esc(karakter(h).ord)}</span></p>`;
  }
  function timeGrunnHtml(s, h, t){
    // årsaken og hvert tap med sitt stiplede poeng i blekk (fase 3 punkt 4: tapte poeng i blekk, ikke korall).
    // Eldre varsel uten delingen: bare «−1».
    if(!h || h._forbud || (H.forbudInfo && H.forbudInfo(s, t.getTime())) || !H.known(h) || H.mork(h)) return "";
    const g = karakter(h).aarsak;
    const tapt = lostParts(h).map(p=> `<span class="tapt"><i${p.hva === "tidevann" ? ' class="tv"' : ""} aria-hidden="true"></i>${esc(p.tekst)}</span>`);
    const deler = [g ? `<span>${esc(g)}</span>` : null, ...tapt].filter(Boolean);
    return deler.length ? `<p class="etikett tgrunn">${deler.join(`<span class="sk" aria-hidden="true"> · </span>`)}</p>` : "";
  }
  function timeHtml(s, h, t, ev){
    const hh = fmtHour.format(t);
    const maal = (ikon, key, k, v, enhet, sub, under, kl)=> `<div class="maal${kl ? " " + kl : ""}"><span class="etikett">${forklar(key, `${ikon}${esc(k)}`)}</span><span class="mv">${v}${enhet ? `<small class="enhet">${enhet}</small>` : ""}</span><span class="mu">${sub || ""}</span>${under ? `<span class="mu-pref">${esc(under)}</span>` : ""}</div>`;
    // Surfehøyden ved spoten er det store tallet (fase 3 punkt 1), med kroppsmålet under. Høyden er den samme som
    // listene viser (hoydeVist i ui.js, regel (c)): FLATT og TREFFER IKKE har ingen høyde, da står «–» og ordet. Mørk
    // time: «–» uten tall og uten ord under (S45 5 a, svar.md 26.11.2026 kl. 13.10; som Hjem, Søk og Utforsk, S44 3):
    // mørke timer får ikke tall, og ingen vurdering (SPEC §5). Timestripa viser fortsatt høyden som dempet stolpe.
    // Mangler høyden i dataene, står «Mangler data» under streken, også i en mørk time, så streken alene betyr mørkt.
    // Er tallet totalhøyden ved spoten (Stormsjø, og Blåst ut når surfehøyden er 0), heter det «SJØ», ikke «SURF», og
    // har ikke kroppsmål (S45 2). Etiketten åpner da arket om signifikant høyde, der tallet står.
    const mork = !!h && H.mork(h), hoyde = mork ? null : H.heightText(h), sjo = !!hoyde && H.erSjo(h);
    const underStrek = !h ? null : h._forbud ? STR.hjem.forbud : H.hoydeMangler(h) ? cap(STR.spot.mangler) : mork ? null : ratingWord(h);
    // et spenn («10,2–13,0») regnes ett tegn bredere: enheten og Linux-skriftens bredere sifre fikk det til å stikke 2 px ut av
    // kolonnen på 1440 i CI (07.12.2026), med denne marginen er det ca. 10 % luft også med andre skriftmetrikker
    // Langt fram (svar.md 27.11.2026 kl. 08.40): tallet og kroppsmålet står som modellen sier. Usikkerhetsspennet står på
    // etter kroppsmålet, i muted: «Kan bli flatt til 3,1 m». På samme linje når det er plass, ellers på linja under, og
    // spennet brytes aldri midt i. Aldri større eller sterkere enn tallet. Utelatt på mobil ved stor tekst (ui.css).
    const kanBli = hoyde && H.kanBliHtml ? H.kanBliHtml(h, true) : null;
    const stort = hoyde ? `<div class="t-svell t-surf${hoyde.includes("–") ? " spenn" : ""}" style="--n:${hoyde.length + (hoyde.includes("–") ? 1 : 0)}">${desTall(hoyde)}<small class="enhet">m</small></div>${kroppshoyde(h) ? `<div class="svell-sub">${esc(kroppshoyde(h))}</div>` : ""}${kanBli ? `<div class="svell-sub kan-bli">${kanBli}</div>` : ""}`
      : h && H.known(h) ? `<div class="t-svell t-surf ingen">–</div>${underStrek ? `<div class="svell-sub">${esc(underStrek)}</div>` : ""}`
      : `<div class="svell-sub">${esc(cap(STR.spot.mangler))}</div>`;
    // S64 (Theodor 09.12.2026): en lys, flat time sier «Flatt» bare én gang, i seksjonsstarten («0 Flatt»). SURF-delen med «–»
    // og ordet under står ikke: flatt er ikke manglende data, og «–» betyr «mangler». En mørk flat time har «–» som før (S45 5).
    const flatt = !!h && !h._forbud && !(H.forbudInfo && H.forbudInfo(s, t.getTime())) && H.known(h) && !mork && !hoyde && !H.hoydeMangler(h) && karakter(h).ord===STR.starWords[0];
    const surf = flatt ? "" : `<div class="svell surf${sjo ? " sjo" : ""}"><div class="etikett">${forklar(sjo ? "hs" : "surf_height", `${PIL("", null, IK_SURF)}${esc(sjo ? STR.sjo : STR.spot.surf)}`)}</div>${stort}</div>`;
    const rader = [];
    // svellet ute er en rad på linje med vind og tidevann (fase 3 punkt 1). Pila er korall bare når svellet er i
    // vinduet og timen har 4 eller mer (fase 3 punkt 4), ellers blekk i vinduet og grå utenfor.
    // Mangler svellet i en time med andre tall, står raden med ordet for det (feiljegeren, funn 6), og periode og retning
    // står når de finnes.
    if(h && (h.swell_offshore!=null || H.known(h))){
      const dir = h.dir_offshore!=null ? h.dir_offshore : null;
      const inne = dir!=null && visVindu(s) ? inSwellWindow(dir, s) : false;
      const hoy = inne && fire(h);
      const sub = h.period!=null && dir!=null ? STR.spot.svellSub(nf0.format(h.period), compass(dir), Math.round(dir))
        : [h.period!=null ? `${nf0.format(h.period)} s` : null, dir!=null ? `${STR.fromDir(compass(dir))} ${Math.round(dir)}°` : null].filter(Boolean).join(" · ");
      rader.push(maal(dir!=null ? retningspil(dir, inne, 14, "ik sv" + (inne ? " inne" : "") + (hoy ? " hoy" : "")) : PIL("sv", null, ""), "swell", h.long_sea ? STR.spot.langSjo : STR.spot.svell,
        h.swell_offshore!=null ? esc(nf1.format(h.swell_offshore)) : "–", h.swell_offshore!=null ? "m" : "",
        esc([h.swell_offshore!=null ? null : cap(STR.spot.mangler), sub || null].filter(Boolean).join(" · ")), h.long_sea ? STR.spot.langSjoNote : "", h.long_sea ? "lang" : ""));
    }
    if(h && h.wind_speed!=null){
      const fra = h.wind_dir!=null ? `${STR.fromDir(compass(h.wind_dir))} ${Math.round(h.wind_dir)}°` : "";
      rader.push(maal(h.wind_dir!=null ? retningspil(h.wind_dir, h.wind_type==="offshore", 14, "ik vd") : PIL("", null, ""), "wind", STR.spot.vind, windMsText(h), "m/s",
        esc([[windLabel(h), fra].filter(Boolean).join(" "), h.gust!=null ? STR.gust(nf0.format(h.gust)) : null].filter(Boolean).join(" · "))));
    }
    const lv = window.Tidevann ? Tidevann.nivaa(ev, t.getTime()) : null;
    if(lv){
      // nivået over sjøkartnull og hvor det er på vei: mot neste flo/fjære, eller «snur» nær ekstremen
      const naer = [lv.a, lv.b].find(e=> Math.abs(e.ms - t.getTime()) <= 40 * 6e4);
      const vei = naer ? `${esc(STR.spot.snur)} ${fmtTime.format(new Date(naer.ms))}`
        : `${retningspil(lv.stiger ? 180 : 0, false, 12, "tpil")}<span class="sr">${esc(lv.stiger ? STR.spot.stiger : STR.spot.synker)}, </span> ${esc(lv.stiger ? STR.spot.hoy : STR.spot.lav)} ${fmtTime.format(new Date(lv.b.ms))}`;
      // Spotens tidevannsregel på mobil (S33 a, svar.md 23.11.2026 kl. 14.00): en kort setning på egen linje under raden
      // («Best på lav til middels vannstand», Tidevann.prefKort - bygger på Tidevann.prefTekst og s.tide_regel.prefer).
      // Spots uten regel har ingen linje. På nettsiden står setningen i «Om spotten».
      const pref = !H.isDesktop() && window.Tidevann && Tidevann.prefKort ? Tidevann.prefKort(s) : "";
      rader.push(maal(PIL("", null, IK_TIDE), "tide", STR.spot.tidevann, nf1.format(lv.cm / 100), "m", vei, pref));
    }
    return `<div class="sek-spot"><h2 class="h2">${esc(STR.spot.kl(hh))}</h2>${timeDomHtml(s, h, t)}</div>${timeGrunnHtml(s, h, t)}${surf}${rader.length ? `<div class="maalene">${rader.join("")}</div>` : ""}`;
  }
  function dagvelgerHtml(s, dager, d){
    // én knapp per dag i varselet: ukedag, dagens tall i en rute (som ukeoversikten) og datoen
    return `<div class="dagvelger" role="group" aria-label="${esc(STR.spot.velgDag)}">${dager.map(x=>{
      const b = dagsdom(s, x), at = midtPaa(x.key), n = b.st!=null ? Math.min(5, b.st) : null;
      const cls = n!=null ? `r-${n}` : b.cls==="dark" ? "mork" : b.cls;
      const aria = `${cap(fmtDato.format(at))}: ${n!=null ? STR.starsAria(n, 0) : domOrd(b).toLowerCase()}`;
      return `<button type="button" class="dagknapp" data-day="${x.key}" aria-pressed="${x.key===d.key}" aria-label="${esc(aria)}"><span class="ud">${esc(ukedagKort(at))}</span><span class="vurd vurd-m rute ${cls}">${n!=null ? n : ""}</span><span class="dt">${at.getUTCDate()}</span></button>`;
    }).join("")}</div>`;
  }
  function renderMobil(root, s, S){
    const {dager, d, idx: idx0} = valgMobil(s, S); let idx = idx0;
    S.tideMin = 0;   // kvarter-forskyvningen hører til tidevannskortet på PC
    const b = dagsdom(s, d), best = besteSett(s, d, b);
    const ev = window.Tidevann ? Tidevann.hendelser(s) : [];
    const foto = !!(window.Skive && Skive.harBilde(s.id));
    const timen = ()=>{ const h = idx!=null ? s.hours[idx] || null : null; return {h, t: h ? new Date(h.t) : new Date()}; };
    const over = ()=>{ const {h, t} = timen(); return faktaHtml(s, h, t) + timeHtml(s, h, t, ev); };
    const under = ()=>{
      const {h, t} = timen(), hh = fmtHour.format(t), sikk = h ? sikkerhet(h, s) : "–";
      return `<div class="sek-spot"><h2 class="h2">${esc(STR.spot.retning(hh))}</h2></div>${window.Skive ? Skive.html(s, h, hh, {hoy: fire(h)}) : ""}${hvorforHtml(h)}
        <div class="logg-her"><button type="button" class="primary" id="loggHer">Logg en økt her</button></div>
        ${sikk!=="–" ? `<p class="kilder sikk">${forklar("confidence", esc(sikk))}</p>` : ""}<p class="kilder">Varsel fra ${esc(relDay(new Date(DATA.generated)))} kl. ${fmtTime.format(new Date(DATA.generated))}. Kilder: BarentsWatch <span class="ubrutt">(${forklar("hs", "kystmodell 100&nbsp;m")}),</span> MET Norge, Open-Meteo og Kartverket.${foto ? ` <span class="foto">${esc(STR.spot.bildet)}: ${fotoKreditHtml(true)}</span>` : ""}</p>`;
    };
    const id = encodeURIComponent(s.id);
    const fra = STR.spot.fra[S.from] || null, K = window.KJORETID, kj = H.kjoreText(s.id);
    const at = midtPaa(d.key), omr = s.area || H.regionOf(s);
    const meta = [omr, kj && K ? STR.hjem.kjoreAria(kj, K.fra.navn) : null, `${ukedagKort(at)} ${d.key.slice(8, 10)}.${d.key.slice(5, 7)}`].filter(Boolean).join(" · ");
    const merker = H.merker(s);
    const morkeKol = Timestripe.kolonner(s, d, idx, H).some(c=> c.i >= 0 && H.mork(s.hours[c.i]));
    const tilbakeNa = ()=> S.idx!=null ? `<button type="button" class="tilbakena" id="tilbakeNa">${esc(STR.spot.tilbakeNa)}</button>` : "";
    root.innerHTML = `${typeof staleBanner==="function" ? staleBanner() : ""}<div class="sp-hode${foto ? "" : " uten"}">
        ${foto ? `<img class="sp-foto trykk" src="img/spots/${id}-trykk.jpg" alt="${esc(STR.spot.bildeAlt(s.name))}" loading="lazy" decoding="async"><img class="sp-foto lodd" src="img/spots/${id}-lodd.jpg" alt="${esc(STR.spot.bildeAlt(s.name))}" loading="lazy" decoding="async">` : ""}
        <div class="sp-knapper"><button type="button" class="sp-tilbake" id="spotBack" aria-label="${esc(fra ? STR.spot.tilbakeTil(fra) : STR.spot.tilbake)}"><span>${vinkel(16)}${esc(fra || STR.spot.tilbake)}</span></button><span class="sp-fav">${favBtnHtml(s.id, false)}</span></div>
        <div class="sp-navn"><h1 class="t-hero${lengsteOrd(s.name) > 8 ? " lang" : ""}" style="--n:${lengsteOrd(s.name)}">${esc(s.name)}</h1></div>
      </div>
      <div class="sp-inn">
        <p class="etikett sp-meta">${esc(meta)}</p>${merker.length ? `<p class="etikett sp-merker">${esc(merker.join(" · "))}</p>` : ""}
        ${foto ? `<p class="kredit linje">${kreditHtml()}</p>` : ""}
        <p class="etikett sp-usikre">${esc(STR.web.usikre)}</p>
        ${dagvelgerHtml(s, dager, d)}
        ${domHtml(s, d, b, true)}${langtFramHtml(b, b.st!=null ? Math.min(5, b.st) : null, "i-dom")}
        <div id="spOver">${over()}</div>${langtFramHtml(b, b.st!=null ? Math.min(5, b.st) : null, "etter")}
        <div class="sek-spot"><h2 class="h2">${esc(STR.spot.timeForTime)}</h2>${morkeKol ? `<p class="sub">${esc(STR.lightOnly)}</p>` : ""}</div>
        <div id="spStripe">${Timestripe.html(s, d, idx, best, H)}</div>
        <div class="sp-tilbakena" id="spTilbakeNa">${tilbakeNa()}</div>
        ${window.Terreng3d ? Terreng3d.plassHtml(s) : ""}
        <div id="spUnder">${under()}</div>
      </div>`;
    if(window.Terreng3d) Terreng3d.mount($("#sp3d", root), s, timen().h);   // R9-prototypen: 3D bare på spotsiden
    const heleSiden = (etter, visDom)=>{
      // nytt valg som bytter dag: tegn alt på nytt uten å hoppe i siden eller i dagrekka
      const y = window.scrollY, dv = $(".dagvelger", root), x = dv ? dv.scrollLeft : 0;
      renderMobil(root, s, S);
      const dv2 = $(".dagvelger", root); if(dv2) dv2.scrollLeft = x;
      window.scrollTo(0, y);
      // Dagbytte (designrevisjonen fase 2 punkt 4): dagvelgeren står fast øverst. Er dommen for den nye dagen rullet ut
      // over den, rulles siden så dommen står rett under dagvelgeren - dag, dom og time synes sammen.
      // Står timen (KL.-blokka) under fanelinja, rulles siden ned så langt det går uten at dommen går under dagvelgeren.
      const dom = visDom && dv2 ? $(".dom", root) : null, time = $("#spOver", root), fane = document.querySelector(".tabbar");
      if(dom){
        const hoyde = dv2.getBoundingClientRect().height, feste = parseFloat(getComputedStyle(dv2).top) || 0;
        const ledig = dom.getBoundingClientRect().top - (feste + hoyde + 8);   // så mye kan siden rulles før dommen når dagvelgeren
        const synlig = fane && fane.getBoundingClientRect().height ? fane.getBoundingClientRect().top : window.innerHeight;
        const under = time ? time.getBoundingClientRect().bottom + 8 - synlig : 0;
        // mangler det bare noen piksler, får dommen stå 4 px under dagvelgeren i stedet for 8
        if(ledig < 0) window.scrollBy(0, ledig); else if(under > 0) window.scrollBy(0, Math.min(under, ledig + 4));
      }
      if(etter) etter();
    };
    const kobleTilbakeNa = ()=>{ const tn = $("#tilbakeNa", root); if(tn) tn.onclick = ()=>{ S.idx = null; heleSiden(); }; };
    const kobleUnder = ()=>{
      if(window.wireExplain) wireExplain(root, timen().h, s);
      $("#loggHer", root).onclick = ()=> openSheet(s.id, timen().t);
      const hv = $("#hvorfor", root); if(hv) hv.addEventListener("toggle", ()=> hv.querySelector("summary").setAttribute("aria-expanded", String(hv.open)));
    };
    $("#spotBack", root).onclick = H.close;
    wireFavButtons(); kobleUnder(); kobleTilbakeNa();
    $$(".dagknapp", root).forEach(kn=> kn.onclick = ()=>{
      const nd = dager.find(x=> x.key===kn.dataset.day); if(!nd || nd.key===d.key || !nd.idxs.length) return;
      const n = H.nowIdx(s);
      // i dag med lys nå: tilbake til «nå»; ellers dagens beste lyse time
      S.idx = nd.key===dayKey(new Date()) && nd.idxs.includes(n) && H.usable(s.hours[n]) ? null : SpotGraf.bestOfDay(s, nd);
      heleSiden(()=>{ const k2 = $(`.dagknapp[data-day="${nd.key}"]`, root); if(k2) k2.focus({preventScroll: true}); }, true);
    });
    const valgt = $('.dagknapp[aria-pressed="true"]', root), dv = $(".dagvelger", root);
    if(valgt && dv) dv.scrollLeft = Math.max(0, valgt.offsetLeft - dv.offsetLeft - 16);
    if(dv) Timestripe.rullekant(dv);   // kanten tones ut der det er flere dager å rulle til (S61 b)
    Timestripe.mount(root, s, d, idx, best, H, (i)=>{
      // timevalg i samme dag: bytt bare det som hører til timen, og hold stripa i ro under fingeren
      const stripe = $("#spStripe", root), y0 = stripe.getBoundingClientRect().top;
      const hv = $("#hvorfor", root), open = hv ? hv.open : false;
      idx = i; S.idx = i;
      $("#spOver", root).innerHTML = over(); $("#spUnder", root).innerHTML = under(); $("#spTilbakeNa", root).innerHTML = tilbakeNa();
      kobleUnder(); kobleTilbakeNa();
      if(window.Terreng3d) Terreng3d.oppdater(s, timen().h);
      const hv2 = $("#hvorfor", root); if(hv2 && open) hv2.open = true;
      const dy = stripe.getBoundingClientRect().top - y0; if(dy) window.scrollBy(0, dy);
    });
  }

  /* ---------- nettsiden fra 1024 px (design B 4.0 steg 6, SPEC §6C) ---------- */
  // Samme valg av dag og time, dom, time, timestripe og skive som på mobil - og samme id-er (#spOver, #spUnder, #tstripe,
  // .dagknapp, #tilbakeNa), så timevalget og testene er felles. Lagt ut i et 12-kolonners rutenett: kornfoto 420 px med
  // navneplate, dom | kl. hh | skive, «Neste 7 dager», «Time for time» som tabell med etikettkolonne (hold musa over en
  // time for å velge den), «Spotten» (flyfotoet med vinduet, 07.12.2026) og «Om spotten». Ren visning som resten av fila.
  function dagKolHtml(s, x, valgt){
    // én stor kolonne i «Neste 7 dager»: dato, dagens tall (44 px) og karakter, årsaken, beste vindu, surfehøyden ved
    // spoten og vinden i den beste timen. Surfehøyden, ikke svellet ute (fase 3 punkt 3): «–» når ordet er Flatt eller Treffer ikke
    const b = dagsdom(s, x), at = midtPaa(x.key), n = b.st!=null ? Math.min(5, b.st) : null, h = b.h;
    const vindu = n!=null && n >= 1 && H.fsApent(b) ? (x.step===1 ? H.vinduKl(b.start, b.slutt).join("–") : fmtHour.format(new Date(h.t))) : null;   // som i domHtml: et vindu som er over, vises ikke
    const ht = n!=null && h ? H.hoydeMedMerke(h) : null, sjo = !!ht && H.erSjo(h), surf = n!=null ? (ht || "–") : "", grunn = domGrunn(b), ord = domOrd(b) + (n!=null ? H.usikkertTillegg(h) : "");   // «, usikkert» ved lang sjø (S40), som i listene
    const vind = h && h.wind_speed!=null ? windLabel(h) : "";
    const kanBli = ht && H.kanBli ? H.kanBli(h) : null;
    // S64 (Theodor 09.12.2026): under en flat dag står ingenting - verken «–» for vindu og surf eller vinden
    const flatDag = n===0 && !!h && !ht && !grunn && !H.hoydeMangler(h) && karakter(h).ord===STR.starWords[0];   // langt fram: usikkerhetsspennet som tillegg, sist i kolonnen
    const aria = `${cap(fmtDato.format(at))}: ${n!=null ? STR.starsAria(n, 0) + ", " + ord + (grunn ? ", " + grunn.toLowerCase() : "") : domOrd(b).toLowerCase()}${vindu ? `, ${STR.spot.best.toLowerCase()} ${vindu}` : ""}${surf && surf!=="–" ? `, ${sjo ? "" : STR.spot.surf.toLowerCase() + " "}${surf}` : ""}${kanBli ? `, ${kanBli}` : ""}`;
    return `<button type="button" class="dagknapp stor r-${n!=null ? n : 0}${n==null ? " " + b.cls : ""}" data-day="${x.key}" aria-pressed="${x.key===valgt}" aria-label="${esc(aria)}">
        <span class="ud">${esc(ukedagKort(at))} ${x.key.slice(8, 10)}.${x.key.slice(5, 7)}</span>
        <span class="dk-v">${n!=null ? `<span class="vurd dk-tall">${n}</span>` : ""}<span class="dk-ord">${esc(ord)}</span></span>
        ${flatDag ? "" : `${grunn ? `<span class="dk-grunn">${esc(grunn)}</span>` : ""}<span class="dk-best">${vindu ? `${esc(STR.spot.best)} ${esc(vindu)}` : "–"}</span>
        <span class="dk-sub">${esc(surf)}</span><span class="dk-sub">${esc(vind)}</span>${kanBli ? `<span class="dk-sub kan-bli">${H.kanBliHtml(h)}</span>` : ""}`}</button>`;
  }
  function omSpottenHtml(s, h){
    // det spoten selv har i spots.json, og sikkerheten for timen som er valgt. Beskrivelsen (én eller to setninger) står
    // øverst når spoten har feltet `beskrivelse` (Theodor 07.12.2026, punkt 2). 07.12.2026 har ingen spot det: teksten må
    // skrives av Theodor, ikke lånes fra andre nettsider (privat/kandidater/surfespots_norge.json holdes utenfor git).
    const sek = (w)=> !w ? [] : Array.isArray(w[0]) ? w : [w];
    const rad = (k, v, html)=> v ? `<div><dt class="etikett">${esc(k)}</dt><dd>${html || esc(v)}</dd></div>` : "";
    const sikk = h ? sikkerhet(h, s) : "–";
    const besk = typeof s.beskrivelse==="string" && s.beskrivelse.trim() ? `<p class="spw-besk">${esc(s.beskrivelse.trim())}</p>` : "";
    return `${besk}<dl class="spw-om">
        ${rad(STR.spot.vindu, sek(visVindu(s)).map(([a, b])=> `${a}–${b}°`).join(", "))}
        ${rad(cap(STR.wind.offshore), sek(s.offshore_wind).map(([a, b])=> `${a}–${b}°`).join(", "))}
        ${rad(STR.web.om.vender, s.facing!=null ? `${compass(s.facing)} ${Math.round(s.facing)}°` : "")}
        ${rad(STR.spot.tidevann, window.Tidevann ? Tidevann.prefTekst(s) : "")}
        ${rad(STR.web.om.hoyde, s.ideal_height ? `${nf1.format(s.ideal_height[0])}–${nf1.format(s.ideal_height[1])} m` : "")}
        ${rad(STR.web.om.data, "–", `${sikk!=="–" ? forklar("confidence", esc(sikk)) + "<br>" : ""}${esc(STR.web.varselFra(relDay(new Date(DATA.generated)), fmtTime.format(new Date(DATA.generated))))}. ${esc(STR.web.usikre)}.`)}
      </dl>`;
  }
  function renderWeb(root, s, S){
    const {dager, d, idx: idx0} = valgMobil(s, S); let idx = idx0;
    S.tideMin = 0;
    const b = dagsdom(s, d), best = besteSett(s, d, b);
    const ev = window.Tidevann ? Tidevann.hendelser(s) : [];
    const timen = ()=>{ const h = idx!=null ? s.hours[idx] || null : null; return {h, t: h ? new Date(h.t) : new Date()}; };
    const foto = !!(window.Skive && Skive.harBilde(s.id)), id = encodeURIComponent(s.id);
    const K = window.KJORETID, kj = H.kjoreText(s.id), at = midtPaa(d.key), reg = H.regionOf(s);
    const meta = ()=>{ const {h, t} = timen();
      return [kj && K ? STR.hjem.kjoreAria(kj, K.fra.navn) : null, `${ukedagKort(at)} ${d.key.slice(8, 10)}.${d.key.slice(5, 7)}`, ...faktaDeler(s, h, t)].filter(Boolean).map(x=> `<span>${esc(x)}</span>`).join(" "); };   // mellomrom: skjermleseren leser delene hver for seg
    const over = ()=>{ const {h, t} = timen(); return timeHtml(s, h, t, ev); };
    const under = ()=>{ const {h, t} = timen(), hh = fmtHour.format(t); return `<h2 class="sr">${esc(STR.spot.retning(hh))}</h2>${window.Skive ? Skive.html(s, h, hh, {stor: true, hoy: fire(h), utenForkl: true}) : ""}`; };
    // ett kompass på nettsiden (fase 4 del 2, valg 1 a): skiva står øverst til høyre, og forklaringen til den (svell fra, vind
    // fra, vindu) står vannrett under dommen. «Spotten» nederst er flyfotoet (07.12.2026, punkt 2), ikke et kompass til.
    const forkl = ()=>{ const {h, t} = timen(); return window.Skive ? Skive.html(s, h, fmtHour.format(t), {bareForkl: true}) : ""; };
    const hvorfor = ()=> hvorforHtml(timen().h);
    const merker = H.merker(s);
    const morkeKol = Timestripe.kolonner(s, d, idx, H).some(c=> c.i >= 0 && H.mork(s.hours[c.i]));
    const tilbakeNa = ()=> S.idx!=null ? `<button type="button" class="tilbakena" id="tilbakeNa">${esc(STR.spot.tilbakeNa)}</button>` : "";
    const fav = isFavSpot(s.id), ff = harFlyfoto(s);
    const sju = dager.slice(0, 7), resten = dager.slice(7);
    root.innerHTML = `${typeof staleBanner==="function" ? staleBanner() : ""}<div class="spw">
      <div class="spw-hode${foto ? "" : " uten"}">
        ${foto ? `<img class="sp-foto trykk" src="img/spots/${id}-trykk-web.jpg" alt="${esc(STR.spot.bildeAlt(s.name))}" decoding="async"><img class="sp-foto lodd" src="img/spots/${id}-lodd-web.jpg" alt="${esc(STR.spot.bildeAlt(s.name))}" decoding="async">` : ""}
        <div class="spw-plate"><a class="etikett spw-reg" href="#utforsk" id="spotRegion">${esc(reg)}${vinkel(12, "hoyre")}</a>
          <h1 class="t-hero${lengsteOrd(s.name) > 8 ? " lang" : ""}" style="--n:${lengsteOrd(s.name)}">${esc(s.name)}</h1></div>
      </div>
      <div class="spw-inn">
        <p class="fakta-linje spw-meta" id="spMeta">${meta()}</p>${merker.length ? `<p class="etikett sp-merker">${esc(merker.join(" · "))}</p>` : ""}
        ${foto ? `<p class="kredit linje">${kreditHtml()}</p>` : ""}
        <div class="spw-grid">
          <div class="spw-dom">${domHtml(s, d, b)}
            <div class="spw-knapper"><button type="button" class="fav-btn knapp1" data-fav="${esc(s.id)}" aria-pressed="${fav}">${esc(fav ? STR.web.fjernFav : STR.web.lagreFav)}</button><button type="button" class="knapp2" id="loggHer">${esc(STR.logSession)}</button></div>
            <div id="spForkl">${forkl()}</div></div>
          <div class="spw-time" id="spOver">${over()}</div>
          <div class="spw-skive" id="spUnder">${under()}</div>
        </div>
        <div class="sek-spot"><h2 class="h2">${esc(STR.web.neste7)}</h2><p class="sub">${esc(STR.web.usikre)}</p></div>
        <div class="dagvelger sju" role="group" aria-label="${esc(STR.spot.velgDag)}">${sju.map(x=> dagKolHtml(s, x, d.key)).join("")}</div>
        ${resten.length ? `<div class="uke2"><p class="etikett">${esc(STR.web.uke2)}</p>${dagvelgerHtml(s, resten, d)}</div>` : ""}
        <div class="sek-spot"><h2 class="h2">${esc(STR.web.timeForTime(cap(fmtWd.format(at))))}</h2><p class="sub">${esc([morkeKol ? STR.lightOnly : null, STR.web.holdMusa].filter(Boolean).join(" · "))}</p></div>
        <div id="spStripe">${Timestripe.html(s, d, idx, best, H, {bred: true})}</div>
        <div class="sp-tilbakena" id="spTilbakeNa">${tilbakeNa()}</div>
        <div id="spHvorfor">${hvorfor()}</div>
        ${window.Terreng3d ? Terreng3d.plassHtml(s) : ""}
        <div class="spw-to${ff ? "" : " alene"}">
          ${ff ? `<section><div class="sek-spot"><h2 class="h2">${esc(STR.web.spotten)}</h2></div><div id="spFly">${flyfotoHtml(s, timen().h)}</div></section>` : ""}
          <section><div class="sek-spot"><h2 class="h2">${esc(STR.web.omSpotten)}</h2></div><div id="spOm">${omSpottenHtml(s, timen().h)}</div></section>
        </div>
      </div></div>`;
    if(window.Terreng3d) Terreng3d.mount($("#sp3d", root), s, timen().h);
    const heleSiden = (etter)=>{ const y = window.scrollY; renderWeb(root, s, S); window.scrollTo(0, y); if(etter) etter(); };
    const kobleTilbakeNa = ()=>{ const tn = $("#tilbakeNa", root); if(tn) tn.onclick = ()=>{ S.idx = null; heleSiden(); }; };
    const kobleHvorfor = ()=>{ const hv = $("#hvorfor", root); if(hv) hv.addEventListener("toggle", ()=> hv.querySelector("summary").setAttribute("aria-expanded", String(hv.open)));
      if(window.wireExplain) wireExplain(root, timen().h, s); };   // forklaringsarkene (S38 2 a) for timen som er valgt
    $("#loggHer", root).onclick = ()=> openSheet(s.id, timen().t);
    $("#spotRegion", root).onclick = ()=>{ S.utforskView = reg; S.utforskViewSatt = true; };   // Utforsk åpner på spotens region
    wireFavButtons(); kobleTilbakeNa(); kobleHvorfor();
    $$(".dagknapp", root).forEach(kn=> kn.onclick = ()=>{
      const nd = dager.find(x=> x.key===kn.dataset.day); if(!nd || nd.key===d.key || !nd.idxs.length) return;
      const n = H.nowIdx(s);
      S.idx = nd.key===dayKey(new Date()) && nd.idxs.includes(n) && H.usable(s.hours[n]) ? null : SpotGraf.bestOfDay(s, nd);
      heleSiden(()=>{ const k2 = $(`.dagknapp[data-day="${nd.key}"]`, root); if(k2) k2.focus({preventScroll: true}); });
    });
    Timestripe.mount(root, s, d, idx, best, H, (i)=>{
      // timevalg i samme dag (dra, trykk, piltaster eller musa over en time): bytt bare det som hører til timen
      const hv = $("#hvorfor", root), open = hv ? hv.open : false;
      idx = i; S.idx = i;
      $("#spMeta", root).innerHTML = meta(); $("#spOver", root).innerHTML = over(); $("#spUnder", root).innerHTML = under();
      $("#spHvorfor", root).innerHTML = hvorfor(); $("#spOm", root).innerHTML = omSpottenHtml(s, timen().h); $("#spTilbakeNa", root).innerHTML = tilbakeNa();
      $("#spForkl", root).innerHTML = forkl(); if(ff) $("#spFly", root).innerHTML = flyfotoHtml(s, timen().h);
      kobleTilbakeNa(); kobleHvorfor();
      if(window.Terreng3d) Terreng3d.oppdater(s, timen().h);
      const hv2 = $("#hvorfor", root); if(hv2 && open) hv2.open = true;
    });
  }

  /* ---------- render ---------- */
  function render(root, s, S, helpers){
    H = helpers;
    return H.isDesktop() ? renderWeb(root, s, S) : renderMobil(root, s, S);
  }
  window.Spot = { render, kroppshoyde, visHoyde, energiOrd, energiGrenser, vinduTekst, sikkerhet, tideLevel, tzOffsetMs };
})();
