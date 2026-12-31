#!/usr/bin/env python3
"""Rafraîchit la copie figée des données lue par les tests (tests/fixtures/, posée sur la copie du dépôt par tests/run_all.sh).

Données commitées par le robot et fichiers générés (config/storage.toml [generated]) : les tests ne lisent jamais les fichiers
du jour. À relancer seulement si le format d'un fichier change (nouvelle colonne, nouveau champ), après avoir régénéré ou téléchargé les fichiers (python generated.py fetch --force) ; seuls les fichiers déjà présents dans
tests/fixtures/ sont recopiés (un test qui ouvre une autre industrie : copier son fichier une fois à la main).
"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"


def main():
    olds = sorted(p for p in FIX.rglob("*") if p.suffix in (".js", ".csv"))
    absent = [p.relative_to(FIX).as_posix() for p in olds if not (ROOT / p.relative_to(FIX)).is_file()]
    if absent:
        sys.exit(f"Absents à la racine (python generated.py fetch) : {', '.join(absent)}")
    for p in olds:
        shutil.copy2(ROOT / p.relative_to(FIX), p)
    print(f"{len(olds)} fichiers recopiés dans {FIX.relative_to(ROOT)}/")


if __name__ == "__main__":
    main()
