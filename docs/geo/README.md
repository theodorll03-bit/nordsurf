# Kystlinje for kartet

`coast.json` er en forenklet kystlinje for Nord-Norge (fra GSHHS, Global
Self-consistent Hierarchical High-resolution Shorelines, Wessel og Smith,
LGPL), levert av Theodor sammen med designskissen «kart først» (09.10.2026,
se docs/design/kart-forst/). Feltene: `bbox` [vest, sør, øst, nord] i grader,
`vw`/`vh` kartrommets størrelse (1000 × 844), `d` én SVG-sti (Mercator
innenfor bbox). Appen projiserer spotene inn i samme rom (js/kart.js).

Kartet virker uten nett (fila ligger i sw.js sin precache). Kartfliser fra
Kartverket kan komme tilbake som valg senere. En versjon med høyere
oppløsning kan lages fra GSHHS med samme format.

## hjemkart.json (designfase 4, 07.12.2026)

Kartet øverst på mobil-Hjem (docs/js/hjemkart.js) bruker `hjemkart.json`: Kartverkets kyst (topografisk kart, WMTS
`topo` på cache.kartverket.no, zoom 7-10, CC BY 4.0), bearbeidet - hav og land skilt etter fargen i flisene, gjort om
til linjer og forenklet til en halv skjermpiksel. Laget av `tools/lag_hjemkart.py`; flisene lagres i
privat/geodata/kartverket_topo/ og aldri i git. Koordinater: Web Mercator i piksler på zoom 10, minus `origo`.
Kreditering i appen: «Kart: © Kartverket (bearbeidet)». `coast.json` (GSHHS) brukes ikke lenger av appen og er tatt ut
av precachen; fila står igjen til den kan slettes i en egen opprydding.
