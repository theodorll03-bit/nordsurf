/* Nordsurf: kartlaget og merkene for Utforsk (Tillegg 2, Theodor 15.10.2026; S3 16.10.2026).

   Kartlaget ligger bak et lite grensesnitt (Kart.lag): init, setExtent(ramme), toScreen(lat, lon),
   extent(), drawCoast(), covers(lat, lon). S3 (ROADMAP K del B): MapLibre GL JS 5.24.0
   (docs/vendor/, selvhostet) med land og kyst for hele Norge fra docs/geo/norge-*.pmtiles
   (tools/lag_kartfliser.py, OpenStreetMap, ODbL). MapLibre tegner bare land/hav/kyst - merker,
   klynger, lapper og kort er HTML over kartet som før (ingen tekst i kartstilen, ingen glyph-filer).
   Ingen rotasjon eller tilt; maxBounds rundt Norge, zoom 4-15 (MAX_ZOOM); fargene følger systemtemaet live.

   Theodor 16.10.2026: bakgrunnen er Kartverkets «topograatone» (WMTS, Web Mercator, 256 px, mal fra
   cache.kartverket.no/v1/wmts/1.0.0/WMTSCapabilities.xml), CC BY 4.0, «© Kartverket» alltid synlig. Flisene fra z12
   (Geovekst) kan vises, men ikke lagres - de går aldri via service workeren (sw.js slipper andre domener rett til
   nett), bare vanlig nettleser-cache. Mørk modus: samme raster invertert og uten farge. OSM-kysten (PMTiles) er
   reserven: oversikten ligger alltid under (precachet), detaljflisene slås på bare når Kartverket-flisene feiler
   eller appen er uten nett. OSM-kildemerket vises da, og ellers bare under zoom 7,5 - der er Kartverket-flisene
   gjennomsiktige, og land og kyst kommer fra OSM-oversikten. Vindstrekene og svellkilen med bølgefronter (fra «kart først»,
   commit dac1d4a) ligger som HTML/SVG over kartet; kilen følger valgt spot via map.project.

   B 4.0 «Papir» (steg 5, SPEC §6A): hav i papirfargen, land i blekk (sand i mørketid) og et grunnvannsbånd langs
   kysten, alt fra OSM-flisene til zoom 11. Kartverket-rasteret er detaljkartet fra zoom 11 (se KV_DETALJ_Z).

   Merker: Vinduet-merket (ringSvg) + lapp «NAVN 2», lappen prøver høyre, venstre, over og under - er det ikke
   plass, bare prikken. Klynging: merker nærmere hverandre enn CLUSTER_PX på skjermen slås
   sammen til én sirkel med antall og farge etter beste vurdering; trykk zoomer inn. Bare merker
   i utsnittet tegnes, og klyngene regnes på nytt høyst én gang per bilde (requestAnimationFrame).
   Ren visning: verdi/ord per spot kommer fra utforsk.js.

   Kartet på Hjem (mobil) er docs/js/hjemkart.js, med Kartverkets kyst som statisk fil (designfase 4). */
