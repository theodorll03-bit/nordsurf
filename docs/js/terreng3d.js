/* Nordsurf: terrenget i 3D på spotsiden (R9, PROTOTYPE 10.12.2026 - grenen proto/3d-kart, ikke live).

   privat/ideer/3d-kart.md trinn 1: forsiden og Utforsk står flate som før (kart.js har fortsatt maxPitch 0 og ingen
   rotering). Bare her, på spotsiden, kan kartet vippes og roteres, og kameraet vipper inn når kartet kommer til syne
   (ved prefers-reduced-motion hopper det rett til sluttbildet, uten flytur).

   Terrenget er egne fliser rundt spoten (tools/lag_terreng.py): Kartverkets høydemodell DTM 10 m (CC BY 4.0,
   «© Kartverket»), hentet åpent fra Geonorge sin WCS, Terrarium-kodet. Sjøen er havflaten (0 m) i terrenget.

   Havbunnen (13.12.2026, svar.md 12.12.2026 kl. 11.55 del 2, tools/lag_dybde.py): Kartverkets «Sjøkart - Dybdedata»
   (CC BY 4.0, «Dybdedata © Kartverket (CC BY 4.0)»), bygd av loddskudd ca. 50 m fra hverandre og dybdekurvene. Den
   tegnes som farge på havflaten (grunt vann i --data, dypt i papir), ikke som høyde: en havbunn under terrenget ville
   gjort havflaten til et hull, og svellkilen ligger på havflaten. Kurvene 5, 10 og 20 m er Kartverkets egne; 2 m-kurven
   finnes ikke i datasettet og er regnet ut (prikket, «anslag»). Farge og kurver er bakt inn i relieff-flisene, én per
   tema, så kartet har like mange lag og kilder som før (tools/maal_3d_hakk.py: GeoJSON-kurver i egne linjelag ga flere
   lange bilder og 0,7 s lengre lastetid, og et eget rasterlag ga fortsatt flere bilder over 100 ms). Farge og kurver
   ligger derfor i laget over landet; dybdefargen dekker bare sjøen i Kartverkets dybdeareal, som slutter ved
   sjøkartnull, utenfor kystlinja. BarentsWatch-punktene ligger i figuren (ingen ny kilde) og tegnes i spotlaget.
   Merkelappene på kurvene er egne HTML-elementer flyttet med map.project(): MapLibres Marker leser dybdebufferen med
   readPixels for å se om den er dekket, og det tvinger GPU-en til å bli ferdig (det som var hakket i R4).
   Stilen er papir, ikke satellitt: hav i Skum (--bg), land i varm grå med relieffskygge i varm grå (--muted, bakt inn i egne
   fliser), grunnvannsbåndet (--data) langs kysten. Ingen Kartverket-raster her (Geovekst fra z12 kan ikke
   kopieres, og rasteret er grått). Land og kyst er de samme OSM-flisene som Utforsk bruker (ODbL).

   Svellkilen, svellpila og spotmerket er ekte MapLibre-lag (fill, line, circle) og står derfor riktig i 3D:
   kilen ligger draperet på havflaten og terrenget, merket står på bakken. Regelen for treff er spotsidens egen
   (vinduStatus i app.js, samme som kilen på Utforsk). Ren visning: ingen tall regnes her. */
