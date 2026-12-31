#!/usr/bin/env bash
# Lance tous les tests (Node avec DOM simulé, Python) : aucune dépendance à installer, aucun accès réseau.
# Usage : depuis agents/market-monitor :  bash tests/run_all.sh        (TESTS_PROCESSUS=1 : l'un après l'autre)
# Les tests portent sur le code, jamais sur l'état des sources : ils tournent dans une copie temporaire du dépôt où les données
# sont remplacées par la copie figée tests/fixtures/ (une source en panne ne doit pas bloquer la publication).
# Un test échoue si son code de sortie n'est pas 0 ; pour Node, aussi si sa sortie contient « error ».
cd "$(dirname "$0")/.." || exit 1
. ci/commun.sh
tmp=$(mktemp -d "${TMPDIR:-/tmp}/mm-tests.XXXXXX") || exit 1
trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/depot" "$tmp/sorties"
git -c core.quotepath=off ls-files -co --exclude-standard | sans_donnees | while IFS= read -r f; do
  if [ -f "$f" ]; then printf '%s\n' "$f"; fi
done > "$tmp/fichiers"
[ -s "$tmp/fichiers" ] || { echo "ECHEC  copie du dépôt impossible"; exit 1; }
tar -cf - -T "$tmp/fichiers" | tar -xf - -C "$tmp/depot" || exit 1
cp -R tests/fixtures/. "$tmp/depot/" || exit 1
cd "$tmp/depot" || exit 1

lancer() {   # $1 : test, $2 : dossier des sorties
  local out="$2/$(basename "$1").txt" code n=0
  case "$1" in
    config) python3 mmconfig.py --check > "$out" 2>&1; code=$? ;;
    yaml)
      if command -v ruby > /dev/null; then
        ruby -ryaml -e 'ARGV.each { |f| YAML.safe_load(File.read(f), aliases: true) }' .github/workflows/*.yml > "$out" 2>&1; code=$?
      else echo "saute  yaml (ruby absent)"; return; fi ;;
    *.js) node "$1" > "$out" 2>&1; code=$?; n=$(grep -ci error "$out") ;;
    *) python3 "$1" > "$out" 2>&1; code=$? ;;
  esac
  if [ "$code" -eq 0 ] && [ "$n" -eq 0 ]; then echo "ok     $1"
  else
    echo "ECHEC  $1"
    { grep -iE 'error|echec' "$out" | head -5; echo "..."; tail -5 "$out"; } | cut -c1-600 | sed 's/^/       /'
    touch "$2/echec"
  fi
}
export -f lancer
nb=${TESTS_PROCESSUS:-$(getconf _NPROCESSORS_ONLN 2>/dev/null || echo 2)}
[ "$nb" -gt 4 ] && nb=4
{ echo config; echo yaml; ls tests/node/*.js tests/test_*.py; } > "$tmp/liste"
tr '\n' '\0' < "$tmp/liste" | xargs -0 -n 1 -P "$nb" bash -c 'lancer "$1" "$0"' "$tmp/sorties" || touch "$tmp/sorties/echec"
if [ -e "$tmp/sorties/echec" ]; then echo "TESTS EN ÉCHEC"; exit 1; fi
echo "Tous les tests passent ($(wc -l < "$tmp/liste" | tr -d ' '))."
