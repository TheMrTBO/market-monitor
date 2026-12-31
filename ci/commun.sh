# Fonctions partagées par ci.yml, ci/publier.sh et tests/run_all.sh (à charger avec « . ci/commun.sh »).
# Données = fichiers que le robot commite à la racine de main ; tout le reste compte comme du code (un fichier inconnu est donc
# testé, jamais ignoré). config_data.js est généré depuis config/ : c'est du code.

# Retire les lignes des fichiers de données ; le chemin est la dernière colonne (séparateur : tabulation).
sans_donnees() {
  awk -F'\t' '!($NF ~ /^([a-z_]+_data\.js|stockbee_market_monitor\.csv)$/ && $NF != "config_data.js")'
}

# Empreinte du code du commit courant : ne change pas quand seules les données changent.
empreinte_code() {
  git ls-tree -r HEAD | sans_donnees | git hash-object --stdin
}
