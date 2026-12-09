# Theodors bilder (designfase 5)

Foto: Theodor Lund. Alle rettigheter forbeholdt: bildene er **ikke** under en åpen lisens, og de kan ikke brukes
utenfor Nordsurf uten Theodors tillatelse. Theodor sa ja 09.12.2026 (privat/kontor/svar.md, kl. 11.10) til at de
ligger åpent på nettet og i git-historikken i opptil 2426 px, og til at surferne på bildene vises.

Regler (svar.md 09.12.2026 kl. 11.10 og 11.35):
- Aldri sammen med et spotnavn (ikke på spotsiden, ikke på favorittkortet med navn). Spotsidene har satellittbildet.
- «Foto: Theodor Lund» står ved hvert bilde.
- Samme bilde i begge temaene og døgnet rundt (ingen Trykk/Lodd).

Filene er laget av `privat/design-b4/revisjon-2026-11-21/fase-5/lag_web.py --alle beskjaering.json` fra originalene
(utenfor git), med stilen «Lett» (fargemetning 0,70, 25 % dagrampe, korn 0,035 / 1,8 skjermpiksler, svartpunkt 0,04),
lagt på før beskjæring og skalering. Ingen metadata (EXIF, GPS, XMP, IPTC, fargeprofil) i noen fil; skriptet
kontrollerer hver fil byte for byte. Ikke rediger dem for hånd.

| Fil | Brukes |
|---|---|
| `foto2-topp-pc-1664.*` | toppen av Hjem på PC, skjermer under 1600 px |
| `foto2-topp-bred-pc-2014.*` | toppen av Hjem på PC, fra 1600 px (videre utsnitt, surferen fortsatt til høyre) |
| `foto1-pc-2020.*`, `foto1-mobil-780.*` | tom Logger («Ingen økter logget ennå») |
| `foto4-deling-1200.jpg` | delingsbildet (`og:image` i index.html) |

Bildene ligger ikke i forhåndslageret i `sw.js`: uten nett står blekkflaten (Hjem) eller `--sunken` (Logger) med fast høyde.
