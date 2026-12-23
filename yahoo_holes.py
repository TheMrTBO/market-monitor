"""Séances oubliées par Yahoo : les collectes réécrivent toute la série, un oubli effaçait donc une séance déjà publiée
(22/12/2026 absent le 23 au soir pour QQQ, IWM et les ETF). Utilisé par fetch_prices.py et fetch_sectors.py."""
import json
from pathlib import Path

import mmconfig


def load_js(path):
    """Données d'un fichier `window.X = {...};` déjà publié ; None s'il manque ou est illisible."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        return json.loads(text[text.index("=") + 1:].strip().rstrip(";"))
    except (OSError, ValueError):
        return None


def missing_sessions(new, old, tolerance=None):
    """Dates de `old` absentes de `new` et à garder ; new, old = {date: clôture ou None}. Seulement après le début de `new`, et si la
    séance commune précédente a la même clôture à `tolerance` près : après un split, l'ancienne séance n'est plus à l'échelle."""
    tol = mmconfig.load("sources")["yahoo"]["hole_tolerance"] if tolerance is None else tolerance
    new = {d: c for d, c in new.items() if c}
    old = {d: c for d, c in old.items() if c}
    if not new:
        return []
    first, common, keep = min(new), None, []
    for d in sorted(old):
        if d in new:
            common = d
        elif d > first and common and abs(new[common] / old[common] - 1) <= tol:
            keep.append(d)
    return keep
