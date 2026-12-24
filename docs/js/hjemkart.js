/* Nordsurf: kartet øverst på mobil-Hjem (Theodor 02.12.2026 kl. 15.45 og 16.10, designfase 4).

   Kystlinja er Kartverkets (CC BY 4.0), forenklet til målestokken og lagt inn som én statisk fil, docs/geo/hjemkart.json
   (tools/lag_hjemkart.py). Ingen ny tjeneste, og Hjem venter aldri på MapLibre.

   Farger (docs/css/ui.css): havet har samme farge i begge temaene (--kart-hav), landet er papir om dagen og bare litt
   lysere enn havet i mørketid (--kart-land). Ingen glød og ingen fargekant langs kysten. Merkene er ruter med dagens tall
   i de samme fargene som ukestripa (4-5 korall, 3 havfarge, 1-2 grå, 0 hul), og tallet står alltid i ruta. Uten tall
   (mørkt, mangler, forbud, dagens lys over) er ruta tom, som i lista, og ordet står etter navnet.

   Bytte av region: kartet er ett SVG-element som blir stående mellom tegningene av Hjem (ui.js flytter det inn på plassen
   sin igjen). Bare transform-attributtene endres: kysten tegnes aldri på nytt, og stien leses bare én gang. Kameraet glir
   fra det gamle utsnittet til det nye (450-700 ms, zoomer ut underveis når avstanden er stor). prefers-reduced-motion:
   ingen animasjon, kartet står rett på det nye utsnittet.

   Ren visning: tallene og ordene per spot kommer fra Utforsk.valueFor() (samme dagstall som radene). */