(function(){
  // GAP: fra midten av merket til lappen (skiva bak ringen er 26 pt); ADV: bredden på ett tegn i Martian Mono 12/800
  const CLUSTER_PX = 48, PH = 28, GAP = 16, ADV = 8.4;
  const BOUNDS = [[1.0, 56.3], [34.0, 72.3]];          // maxBounds: fastlands-Norge med luft
  // flisene dekker mer enn maxBounds (tools/lag_kartfliser.py, ramme -1..36 Ø, 55..73,5 N), så hele det synlige kartet har land
  const COVER = {s: BOUNDS[0][1], w: BOUNDS[0][0], n: BOUNDS[1][1], e: BOUNDS[1][0]};
  // Theodor 16.10: kysten er grov helt inne på en spot. Detaljflisene går til z12 (forenklet til en halv piksel der) -
  // over z12 forstørres de bare, så maks zoom settes dit dataene faktisk har detaljer. Finere kyst rundt spotene: ROADMAP S3.
  // Theodor 16.10: med Kartverkets bakgrunn er det detaljer til z15 (OSM-reserven forstørres bare over z12)
  const MAX_ZOOM = 15;
  const KV_TILES = "https://cache.kartverket.no/v1/wmts/1.0.0/topograatone/default/webmercator/{z}/{y}/{x}.png";
  const KV_ATTR = '<a href="https://www.kartverket.no" target="_blank" rel="noopener">© Kartverket</a>';
  // CC BY 4.0 krever at endringer opplyses: i mørk modus er rasteret invertert og uten farge
  const KV_ATTR_ENDRET = '<a href="https://www.kartverket.no" target="_blank" rel="noopener">© Kartverket (farger endret)</a>';
  const OSM_ATTR = '<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener">© OpenStreetMap-bidragsytere</a>';
  const OVERSIKT_MAX = 7;                                 // norge-oversikt.pmtiles z0-7, norge-detalj.pmtiles z8+
  const merc = (lat)=> Math.log(Math.tan(Math.PI/4 + lat*Math.PI/360));
  const esc = (s)=> String(s).replace(/[&<>"]/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  const reduced = ()=> matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* Vinduet-merket (SPEC §6A, B 4.0 steg 5): ring på 18 pt med 3 pt strek og en åpning på 84° som peker mot midten
     av spotens svellvindu, en papirfarget skive på 26 pt bak og en prikk i midten. Farge: korall fra 4, ellers blekk
     (CSS, --mk-ring). Har spoten flere vinduer, peker åpningen mot det bredeste. Uten vindu: hel ring. */
  function midtVindu(win){
    if(!Array.isArray(win) || !win.length) return null;
    let best = null, bw = -1;
    for(const [a, b] of (Array.isArray(win[0]) ? win : [win])){ const span = (b - a + 360) % 360; if(span > bw){ bw = span; best = (a + span / 2) % 360; } }
    return best;
  }
  const RING_R = 9, ringCache = new Map();
  function ringInner(gap){
    const k = gap==null ? "hel" : gap.toFixed(0);
    let out = ringCache.get(k);
    if(out) return out;
    let bue = `<circle r="${RING_R}" class="ring"/>`;
    if(gap!=null){
      const a1 = (gap + 42) * Math.PI / 180, a2 = (gap - 42) * Math.PI / 180, f = (v)=> v.toFixed(2);
      bue = `<path class="ring" d="M${f(RING_R * Math.sin(a1))} ${f(-RING_R * Math.cos(a1))}A${RING_R} ${RING_R} 0 1 1 ${f(RING_R * Math.sin(a2))} ${f(-RING_R * Math.cos(a2))}"/>`;
    }
    out = `<circle r="13" class="skive"/>${bue}<circle r="2.6" class="kjerne"/>`;
    ringCache.set(k, out);
    return out;
  }
  const ringSvg = (gap)=> `<svg class="vinduet" viewBox="-13 -13 26 26" aria-hidden="true">${ringInner(gap)}</svg>`;
  let root, markersEl, map = null, coast = null, thumbProj = null, attrEl = null, vindEl = null, kileSvg = null;
  let area = {x:0, y:0, w:390, h:600};
  let spots = [], valueOf = ()=>({st:0, word:"", miss:false, aria:""}), onPick = ()=>{}, onCluster = ()=>{}, onMoveEnd = ()=>{};
  let selected = null, rafId = 0;

  function cssVar(name){ return getComputedStyle(document.documentElement).getPropertyValue(name).trim(); }
  // B 4.0 «Papir» (SPEC §6A, steg 5): hav = papiret (--bg), land = --kartland (blekk om dagen, sand i mørketid),
  // og et grunnvannsbånd i --data langs kysten, tegnet som linje under landfyllet
  function colors(){ return {land: cssVar("--kartland") || "#002941", sea: cssVar("--bg") || "#F2EFE8", coast: cssVar("--data") || "#B6DFED"}; }
  // båndet er 6,5 px der kysten er detaljert; smalere på oversikten, der det ellers fyller fjordene
  const BAND = ["interpolate", ["linear"], ["zoom"], 4, 1.5, 7, 4, 9, 6.5];
  const dark = ()=> { const t = document.documentElement.dataset.theme; return t ? t === "dark" : matchMedia("(prefers-color-scheme: dark)").matches; };
  // Kartverket-rasteret: lyst helt uendret (kildemerket «© Kartverket»); mørkt invertert, uten farge og med litt lavere
  // kontrast (et rolig mørkt kart) - da står det «© Kartverket (farger endret)» (CC BY 4.0: endringer skal opplyses)
  const kvPaint = ()=> dark()
    ? {"raster-brightness-min": 1, "raster-brightness-max": 0, "raster-saturation": -1, "raster-contrast": -0.25}
    : {"raster-brightness-min": 0, "raster-brightness-max": 1, "raster-saturation": 0, "raster-contrast": 0};
  // Fra zoom 11 er bakgrunnen Kartverkets egen grunnfarge (sjøen i flisene er hvit; invertert i mørk modus: #FEFEFE blir
  // #212121, målt fra skjermbildet 16.10.2026), så hull mellom flisene ikke blir papirfarget. I reserven er den alltid papiret.
  // B 4.0 steg 5: papirstilen trenger land og kyst som vektor, så OSM-flisene tegner kartet til og med zoom 11.
  // Kartverket-rasteret (grått, kan ikke farges som blekk på papir) er detaljkartet fra zoom 11, der Theodor ville ha
  // finere kyst enn OSM (16.10.2026). Under zoom 11 bes det ikke om en eneste Kartverket-flis.
  const KV_DETALJ_Z = 11, MAX_Z_ALLE = 24;
  const havFarge = (c)=> reserve ? c.sea : ["step", ["zoom"], c.sea, KV_DETALJ_Z, dark() ? "#212121" : "#FEFEFE"];
  // detaljlagene (OSM, z8+) stopper der Kartverket tar over - i reserven går de helt inn
  const DETALJ = ["kjerne-lav", "land-hoy", "kyst-hoy"];
  function style(){
    const c = colors(), abs = (f)=> "pmtiles://" + new URL("geo/" + f, location.href).href;
    return {
      version: 8,
      sources: {
        lav: {type: "vector", url: abs("norge-oversikt.pmtiles")},
        hoy: {type: "vector", url: abs("norge-detalj.pmtiles")},
        kv: {type: "raster", tiles: [KV_TILES], tileSize: 256, minzoom: 0, maxzoom: 18},
      },
      layers: [
        {id: "hav", type: "background", paint: {"background-color": havFarge(c)}},
        // grunnvannsbåndet først: linja langs kysten, og landfyllet over dekker den indre halvdelen
        {id: "kyst-lav", type: "line", source: "lav", "source-layer": "kyst", maxzoom: OVERSIKT_MAX + 1, layout: {"line-join": "round", "line-cap": "round"}, paint: {"line-color": c.coast, "line-width": BAND}},
        {id: "kyst-hoy", type: "line", source: "hoy", "source-layer": "kyst", minzoom: OVERSIKT_MAX + 1, maxzoom: KV_DETALJ_Z, layout: {"line-join": "round", "line-cap": "round"}, paint: {"line-color": c.coast, "line-width": BAND}},
        // oversikten (precachet) til og med z7. Fra z8: detaljflisene finnes bare der det er kyst innen 1 km; inne på land
        // fyller oversiktens «kjerne» (landet krympet 600 m innover, tools/lag_kartfliser.py) - den når aldri ut i sjøen.
        {id: "land-lav", type: "fill", source: "lav", "source-layer": "land", maxzoom: OVERSIKT_MAX + 1, paint: {"fill-color": c.land}},
        {id: "kjerne-lav", type: "fill", source: "lav", "source-layer": "kjerne", minzoom: OVERSIKT_MAX + 1, maxzoom: KV_DETALJ_Z, paint: {"fill-color": c.land}},
        {id: "land-hoy", type: "fill", source: "hoy", "source-layer": "land", minzoom: OVERSIKT_MAX + 1, maxzoom: KV_DETALJ_Z, paint: {"fill-color": c.land}},
        // Kartverket fra zoom 11 over alt; feiler flisene (reserven), går OSM-lagene videre innover under
        {id: "kartverket", type: "raster", source: "kv", minzoom: KV_DETALJ_Z, paint: {...kvPaint(), "raster-fade-duration": 0}},
      ],
    };
  }
  /* ---------- reserve: OSM når Kartverket feiler eller uten nett ---------- */
  let kvFeil = 0, kvOk = 0, reserve = null;
  function setReserve(on){
    if(!map || reserve === on) return;
    reserve = on;
    // detaljflisene (range fra 33 MB-fila) innover fra zoom 11 bare når reserven faktisk vises
    for(const id of DETALJ) if(map.getLayer(id)) map.setLayerZoomRange(id, OVERSIKT_MAX + 1, on ? MAX_Z_ALLE : KV_DETALJ_Z);
    root.dataset.kartkilde = on ? "osm" : "kartverket";
    merk();
    if(map.getLayer("hav")) map.setPaintProperty("hav", "background-color", havFarge(colors()));
  }
  // kildemerket: «© Kartverket» alltid; OSM-merket når OSM-data faktisk vises - i reserven, og under zoom 11 der
  // land og kyst kommer fra OSM (ODbL krever kreditering da)
  function merk(){
    if(!attrEl || !map) return;
    const osm = reserve || map.getZoom() < KV_DETALJ_Z, endret = dark();
    if(attrEl.dataset.osm === String(osm) && attrEl.dataset.endret === String(endret)) return;
    attrEl.dataset.osm = String(osm); attrEl.dataset.endret = String(endret);
    attrEl.innerHTML = (endret ? KV_ATTR_ENDRET : KV_ATTR) + (osm ? " · " + OSM_ATTR : "");
  }
  // kildemerket skal alltid synes: på mobil ligger kortet for valgt spot (.kartkort, z-index 7) der merket står -
  // da flyttes merket rett over kortet. På PC ligger kortet under kartet, og merket blir stående.
  function kildePlass(){
    if(!attrEl || !root) return;
    attrEl.style.bottom = "";
    const kort = document.getElementById("kartKort");
    if(!kort || kort.hidden) return;
    const k = kort.getBoundingClientRect(), a = attrEl.getBoundingClientRect();
    if(!k.width || !k.height || !(a.left < k.right && a.right > k.left && a.top < k.bottom && a.bottom > k.top)) return;
    attrEl.style.bottom = Math.round(root.getBoundingClientRect().bottom - k.top + 6) + "px";
  }
  function vurderReserve(){
    // offline, eller flere feilede enn lastede Kartverket-fliser i det siste → OSM
    setReserve(!navigator.onLine || (kvFeil > 0 && kvFeil >= kvOk));
  }
  function applyColors(){
    if(!map) return;
    merk();   // «(farger endret)» følger temaet
    // isStyleLoaded() er usann mens fliser lastes - prøv igjen når kartet er ferdig, ellers blir et temabytte borte
    if(!map.isStyleLoaded()){ map.once("idle", applyColors); return; }
    const c = colors();
    for(const [k, v] of Object.entries(kvPaint())) map.setPaintProperty("kartverket", k, v);
    map.setPaintProperty("hav", "background-color", havFarge(c));
    for(const id of ["land-lav", "kjerne-lav", "land-hoy"]) map.setPaintProperty(id, "fill-color", c.land);
    for(const id of ["kyst-lav", "kyst-hoy"]) map.setPaintProperty(id, "line-color", c.coast);
    schedule();   // merkene leser fargene fra CSS, men kildemerket og lappene tegnes på nytt med riktig tema
  }
  // MapLibre (1 MB) og PMTiles lastes først når Utforsk åpnes - Hjem skal ikke vente på dem
  const LIB = ["vendor/maplibre-gl-5.24.0.js", "vendor/pmtiles-4.5.0.js"], LIB_CSS = "vendor/maplibre-gl-5.24.0.css";
  let libP = null;
  function loadLib(){
    if(window.maplibregl && window.pmtiles) return Promise.resolve();
    if(libP) return libP;
    // Kartverket-flisene: åpne forbindelsen (DNS + TLS) mens MapLibre lastes, så de første flisene kommer raskere
    if(!document.querySelector('link[rel="preconnect"][href="https://cache.kartverket.no"]')){ const pc = document.createElement("link"); pc.rel = "preconnect"; pc.href = "https://cache.kartverket.no"; pc.crossOrigin = "anonymous"; document.head.appendChild(pc); }
    if(!document.querySelector(`link[href="${LIB_CSS}"]`)){ const l = document.createElement("link"); l.rel = "stylesheet"; l.href = LIB_CSS; document.head.appendChild(l); }
    const one = (src)=> new Promise((ok, fail)=>{ const sc = document.createElement("script"); sc.src = src; sc.onload = ok; sc.onerror = ()=> fail(new Error("kunne ikke laste " + src)); document.head.appendChild(sc); });
    libP = Promise.all(LIB.map(one)).catch(e=>{ libP = null; throw e; });
    return libP;
  }
  function setCoast(c){
    coast = c;
    if(!coast) return;
    const [w0, s0, e0, n0] = coast.bbox, mN = merc(n0), mS = merc(s0);
    thumbProj = { x: (lon)=> (lon - w0) / (e0 - w0) * coast.vw, y: (lat)=> (mN - merc(lat)) / (mN - mS) * coast.vh, bbox: coast.bbox };
  }
  function schedule(){ if(!rafId) rafId = requestAnimationFrame(()=>{ rafId = 0; draw(); }); }
  /* Under dra og zoom (Theodor 09.12.2026: «de hakker»): før ble alle merkene bygd på nytt med innerHTML i neste
     requestAnimationFrame, altså ett bilde etter kartet og med ny tegning av hver lapp. Nå flyttes merkene og klyngene
     som står (bare transform, samme elementer) i samme bilde som kartet. draw() tegner et halvt utsnitt ekstra rundt
     kanten (MARG), skjult i ro (.utenfor), så spots glir inn i stedet for å dukke opp når kartet stopper. Klyngene og
     lappene regnes på nytt når kartet stopper, når zoomen har endret seg et halvt nivå (ZOOM_STEG), og når utsnittet har
     flyttet seg nesten en hel marg. */
  const MARG = 0.6, ZOOM_STEG = 0.5;   // 0,6: rask zoom ut og panorering samtidig (0,4 bredde + 1,41x) holder seg innenfor margen (feiljegeren)
  let tegnet = null;   // kameraet ved siste draw(): {zoom, anker (lnglat), ax, ay}
  function flytt(){
    if(!markersEl || !map) return;
    for(const el of markersEl.children){
      if(!el._ll) continue;
      const p = map.project(el._ll);
      el.style.transform = `translate3d(${(p.x-22).toFixed(1)}px,${(p.y-22).toFixed(1)}px,0)`;
    }
    if(!tegnet) return;
    const a = map.project(tegnet.anker);
    if(Math.abs(map.getZoom() - tegnet.zoom) >= ZOOM_STEG || Math.abs(a.x - tegnet.ax) > area.w * MARG * 0.8 || Math.abs(a.y - tegnet.ay) > area.h * MARG * 0.8) schedule();
  }
  // klipper merkelaget til utsnittet (med 8 px luft, avstanden til brikkene), så merker i margen ikke tegnes oppå
  // brikkene mens de glir inn - i ro står det ingen merker der (som før)
  function klipp(){
    if(!markersEl) return;
    const W = root.clientWidth || area.w, Hh = root.clientHeight || area.h;
    const t = area.y - 8, l = area.x - 8, b = Hh - (area.y + area.h) - 8, r = W - (area.x + area.w) - 8;
    markersEl.style.clipPath = `inset(${t.toFixed(0)}px ${r.toFixed(0)}px ${b.toFixed(0)}px ${l.toFixed(0)}px)`;
  }

  /* ---------- kartlaget (grensesnittet S3 byttet ut) ---------- */
  const Lag = {
    init(el, coastJson){
      root = el; if(coastJson) setCoast(coastJson);
      root.innerHTML = `<div class="ml-kart" id="mlKart" aria-hidden="true"></div>
        <div class="vindlag" id="vindLag" aria-hidden="true"><svg id="vindSvg"></svg></div>
        <svg class="kilelag" id="kileLag" aria-hidden="true"><g id="kileG"></g></svg>
        <div class="markers" id="markersLayer"></div>
        <div class="kartkilde" id="kartKilde" data-kart-hinder>${dark() ? KV_ATTR_ENDRET : KV_ATTR}</div>`;
      markersEl = root.querySelector("#markersLayer");
      attrEl = root.querySelector("#kartKilde"); vindEl = root.querySelector("#vindLag"); kileSvg = root.querySelector("#kileLag");
      lagVind();
      bevegelse();
      if(!window.maplibregl || !window.pmtiles){ console.error("MapLibre/PMTiles mangler"); return; }
      if(!window.__nsPm){ window.__nsPm = new pmtiles.Protocol(); maplibregl.addProtocol("pmtiles", window.__nsPm.tile); }   // delt med terreng3d.js (spotsiden)
      const tGl = performance.now();
      map = new maplibregl.Map({
        container: root.querySelector("#mlKart"), style: style(), bounds: [[4, 57.5], [31.5, 71.3]],
        maxBounds: BOUNDS, minZoom: 4, maxZoom: MAX_ZOOM, maxPitch: 0, pitchWithRotate: false, dragRotate: false, touchPitch: false,
        renderWorldCopies: false, attributionControl: false, fadeDuration: 0, keyboard: true,
      });
      map.on("error", (e)=>{ if(e && e.sourceId === "kv"){ kvFeil++; vurderReserve(); } });
      map.on("sourcedata", (e)=>{ if(e.sourceId === "kv" && e.tile && e.tile.state === "loaded"){ kvOk++; if(reserve) vurderReserve(); } });
      window.addEventListener("online", vurderReserve); window.addEventListener("offline", vurderReserve);
      window.__kartOppsettMs = performance.now() - tGl;   // WebGL-kontekst og shadere (testene skiller dette ut)
      map.touchZoomRotate.disableRotation();
      map.keyboard.disableRotation();
      // Theodor 09.12.2026: «Spotsene glir ikke noe pent når man flytter på kartet. De hakker.» move kommer fra MapLibres
      // egen tegning, så merkene flyttes her, i samme bilde som kartet (flytt). Klyngene og lappene regnes på nytt når
      // kartet stopper - synkront, så merker som gled inn ikke blinker et bilde før de tegnes som synlige.
      map.on("move", ()=>{ flytt(); plasserKile(); });
      map.on("movestart", ()=> setStill(true));
      map.on("moveend", ()=>{ draw(); setStill(false); merk(); onMoveEnd(); });
      map.on("resize", schedule);
      map.on("load", ()=>{ applyColors(); reserve = null; vurderReserve(); schedule(); });
      const mq = matchMedia("(prefers-color-scheme: dark)");
      (mq.addEventListener ? mq.addEventListener("change", applyColors) : mq.addListener(applyColors));
      new MutationObserver(applyColors).observe(document.documentElement, {attributes: true, attributeFilter: ["data-theme"]});
      window.__kart = map;   // testene leser kameraet herfra
    },
    covers(lat, lon){ return lat >= COVER.s && lat <= COVER.n && lon >= COVER.w && lon <= COVER.e; },
    // ramme [latMin, lonMin, latMax, lonMax] -> utsnitt som fyller det synlige området (med kant)
    setExtent(ext, animate){
      if(!map) return;
      const W = root.clientWidth || 390, Hh = root.clientHeight || 600, pad = Math.min(60, area.w * 0.08);
      // ekstra luft nederst til kildemerket (© Kartverket), så ingen spot havner under det
      const attr = root.querySelector("#kartKilde"), aH = attr ? attr.getBoundingClientRect().height + 8 : 30;
      const padding = {top: area.y + pad, bottom: Math.max(pad, Hh - (area.y + area.h) + pad) + aH, left: area.x + pad, right: Math.max(pad, W - (area.x + area.w) + pad)};
      map.fitBounds([[ext[1], ext[0]], [ext[3], ext[2]]], {padding, duration: animate && !reduced() ? 700 : 0, maxZoom: MAX_ZOOM});
    },
    toScreen(lat, lon){ if(!map) return {x: -1e4, y: -1e4}; const p = map.project([lon, lat]); return {x: p.x, y: p.y}; },
    extent(){ if(!map) return null; const b = map.getBounds(); return [b.getSouth(), b.getWest(), b.getNorth(), b.getEast()]; },
    resize(){ if(map) map.resize(); },
    zoomIn(lat, lon){ if(map) map.easeTo({center: [lon, lat], zoom: Math.min(MAX_ZOOM, map.getZoom() + 2), duration: reduced() ? 0 : 500}); },
    drawCoast(){ /* MapLibre tegner kysten selv (flisene) */ },
  };

  /* ---------- vind: faste streker, retning/fart via CSS (fra «kart først», dac1d4a) ---------- */
  function lagVind(){
    // Fast, gjentakbart mønster i et stort lag som roteres mot vindretningen. Strekene animeres bare med CSS
    // (translateX i det roterte rommet) - ingen JS per bilde. Vinden er ikke knyttet til et kartpunkt, så laget
    // følger ikke panorering.
    let seed = 11; const rnd = ()=>{ seed = (seed*9301 + 49297) % 233280; return seed/233280; };
    const n = 150, W = 2000, H = 2000;
    let out = "";
    for(let i=0;i<n;i++){
      const len = 16 + rnd()*36, x = rnd()*(W-60), y = rnd()*H;
      const w = 0.8 + rnd()*1.2, a = (0.18 + rnd()*0.34).toFixed(2);
      // B4 steg 6: hver strek er en avrundet stav i vindfargen med en glorie i bakgrunnsfargen (stroke under fyllet),
      // så den synes både over havet (papir) og over land (blekk om dagen, sand i mørketid) - ett element per strek som før
      out += `<rect x="${x.toFixed(0)}" y="${(y - w / 2).toFixed(1)}" width="${len.toFixed(0)}" height="${w.toFixed(2)}" rx="${(w / 2).toFixed(2)}" style="fill-opacity:${a};stroke-opacity:${a};animation-delay:-${(rnd()*6).toFixed(2)}s;animation-duration:calc(var(--wd) * ${(0.7+rnd()*0.7).toFixed(2)})"/>`;
    }
    const svg = vindEl.querySelector("svg");
    svg.setAttribute("width", W); svg.setAttribute("height", H);
    svg.innerHTML = out;
  }
  let vindVinkel = null;   // akkumulert vinkel, så overgangen alltid tar korteste vei (ingen nesten-hel runde ved 0/360)
  function setWind(h, spotId){
    if(!vindEl) return;
    vindEl.dataset.spot = h && spotId ? spotId : "";   // hvilken spots vind som vises (testene leser den)
    const ws = h && h.wind_speed!=null ? h.wind_speed : null;
    const wd = h && h.wind_dir!=null ? h.wind_dir : null;
    if(ws==null || wd==null){ vindEl.style.opacity = "0"; vindEl.dataset.retning = ""; return; }   // ukjent vind: ingen streker
    const travel = (wd + 180) % 360;                       // «fra» → dit vinden går (strekene peker dit)
    const target = travel - 90;                            // strekene er tegnet vannrett mot øst
    if(vindVinkel==null) vindVinkel = target;
    else { const d = ((target - vindVinkel) % 360 + 540) % 360 - 180; vindVinkel += d; }
    const dur = Math.max(1.1, Math.min(6, 5.6 - ws*0.42)); // fart etter styrke
    const op = ws < 0.6 ? 0.18 : Math.min(0.95, 0.35 + ws*0.06);
    vindEl.style.setProperty("--wd", dur.toFixed(2)+"s");
    vindEl.style.opacity = op.toFixed(2);
    vindEl.style.transform = `rotate(${vindVinkel.toFixed(1)}deg)`;
    vindEl.dataset.retning = String(Math.round(travel));   // testene leser retningen vinden går
  }

  /* ---------- svellkilen ved valgt spot (fra «kart først», dac1d4a) ---------- */
  // Samme regel og tekst som spotsiden: app.js vinduStatus (også Spot.vinduTekst) - utenfor vinduet er
  // «Utenfor vinduet» uansett directness, i vinduet gir directness innenfor/kanten/skjermet. Mangler
  // retningen eller treffgraden, er klassen «ukjent»: ingen fronter og ingen bom-strek (aldri en verdi).
  function hitClass(h, spot){
    const v = vinduStatus(h, spot);
    return v ? v.klasse : "ukjent";
  }
  function kileAria(h, spot){
    const v = vinduStatus(h, spot);
    if(!v) return "svellretning ukjent";
    return v.klasse === "ukjent" ? `Svell: ${v.txt.toLowerCase()}, treffgrad ukjent` : `Svell: ${v.txt.toLowerCase()}`;
  }
  const R0 = 64;   // kilens radius i SVG-enheter; skaleres med zoomen i plasserKile()
  function pt(bearing, r){ const a = bearing*Math.PI/180; return [r*Math.sin(a), -r*Math.cos(a)]; }
  const segs = (win)=> Array.isArray(win[0]) ? win : [win];
  function kileSti(win, r){
    return segs(win).map(([a, b])=>{
      const span = (b - a + 360) % 360, p1 = pt(a, r), p2 = pt(b, r);
      return `M0,0L${p1[0].toFixed(1)},${p1[1].toFixed(1)}A${r},${r} 0 ${span>180?1:0} 1 ${p2[0].toFixed(1)},${p2[1].toFixed(1)}Z`;
    }).join("");
  }
  let kile = null;   // {lat, lon, id}
  function setWedge(spot, h){
    const g = kileSvg && kileSvg.querySelector("#kileG"); if(!g) return;
    const win = visVindu(spot);
    if(!spot || !win || !h || !spot.spot){ kile = null; g.innerHTML = ""; g.removeAttribute("data-spot"); return; }
    const st = Math.min(5, h.stars||0), cls = hitClass(h, spot);
    // periode mangler: fronter tegnes likevel bare når retning og treff er kjent - farten er da en nøytral 10 s
    // (bare animasjonstempo, ingen tallverdi vises)
    const per = h.period!=null ? h.period : 10;
    const dur = Math.max(1.8, Math.min(4.4, per*0.26));        // bølgefrontenes fart etter perioden
    // fronter: 4 ved treff, 3 stiplede i kanten, 2 svake stiplede når bare en del når inn (skjermet i vinduet,
    // eller utenfor vinduet men bekreftet ved spoten), bom-strek utenfor vinduet, ingenting når treffet er ukjent
    const n = {hit: 4, edge: 3, skjermet: 2, bekreftet: 2}[cls] || 0;
    let fronter = "";
    for(let i=0;i<n;i++) fronter += `<path class="arc ${cls}" d="M-17,-60 Q0,-66 17,-60" style="animation-duration:${dur.toFixed(2)}s;animation-delay:-${(dur*i/4).toFixed(2)}s"/>`;
    if(cls === "miss") fronter = `<line class="arc-miss" x1="0" y1="-64" x2="0" y2="-8"/>`;
    g.setAttribute("class", `kile ${cls}`);
    // farge etter stjernene (minst 1) som merkene, ellers vindusfargen; bom og ukjent alltid vindusfargen
    g.setAttribute("style", `--kc:${st >= 1 && cls !== "miss" && cls !== "ukjent" ? `var(--r${st})` : "var(--window)"}`);
    g.setAttribute("aria-label", kileAria(h, spot));
    g.dataset.spot = spot.id; g.dataset.treff = cls;
    g.innerHTML = `<g class="kile-skala"><path class="kile-fyll" d="${kileSti(win, R0)}"/><circle r="1.6" class="kile-c"/>
      ${fronter ? `<g transform="rotate(${h.dir_offshore})">${fronter}</g>` : ""}</g>`;
    kile = {lat: spot.spot.lat, lon: spot.spot.lon, id: spot.id};
    plasserKile();
  }
  function plasserKile(){
    const g = kileSvg && kileSvg.querySelector("#kileG");
    if(!g || !kile || !map) return;
    const p = map.project([kile.lon, kile.lat]);
    // størrelse følger zoomen (dobbel størrelse per to zoomnivåer), innenfor rimelige grenser
    const sk = Math.max(0.7, Math.min(2.6, Math.pow(2, (map.getZoom() - 9) / 2)));
    g.setAttribute("transform", `translate(${p.x.toFixed(1)} ${p.y.toFixed(1)}) scale(${sk.toFixed(3)})`);
  }
  function bevegelse(){
    // animasjonene står stille når fanen er skjult (visibilitychange) og mens kartet dras/zoomes (målt:
    // se test_kart_browser - ingen bølger/strek-animasjon under bevegelse sparer bilder på svake telefoner)
    const sett = ()=> root.classList.toggle("skjult-fane", document.hidden);
    document.addEventListener("visibilitychange", sett); sett();
  }
  function setStill(on){ if(root) root.classList.toggle("beveger", !!on); }

  /* ---------- merker og klynger ---------- */
  function init(el, coastJson, list, o){
    Lag.init(el, coastJson);
    spots = list.map(s=>({s, id: s.id, name: s.name, lat: s.spot && s.spot.lat, lon: s.spot && s.spot.lon, gap: midtVindu(visVindu(s))}))
      .map(p=>({...p, offMap: !(p.lat!=null && p.lon!=null && Lag.covers(p.lat, p.lon))}));
    valueOf = o.valueOf || valueOf; onPick = o.onPick || onPick; onCluster = o.onCluster || onCluster; onMoveEnd = o.onMoveEnd || onMoveEnd;
  }
  function setArea(a){ area = a; Lag.resize(); }
  function setSelected(id){ selected = id; draw(); }
  const offMapSpots = ()=> spots.filter(p=>p.offMap);
  const screenOf = (id)=>{ const p = spots.find(x=>x.id===id); return p && !p.offMap ? Lag.toScreen(p.lat, p.lon) : null; };
  function clusters(){
    // greedy klynging som før (merker innenfor CLUSTER_PX slås sammen), men med et rutenett av
    // CLUSTER_PX-celler så hver ny prikk bare sjekker klyngene i nabocellene (500 spots: O(n)).
    // Merkene i utsnittet klynges først og alene, som før; merkene i margen (MARG, skjult i ro) etterpå og bare med
    // hverandre, så en spot rett utenfor kanten aldri drar en synlig spot inn i en skjult klynge.
    const inside = [], margin = [];
    const x0 = area.x + 10, x1 = area.x + area.w - 10, y0 = area.y + 10, y1 = area.y + area.h - 10;
    const mw = area.w * MARG, mh = area.h * MARG;
    for(const p of spots){
      if(p.offMap) continue;
      const sc = Lag.toScreen(p.lat, p.lon);
      const inne = !(sc.x < x0 || sc.x > x1 || sc.y < y0 || sc.y > y1);
      if(!inne && (sc.x < x0 - mw || sc.x > x1 + mw || sc.y < y0 - mh || sc.y > y1 + mh)) continue;
      (inne ? inside : margin).push({p, x: sc.x, y: sc.y, v: valueOf(p)});
    }
    const groups = [];
    const key = (cx, cy)=> cx * 100003 + cy;
    for(const [list, utenfor] of [[inside, false], [margin, true]]){
      const grid = new Map();
      for(const m of list){
        const cx = Math.floor(m.x / CLUSTER_PX), cy = Math.floor(m.y / CLUSTER_PX);
        let g = null;
        for(let dx = -1; dx <= 1 && !g; dx++) for(let dy = -1; dy <= 1 && !g; dy++){
          const l = grid.get(key(cx + dx, cy + dy));
          if(l) g = l.find(g=> Math.hypot(g.x - m.x, g.y - m.y) < CLUSTER_PX) || null;
        }
        if(g){ g.members.push(m); g.sx += m.x; g.sy += m.y; g.x = g.sx / g.members.length; g.y = g.sy / g.members.length; }
        else { g = {x: m.x, y: m.y, sx: m.x, sy: m.y, members: [m], utenfor}; groups.push(g); const k = key(cx, cy); if(!grid.has(k)) grid.set(k, []); grid.get(k).push(g); }
      }
    }
    return groups;
  }
  const OVERLAY_SEL = ".maplibregl-ctrl-attrib, .maplibregl-ctrl, #viewUtforsk button, #viewUtforsk a, #viewUtforsk [data-kart-hinder], #kartKilde";
  function overlays(){
    // boksene (i markørlagets koordinater, med 4 px luft) til alt som ligger over kartet og ikke er merker/klynger
    const base = markersEl.getBoundingClientRect(), out = [];
    for(const e of document.querySelectorAll(OVERLAY_SEL)){
      if(markersEl.contains(e)) continue;
      const r = e.getBoundingClientRect();
      if(!r.width || !r.height || r.right <= base.left || r.left >= base.right || r.bottom <= base.top || r.top >= base.bottom) continue;
      out.push({x: r.left - base.left - 4, y: r.top - base.top - 4, w: r.width + 8, h: r.height + 8});
    }
    return out;
  }
  const sider = new Map();   // id -> siden lappen sto på sist: prøves først, så lappene ikke bytter side når kartet stopper
  function draw(){
    if(!markersEl) return;
    if(rafId){ cancelAnimationFrame(rafId); rafId = 0; }   // moveend tegner synkront: en ventende tegning er da gammel
    const t0 = performance.now();
    klipp();
    kildePlass();   // før overlays(): lappene skal holde seg unna merket der det faktisk står
    const groups = clusters();
    const html = [], lls = [];   // lls: hvor hvert element står på kartet (lnglat), i samme rekkefølge - flytt() leser dem
    const placed = [];   // lapper plassert, til kollisjonssjekk
    // hindre for lappene: merkene (skiva 26 px) og klyngeringer (30 px, med antallet 36 x 35), og det som ligger over kartet - kildemerket,
    // tids- og regionbrikkene og andre knapper (Theodor 16.10: kildemerket kolliderte med Farstadsanden-lappen på PC)
    // Merker i margen (skjult i ro) stenger ikke for synlige lapper - de ble ikke tegnet før heller. Klyngeringer i margen gjør
    // det, fordi de er store og står oppå lappen når de glir inn (feiljegeren 09.12.2026). Lappene i margen holder seg unna alt.
    const dots = groups.map(g=> ({utenfor: g.utenfor && g.members.length === 1, ...(g.members.length > 1 ? {x: g.x - 15, y: g.y - 15, w: 36, h: 35} : {x: g.x - 13, y: g.y - 13, w: 26, h: 26})}));   // klyngen: ringen og indeksen nede til høyre (S62)
    dots.push(...overlays());
    const over = (r, q)=> r.x < q.x+q.w && r.x+r.w > q.x && r.y < q.y+q.h && r.y+r.h > q.y;
    const hit = (r, inne)=> placed.some(q=> over(r, q)) || dots.some(q=> !(inne && q.utenfor) && over(r, q));
    // synlige før margen (MARG), så valgt (beholder lappen), så høyest tall
    const order = groups.map((g, i)=>({g, i})).sort((a, b)=> (a.g.utenfor ? 1 : 0) - (b.g.utenfor ? 1 : 0) || (b.g.members.some(m=>m.p.id===selected) ? 1 : 0) - (a.g.members.some(m=>m.p.id===selected) ? 1 : 0) || Math.max(...b.g.members.map(m=>m.v.srt!=null ? m.v.srt : m.v.st||0)) - Math.max(...a.g.members.map(m=>m.v.srt!=null ? m.v.srt : m.v.st||0)));   // srt: modellens tall i en mørk time (utforsk.js)
    for(const {g} of order){
      if(g.members.length > 1){
        // ved likhet foretrekkes et medlem som ikke er forbudt (aria-teksten «beste …»); fargen er uansett beste st
        const best = g.members.reduce((a, b)=> (b.v.st||0) > (a.v.st||0) || ((b.v.st||0) === (a.v.st||0) && a.v.forbud && !b.v.forbud) ? b : a);
        const ids = g.members.map(m=>m.p.id).join(",");
        // S62 (Theodor 09.12.2026): ringen viser det beste tallet i klyngen, som tallene på merkene, og antallet står som
        // liten indeks nede til høyre. Har ingen i klyngen tall (mørkt, mangler, forbud), er ringen tom - aldri en 0 som
        // ser ut som et poeng.
        const medTall = g.members.filter(m=> !m.v.rute), tall = medTall.length ? String(Math.min(5, Math.max(...medTall.map(m=> m.v.st || 0)))) : "";
        // klyngens midtpunkt er snittet av merkene på skjermen: uten rotasjon er det samme punkt på kartet ved all panorering og zoom
        lls.push(map ? map.unproject([g.x, g.y]) : null);
        html.push(`<button type="button" class="klynge r-${Math.min(5, best.v.st||0)}${tall ? "" : " uten-tall"}${g.utenfor ? " utenfor" : ""}" style="transform:translate3d(${(g.x-22).toFixed(1)}px,${(g.y-22).toFixed(1)}px,0)" data-ids="${esc(ids)}" data-n="${g.members.length}"${g.utenfor ? ' tabindex="-1" aria-hidden="true"' : ""} aria-label="${esc(`${g.members.length} spots, beste ${best.v.word || "–"}. Zoom inn`)}"><span class="ring"><b>${tall}</b></span><span class="ant" aria-hidden="true">${g.members.length}</span></button>`);
        continue;
      }
      const m = g.members[0], sel = m.p.id===selected;
      const tall = m.v.rute ? "" : String(Math.min(5, m.v.st||0));   // tallet 0-5 foran ordet; tom når ruta ville vært tom (mangler, mørkt, forbud)
      // lappen er «NAVN 2» (SPEC §6A); uten tall står ordet («Mørkt», «–», forbudet) i stedet for tallet
      const txt = `${m.p.name} ${tall || (m.v.miss ? "–" : (m.v.word || ""))}`.replace(/\s+/g, " ").trim();
      const w = 10 + txt.length * ADV;
      const cands = [["right", m.x + GAP, m.y - PH/2], ["left", m.x - GAP - w, m.y - PH/2], ["over", m.x - w/2, m.y - GAP - PH - 2], ["under", m.x - w/2, m.y + GAP + 2]];
      const forr = sider.get(m.p.id), fi = forr ? cands.findIndex(c=> c[0]===forr) : -1;
      if(fi > 0) cands.unshift(cands.splice(fi, 1)[0]);
      let pos = null;
      for(const [side, x, y] of cands){
        const r = {x, y, w, h: PH};
        // i margen (skjult i ro) kan lappen stå hvor som helst utenfor andre lapper og merker - den glir inn med merket
        if(!g.utenfor && (x < area.x + 4 || x + w > area.x + area.w - 4 || y < area.y + 2 || y + PH > area.y + area.h - 2)) continue;
        if(hit(r, !g.utenfor)) continue;
        pos = {side, r}; break;
      }
      if(pos) sider.set(m.p.id, pos.side);
      if(!pos && sel && !g.utenfor) pos = {side: "right", r: {x: Math.max(area.x + 4, Math.min(area.x + area.w - 4 - w, m.x + GAP)), y: m.y - PH/2, w, h: PH}};
      if(pos) placed.push(pos.r);
      lls.push([m.p.lon, m.p.lat]);
      html.push(`<button type="button" class="mk r-${Math.min(5, m.v.st||0)}${m.v.miss ? " miss" : ""}${sel ? " sel" : ""}${pos ? "" : " bare"}${g.utenfor ? " utenfor" : ""}" style="transform:translate3d(${(m.x-22).toFixed(1)}px,${(m.y-22).toFixed(1)}px,0)" data-id="${esc(m.p.id)}"${g.utenfor ? ' tabindex="-1" aria-hidden="true"' : ""} aria-label="${esc(m.v.aria || m.p.name)}" aria-pressed="${sel}">
        <span class="mk-dot">${ringSvg(m.p.gap)}</span>${pos ? `<span class="mk-pill" style="left:${(pos.r.x - (m.x-22)).toFixed(1)}px;top:${(pos.r.y - (m.y-22)).toFixed(1)}px"><span class="nm">${esc(m.p.name)}</span>${tall ? `<span class="mk-tall">${tall}</span>` : ""}<span class="ord">${esc(m.v.miss ? "–" : (m.v.word || ""))}</span></span>` : ""}</button>`);
    }
    markersEl.innerHTML = html.join("");
    [...markersEl.children].forEach((el, i)=>{ el._ll = lls[i]; });
    if(map){ const ax = area.x + area.w / 2, ay = area.y + area.h / 2; tegnet = {zoom: map.getZoom(), anker: map.unproject([ax, ay]), ax, ay}; }
    markersEl.querySelectorAll(".mk").forEach(b=> b.onclick = ()=> onPick(b.dataset.id));
    markersEl.querySelectorAll(".klynge").forEach(b=> b.onclick = ()=> onCluster(b.dataset.ids.split(",")));
    markersEl.dataset.clusters = String(groups.filter(g=>g.members.length > 1 && !g.utenfor).length);   // de synlige
    markersEl.dataset.ms = (performance.now() - t0).toFixed(1);   // testene måler klyngetiden her
  }
  function extentOf(ids){
    const pts = spots.filter(p=> ids.includes(p.id) && !p.offMap);
    if(!pts.length) return null;
    const la = pts.map(p=>p.lat), lo = pts.map(p=>p.lon);
    const dl = Math.max(0.03, (Math.max(...la) - Math.min(...la)) * 0.6), dn = Math.max(0.08, (Math.max(...lo) - Math.min(...lo)) * 0.6);
    return [Math.min(...la) - dl, Math.min(...lo) - dn, Math.max(...la) + dl, Math.max(...lo) + dn];
  }
  // åpnes appen rett på Utforsk, lastes MapLibre parallelt med varseldataene i stedet for etter dem
  if(/^#utforsk/.test(location.hash)) loadLib().catch(()=>{});
  window.addEventListener("hashchange", ()=>{ if(/^#utforsk/.test(location.hash)) loadLib().catch(()=>{}); });
  window.Kart = { lag: Lag, init, loadLib, setCoast, setArea, setExtent: (e, a)=> Lag.setExtent(e, a), setSelected, redraw: ()=> draw(), offMapSpots, screenOf, extentOf, covers: (la, lo)=> Lag.covers(la, lo),
    setWind, setWedge, hitClass, ringSvg, midtVindu, sentrum: ()=> map ? map.getCenter() : null, zoom: ()=> map ? map.getZoom() : null };
})();
