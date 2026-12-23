#!/usr/bin/env python3
"""Prépare le dossier _site publié sur GitHub Pages, depuis la liste unique de config/storage.toml [site].

Appelé par les workflows (update.yml, postmarket.yml, short.yml) à la place de listes `cp` recopiées dans chacun : un nouveau
fichier de données s'ajoute à un seul endroit. Fichier obligatoire absent : code de sortie 1, rien n'est publié.
Usage : python build_site.py [dossier]   (défaut : _site)
"""
import hashlib
import shutil
import sys
from pathlib import Path

import mmconfig

HERE = Path(__file__).resolve().parent

PAGE, CONFIG, MARK = "stockbee_dashboard.html", "config_data.js", "var cfgHash = '';"


def stamp(out):
    """Écrit dans la page publiée l'empreinte de config_data.js (GitHub Pages garde les fichiers 10 min en cache : sans elle, une page
    neuve pouvait lire l'ancienne configuration et l'onglet Secteurs plantait, 23/12/2026)."""
    page = out / PAGE
    text = page.read_text(encoding="utf-8")
    if text.count(MARK) != 1:
        sys.exit(f"{PAGE} : repère « {MARK} » introuvable ; site non préparé.")
    digest = hashlib.sha256((out / CONFIG).read_bytes()).hexdigest()[:12]
    page.write_text(text.replace(MARK, f"var cfgHash = '{digest}';"), encoding="utf-8")


def build(out):
    site = mmconfig.load("storage")["site"]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    missing = [f for f in site["required"] if not (HERE / f).is_file()]
    if missing:
        sys.exit(f"Fichiers obligatoires absents : {', '.join(missing)} ; site non préparé.")
    copied = 0
    for f in site["required"] + [f for f in site["optional"] if (HERE / f).is_file()]:
        shutil.copy2(HERE / f, out / f)
        copied += 1
    for d in site["dirs"]:
        if (HERE / d).is_dir():
            shutil.copytree(HERE / d, out / d, dirs_exist_ok=True)
            copied += 1
    stamp(out)
    (out / ".nojekyll").touch()
    print(f"{out}/ : {copied} fichiers ou dossiers copiés")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else HERE / "_site")