(function(){
  const NS = "http://www.w3.org/2000/svg";
  const MIN_KM = 50, MARG_X = 70, MARG_Y = 30;   // speiles i tools/lag_hjemkart.py (utsnitt())
  // målene til merkene følger tekststørrelsen (rem), så navnene ikke overlapper ved 200 % tekst
  let RUTE = 22, NAER = 26, ADV = 7.4, LH = 16, F = 1;
  const skaler = ()=>{ F = (parseFloat(getComputedStyle(document.documentElement).fontSize) || 16) / 16; RUTE = 22 * F; NAER = 26 * F; ADV = 7.4 * F; LH = 16 * F; };
  let geo = null, laster = null, el = null, svg = null, verden = null, merkeLag = null;
  let kamera = null, anim = 0, W = 0, H = 0, sisteNokkel = "";
  const esc = (s)=> String(s).replace(/[&<>"]/g, c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
  // navnelappene måles med ekte tekst (samme klasse og tspan som på kartet), ikke en anslått tegnbredde (feiljegeren 07.12.2026)
  let probe = null;
  function maal(deler){
    if(!probe){ probe = document.createElementNS(NS, "svg"); probe.setAttribute("aria-hidden", "true");
      probe.style.cssText = "position:absolute;left:-9999px;top:0;width:10px;height:10px;visibility:hidden;pointer-events:none";
      probe.innerHTML = '<text class="hk-navn"></text>'; document.body.appendChild(probe); }
    const t = probe.firstChild; t.innerHTML = lappInnhold(deler);
    try { const b = t.getComputedTextLength(); if(b > 0) return b; } catch(e){}
    return deler.map(([a, b])=> b ? `${a} ${b}` : a).join(STR.sk).length * ADV;
  }
  const lappInnhold = (deler)=> deler.map(([a, b])=> `${esc(a)}${b ? ` <tspan>${esc(b)}</tspan>` : ""}`).join(STR.sk);
  const KANT = 8;   // minst 8 px luft mellom en lapp og kanten av kartet
  const reduced = ()=> matchMedia("(prefers-reduced-motion: reduce)").matches;

  function last(){
    if(geo) return Promise.resolve(geo);
    laster = laster || fetch("geo/hjemkart.json", {cache: "force-cache"}).then(r=> r.json()).then(g=>{ geo = g; if(window.Front) Front.refresh(); return g; })
      .catch(e=>{ laster = null; console.error(e); });
    return laster;
  }
  // Web Mercator i piksler på zoom geo.z, minus origo (samme rom som stien)
  function proj(lat, lon){
    const n = 256 * 2 ** geo.z;
    return [(lon + 180) / 360 * n - geo.origo[0], (1 - Math.asinh(Math.tan(lat * Math.PI / 180)) / Math.PI) / 2 * n - geo.origo[1]];
  }
  const mPerPx = (lat)=> 40075016.686 * Math.cos(lat * Math.PI / 180) / (256 * 2 ** geo.z);
  // utsnittet: alle punktene med luft til merker og navn, aldri smalere enn MIN_KM. [x, y, bredde] i kartrommet
  function utsnitt(pts, w, h){
    const xs = pts.map(p=> p.x), ys = pts.map(p=> p.y), lat = pts.reduce((a, p)=> a + p.lat, 0) / pts.length;
    const sx = Math.max(...xs) - Math.min(...xs), sy = Math.max(...ys) - Math.min(...ys);
    const bw = Math.max(MIN_KM * 1000 / mPerPx(lat), sx * w / (w - 2 * MARG_X), sy * h / (h - 2 * MARG_Y) * w / h);
    return {x: (Math.max(...xs) + Math.min(...xs)) / 2 - bw / 2, y: (Math.max(...ys) + Math.min(...ys)) / 2 - bw * h / w / 2, b: bw};
  }
  const dekket = (k)=>{ const r = geo.ramme; return k.x >= r[0] && k.y >= r[1] && k.x + k.b <= r[2] && k.y + k.b * H / W <= r[3]; };
  const tf = (k)=>{ const s = W / k.b; return `matrix(${s.toFixed(5)} 0 0 ${s.toFixed(5)} ${(-k.x * s).toFixed(2)} ${(-k.y * s).toFixed(2)})`; };

  function bygg(){
    el = document.createElement("div");
    el.className = "hjemkart-blokk";
    el.innerHTML = `<a class="hjemkart" href="#utforsk"><svg class="hjemkart-svg" aria-hidden="true"><rect class="hk-hav" width="100%" height="100%"/>
      <g class="hk-verden"><path class="hk-land" fill-rule="evenodd"/></g><g class="hk-merker"></g></svg></a><ul class="hjemkart-tegn" hidden></ul><p class="hjemkart-kilde"></p>`;
    svg = el.querySelector("svg"); verden = el.querySelector(".hk-verden"); merkeLag = el.querySelector(".hk-merker");
    el.querySelector(".hk-land").setAttribute("d", geo.d);   // én gang: stien leses aldri på nytt
  }

  /* merkene for et utsnitt: grupper innen NAER px (grådig, høyeste tall først), og navnet høyre, venstre, over eller under -
     første plass som ikke treffer et annet merke eller navn; ellers bare ruta. Et sammenslått merke har tallet til spoten
     med høyest tall, og navnene bak hverandre - med tall eller ord bak hvert navn når de ikke har samme tall, så et tall
     aldri står for en spot det ikke gjelder (fysikk-kontrolløren 16.11.2026). */
  function merker(pts, k){
    skaler();
    const s = W / k.b, px = pts.map(p=> ({...p, sx: (p.x - k.x) * s, sy: (p.y - k.y) * s}));
    const grupper = [], rang = (p)=> p.tall!=="" ? (p.st || 0) : -1;
    for(const p of px.sort((a, b)=> rang(b) - rang(a))){
      const g = grupper.find(g=> Math.hypot(g.sx - p.sx, g.sy - p.sy) < NAER);
      if(g) g.m.push(p); else grupper.push({sx: p.sx, sy: p.sy, m: [p]});
    }
    const opptatt = grupper.map(g=> ({x: g.sx - RUTE / 2 - 2, y: g.sy - RUTE / 2 - 2, w: RUTE + 4, h: RUTE + 4}));
    const treff = (r)=> r.x < KANT || r.x + r.w > W - KANT || r.y < 2 || r.y + r.h > H - 2 || opptatt.some(q=> r.x < q.x + q.w && r.x + r.w > q.x && r.y < q.y + q.h && r.y + r.h > q.y);
    const stor = (t)=> String(t).toLocaleUpperCase("nb-NO");
    return grupper.map(g=>{
      const best = g.m[0], felles = g.m.every(p=> p.tall!=="" && p.tall===best.tall);
      // tallet står i ruta; bak navnet står bare det ruta ikke sier (ordet uten tall, eller tallet til de andre i gruppa)
      const deler = g.m.length===1 ? [[stor(best.name), best.tall!=="" ? "" : stor(best.ord || "")]]
        : felles ? [[g.m.map(p=> stor(p.name)).join(STR.sk), ""]] : g.m.map(p=> [stor(p.name), p.tall!=="" ? p.tall : (stor(p.ord || "") || "–")]);   // «dagens lys er over» står som «–» i en gruppe (fysikk-kontrolløren 07.12.2026, funn 2)
      const bredde = maal(deler) + 3;   // + glorien (strek 3 px, halvparten på hver side)
      // over og under kan også skyves sidelengs inn fra kanten (smal skjerm), før lappen gis opp
      const inn = (dx)=> Math.min(Math.max(dx, KANT - g.sx), W - KANT - bredde - g.sx);
      const valg = [[RUTE / 2 + 5, -LH / 2, "start"], [-RUTE / 2 - 5 - bredde, -LH / 2, "end"], [-bredde / 2, -RUTE / 2 - 4 - LH, "middle"], [-bredde / 2, RUTE / 2 + 4, "middle"],
        [inn(-bredde / 2), -RUTE / 2 - 4 - LH, "middle"], [inn(-bredde / 2), RUTE / 2 + 4, "middle"]];
      const v = valg.find(([dx, dy])=> !treff({x: g.sx + dx, y: g.sy + dy, w: bredde, h: LH}));
      let lapp = null;
      if(v){ const [dx, dy, a] = v; opptatt.push({x: g.sx + dx, y: g.sy + dy, w: bredde, h: LH}); lapp = {dx: a==="start" ? dx : a==="end" ? dx + bredde : dx + bredde / 2, dy: dy + 12 * F, a, deler}; }
      const cls = best.tall!=="" ? `r-${Math.min(5, best.st || 0)}` : (best.rute || "miss");
      // verdenskoordinatene er gruppas første punkt: merket følger kameraet under glidningen
      return {x: g.m[0].x, y: g.m[0].y, cls, tall: best.tall, lapp, deler, ids: g.m.map(p=> p.id)};
    });
  }
  function merkeSvg(m){
    const lapp = m.lapp ? `<text class="hk-navn" x="${m.lapp.dx.toFixed(1)}" y="${m.lapp.dy.toFixed(1)}" text-anchor="${m.lapp.a}">${lappInnhold(m.lapp.deler)}</text>` : "";
    return `<g class="hk-mk ${m.cls}" data-ids="${esc(m.ids.join(" "))}"><rect class="hk-rute" x="${-RUTE / 2}" y="${-RUTE / 2}" width="${RUTE}" height="${RUTE}"/>${m.tall!=="" ? `<text class="hk-tall" y="0.5">${esc(m.tall)}</text>` : ""}${lapp}</g>`;
  }
  /* S61 b (Theodor 09.12.2026): når navnet ikke får plass på kartet (smal skjerm, stor tekst), står det i en forklaring
     under kartet, bak en kopi av ruta - samme farge og tall - så ruta aldri står uten navn. Lappens tekst er den samme
     som på kartet; for én spot med tall står tallet bare i ruta, som på kartet. Rekkefølgen er fra vest til øst, som på kartet. */
  function tegnForklaring(ms){
    const ul = el.querySelector(".hjemkart-tegn"), uten = ms.filter(m=> !m.lapp).sort((a, b)=> a.x - b.x);
    ul.hidden = !uten.length;
    ul.innerHTML = uten.map(m=> `<li><span class="hk-tegn-rute ${m.cls}" aria-hidden="true">${m.tall!=="" ? esc(m.tall) : ""}</span><span class="hk-tegn-navn">${lappInnhold(m.deler).replace(/<(\/?)tspan>/g, "<$1span>")}</span></li>`).join("");
  }
  function plasser(k){
    const s = W / k.b;
    verden.setAttribute("transform", tf(k));
    for(const g of merkeLag.children) g.setAttribute("transform", `translate(${((+g.dataset.x - k.x) * s).toFixed(1)} ${((+g.dataset.y - k.y) * s).toFixed(1)})`);
  }
  const ease = (t)=> t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
  // glidningen: sentrum følger en jevn kurve, bredden interpoleres logaritmisk og går ut (zoomer ut) midt i når to
  // utsnitt ligger langt fra hverandre, så begge synes underveis
  function gli(fra, til, ferdig){
    cancelAnimationFrame(anim);
    const c0 = [fra.x + fra.b / 2, fra.y + fra.b * H / W / 2], c1 = [til.x + til.b / 2, til.y + til.b * H / W / 2];
    const avstand = Math.hypot(c1[0] - c0[0], c1[1] - c0[1]), midt = Math.sqrt(fra.b * til.b);
    const topp = Math.max(midt, avstand * 1.15), loft = Math.log(topp / midt);
    const varighet = Math.min(700, 450 + 120 * Math.log2(1 + avstand / Math.max(fra.b, til.b))), t0 = performance.now();
    const steg = (n)=>{
      const t = Math.min(1, (n - t0) / varighet), e = ease(t);
      const b = Math.exp(Math.log(fra.b) * (1 - e) + Math.log(til.b) * e + loft * Math.sin(Math.PI * e));
      const cx = c0[0] + (c1[0] - c0[0]) * e, cy = c0[1] + (c1[1] - c0[1]) * e;
      kamera = {x: cx - b / 2, y: cy - b * H / W / 2, b};
      plasser(kamera);
      if(t < 1) anim = requestAnimationFrame(steg); else { anim = 0; kamera = til; plasser(til); ferdig(); }
    };
    anim = requestAnimationFrame(steg);
  }

  /* Setter kartet inn på plassen (et tomt element fra ui.js). pts: [{id, name, lat, lon, st, tall, ord, rute}]; tall er ""
     når spoten ikke har tall. Gir false når kartet ikke kan vises (fila er ikke lastet ennå, eller spotene ligger utenfor
     den) - da tas plassen bort. */
  function sett(plass, pts, opt){
    if(!plass) return false;
    if(!geo){ last(); plass.remove(); return false; }
    const inn = pts.filter(p=> p.lat!=null && p.lon!=null).map(p=>{ const [x, y] = proj(p.lat, p.lon); return {...p, x, y}; });
    const w = Math.round(opt.bredde), h = Math.round(opt.hoyde);
    if(!inn.length || !(w > 100)){ plass.remove(); return false; }
    const gammelW = W, gammelH = H;
    W = w; H = h;
    const ny = utsnitt(inn, W, H);
    if(!dekket(ny)){ W = gammelW; H = gammelH; plass.remove(); return false; }
    const forst = !el;
    if(forst) bygg();
    plass.replaceWith(el);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.style.height = H + "px";
    el.querySelector(".hjemkart").setAttribute("aria-label", opt.aria || "");
    const k = opt.kilde || {}, kl = el.querySelector(".hjemkart-kilde"), i = k.tekst && k.lisens ? k.tekst.indexOf(k.lisens) : -1;
    kl.innerHTML = i < 0 ? esc(k.tekst || "") : `${esc(k.tekst.slice(0, i))}<a href="${esc(k.url)}" target="_blank" rel="noopener license">${esc(k.lisens)}</a>${esc(k.tekst.slice(i + k.lisens.length))}`;
    const nokkel = JSON.stringify([W, H, getComputedStyle(document.documentElement).fontSize, inn.map(p=> [p.id, p.tall, p.ord, p.rute])]);
    const ms = merker(inn, ny);
    const tegnMerker = ()=>{ merkeLag.innerHTML = ms.map(merkeSvg).join(""); [...merkeLag.children].forEach((g, i)=>{ g.dataset.x = ms[i].x; g.dataset.y = ms[i].y; }); tegnForklaring(ms); };
    const samme = kamera && gammelW===W && gammelH===H && Math.abs(kamera.x - ny.x) < 0.5 && Math.abs(kamera.y - ny.y) < 0.5 && Math.abs(kamera.b - ny.b) < 0.5;
    if(forst || !kamera || gammelW!==W || gammelH!==H || reduced() || opt.hopp){
      cancelAnimationFrame(anim); anim = 0; kamera = ny; tegnMerker(); plasser(ny); el.dataset.glir = "nei";
    } else if(samme){
      if(nokkel!==sisteNokkel && !anim){ tegnMerker(); plasser(ny); }
    } else {
      // de gamle merkene blekner ut og følger kartet, de nye kommer når kameraet er framme
      el.dataset.glir = "ja"; merkeLag.classList.add("ut");
      const fra = kamera;
      gli(fra, ny, ()=>{ tegnMerker(); plasser(ny); merkeLag.classList.remove("ut"); el.dataset.glir = "nei"; });
    }
    sisteNokkel = nokkel;
    return true;
  }
  // til testene: merkene et sett punkter får i et utsnitt på w x h px, uten å røre kartet på siden
  function merkerFor(pts, w, h){
    if(!geo) return null;
    const gW = W, gH = H; W = w; H = h;
    try{ const inn = pts.map(p=>{ const [x, y] = proj(p.lat, p.lon); return {...p, x, y}; });
      return merker(inn, utsnitt(inn, w, h)).map(m=> ({cls: m.cls, tall: m.tall, ids: m.ids, navn: m.lapp ? m.lapp.deler.map(([a, b])=> b ? `${a} ${b}` : a).join(STR.sk) : null})); }
    finally{ W = gW; H = gH; }
  }
  window.HjemKart = { last, sett, merkerFor, klar: ()=> !!geo, kamera: ()=> kamera && {...kamera}, glir: ()=> !!anim, utsnitt: (pts, w, h)=> geo ? utsnitt(pts.map(p=>{ const [x, y] = proj(p.lat, p.lon); return {...p, x, y}; }), w, h) : null };
})();
