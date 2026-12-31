#!/usr/bin/env python3
"""Test : copies de l'historique Polygon dans le cache Actions (history_cache.py, config/storage.toml [history_cache]).

  - contenu identique (même réécrit, clés dans un autre ordre) : pas de copie ; nouvelle séance : une copie
  - séance perdue, fichier illisible ou état d'avant absent : copie refusée (code 1, save=false) ; élagage normal accepté
  - reconstruction : préfixe à part tant que l'historique est incomplet, même si le cache n'a manqué qu'une fois
  - mmconfig.py --check : préfixes et dossier des workflows conformes à la config, écriture par update.yml seul
Aucun accès réseau. Sortie : code 0 si tout est conforme.
"""
import contextlib
import gzip
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import history_cache as hc  # noqa: E402
import mmconfig  # noqa: E402

FAILS = []
FULL, PART = hc.CFG["prefix"], hc.CFG["rebuild_prefix"]
KEY = FULL + "123-1"


def check(label, cond, detail=""):
    print(("ok     " if cond else "ECHEC  ") + label + (f"  ({detail})" if detail and not cond else ""))
    if not cond:
        FAILS.append(label)


def day(root, d, rows):
    (root / "history").mkdir(parents=True, exist_ok=True)
    with gzip.open(root / "history" / f"{d}.json.gz", "wt") as f:
        json.dump({"adjusted": False, "ohlc": True, "rows": rows}, f)


def fill(root, n):
    shutil.rmtree(root, ignore_errors=True)
    for i in range(1, n + 1):
        day(root, f"2026-01-{i:02d}", {"A": [1, 2, 3, 4, 5]})
    day(root, "2026-01-31", {})                          # jour férié : ni une séance, ni un fichier illisible
    (root / "splits.json").write_text('{"a": 1, "b": 2}')


def run(root, change=lambda: None, key=KEY, **kw):
    before = hc.manifest(root)
    change()
    try:
        return hc.decide(root, before, key, **{"sessions": 5, "keep": 20, **kw})[:2]
    except ValueError as e:
        return str(e)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / hc.CFG["folder"]
        last, first = root / "history" / "2026-01-06.json.gz", root / "history" / "2026-01-01.json.gz"
        fill(root, 6)
        check("rien de changé : pas de copie", run(root) == (False, FULL))
        check("json réécrit dans un autre ordre : pas de copie",
              run(root, lambda: (root / "splits.json").write_text('{"b": 2, "a": 1}')) == (False, FULL))
        check("fichier temporaire : pas de copie", run(root, lambda: (root / "history" / "x.json.tmp").write_text("x")) == (False, FULL))
        check("splits modifiés : une copie", run(root, lambda: (root / "splits.json").write_text('{"a": 3}')) == (True, FULL))
        check("nouvelle séance : une copie", run(root, lambda: day(root, "2026-01-07", {"A": [1, 1]})) == (True, FULL))

        r = run(root, last.unlink)
        check("séance perdue : refus", isinstance(r, str) and "perdu" in r, r)
        fill(root, 6)
        r = run(root, lambda: last.write_bytes(last.read_bytes()[:20]))
        check("séance tronquée : refus", isinstance(r, str) and "illisible" in r, r)
        fill(root, 6)
        r = run(root, (root / "splits.json").unlink)
        check("splits perdus : refus", isinstance(r, str) and "perdu" in r, r)
        fill(root, 6)
        r = run(root, first.unlink, keep=20)
        check("plus ancienne séance perdue avant la limite de conservation : refus", isinstance(r, str), r)
        fill(root, 6)
        r = run(root, lambda: (day(root, "2026-01-07", {"A": [1, 1]}), first.unlink()), keep=6)
        check("élagage normal (fetch_history.prune) : une copie", r == (True, FULL), r)

        # le cache n'a rien rendu : reconstruction par morceaux
        shutil.rmtree(root)
        check("rien à enregistrer : pas de copie", run(root, key="") == (False, FULL))
        r = run(root, lambda: fill(root, 3), key="")
        check("reconstruction incomplète : préfixe à part", r == (True, PART), r)
        check("reconstruction sans progrès : pas de copie", run(root, key=PART + "1-1") == (False, PART))
        r = run(root, lambda: day(root, "2026-01-04", {"A": [1, 1]}), key=PART + "1-1")
        check("reconstruction qui avance (jour férié non compté) : préfixe à part", r == (True, PART), r)
        r = run(root, lambda: day(root, "2026-01-05", {"A": [1, 1]}), key=PART + "1-1")
        check("reconstruction terminée : préfixe normal", r == (True, FULL), r)

        # ligne de commande, comme dans update.yml
        hc.HERE, state = Path(tmp), Path(tmp) / "etat.json"

        def cli(*a):
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = hc.main(list(a))
            return code, out.getvalue().split(), err.getvalue()
        fill(root, 6)
        check("before : rien sur la sortie", cli("before", str(state))[:2] == (0, []))
        r = cli("after", str(state), KEY)
        check("after : sortie prête pour GITHUB_OUTPUT", r[:2] == (0, ["save=false", f"prefix={FULL}"]), r)
        last.unlink()
        r = cli("after", str(state), KEY)
        check("refus : code 1, save=false, erreur visible", r[:2] == (1, ["save=false"]) and "::error::" in r[2], r)
        r = cli("after", str(Path(tmp) / "absent.json"), KEY)
        check("état d'avant absent : refus", r[:2] == (1, ["save=false"]), r)

        # contrôle des workflows
        wf = Path(tmp) / "workflows"
        shutil.copytree(ROOT / ".github" / "workflows", wf)
        real, mmconfig.WORKFLOWS = mmconfig.WORKFLOWS, wf
        errs = lambda: [e for e in mmconfig.check() if "historique" in e]
        try:
            check("workflows du dépôt conformes", errs() == [], errs())
            for name, old, new in (("intraday.yml", "restore-keys: historique-", "restore-keys: autre-"),
                                   ("update.yml", "            reprise-\n", ""),
                                   ("update.yml", "steps.history_state.outputs.prefix", "github.sha")):
                text = (wf / name).read_text()
                (wf / name).write_text(text.replace(old, new))
                check(f"--check signale {name} sans « {old.strip()} »", old in text and any(name in e for e in errs()), errs())
                (wf / name).write_text(text)
        finally:
            mmconfig.WORKFLOWS = real
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