(function(){
  // spots med egne terrengfliser (tools/lag_terreng.py skriver bounds/fin ut når flisene lages)
  const TERRENG = {
    unstad: {bounds: [12.956, 68.0389, 14.1937, 68.4975], fin: [13.407, 68.2049, 13.7536, 68.3333], minzoom: 9, maxzoom: 12,
      // havbunnen (tools/lag_dybde.py skriver dette ut og bygger relieff/lys|mork): BarentsWatch-punktene fra spots.json med
      // avstand fra spoten (nærmeste 10 m) og dybde (hel meter), og hvor merkelappene på kurvene står
      dybde: {
        bw: [{t: "idag", ll: [13.575278, 68.270164], m: 250, d: 4}, {t: "mulig", ll: [13.565367, 68.271871], m: 700, d: 11}],
        merker: [{d: 5, ll: [13.56899, 68.2691]}, {d: 10, ll: [13.56179, 68.26903]}, {d: 20, ll: [13.5404, 68.26881]}]},
      // havet ut til åpent hav (tools/lag_havdybde.py, 15.12.2026; EMODnet-dekningen emodnet__mean er DTM 2024 ifølge metadataene cf51df64): EMODnet og Kartverkets 50 m-rutenett som ett bilde i Web Mercator,
      // og strålene fra strålefølgingen (14 s fra 225°, hver 15. stråle). Lastes først når «Havet» eller «Strålene» velges.
      hav: {bounds: [8.5, 67.0, 16.5, 69.7], straler: "straler_14s_225.geojson"}},
  };
  const KILE_M = 1800, PIL_FRA_M = 2300, PIL_TIL_M = 250;
  const OVERDRIV = 1.25;   // terrenget forsterkes litt (1,25x), så fjellene leses på en liten skjerm
  // Terrengnettet: MapLibre tegner hver terrengflis som et rutenett på 128x128 ruter (33 000 trekanter), to ganger per
  // bilde (dybde og farge). Det var det meste av hakket (R4, 10.12.2026, tools/maal_3d_hakk.py): i programvare-GPU kostet
  // et bilde 54 ms GPU-tid mot de 17 ms nettleseren ga det, køen vokste under bevegelse og ble tømt i ett bilde på 1-11 s.
  // 64x64 ruter koster 30 ms og ser likt ut (under 0,5 % av pikslene endret i skjermbildene). Ruta er 57 m i de nære
  // flisene (z12), og høydeflisene har 14 m per piksel der.
  // meshSize er ikke et offentlig valg i MapLibre 5.24, så det settes på terrengobjektet (og på nytt hvis det lages på nytt).
  const NETT = 64;
  // GPU-mottrykk: høyst KO bilder kan ligge i GPU-køen. Er GPU-en ikke ferdig med bildet for KO bilder siden, hopper kartet
  // over dette bildet og prøver igjen neste gang (i stedet for å legge enda et bilde i køen). Uten dette godtok nettleseren
  // nye bilder i 60 per sekund selv om programvare-GPU-en klarte 20-30, og køen ble tømt i ett hakk på flere sekunder
  // (R4). På en telefon med ekte GPU er bildene ferdige i tide, og ingenting hoppes over. Venter et bilde i mer enn
  // MAKS_VENT_MS, tegnes neste likevel, så kartet aldri står fast om en nettleser ikke melder fra. Skjer det AV_ETTER
  // ganger på rad uten at et eneste bilde noen gang er meldt ferdig, slås mottrykket av for dette kartet (da er det
  // nettleseren som ikke melder fra, ikke GPU-en som er treg: i programvare-GPU kan første bilde med nye fliser ta over 250 ms).
  const KO = 2, MAKS_VENT_MS = 250, AV_ETTER = 5;
  const reduced = ()=> matchMedia("(prefers-reduced-motion: reduce)").matches;
  const dark = ()=> { const t = document.documentElement.dataset.theme; return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; };
  const cssVar = (n)=> getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const har = (id)=> Object.prototype.hasOwnProperty.call(TERRENG, id);
  let st = null;   // {id, el, map, spot, h, inn (har vippet inn), obs, merker}
  const S = ()=> (window.STR && STR.t3d) || {};

  function farger(){
    const d = dark();
    return {
      hav: cssVar("--bg") || "#F2EFE8", kyst: cssVar("--data") || "#B6DFED", blekk: cssVar("--ink") || "#002941",
      // land: varm grå på Skum om dagen, sand i mørketid (--kartland) - relieffet tegnes oppå
      land: d ? (cssVar("--kartland") || "#E3D3B0") : "#E2DCD0",
      signal: cssVar("--signal") || "#C05151", bom: cssVar("--swell-miss") || "#5E5A51", fyll: cssVar("--data") || "#B6DFED",
    };
  }
  function style(){
    const c = farger(), d = dark(), abs = (f)=> new URL(f, location.href).href;
    const t = TERRENG[st.id], dem = {type: "raster-dem", tiles: [abs(`geo/terreng/${st.id}/dem/`) + "{z}/{x}/{y}.png"], encoding: "terrarium",
      tileSize: 256, minzoom: t.minzoom, maxzoom: t.maxzoom, bounds: t.bounds};
    return {
      version: 8,
      sources: {
        lav: {type: "vector", url: "pmtiles://" + abs("geo/norge-oversikt.pmtiles")},
        hoy: {type: "vector", url: "pmtiles://" + abs("geo/norge-detalj.pmtiles")},
        dem: dem,
        // relieffskyggen er bakt inn i egne fliser (tools/lag_terreng.py skygge()): MapLibres hillshade-lag tegnet hver ny
        // flis på nytt under bevegelse og ga bilder på 0,5-1 s i målingene (4x struping) - et rasterlag koster nesten ingenting
        // med havbunnen (tools/lag_dybde.py): relieffet med dybdefarge og kurver bakt inn under, én flis per tema (relieff/lys|mork,
        // mørketid bakt inn), så kartet har like mange lag og kilder som før
        skygge: {type: "raster", tiles: [abs(t.dybde ? `geo/terreng/${st.id}/relieff/${d ? "mork" : "lys"}/` : `geo/terreng/${st.id}/skygge/`) + "{z}/{x}/{y}.png"],
          tileSize: 256, minzoom: t.minzoom, maxzoom: t.maxzoom, bounds: t.bounds},
        figur: {type: "geojson", data: figur()},
        ...havKilder(t, d, abs),
      },
      sky: {"sky-color": c.hav, "horizon-color": c.hav, "fog-color": c.hav, "sky-horizon-blend": 0.6, "horizon-fog-blend": 0.8, "fog-ground-blend": 0.75, "atmosphere-blend": 0},
      terrain: {source: "dem", exaggeration: OVERDRIV},
      layers: [
        {id: "hav", type: "background", paint: {"background-color": c.hav}},
        // havbunnen ut til havet (bare etter «Havet»): skyggerelieff, grunt i --data og tynne kurver, land i landfargen
        ...(st.havPa && t.hav ? [{id: "havbunn", type: "raster", source: "havbunn", paint: {"raster-fade-duration": 0}}] : []),
        {id: "kyst", type: "line", source: "hoy", "source-layer": "kyst", layout: {"line-join": "round", "line-cap": "round"}, paint: {"line-color": c.kyst, "line-width": ["interpolate", ["linear"], ["zoom"], 9, 3, 13, 9]}},
        {id: "kjerne", type: "fill", source: "lav", "source-layer": "kjerne", paint: {"fill-color": c.land}},
        {id: "land", type: "fill", source: "hoy", "source-layer": "land", paint: {"fill-color": c.land}},
        // relieffet (og havbunnen, se kilden): grunt vann i --data i trinn mot dypt, kurvene i blekk (papir i mørketid)
        {id: "relieff", type: "raster", source: "skygge", paint: {"raster-fade-duration": 0, "raster-opacity": d && !t.dybde ? 0.9 : 1, "raster-brightness-max": d && !t.dybde ? 0.45 : 1}},
        // med havbunnen er kilen svakere (0,3), så dybdetrinnene under synes; kanten og frontene viser den fortsatt
        // strålene (modell, ikke målinger): tynne blekklinjer, under kilen og merket
        ...(st.stralerPa && t.hav ? [{id: "straler", type: "line", source: "straler", layout: {"line-join": "round", "line-cap": "round"},
          paint: {"line-color": c.blekk, "line-opacity": d ? 0.3 : 0.35, "line-width": ["interpolate", ["linear"], ["zoom"], 7, 0.5, 12, 1.4]}}] : []),
        {id: "kile", type: "fill", source: "figur", filter: ["==", ["get", "k"], "kile"], paint: {"fill-color": c.fyll, "fill-opacity": t.dybde ? 0.3 : 0.5}},
        {id: "kile-kant", type: "line", source: "figur", filter: ["==", ["get", "k"], "kile"], paint: {"line-color": c.blekk, "line-width": 1.2, "line-dasharray": [3, 3]}},
        {id: "fronter", type: "line", source: "figur", filter: ["==", ["get", "k"], "front"], layout: {"line-cap": "round"}, paint: {"line-color": c.blekk, "line-width": 2, "line-opacity": 0.75}},
        {id: "pil-u", type: "line", source: "figur", filter: ["==", ["get", "k"], "pil"], layout: {"line-cap": "round"}, paint: {"line-color": c.hav, "line-width": 7}},
        {id: "pil", type: "line", source: "figur", filter: ["==", ["get", "k"], "pil"], layout: {"line-cap": "round"},
          paint: {"line-color": ["match", ["get", "t"], "hoy", c.signal, "bom", c.bom, c.blekk], "line-width": 3, "line-dasharray": ["match", ["get", "t"], "bom", ["literal", [2, 2]], ["literal", [1, 0]]]}},
        {id: "spiss", type: "fill", source: "figur", filter: ["==", ["get", "k"], "spiss"], paint: {"fill-color": ["match", ["get", "t"], "hoy", c.signal, "bom", c.bom, c.blekk]}},
        // spotmerket, og BarentsWatch-punktene i samme lag (ingen ekstra tegning): i dag fylt blekk, det mulige nye punktet en ring
        {id: "spot", type: "circle", source: "figur", filter: ["match", ["get", "k"], ["spot", "bw"], true, false], paint: {
          "circle-radius": ["match", ["get", "k"], "bw", 4.5, 6.5], "circle-color": ["match", ["get", "t"], "idag", c.blekk, c.hav],
          "circle-stroke-color": ["match", ["get", "t"], "idag", c.hav, c.blekk], "circle-stroke-width": ["match", ["get", "k"], "bw", 2, 3],
          "circle-pitch-alignment": "viewport", "circle-pitch-scale": "viewport"}},
      ],
    };
  }

  function havKilder(t, d, abs){
    if(!t.hav) return {};
    const o = {}, mappe = abs(`geo/terreng/${st.id}/hav/`), [v, s, ø, n] = t.hav.bounds;
    if(st.havPa) o.havbunn = {type: "image", url: mappe + (d ? "mork.png" : "lys.png"), coordinates: [[v, n], [ø, n], [ø, s], [v, s]]};
    if(st.stralerPa) o.straler = {type: "geojson", data: mappe + t.hav.straler};
    return o;
  }
  // «Havet»: kameraet over havet sørvest for spoten, mot land (strålene går samme vei); «Stranda»: tilbake til sluttbildet
  function havMot(s){
    const w = st && st.el ? st.el.clientWidth : 390;
    return {center: ut(s.spot.lat, s.spot.lon, 225, w >= 700 ? 60000 : 75000), zoom: w >= 700 ? 7.7 : 6.75, pitch: 50, bearing: 40};
  }
  function velgHav(pa){
    if(!st || !st.map || !TERRENG[st.id].hav || !!st.havPa === pa) return;
    const map = st.map, t = TERRENG[st.id];
    st.havPa = pa;
    st.el.classList.toggle("hav", pa);
    knapper();
    if(pa){
      map.setMaxBounds(null); map.setMinZoom(6);
      map.setStyle(style(), {diff: true});
      const m = havMot(st.spot);
      reduced() ? map.jumpTo(m) : map.flyTo({...m, duration: 2600});
    } else {
      const m = mot(st.spot), ferdig = ()=>{ if(st && st.map === map && !st.havPa){ map.setMinZoom(10); map.setMaxBounds([[t.fin[0], t.fin[1]], [t.fin[2], t.fin[3]]]); } };
      if(reduced()){ map.jumpTo(m); ferdig(); } else { map.flyTo({...m, duration: 2200}); map.once("moveend", ferdig); }
    }
  }
  function velgStraler(pa){
    if(!st || !st.map || !TERRENG[st.id].hav) return;
    st.stralerPa = pa; knapper();
    st.map.setStyle(style(), {diff: true});
    const f = st.el.querySelector(".t3d-stralertekst");
    if(f) f.hidden = !pa;
  }
  function knapper(){
    if(!st) return;
    for(const b of st.el.querySelectorAll(".t3d-valg button")){
      const v = b.dataset.v;
      b.setAttribute("aria-pressed", String(v === "straler" ? !!st.stralerPa : (v === "hav") === !!st.havPa));
    }
  }

  /* ---------- figuren: kile, svellpil, fronter og merket som GeoJSON ---------- */
  function ut(lat, lon, b, m){   // punkt m meter ut i retning b (lokalt plan, godt nok innen noen km)
    const a = b * Math.PI / 180;
    return [lon + m * Math.sin(a) / (111320 * Math.cos(lat * Math.PI / 180)), lat + m * Math.cos(a) / 111320];
  }
  const segs = (w)=> !w ? [] : Array.isArray(w[0]) ? w : [w];
  function figur(){
    const f = [], s = st.spot, h = st.h, lat = s.spot.lat, lon = s.spot.lon;
    const feat = (k, type, coordinates, t)=> f.push({type: "Feature", properties: {k, t: t || ""}, geometry: {type, coordinates}});
    for(const [a, b] of segs(typeof visVindu === "function" ? visVindu(s) : null)){
      const span = (b - a + 360) % 360, ring = [[lon, lat]];
      for(let i = 0; i <= 48; i++) ring.push(ut(lat, lon, a + span * i / 48, KILE_M));
      ring.push([lon, lat]);
      feat("kile", "Polygon", [ring]);
    }
    const dir = h && h.dir_offshore!=null ? h.dir_offshore : null;
    if(dir!=null){
      const v = typeof vinduStatus === "function" ? vinduStatus(h, s) : null, kl = v ? v.klasse : "ukjent";
      const t = kl === "miss" ? "bom" : (kl === "hit" && h.stars >= 4 ? "hoy" : "");
      const fra = ut(lat, lon, dir, PIL_FRA_M), til = ut(lat, lon, dir, PIL_TIL_M), hals = ut(lat, lon, dir, PIL_TIL_M + 200);
      feat("pil", "LineString", [fra, hals], t);
      // spissen: trekant fra halsen til spissen, 170 m bred, 200 m lang
      const v1 = ut(hals[1], hals[0], dir + 90, 85), v2 = ut(hals[1], hals[0], dir - 90, 85);
      feat("spiss", "Polygon", [[til, v1, v2, til]], t);
      // bølgefronter på tvers av svellet: 4 ved treff, 2 i kanten/skjermet, ingen ved bom eller ukjent treff (som kilen på Utforsk)
      const n = {hit: 4, edge: 3, skjermet: 2, bekreftet: 2}[kl] || 0;
      for(let i = 0; i < n; i++){
        const r = 600 + i * 380, m = ut(lat, lon, dir, r), bred = 200 + i * 30, buk = 45;
        const p = [];
        for(let j = -4; j <= 4; j++){ const q = ut(m[1], m[0], dir + 90, bred * j / 4); p.push(ut(q[1], q[0], dir, buk * (1 - (j / 4) ** 2))); }
        feat("front", "LineString", p);
      }
    }
    const dyp = TERRENG[st.id].dybde;
    for(const p of (dyp && dyp.bw) || []) feat("bw", "Point", p.ll, p.t);
    feat("spot", "Point", [lon, lat]);
    return {type: "FeatureCollection", features: f};
  }

  /* ---------- havbunnen: merkelappene på kurvene og tegnforklaringen ---------- */
  function merker(){
    const map = st && st.map, dyp = st && TERRENG[st.id].dybde;
    if(!map || !dyp || st.merker) return;
    const lag = document.createElement("div");
    lag.className = "t3d-merker"; lag.setAttribute("aria-hidden", "true");
    st.merker = dyp.merker.map((m)=>{
      const el = document.createElement("span");
      el.className = "t3d-dyp"; el.textContent = `${m.d}\u00a0m`;
      lag.appendChild(el);
      return {el, ll: m.ll};
    });
    map.getContainer().appendChild(lag);
    // bredden måles på nytt når merkelappen endrer størrelse (skrifta lastes, større tekst), ellers kan en lapp som er blitt
    // bredere, stå halvveis utenfor kanten (spotsidetesten med 200 % tekst, 15.12.2026)
    if(typeof ResizeObserver === "function"){
      const ro = new ResizeObserver(()=>{ if(!st || !st.merker) return; for(const m of st.merker) m.w = 0; plasser(); });
      for(const m of st.merker) ro.observe(m.el);
      map.once("remove", ()=> ro.disconnect());
    }
    map.on("move", plasser); map.on("resize", plasser);
    plasser();
  }
  // en merkelapp som ikke får plass helt inne i kartet, skjules (ikke halvveis klippet av kanten)
  function plasser(){
    const map = st && st.map;
    if(!map || !st.merker) return;
    const c = map.getContainer(), W = c.clientWidth, H = c.clientHeight;
    for(const m of st.merker){
      if(!m.w){ m.w = m.el.offsetWidth; m.h = m.el.offsetHeight; }
      const p = map.project(m.ll), inne = p.x - m.w / 2 >= 2 && p.x + m.w / 2 <= W - 2 && p.y - m.h / 2 >= 2 && p.y + m.h / 2 <= H - 2;
      m.el.style.visibility = inne ? "" : "hidden";
      m.el.style.transform = `translate(${p.x.toFixed(1)}px,${p.y.toFixed(1)}px) translate(-50%,-50%)`;
    }
  }
  function tegnforklaring(s, dyp){
    const t = S(), esc = (x)=> String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;");
    const bw = dyp.bw.filter((p)=> p.d != null).map((p)=> `<li><svg class="t3d-prikk ${p.t}" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="4.5"/></svg>${esc(p.t === "idag" ? t.bwIdag(p.m, p.d) : t.bwMulig(p.m, p.d))}</li>`).join("");
    return `<ul class="t3d-tegn">
        <li><span class="t3d-farge" aria-hidden="true"></span>${esc(t.farge)}</li>
        <li><span class="t3d-strek" aria-hidden="true"></span>${esc(t.kurver)}</li>
        <li><span class="t3d-strek prikket" aria-hidden="true"></span>${esc(t.kurve2)}</li>${bw}
      </ul>
      <p class="sub t3d-grovt">${esc(t.grovt)}</p>`;
  }

  function mottrykk(map){
    const gl = map.painter && map.painter.context && map.painter.context.gl;
    if(!gl || typeof gl.fenceSync !== "function") return;   // WebGL1: som før
    const ko = [], tegn = map._render, tall = map.__mottrykk = {hoppet: 0, tvunget: 0, av: false};
    let paRad = 0, meldt = false;
    const tom = ()=>{ for(const f of ko) gl.deleteSync(f.sync); ko.length = 0; };
    map._render = function(t){
      while(!tall.av && ko.length >= KO){
        const f = ko[0], s = gl.clientWaitSync(f.sync, 0, 0);
        if(s === gl.TIMEOUT_EXPIRED){
          if(performance.now() - f.t < MAKS_VENT_MS){ tall.hoppet++; this.triggerRepaint(); return this; }
          tall.tvunget++;
          if(++paRad >= AV_ETTER && !meldt){ tall.av = true; tom(); break; }
        } else { paRad = 0; meldt = true; }
        gl.deleteSync(f.sync); ko.shift();
      }
      const svar = tegn.call(this, t);
      if(!tall.av){
        const sync = gl.fenceSync(gl.SYNC_GPU_COMMANDS_COMPLETE, 0);
        if(sync){ ko.push({sync, t: performance.now()}); gl.flush(); }
      }
      return svar;
    };
    map.once("remove", tom);
  }

  /* ---------- kameraet ---------- */
  // sluttbildet: fra sjøen mot land (svellet kommer bak kameraet og inn mot stranda), med fjellene bak
  function mot(s){
    const b = ((s.facing!=null ? s.facing : 0) + 180) % 360, w = st && st.el ? st.el.clientWidth : 390;
    // midten 500 m inn på land fra spoten, så stranda står i nedre del og fjellene bak synes; litt nærmere på PC
    return {center: ut(s.spot.lat, s.spot.lon, b, 500), zoom: w >= 700 ? 12.6 : 11.9, pitch: 58, bearing: b};
  }
  function vippInn(){
    if(!st || !st.map || st.inn) return;
    st.inn = true;
    const m = mot(st.spot);
    if(reduced()) st.map.jumpTo(m);
    else st.map.easeTo({...m, duration: 2200, easing: (t)=> t < 0.5 ? 2 * t * t : 1 - (-2 * t + 2) ** 2 / 2});
    st.el.dataset.vippet = "1";
  }

  function lag(){
    const t = TERRENG[st.id], s = st.spot, mapEl = st.el.querySelector(".t3d-kart");
    if(!window.__nsPm){ window.__nsPm = new pmtiles.Protocol(); maplibregl.addProtocol("pmtiles", window.__nsPm.tile); }
    const t0 = performance.now();
    const map = new maplibregl.Map({
      container: mapEl, style: style(), center: [s.spot.lon, s.spot.lat], zoom: 11.6, pitch: 0, bearing: 0,
      // midten holdes innenfor de fine flisene (z11-12); lenger ut ser man bare de grove mot horisonten
      minZoom: 10, maxZoom: 15.5, maxPitch: 70, maxBounds: [[t.fin[0], t.fin[1]], [t.fin[2], t.fin[3]]],
      dragRotate: true, pitchWithRotate: true, touchPitch: true, renderWorldCopies: false, attributionControl: false, fadeDuration: 0,
      // én finger ruller siden på mobil; to fingre flytter, vipper og roterer kartet (Ctrl/⌘ + hjul zoomer på PC)
      cooperativeGestures: true,
      locale: {"CooperativeGesturesHandler.WindowsHelpText": "Hold Ctrl og rull for å zoome", "CooperativeGesturesHandler.MacHelpText": "Hold ⌘ og rull for å zoome",
        "CooperativeGesturesHandler.MobileHelpText": "Bruk to fingre for å flytte, vippe og rotere", "NavigationControl.ResetBearing": "Nord opp og flatt kart"},
    });
    map.addControl(new maplibregl.NavigationControl({showZoom: false, visualizePitch: true}), "top-right");
    st.map = map;
    const nett = ()=>{
      const tr = map.terrain;
      if(!tr || typeof tr.meshSize !== "number" || tr.meshSize === NETT) return;
      tr.meshSize = NETT;
      for(const k in tr._meshCache) tr._meshCache[k].destroy();
      tr._meshCache = {};
    };
    map.on("terrain", nett);
    mottrykk(map);
    window.__t3d = map;   // målingene leser kameraet herfra
    window.__t3dOppsettMs = performance.now() - t0;
    // Forvarming: flisene til sluttbildet lastes (usynlig) før flyturen. Ellers kommer nye terreng- og relieff-fliser inn
    // midt i flyturen, og hver av dem koster et langt bilde (målt 0,4-2,7 s i SwiftShader med 4x struping, se rapporten).
    const start = {center: [s.spot.lon, s.spot.lat], zoom: 11.6, pitch: 0, bearing: 0};
    const klar = ()=>{ if(!st || st.map !== map) return; st.el.classList.remove("forvarm"); window.__t3dLastMs = performance.now() - st.t0; st.el.dataset.lastet = "1"; if(st.synlig) vippInn(); };
    map.once("load", ()=>{
      nett(); merker();
      st.el.classList.add("forvarm");
      map.jumpTo(mot(s));
      map.once("idle", ()=>{ if(reduced()){ st.inn = true; st.el.dataset.vippet = "1"; klar(); return; } map.jumpTo(start); map.once("idle", klar); });
    });
    const mq = matchMedia("(prefers-color-scheme: dark)");
    const tema = ()=>{ if(st && st.map === map && map.isStyleLoaded()) map.setStyle(style(), {diff: true}); };
    (mq.addEventListener ? mq.addEventListener("change", tema) : mq.addListener(tema));
    new MutationObserver(tema).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme"]});
  }
  function fjern(){
    if(!st) return;
    if(st.obs) st.obs.disconnect();
    if(st.map) st.map.remove();
    st = null; window.__t3d = null;
  }
  // forlater man spotsiden, frigjøres WebGL-konteksten
  const rydd = ()=> setTimeout(()=>{ if(st && !st.el.isConnected) fjern(); }, 0);
  window.addEventListener("hashchange", rydd); window.addEventListener("popstate", rydd);

  function plassHtml(s){
    if(!har(s.id)) return "";
    const t = S();
    return `<section class="t3d" aria-labelledby="t3dTittel"><div class="sek-spot"><h2 class="h2" id="t3dTittel">${t.tittel}</h2><p class="sub">${TERRENG[s.id].dybde ? t.subDybde : t.sub}</p></div><div id="sp3d"></div></section>`;
  }
  function mount(plass, s, h){
    if(!plass) { rydd(); return; }
    if(st && st.id === s.id && st.el){   // samme spot (dagbytte tegner siden på nytt): flytt kartet inn, ingen ny flytur
      plass.appendChild(st.el); st.h = h; oppdater(s, h);
      if(st.map) st.map.resize();
      observer(); return;
    }
    fjern();
    const el = document.createElement("figure");
    el.className = "t3d-fig";
    const t = S(), dyp = !!TERRENG[s.id].dybde, esc = (x)=> String(x).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
    const tegn = dyp ? tegnforklaring(s, TERRENG[s.id].dybde) : "";
    const hav = !!TERRENG[s.id].hav;
    const valg = hav ? `<div class="chips t3d-valg" role="group" aria-label="${esc(t.valgAria)}">
        <button type="button" data-v="strand" aria-pressed="true">${esc(t.valgStrand)}</button>
        <button type="button" data-v="hav" aria-pressed="false">${esc(t.valgHav)}</button>
        <button type="button" data-v="straler" aria-pressed="false">${esc(t.valgStraler)}</button></div>` : "";
    const havTegn = hav ? `<ul class="t3d-tegn t3d-havtegn">
        <li><span class="t3d-farge hav" aria-hidden="true"></span>${esc(t.havbunn)}</li>
        <li><span class="t3d-strek straale" aria-hidden="true"></span>${esc(t.straler)}</li></ul>
      <p class="sub t3d-havgrovt">${esc(t.havGrovt)}</p>
      <p class="sub t3d-stralertekst" hidden>${esc(t.stralerModell)}</p>` : "";
    el.innerHTML = `${valg}<div class="t3d-kart" role="img" aria-label="${esc(dyp ? t.ariaDybde(s.name) : t.aria(s.name))}"></div>${tegn}${havTegn}
      <figcaption class="kredit">Høydemodell <a href="https://hoydedata.no" target="_blank" rel="noopener">© Kartverket</a> (DTM 10&nbsp;m, CC BY 4.0)${dyp ? ` · Dybdedata <a href="https://kartkatalog.geonorge.no/metadata/2751aacf-5472-4850-a208-3532a51c529a" target="_blank" rel="noopener">© Kartverket</a> (CC BY 4.0)` : ""}${hav ? ` og <a href="https://kartkatalog.geonorge.no/metadata/67a3a191-49cc-45bc-baf0-eaaf7c513549" target="_blank" rel="noopener">50 m-rutenett © Kartverket</a> (CC BY 4.0) · EMODnet Bathymetry Consortium (2024): EMODnet Digital Bathymetry (DTM 2024), <a href="https://doi.org/10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1" target="_blank" rel="noopener" title="doi:10.12770/cf51df64-56f9-4a99-b1aa-36b8d7b743a1">DOI</a>, CC BY 4.0` : ""} · Kyst <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap-bidragsytere</a></figcaption>`;
    plass.appendChild(el);
    st = {id: s.id, el, map: null, spot: s, h, inn: false, synlig: false, t0: performance.now(), merker: null, havPa: false, stralerPa: false};
    for(const b of el.querySelectorAll(".t3d-valg button")) b.addEventListener("click", ()=>{
      const v = b.dataset.v;
      if(v === "straler") velgStraler(!st.stralerPa); else velgHav(v === "hav");
    });
    observer();
  }
  function observer(){
    if(st.obs) st.obs.disconnect();
    // MapLibre (1 MB) lastes først når kartet nærmer seg skjermen; flyturen starter når minst halve kartet synes
    st.obs = new IntersectionObserver((ents)=>{
      if(!st) return;
      for(const e of ents){
        if(e.isIntersecting && !st.map && !st.laster){
          st.laster = true; st.t0 = performance.now();
          window.Kart.loadLib().then(()=>{ if(st && !st.map) lag(); }).catch((err)=> console.error(err));
        }
        st.synlig = e.intersectionRatio >= 0.5;
        if(st.synlig && st.map && st.map.loaded()) vippInn();
      }
    }, {rootMargin: "300px 0px", threshold: [0, 0.5]});
    st.obs.observe(st.el);
  }
  function oppdater(s, h){
    if(!st || st.id !== s.id) return;
    st.h = h; st.spot = s;
    const src = st.map && st.map.getSource("figur");
    if(src) src.setData(figur());
  }
  window.Terreng3d = {har, plassHtml, mount, oppdater, fjern, velgHav, velgStraler, _vippInn: (paNytt)=>{ if(paNytt && st) st.inn = false; vippInn(); }};
})();
