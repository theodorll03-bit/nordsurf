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
      dybde: {maalt: {fra: 2007, til: 2007},
        bw: [{t: "idag", ll: [13.575278, 68.270164], m: 250, d: 4}, {t: "mulig", ll: [13.565367, 68.271871], m: 700, d: 11}],
        merker: [{d: 5, ll: [13.56899, 68.2691]}, {d: 10, ll: [13.56179, 68.26903]}, {d: 20, ll: [13.5404, 68.26881]}]},
      // havet ut til åpent hav (tools/lag_havdybde.py, 15.12.2026; EMODnet-dekningen emodnet__mean er DTM 2024 ifølge metadataene cf51df64): EMODnet og Kartverkets 50 m-rutenett som ett bilde i Web Mercator,
      // og strålene fra strålefølgingen (14 s fra 225°, hver 15. stråle). Lastes først når «Havet» eller «Strålene» velges.
      hav: {bounds: [8.5, 67.0, 16.5, 69.7], straler: "straler_14s_225.geojson", fra: 225}},
    // De andre Lofoten-spotene (S4, 24.12.2026, PROTOTYPE): egne fliser fra tools/lag_terreng.py og tools/lag_dybde.py
    // (Sjøkart - Dybdedata hentet ±3,5 km rundt hver spot, privat/dybde/lofoten/KILDER.md). Unstad Left/Right og
    // Søppelplassen ligger under 1 km fra Unstad og bruker Unstads fliser (mappe). Havet (EMODnet og 50 m-rutenettet)
    // er ett bilde for hele Lofoten og deles; strålene finnes bare for Unstadbukta.
    "unstad-left": {mappe: "unstad", bounds: [12.956, 68.0389, 14.1937, 68.4975], fin: [13.407, 68.2049, 13.7536, 68.3333], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.568434, 68.273657], m: 710, d: 10}], merker: [{d: 5, ll: [13.56504, 68.26784]}, {d: 10, ll: [13.55432, 68.26774]}, {d: 20, ll: [13.54038, 68.2676]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7], straler: "straler_14s_225.geojson", fra: 225}},
    "unstad-right": {mappe: "unstad", bounds: [12.956, 68.0389, 14.1937, 68.4975], fin: [13.407, 68.2049, 13.7536, 68.3333], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.562945, 68.270129], m: 700, d: 10}], merker: [{d: 5, ll: [13.57336, 68.27336]}, {d: 10, ll: [13.56736, 68.2733]}, {d: 20, ll: [13.55035, 68.27313]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7], straler: "straler_14s_225.geojson", fra: 225}},
    "soppelplassen": {mappe: "unstad", bounds: [12.956, 68.0389, 14.1937, 68.4975], fin: [13.407, 68.2049, 13.7536, 68.3333], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.555641, 68.269442], m: 400, d: 15}], merker: [{d: 5, ll: [13.551, 68.26589]}, {d: 10, ll: [13.54819, 68.26586]}, {d: 20, ll: [13.53785, 68.26575]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7], straler: "straler_14s_225.geojson", fra: 225}},
    bunes: {bounds: [12.3378,  67.7487,  13.5716,  68.2116], fin: [12.7873,  67.9163,  13.1328,  68.0459], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [12.954839, 67.985151], m: 500, d: 9}], merker: [{d: 5, ll: [12.95664, 67.98217]}, {d: 10, ll: [12.95166, 67.98348]}, {d: 20, ll: [12.94372, 67.98557]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    eggum: {bounds: [13.0296,  68.0806,  14.2681,  68.5387], fin: [13.481,  68.2465,  13.8277,  68.3747], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.64172, 68.319372], m: 1110, d: 19}], merker: [{d: 5, ll: [13.64781, 68.31247]}, {d: 10, ll: [13.64149, 68.31407]}, {d: 20, ll: [13.63541, 68.31561]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    haukland: {bounds: [12.9021,  67.967,  14.1369,  68.426], fin: [13.3521,  68.1332,  13.6978,  68.2617], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.51855, 68.194957], m: 400, d: 8}], merker: [{d: 5, ll: [13.52468, 68.19673]}, {d: 10, ll: [13.52224, 68.19404]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    horseid: {bounds: [12.3631,  67.7942,  13.5989,  68.2569], fin: [12.8133,  67.9617,  13.1593,  68.0913], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [12.978899, 68.028625], m: 400, d: 9}], merker: [{d: 5, ll: [12.97567, 68.02714]}, {d: 10, ll: [12.95841, 68.02807]}, {d: 20, ll: [12.9579, 68.02809]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    kvalnes: {bounds: [13.3065,  68.1158,  14.5416,  68.5719], fin: [13.7566,  68.281,  14.1024,  68.4087], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2005, til: 2007}, bw: [{t: "idag", ll: [13.928249, 68.347537], m: 300, d: null}], merker: [{d: 5, ll: [13.92727, 68.34611]}, {d: 10, ll: [13.9228, 68.34809]}, {d: 20, ll: [13.90507, 68.35594]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    kvalvika: {bounds: [12.4683,  67.8452,  13.7048,  68.3072], fin: [12.9189,  68.0124,  13.2651,  68.1418], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.080912, 68.080482], m: 600, d: 11}], merker: [{d: 5, ll: [13.08461, 68.07774]}, {d: 10, ll: [13.07847, 68.07816]}, {d: 20, ll: [13.06693, 68.07895]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    ramberg: {bounds: [12.6158,  67.8655,  13.8506,  68.3265], fin: [13.0657,  68.0324,  13.4114,  68.1615], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2008}, bw: [{t: "idag", ll: [13.218344, 68.099482], m: 900, d: 9}], merker: [{d: 5, ll: [13.2359, 68.09683]}, {d: 10, ll: [13.20887, 68.09524]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    skagsanden: {bounds: [12.6679,  67.8757,  13.9023,  68.3364], fin: [13.1177,  68.0425,  13.4633,  68.1715], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2008}, bw: [{t: "idag", ll: [13.283045, 68.110503], m: 500, d: null}], merker: [{d: 10, ll: [13.27762, 68.10915]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    utakleiv: {bounds: [12.8795,  67.9826,  14.1155,  68.4417], fin: [13.3299,  68.1488,  13.676,  68.2774], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2007}, bw: [{t: "idag", ll: [13.496685, 68.214214], m: 300, d: 10}], merker: [{d: 5, ll: [13.50008, 68.21309]}, {d: 10, ll: [13.49775, 68.21303]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
    vikten: {bounds: [12.6868,  67.9093,  13.9227,  68.3699], fin: [13.1371,  68.0761,  13.4831,  68.205], minzoom: 9, maxzoom: 12,
      dybde: {maalt: {fra: 2007, til: 2008}, bw: [{t: "idag", ll: [13.303437, 68.141023], m: 300, d: null}], merker: [{d: 5, ll: [13.30667, 68.14014]}, {d: 10, ll: [13.3028, 68.13967]}, {d: 20, ll: [13.26417, 68.13497]}]},
      hav: {mappe: "unstad", bounds: [8.5, 67.0, 16.5, 69.7]}},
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
    const t = TERRENG[st.id], mp = t.mappe || st.id, dem = {type: "raster-dem", tiles: [abs(`geo/terreng/${mp}/dem/`) + "{z}/{x}/{y}.png"], encoding: "terrarium",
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
        skygge: {type: "raster", tiles: [abs(t.dybde ? `geo/terreng/${mp}/relieff/${d ? "mork" : "lys"}/` : `geo/terreng/${mp}/skygge/`) + "{z}/{x}/{y}.png"],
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
        ...(st.stralerPa && t.hav && t.hav.straler ? [{id: "straler", type: "line", source: "straler", layout: {"line-join": "round", "line-cap": "round"},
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
    const o = {}, mappe = abs(`geo/terreng/${t.hav.mappe || t.mappe || st.id}/hav/`), [v, s, ø, n] = t.hav.bounds;
    if(st.havPa) o.havbunn = {type: "image", url: mappe + (d ? "mork.png" : "lys.png"), coordinates: [[v, n], [ø, n], [ø, s], [v, s]]};
    if(st.stralerPa && t.hav.straler) o.straler = {type: "geojson", data: mappe + t.hav.straler};
    return o;
  }
  // «Havet»: kameraet over havet sørvest for spoten, mot land (strålene går samme vei); «Stranda»: tilbake til sluttbildet
  // Kameraet står på havsiden langs spotens facing og ser mot land (S4, 24.12.2026). Der strålene finnes, står det i
  // strålenes retning i stedet (hav.fra, Unstadbukta: 225°), så strålene går samme vei som blikket.
  function havMot(s){
    const w = st && st.el ? st.el.clientWidth : 390, t = TERRENG[st.id], fra = t.hav && t.hav.fra != null ? t.hav.fra : (s.facing != null ? s.facing : 225);
    return {center: ut(s.spot.lat, s.spot.lon, fra, w >= 700 ? 60000 : 75000), zoom: w >= 700 ? 7.7 : 6.75, pitch: 50, bearing: (fra + 180) % 360};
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
    if(!st || !st.map || !TERRENG[st.id].hav || !TERRENG[st.id].hav.straler) return;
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
    const bw = dyp.bw.map((p)=> `<li><svg class="t3d-prikk ${p.t}" viewBox="0 0 12 12" aria-hidden="true"><circle cx="6" cy="6" r="4.5"/></svg>${esc(p.t === "idag" ? t.bwIdag(p.m, p.d) : t.bwMulig(p.m, p.d))}</li>`).join("");
    const langt = dyp.bw.some((p)=> p.t === "idag" && p.m >= 700) ? `<p class="sub t3d-grovt">${esc(t.bwLangt)}</p>` : "";
    return `<ul class="t3d-tegn">
        <li><span class="t3d-farge" aria-hidden="true"></span>${esc(t.farge)}</li>
        <li><span class="t3d-strek" aria-hidden="true"></span>${esc(t.kurver)}</li>
        <li><span class="t3d-strek prikket" aria-hidden="true"></span>${esc(t.kurve2)}</li>${bw}
      </ul>
      ${langt}<p class="sub t3d-grovt">${esc(t.grovt(dyp.maalt))}</p>`;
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
    // tid til første ramme (S4-målingene, 24.12.2026): fra kartet bes om til MapLibre har tegnet sitt første bilde
    window.__t3dForsteMs = null;
    map.once("render", ()=>{ if(st && st.map === map) window.__t3dForsteMs = performance.now() - st.t0; });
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
    const hav = !!TERRENG[s.id].hav, str = hav && !!TERRENG[s.id].hav.straler;
    const valg = hav ? `<div class="chips t3d-valg" role="group" aria-label="${esc(t.valgAria)}">
        <button type="button" data-v="strand" aria-pressed="true">${esc(t.valgStrand)}</button>
        <button type="button" data-v="hav" aria-pressed="false">${esc(t.valgHav)}</button>
        ${str ? `<button type="button" data-v="straler" aria-pressed="false">${esc(t.valgStraler)}</button>` : ""}</div>` : "";
    const havTegn = hav ? `<ul class="t3d-tegn t3d-havtegn">
        <li><span class="t3d-farge hav" aria-hidden="true"></span>${esc(t.havbunn)}</li>
        ${str ? `<li><span class="t3d-strek straale" aria-hidden="true"></span>${esc(t.straler)}</li>` : ""}</ul>
      <p class="sub t3d-havgrovt">${esc(t.havGrovt)}</p>
      ${str ? `<p class="sub t3d-stralertekst" hidden>${esc(t.stralerModell)}</p>` : ""}` : "";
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
