#!/usr/bin/env python3
"""Faut-il enregistrer une nouvelle copie de l'historique Polygon dans le cache Actions ? (update.yml, config/storage.toml
[history_cache])

Une entrée de cache n'est jamais modifiée : chaque enregistrement ajoute une copie entière (~115 Mo). Ce script n'en demande
une que si le contenu a changé, et la refuse si elle est moins bonne que celle d'avant :
  python history_cache.py before ETAT              après la restauration : note l'empreinte de chaque fichier
  python history_cache.py after ETAT [CLE]         après les téléchargements ; CLE = clé du cache restauré (vide : aucun)
Sortie de « after » (à ajouter à GITHUB_OUTPUT) : save=true|false et prefix=<préfixe de la clé>. Messages sur stderr.
Code 1 : copie refusée (séance perdue ou fichier illisible), la précédente reste la plus récente.

Reconstruction (aucun cache restauré) : tant que l'historique n'a pas config/sources.toml [history].sessions séances, la copie
porte `rebuild_prefix`. Une panne passagère du cache ne fait donc pas passer une copie partielle avant la copie complète :
`prefix` est toujours cherché en premier.
"""
import gzip
import hashlib
import json
import sys
from pathlib import Path

import mmconfig

HERE = Path(__file__).resolve().parent
CFG = mmconfig.load("storage")["history_cache"]
HIST = mmconfig.load("sources")["history"]
DAY = ".json.gz"                       # une séance par fichier (fetch_history.py) : history/AAAA-MM-JJ.json.gz


def digest(p):
    """Empreinte du contenu ; pour un .json, l'ordre des clés ne compte pas (splits, univers, descriptions sont réécrits)."""
    raw = p.read_bytes()
    if p.suffix == ".json":
        try:
            raw = json.dumps(json.loads(raw), sort_keys=True).encode()
        except ValueError:
            pass
    return hashlib.sha256(raw).hexdigest()


def manifest(root):
    return {p.relative_to(root).as_posix(): digest(p) for p in sorted(Path(root).rglob("*")) if p.is_file() and p.suffix != ".tmp"}


def rows(p):
    """Titres de la séance (vide : jour férié), ou None si le fichier est illisible."""
    try:
        with gzip.open(p, "rt") as f:
            return json.load(f)["rows"]
    except (OSError, EOFError, ValueError, KeyError, TypeError):
        return None


def problem(root, before, after, keep):
    """Raison de refuser la copie, ou None."""
    days = sorted(n for n in after if n.endswith(DAY))
    bad = [n for n in days if after[n] != before.get(n) and rows(Path(root) / n) is None]
    if bad:
        return f"{len(bad)} séance(s) illisible(s) : {', '.join(bad[:3])}"
    lost = [n for n in before if n not in after]
    pruned = len(days) >= keep         # fetch_history.prune() : les plus anciennes, une fois `keep` séances atteintes
    lost = [n for n in lost if not (n.endswith(DAY) and pruned and n < days[0])]
    return f"{len(lost)} fichier(s) perdu(s) : {', '.join(lost[:3])}" if lost else None


def decide(root, before, key, sessions=HIST["sessions"], keep=HIST["keep"]):
    """(enregistrer ?, préfixe, message). ValueError : copie refusée."""
    after = manifest(root)
    if not after:
        return False, CFG["prefix"], "aucun historique à enregistrer"
    why = problem(root, before, after, keep)
    if why:
        raise ValueError(why)
    if key.startswith(CFG["prefix"]):
        changed = sum(after.get(n) != before.get(n) for n in {*after, *before})
        return changed > 0, CFG["prefix"], f"{changed} fichier(s) modifié(s)" if changed else "inchangé : pas de nouvelle copie"
    n = sum(bool(rows(Path(root) / f)) for f in after if f.endswith(DAY))
    if n >= sessions:
        return True, CFG["prefix"], f"reconstruction terminée ({n} séances)"
    return after != before, CFG["rebuild_prefix"], f"reconstruction en cours ({n} séances sur {sessions})"


def main(argv):
    if len(argv) not in (2, 3) or argv[0] not in ("before", "after"):
        print(__doc__)
        return 2
    root, state = HERE / CFG["folder"], Path(argv[1])
    if argv[0] == "before":
        state.write_text(json.dumps(manifest(root)))
        return 0
    try:
        save, prefix, message = decide(root, json.loads(state.read_text()), argv[2] if len(argv) == 3 else "")
    except (OSError, ValueError) as e:
        print("save=false")
        print(f"::error::Historique Polygon non enregistré, la copie précédente reste en place : {e}", file=sys.stderr)
        return 1
    print(f"save={'true' if save else 'false'}\nprefix={prefix}")
    print(f"Historique Polygon : {message}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
