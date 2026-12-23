#!/usr/bin/env python3
"""Dernier contrôle avant publication (update.yml), source par source : une source en panne ne bloque jamais les autres.

Pour chaque source de update_all.py (config/sources.toml) dont le fichier est invalide ou trop ancien :
  - ses fichiers (`restore`) reviennent à la version d'avant le passage : dépôt (HEAD) pour les fichiers commités, copie de
    `generated.py snapshot` pour les fichiers générés ; sans version d'avant, le produit invalide est retiré ;
  - status_data.js la donne en échec, avec la date réellement publiée (le site affiche « ⚠ non mis à jour »).
Les autres sources gardent leurs nouvelles données. Une source à passage séparé (short interest, thèmes ETF…) est seulement
signalée : ce passage ne l'a pas produite. Le contenu est contrôlé comme avant (validate_data.py).

Usage : python publish_guard.py DOSSIER   (copie faite par generated.py snapshot)
Code de sortie : 0 si tout est valide, 1 si une source est signalée. « handled=true » dans GITHUB_OUTPUT : contrôle allé au
bout ; sinon (plantage) update.yml annule tout le passage par sécurité.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import generated
import mmconfig
import update_all
import validate_data

HERE = Path(__file__).resolve().parent


def _committed(f):
    return subprocess.run(["git", "cat-file", "-e", f"HEAD:./{f}"], cwd=HERE, capture_output=True).returncode == 0


def restore(step, snapshot):
    """Remet les fichiers de la source à leur version d'avant le passage."""
    gen = set(generated.GEN["files"]) | {d.rstrip("/") + "/" for d in generated.GEN["dirs"]}
    if gen & set(step["restore"]):                      # la vue TradingView et l'index Tickers forment un seul bloc
        generated._copy(snapshot, HERE)
    for f in step["restore"]:
        if f in gen:
            continue
        if _committed(f):
            subprocess.run(["git", "checkout", "HEAD", "--", f], cwd=HERE, check=True)
        else:
            (HERE / f).unlink(missing_ok=True)


def main(snapshot):
    status = validate_data.load_js(update_all.STATUS)
    bad = []
    for step in mmconfig.steps():                       # dans l'ordre : breadth est comparé au fichier Stockbee déjà rétabli
        name = step["name"]
        errs = validate_data.validate(name)
        print(f"[{name}] " + ("valide" if not errs else "INVALIDE"))
        for e in errs:
            print("   -", e)
        if not errs:
            continue
        bad.append(name)
        if step.get("separate"):
            print(f"::warning::{name} : {errs[0]} (passage séparé {step['separate']} ; les autres sources sont publiées)")
            continue
        restore(step, snapshot)
        s = status["sources"].setdefault(name, {"attempts": 0})
        s.pop("note", None)
        s.update(ok=False, last=update_all.last_date(name, HERE / step["output"]))
        s.setdefault("error", ("controle avant publication : " + " ; ".join(errs))[:300])
        print(f"::warning::{name} : version précédente gardée ({s['last']}) ; les autres sources sont publiées")
    if bad:
        status["pm"] = update_all.last_scan()
        update_all.write_status(status)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write("handled=true\n")
    print("Contrôle avant publication : " + ("tout est valide." if not bad else f"source(s) isolée(s) : {', '.join(bad)}."))
    return 1 if bad else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(main(Path(sys.argv[1])))
