#!/bin/bash
# S125 (24.12.2026, gjennomgangen av henteren V2): felles lagring av data/ til git for workflowene.
# Kalles ETTER `git add ...` og `git commit ...` i workflowen. Før: `git pull --rebase ... || true; git push`.
# En kjøring som ventet i kø (concurrency) kunne ha gammel data/, rebasen fikk konflikt, `|| true` skjulte den, og
# push feilet med «You are not currently on a branch» (run 48185174912, 08.12.2026) - læringsdataene gikk tapt
# uten varsel. Nå: rebase mot grenens tupp; ved konflikt avbrytes rebasen og steget FEILER (synlig, og varselet
# i forecast.yml står etter lagringen). Avvist push (noen andre rakk å pushe imellom) prøves inntil tre ganger.
# Workflowene sjekker i tillegg ut grenens tupp (ref: github.ref_name), ikke github.sha, så data/ er fersk.
set -u
BRANCH="${1:-${GITHUB_REF_NAME:?GITHUB_REF_NAME mangler}}"
PAUSE="${LAGRE_PAUSE:-5}"
if [ "$(git rev-list --count "origin/${BRANCH}..HEAD" 2>/dev/null || echo 1)" = "0" ] && git diff --cached --quiet; then
  echo "Ingenting nytt å lagre."
  exit 0
fi
for forsok in 1 2 3; do
  if ! git pull --rebase origin "$BRANCH"; then
    if [ -d "$(git rev-parse --git-path rebase-merge)" ] || [ -d "$(git rev-parse --git-path rebase-apply)" ]; then
      echo "::error::Lagringen fikk konflikt mot ${BRANCH} - læringsdataene fra denne kjøringen er IKKE lagret"
      git status --short | head -20
      git rebase --abort 2>/dev/null || true
      exit 1
    fi
    echo "Hentingen fra origin feilet (forsøk ${forsok}), prøver igjen"   # nett, ikke konflikt
    sleep $((PAUSE * forsok))
    continue
  fi
  if git push origin "HEAD:${BRANCH}"; then
    echo "Lagret (forsøk ${forsok})."
    exit 0
  fi
  echo "Push avvist (forsøk ${forsok}), henter på nytt"
  sleep $((PAUSE * forsok))
done
echo "::error::Henting/push mot ${BRANCH} feilet tre ganger - læringsdataene fra denne kjøringen er IKKE lagret"
exit 1
