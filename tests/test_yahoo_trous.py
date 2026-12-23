#!/usr/bin/env python3
"""Séances oubliées par Yahoo (yahoo_holes.py, 23/12/2026) : une séance déjà publiée n'est jamais effacée par un oubli de la source."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fetch_sectors as fs      # noqa: E402
import yahoo_holes as yh        # noqa: E402

bad = 0


def ok(label, cond, extra=""):
    global bad
    bad += not cond
    print(("ok    " if cond else "ECHEC ") + label + (f" : {extra}" if extra != "" else ""))


old = {"01": 10.0, "02": 11.0, "03": 12.0}
ok("séance oubliée au milieu : gardée", yh.missing_sessions({"01": 10.0, "02": 11.0, "04": 13.0}, old, 0.005) == ["03"])
ok("rien d'oublié : rien à garder", yh.missing_sessions({**old, "04": 13.0}, old, 0.005) == [])
ok("split entre-temps (échelle divisée par 2) : ancienne séance refusée", yh.missing_sessions({"01": 5.0, "02": 5.5, "04": 6.5}, old, 0.005) == [])
ok("séances d'avant le début demandé : pas reprises", yh.missing_sessions({"02": 11.0, "04": 13.0}, old, 0.005) == ["03"])
ok("source vide : rien n'est inventé", yh.missing_sessions({}, old, 0.005) == [])
row = lambda c: {"c": c, "op": c, "h": c, "l": c, "v": 1}
ser = {"XLK": {"01": row(10.0), "03": row(12.0)}, "NEW": {"03": row(5.0)}}
arr = lambda *v: {k: list(v) for k in ("c", "op", "h", "l", "v")}
kept = fs.keep_holes(ser, {"dates": ["01", "02"], "symbols": [{"s": "XLK", **arr(10.0, 11.0)}, {"s": "OLD", **arr(1.0, 1.0)}]})
ok("ETF : séance remise pour le symbole, retiré de la liste ignoré", kept == ["02"] and ser["XLK"]["02"]["c"] == 11.0 and set(ser) == {"XLK", "NEW"}, kept)
ok("premier passage, aucun fichier publié : accepté", fs.keep_holes({"XLK": {"01": row(1.0)}}, None) == [] and yh.load_js(ROOT / "absent.js") is None)
sys.exit(1 if bad else 0)
