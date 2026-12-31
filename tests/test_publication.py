#!/usr/bin/env python3
"""Test : aucun code non testé n'est enregistré ni publié (ci/publier.sh, ci/commun.sh, job « tests » des workflows).

Dépôts Git temporaires, vrais scripts, suite de tests simulée (échoue si code.py contient « casse ») :
  - code sain : données enregistrées sans nouveau test ; code arrivé pendant le passage : testé, puis publié ou refusé ;
  - refus : ni commit sur main, ni changed=true (donc pas de publication) ;
  - workflows : tous ceux qui publient commencent par les tests, extraient le commit testé et passent par ci/publier.sh.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
bad = 0


def check(name, cond, info=""):
    global bad
    print(("ok     " if cond else "ECHEC  ") + name + ("" if cond else f" : {info}"))
    bad += not cond


def git(cwd, *a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


SUITE = 'echo passage >> "$COMPTEUR"\n! grep -q casse code.py\n'


class Depot:
    def __init__(self, tmp):
        self.tmp = Path(tmp)
        self.bare, self.dev, self.robot = (self.tmp / n for n in ("main.git", "dev", "robot"))
        self.compteur, self.sortie = self.tmp / "compteur", self.tmp / "sortie"
        git(self.tmp, "init", "-q", "--bare", "-b", "main", str(self.bare))
        git(self.tmp, "clone", "-q", str(self.bare), str(self.dev))
        git(self.dev, "checkout", "-q", "-B", "main")
        shutil.copytree(ROOT / "ci", self.dev / "ci")
        (self.dev / "tests").mkdir()
        self.push({"tests/run_all.sh": SUITE, "code.py": "ok\n", "config_data.js": "1\n", "a_data.js": "1\n", "b_data.js": "1\n"})
        self.extraire()

    def push(self, files):
        git(self.dev, "pull", "-q", "--rebase", "origin", "main") if git(self.bare, "branch") else None
        for f, t in files.items():
            (self.dev / f).write_text(t)
        git(self.dev, "add", "-A"), git(self.dev, "commit", "-qm", "dev"), git(self.dev, "push", "-q", "origin", "HEAD:main")

    def extraire(self):          # comme actions/checkout : un seul commit, tête détachée
        shutil.rmtree(self.robot, ignore_errors=True)
        git(self.tmp, "clone", "-q", "--depth", "1", self.bare.as_uri(), str(self.robot))
        git(self.robot, "checkout", "-q", "--detach")
        self.teste = self.empreinte()

    def empreinte(self):
        return subprocess.run(["bash", "-c", ". ci/commun.sh; empreinte_code"], cwd=self.robot, check=True, capture_output=True, text=True).stdout.strip()

    def publier(self, data, **env):
        for f, t in data.items():
            (self.robot / f).write_text(t)
        self.compteur.write_text(""), self.sortie.write_text("")
        r = subprocess.run(["bash", "ci/publier.sh", "Données", "a_data.js", "absent_data.js"], cwd=self.robot, capture_output=True, text=True,
                           env={**os.environ, "CODE_TESTE": self.teste, "GITHUB_OUTPUT": str(self.sortie), "COMPTEUR": str(self.compteur),
                                "PAUSE_ESSAIS": "0", **env}, timeout=60)
        return r.returncode, self.sortie.read_text().strip(), len(self.compteur.read_text().split()), r.stdout + r.stderr

    main = property(lambda self: git(self.bare, "rev-parse", "main"))
    lire = lambda self, f: git(self.bare, "show", f"main:{f}")


def scripts():
    with tempfile.TemporaryDirectory() as tmp:
        d = Depot(tmp)
        r = d.publier({"a_data.js": "2\n"})
        check("code sain : données enregistrées, publication, aucun nouveau test", r[:3] == (0, "changed=true", 0) and d.lire("a_data.js") == "2", r)

        d.extraire()
        avant = d.main
        r = d.publier({})
        check("aucun changement : ni commit ni publication", r[:3] == (0, "changed=false", 0) and d.main == avant, r)
        r = d.publier({}, FORCER="true")
        check("aucun changement, publication forcée : pas de commit", r[:3] == (0, "changed=true", 0) and d.main == avant, r)

        d.push({"b_data.js": "2\n"})
        r = d.publier({"a_data.js": "3\n"})
        check("données arrivées pendant le passage : pas de nouveau test, les deux gardées",
              r[:3] == (0, "changed=true", 0) and (d.lire("a_data.js"), d.lire("b_data.js")) == ("3", "2"), r)

        d.extraire()
        d.push({"code.py": "ok 2\n"})
        r = d.publier({"a_data.js": "4\n"})
        check("code sain arrivé pendant le passage : testé une fois, puis publié",
              r[:3] == (0, "changed=true", 1) and (d.lire("a_data.js"), (d.robot / "code.py").read_text()) == ("4", "ok 2\n"), r)

        d.extraire()
        d.push({"code.py": "casse\n"})
        avant = d.main
        r = d.publier({"a_data.js": "5\n"})
        check("code cassé arrivé pendant le passage : refus, main inchangé, pas de publication", r[:3] == (1, "", 1) and d.main == avant, r)
        d.extraire()
        r = d.publier({}, FORCER="true", CODE_TESTE="")
        check("empreinte absente : tests relancés, code cassé non publié même sans commit", r[:3] == (1, "", 1) and d.main == avant, r)

        a = d.empreinte()
        d.push({"config_data.js": "2\n"})
        d.extraire()
        b = d.empreinte()
        d.push({"a_data.js": "9\n"})
        d.extraire()
        check("empreinte : change avec config_data.js, pas avec les données", a != b and b == d.empreinte(), (a, b, d.empreinte()))


def workflows():
    wfs = [p for p in sorted((ROOT / ".github" / "workflows").glob("*.yml")) if "deploy-pages" in p.read_text() or "contents: write" in p.read_text()]
    check("workflows qui publient : au moins 5", len(wfs) >= 5, [p.name for p in wfs])
    for p in wfs:
        text = p.read_text()
        jobs = dict(re.findall(r"^  (\w+):\n((?:(?:    .*)?\n)+)", text.split("\njobs:\n", 1)[1], re.M))
        data = [j for n, j in jobs.items() if n not in ("tests", "deploy")]
        check(f"{p.name} : tests d'abord, commit testé extrait, publication seulement si le site est prêt",
              "uses: ./.github/workflows/ci.yml" in jobs.get("tests", "") and len(data) == 1 and "    needs: tests\n" in data[0]
              and data[0].count("ref: ${{ needs.tests.outputs.sha }}") == 1 and "ref: main" not in data[0]
              and "CODE_TESTE: ${{ needs.tests.outputs.code }}" in data[0]
              and re.search(r"if: \$\{\{ !cancelled\(\) && needs\.\w+\.outputs\.site == 'success' \}\}", jobs.get("deploy", "")), sorted(jobs))
        check(f"{p.name} : écriture sur main par ci/publier.sh seulement", text.count("bash ci/publier.sh ") == 1 and not re.search(r"git (push|commit)", text))
        files = re.search(r"bash ci/publier\.sh .*\)\" (.*)", text).group(1).split()
        out = subprocess.run(["bash", "-c", ". ci/commun.sh; sans_donnees"], cwd=ROOT, input="\n".join(files) + "\n", capture_output=True, text=True).stdout
        check(f"{p.name} : fichiers enregistrés reconnus comme données", files and not out, out)


scripts()
workflows()
sys.exit(1 if bad else 0)
