#!/bin/bash
# Lokal simulering av S125 (etter privat/.../f2_lagring_rebase.sh): tre scenarier med fetcher/lagre_data.sh, uten nett.
# Kjør: bash tools/lagring_simulering.sh "$PWD/fetcher/lagre_data.sh" <tom-mappe>
set -u
SKRIPT=$1; W=$2; cd "$W" || exit 1
export LAGRE_PAUSE=0 GIT_AUTHOR_NAME=t GIT_AUTHOR_EMAIL=t@x GIT_COMMITTER_NAME=t GIT_COMMITTER_EMAIL=t@x
git init -q --bare origin.git
git clone -q origin.git a 2>/dev/null; cd a; git checkout -q -b main
mkdir data; printf '{\n "unstad": [\n  {"t": "20"}\n ]\n}\n' > data/bw_calibration.json; echo x > data/annet.json
git add data && git commit -qm start && git push -q origin main; cd ..
kjor () { # $1 klon, $2 innhold, $3 fil
  ( cd "$1" && printf "$2" > "data/$3" && git add data && git commit -qm "Nytt varsel (læringsdata)" && GITHUB_REF_NAME=main bash "$SKRIPT" >/dev/null 2>logg.txt; echo $? )
}
echo "== 1: kø-kjøring på GAMMEL sha (som før S125), samme fil: skal FEILE synlig, ikke tape stille"
git clone -q -b main origin.git b
echo "  kjøring 1: $(kjor a '{\n "unstad": [\n  {"t": "20"},\n  {"t": "23", "run": 1}\n ]\n}\n' bw_calibration.json)"
r=$(kjor b '{\n "unstad": [\n  {"t": "20"},\n  {"t": "23", "run": 2}\n ]\n}\n' bw_calibration.json); echo "  kjøring 2 exit: $r (forventet 1)"; grep -h "::error" b/logg.txt
echo "  rebase avbrutt, på gren: $(git -C b rev-parse --abbrev-ref HEAD)"
echo "== 2: kø-kjøring som sjekker ut TUPPEN (ref: github.ref_name), samme fil: skal lykkes"
git clone -q -b main origin.git c
r=$(kjor c '{\n "unstad": [\n  {"t": "20"},\n  {"t": "23", "run": 1},\n  {"t": "02", "run": 3}\n ]\n}\n' bw_calibration.json); echo "  exit: $r (forventet 0)"
echo "== 3: annen workflow pushet en annen fil imellom (gammel sha): rebase uten konflikt, skal lykkes"
git clone -q -b main origin.git d; git clone -q -b main origin.git e
kjor d 'y\n' annet.json >/dev/null
r=$(kjor e 'vind\n' vind.json); echo "  exit: $r (forventet 0)"
echo "== 4: samlejobben: shallow, frakoblet checkout av forjobbens sha, og en annen fil pushet imellom: skal lykkes"
sha=$(git -C origin.git rev-parse main)
git init -q f && ( cd f && git remote add origin ../origin.git && git fetch -q --depth 1 origin "$sha" && git checkout -q --detach FETCH_HEAD )
kjor d 'z\n' annet.json >/dev/null
r=$(kjor f 'ny\n' vind2.json); echo "  exit: $r (forventet 0)"
echo "== origin/main:"; git -C origin.git log --oneline main | cat
