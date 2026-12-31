#!/usr/bin/env bash
# Enregistre les données sur main : seul chemin d'écriture des workflows. Le code présent après la mise à jour depuis main est
# celui qui sera publié : s'il n'est pas celui déjà testé (PR fusionnée pendant le passage), il est testé avant le push.
# Usage : bash ci/publier.sh "Message du commit" fichier...        (un fichier absent est ignoré)
# Variables : CODE_TESTE       empreinte du code validé par le job « tests » (absente : les tests sont relancés)
#             FORCER           « true » : le site est republié même sans commit (code vérifié de la même façon)
#             PAUSE_ESSAIS     secondes avant un nouvel essai, multipliées par son numéro (10)
# Sortie (GITHUB_OUTPUT) : changed=true|false. Code 1 : rien n'est écrit sur main.

# Tout est dans une fonction : le script peut être remplacé par le git pull pendant qu'il tourne.
main() {
  set -uo pipefail
  cd "$(dirname "$0")/.." || exit 1
  . ci/commun.sh
  local message=$1 teste=${CODE_TESTE:-} sortie=${GITHUB_OUTPUT:-/dev/null} commit=false f i code
  shift
  git config user.name "github-actions[bot]"
  git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
  for f in "$@"; do
    if [ -f "$f" ]; then git add -- "$f" || exit 1; fi
  done
  if git diff --cached --quiet; then
    echo "Aucun changement de données."
    if [ "${FORCER:-}" != true ]; then echo "changed=false" >> "$sortie"; exit 0; fi
  else
    git commit -q -m "$message" || exit 1
    commit=true
  fi
  for i in 1 2 3; do
    # main a pu avancer (fusion de PR) : notre commit est rejoué par-dessus ; en cas de conflit sur un fichier de données, les
    # nôtres (calculées à l'instant) l'emportent (-X theirs en rebase)
    if git pull -q --rebase -X theirs origin main; then
      code=$(empreinte_code) || exit 1
      if [ "$code" != "$teste" ]; then
        echo "Code différent de celui déjà testé : tests avant publication."
        if ! bash tests/run_all.sh; then
          echo "::error::Tests en échec sur le code arrivé pendant le passage : rien n'est enregistré ni publié."
          exit 1
        fi
        teste=$code
      fi
      if [ "$commit" = false ] || git push -q origin HEAD:main; then
        echo "changed=true" >> "$sortie"
        exit 0
      fi
    fi
    git rebase --abort 2>/dev/null || true
    sleep $((i * ${PAUSE_ESSAIS:-10}))
  done
  echo "::error::Données non enregistrées : main a changé pendant l'exécution ou GitHub ne répond pas (3 essais)."
  exit 1
}
main "$@"
