/* Målepanel for 3D-kartet på en ekte telefon (tools/telefon_hakk.py legger det inn i /maal, R2, 13.12.2026).
   Ikke en del av appen og ligger ikke i docs/. Måler det samme som tools/maal_3d_hakk.py: tiden mellom to rAF-bilder,
   og tiden mellom to kartbilder mens kameraet beveger seg (painter.render; et bilde mottrykket hopper over, er ikke et
   kartbilde). Et hakk er et bilde over 100 ms. */
(function(){
  const now = ()=> performance.now();
  const vent = (ms)=> new Promise((ok)=> setTimeout(ok, ms));
  const median = (a)=> { const s = a.filter((x)=> x != null).sort((x, y)=> x - y); return s.length ? s[Math.floor(s.length / 2)] : null; };
  const r1 = (x)=> x == null ? null : Math.round(x * 10) / 10;

  const css = `#maalP{position:fixed;z-index:99999;top:calc(env(safe-area-inset-top) + 6px);left:6px;right:6px;max-height:70vh;overflow:auto;
    background:rgba(0,41,65,.94);color:#F2EFE8;font:13px/1.35 ui-monospace,Menlo,monospace;padding:8px 10px;border-radius:4px}
    #maalP button{font:inherit;font-weight:700;min-height:44px;padding:0 12px;margin:4px 6px 4px 0;border:1px solid #F2EFE8;background:#F2EFE8;color:#002941;border-radius:4px}
    #maalP button[disabled]{opacity:.5}#maalP .lukk{background:transparent;color:#F2EFE8;float:right}#maalP pre{white-space:pre-wrap;margin:6px 0 0}
    #maalP.liten pre,#maalP.liten .knapper{display:none}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const p = document.createElement("div"); p.id = "maalP";
  p.innerHTML = `<button class="lukk" type="button">Skjul</button><b>Mål hakk i 3D-kartet</b>
    <div class="knapper"><button type="button" data-m="auto">Mål hakk (24 bevegelser, ca. 1,5 min)</button><button type="button" data-m="selv">Mål mens jeg drar (20 s)</button></div>
    <pre id="maalUt">Åpne Unstad, så trykk en knapp. Ikke rør skjermen under «Mål hakk».</pre>`;
  document.body.appendChild(p);
  const ut = p.querySelector("#maalUt"), knapper = [...p.querySelectorAll("[data-m]")];
  const skriv = (t)=>{ ut.textContent = t; };
  p.querySelector(".lukk").onclick = ()=>{ p.classList.toggle("liten"); p.querySelector(".lukk").textContent = p.classList.contains("liten") ? "Vis" : "Skjul"; };

  function enhet(m){
    const gl = m && m.painter && m.painter.context && m.painter.context.gl;
    let gpu = null;
    try { const x = gl && gl.getExtension("WEBGL_debug_renderer_info"); gpu = x ? gl.getParameter(x.UNMASKED_RENDERER_WEBGL) : (gl && gl.getParameter(gl.RENDERER)); } catch(e) { gpu = null; }
    return {ua: navigator.userAgent, dpr: devicePixelRatio, vindu: [innerWidth, innerHeight],
      webgl2: !!(gl && typeof gl.fenceSync === "function"), gpu, kart_px: m ? [m.getCanvas().width, m.getCanvas().height] : null};
  }

  async function klarKart(){
    if(!/spot=unstad/.test(location.hash)) location.hash = "#spot=unstad";
    for(let i = 0; i < 100 && !document.querySelector(".t3d"); i++) await vent(100);
    const sek = document.querySelector(".t3d");
    if(!sek) throw new Error("fant ikke 3D-kartet på siden");
    sek.scrollIntoView({block: "start"});
    for(let i = 0; i < 300; i++){
      const f = document.querySelector(".t3d-fig"), m = window.__t3d;
      if(f && f.dataset.lastet === "1" && f.dataset.vippet === "1" && m && !m.isMoving() && m.areTilesLoaded()) return m;
      await vent(100);
    }
    throw new Error("kartet ble ikke ferdig på 30 s");
  }

  // kartbildene: når painter.render faktisk kjører, og om kameraet beveger seg
  function instrumenter(m){
    if(m.__maalR) return;
    const P = m.painter, pr = P.render;
    m.__maalR = {liste: null};
    P.render = function(...a){ const r = m.__maalR.liste; if(r) r.push({t: now(), mov: m.isMoving()}); return pr.apply(this, a); };
  }
  function kartTall(rr){
    const g = rr.slice(1).map((x, i)=> x.t - rr[i].t);
    const varighet = rr.length > 1 ? rr[rr.length - 1].t - rr[0].t : 0;
    return {bilder: rr.length, fps: varighet ? 1000 * (rr.length - 1) / varighet : null, verst: g.length ? Math.max(...g) : null, over100: g.filter((x)=> x > 100).length};
  }
  function rafOpptak(){
    const d = []; let on = true, prev = null;
    const tick = (t)=>{ if(prev !== null) d.push(t - prev); prev = t; if(on) requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
    return {stopp: ()=>{ on = false; return d; }};
  }
  const rafTall = (d)=> ({bilder: d.length, fps: d.length ? 1000 * d.length / d.reduce((a, b)=> a + b, 0) : null, verst: d.length ? Math.max(...d) : null, over100: d.filter((x)=> x > 100).length});

  async function enBevegelse(m, kind, v){
    const raf = rafOpptak();
    await new Promise((ok)=> requestAnimationFrame(()=> ok()));
    m.__maalR.liste = []; let tEnd = null;
    m.once("moveend", ()=>{ tEnd = now(); });
    await new Promise((ok)=>{
      let ferdig = false; const slutt = ()=>{ if(!ferdig){ ferdig = true; ok(); } };
      m.once("moveend", ()=>{ if(m.loaded() && m.areTilesLoaded() && !m.isMoving()) setTimeout(()=> m.loaded() ? slutt() : m.once("idle", slutt), 50); else m.once("idle", slutt); setTimeout(slutt, 6000); });
      if(kind === "pan") m.panBy(v, {duration: 1500});
      else if(kind === "rot") m.easeTo({bearing: m.getBearing() + v, duration: 1500});
      else if(kind === "zoom") m.easeTo({zoom: m.getZoom() + v, duration: 1500});
      else m.easeTo({pitch: v, duration: 1500});
      setTimeout(slutt, 9500);
    });
    const d = raf.stopp();
    const rr = m.__maalR.liste.filter((x)=> x.mov && x.t <= (tEnd || 1e15)); m.__maalR.liste = null;
    return {kind, v, raf: rafTall(d), kart: kartTall(rr)};
  }

  function sammendrag(bev){
    const verst = (b)=> Math.max(b.raf.verst || 0, b.kart.verst || 0);
    return {
      bevegelser: bev.length,
      med_bilde_over_100ms: bev.filter((b)=> b.raf.over100 || b.kart.over100).length,
      lengste_bilde_ms: Math.round(Math.max(0, ...bev.map(verst))),
      bilder_over_100ms_raf: bev.reduce((a, b)=> a + b.raf.over100, 0),
      kartbilder_over_100ms: bev.reduce((a, b)=> a + b.kart.over100, 0),
      lengste_per_bevegelse_median_ms: Math.round(median(bev.map(verst))),
      raf_fps_median: r1(median(bev.map((b)=> b.raf.fps))),
      kartbilder_per_s_median: r1(median(bev.map((b)=> b.kart.fps))),
    };
  }
  function tekst(s, e, m){
    const mt = m && m.__mottrykk;
    return [`Lengste bilde: ${s.lengste_bilde_ms} ms`,
      `Bilder over 100 ms: ${s.bilder_over_100ms_raf} (rAF), ${s.kartbilder_over_100ms} (kartbilder)`,
      s.bevegelser != null ? `Bevegelser med et bilde over 100 ms: ${s.med_bilde_over_100ms} av ${s.bevegelser}` : null,
      `Bilder per sekund (median): ${s.raf_fps_median} rAF, ${s.kartbilder_per_s_median} kartbilder`,
      `Lastetid kart: ${window.__t3dLastMs != null ? Math.round(window.__t3dLastMs) + " ms" : "ukjent"}`,
      mt ? `Mottrykk: ${mt.hoppet} bilder hoppet over, ${mt.tvunget} tvunget${mt.av ? ", slått av" : ""}` : "Mottrykk: ikke i bruk (WebGL1)",
      `GPU: ${e.gpu || "ukjent"} · DPR ${e.dpr} · ${e.vindu.join("×")}`].filter(Boolean).join("\n");
  }
  async function send(r){
    try {
      const svar = await fetch("/__maal/resultat", {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(r)});
      return svar.ok ? "Sendt til Macen." : `Ikke sendt (${svar.status}).`;
    } catch(e) { return "Ikke sendt (" + e.message + ")."; }
  }

  async function auto(){
    const m = await klarKart(); instrumenter(m);
    const BEV = window.__BEVEGELSER || [], bev = [];
    for(let i = 0; i < BEV.length; i++){
      for(let j = 0; j < 150 && !(m.areTilesLoaded() && !m.isMoving()); j++) await vent(100);
      await vent(300);
      skriv(`Bevegelse ${i + 1} av ${BEV.length} … ikke rør skjermen`);
      bev.push(await enBevegelse(m, BEV[i][0], BEV[i][1]));
    }
    return {m, bev, s: sammendrag(bev)};
  }
  async function selv(){
    const m = await klarKart(); instrumenter(m);
    skriv("Klar: flytt, vipp og roter kartet med to fingre i 20 s, uten pause.");
    const raf = rafOpptak(); m.__maalR.liste = [];
    for(let i = window.__MAAL_S || 20; i > 0; i--){ skriv(`Dra og roter kartet … ${i} s igjen`); await vent(1000); }
    const d = raf.stopp(), alle = m.__maalR.liste; m.__maalR.liste = null;
    // kartbilder i strekk der kameraet beveget seg (et nytt strekk starter etter et opphold)
    const strekk = []; let cur = [];
    for(const x of alle){ if(x.mov) cur.push(x); else if(cur.length){ strekk.push(cur); cur = []; } }
    if(cur.length) strekk.push(cur);
    const k = strekk.map(kartTall), rt = rafTall(d);
    const s = {bevegelser: null, lengste_bilde_ms: Math.round(Math.max(rt.verst || 0, ...k.map((x)=> x.verst || 0))),
      bilder_over_100ms_raf: rt.over100, kartbilder_over_100ms: k.reduce((a, x)=> a + x.over100, 0),
      raf_fps_median: r1(rt.fps), kartbilder_per_s_median: r1(median(k.map((x)=> x.fps))), sekunder_med_bevegelse: r1(k.reduce((a, x, i)=> a + (strekk[i].length > 1 ? strekk[i][strekk[i].length - 1].t - strekk[i][0].t : 0), 0) / 1000)};
    return {m, bev: [{kind: "selv", raf: rt, kart_strekk: k}], s};
  }

  knapper.forEach((b)=> b.addEventListener("click", async ()=>{
    knapper.forEach((x)=> x.disabled = true);
    const modus = b.dataset.m;
    try {
      skriv("Venter på kartet …");
      const {m, bev, s} = modus === "auto" ? await auto() : await selv();
      const e = enhet(m), r = {modus, tid: new Date().toISOString(), enhet: e, last_ms: window.__t3dLastMs, mottrykk: m.__mottrykk || null, terrengnett: m.terrain && m.terrain.meshSize, sammendrag: s, bevegelser: bev};
      skriv(tekst(s, e, m) + "\n\nSender …");
      skriv(tekst(s, e, m) + "\n\n" + await send(r));
    } catch(err) { skriv("Feil: " + err.message); }
    knapper.forEach((x)=> x.disabled = false);
  }));
})();
