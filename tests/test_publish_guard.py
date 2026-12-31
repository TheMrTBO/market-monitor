#!/usr/bin/env python3
"""Test : une source en panne ne bloque plus les autres (publish_guard.py, contrôle avant publication de update.yml).

Dans un dépôt Git temporaire, à une date figée (le lendemain de la dernière séance commitée), sans réseau :
  - passage normal : rien n'est annulé, statut inchangé ;
  - BTC muet depuis des jours : lui seul rétabli et « en échec », QQQ / IWM et VIX du jour publiés ;
  - fichier corrompu, fichier absent du dépôt, fichiers générés invalides : seule la source concernée revient en arrière ;
  - Stockbee arrêté : le reste avance ; source à passage séparé trop ancienne : signalée, jamais annulée ;
  - update.yml : contrôle branché, annulation générale réservée au plantage du contrôle, statut compris.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
DATA = ["stockbee_data.js", "stockbee_market_monitor.csv", "breadth_data.js", "tv_breadth_data.js", "vix_data.js", "prices_data.js", "btc_data.js",
        "sectors_data.js", "postmarket_data.js", "short_data.js", "etf_themes_data.js", "status_data.js"]
GEN = ["industries_data.js", "tickers_data.js"]
fails = 0


def check(label, ok, info=""):
    global fails
    print(("ok     " if ok else "ECHEC  ") + label + ("" if ok else f" : {info}"))
    fails += not ok


def read(p):
    t = p.read_text()
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


def write(p, data):
    t = p.read_text()
    p.write_text(t[:t.index("=") + 1] + " " + json.dumps(data) + ";\n")


# Date du jour figée et âges tolérés élargis à 60 jours : une vraie panne d'une source (données commitées en retard) ne fait pas
# échouer ce test. Vue TradingView (copie figée, ancienne) limitée à sa structure ; ses seuils sont testés ailleurs.
RUNNER = """
import sys, datetime
T = datetime.date.fromisoformat(sys.argv[1])
class D(datetime.date):
    @classmethod
    def today(cls): return T
import validate_data
validate_data.date = D
fresh = validate_data.fresh
validate_data.fresh = lambda name: {k: 60 if k == 'max_age' else v for k, v in fresh(name).items()}
validate_data.CHECKS["industries"] = lambda data, today: [] if data.get("sectors") else ["industries : aucun secteur"]
validate_data.check_industries = lambda data, today, folder=None: validate_data.CHECKS["industries"](data, today)
import publish_guard
from pathlib import Path
sys.exit(publish_guard.main(Path(sys.argv[2])))
"""


def main():
    with tempfile.TemporaryDirectory() as tmp:
        work, snap, out = Path(tmp) / "depot", Path(tmp) / "copie", Path(tmp) / "sortie"
        work.mkdir()
        for p in [*ROOT.glob("*.py"), *(ROOT / f for f in DATA)]:
            shutil.copy(p, work / p.name)
        for d in ("config", ".github"):
            shutil.copytree(ROOT / d, work / d)
        git = lambda *a: subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=work, check=True, capture_output=True)
        git("init", "-q"), git("add", "-A"), git("commit", "-qm", "base")
        day = date.fromisoformat(max(read(work / "vix_data.js")[-1][0], read(work / "btc_data.js")[-1][0])) + timedelta(days=1)

        def fresh():                                    # état d'avant contrôle : dépôt propre, fichiers générés, statut du passage
            git("checkout", "-q", "HEAD", "--", ".")
            for d in (work, snap):
                d.mkdir(exist_ok=True)
                shutil.rmtree(d / "industries", ignore_errors=True)
                shutil.copytree(FIX / "industries", d / "industries")
                for f in GEN:
                    shutil.copy(FIX / f, d / f)
            v = read(work / "vix_data.js")              # donnée nouvelle du passage : la séance du jour
            write(work / "vix_data.js", v + [[day.isoformat(), *v[-1][1:]]])
            p = read(work / "prices_data.js")
            for n in ("QQQ", "IWM"):
                p[n].append([day.isoformat(), *p[n][-1][1:]])
            write(work / "prices_data.js", p)
            st = read(work / "status_data.js")
            st["sources"].setdefault("btc", {"attempts": 1, "last": read(work / "btc_data.js")[-1][0]})
            for s in st["sources"].values():
                s.update(ok=True)
                s.pop("error", None)
            st["sources"]["vix"]["last"] = day.isoformat()
            write(work / "status_data.js", st)
            out.write_text("")

        def run(today=day):
            r = subprocess.run([sys.executable, "-c", RUNNER, today.isoformat(), str(snap)], cwd=work, capture_output=True, text=True,
                               env={**os.environ, "GITHUB_OUTPUT": str(out)}, timeout=60)
            return r, read(work / "status_data.js")["sources"]

        vix_new = lambda: read(work / "vix_data.js")[-1][0] == day.isoformat()
        committed = lambda f: (work / f).read_bytes() == subprocess.run(["git", "show", f"HEAD:{f}"], cwd=work, capture_output=True).stdout

        fresh()
        st0 = (work / "status_data.js").read_bytes()
        r, _ = run()
        check("passage normal : code 0, VIX du jour gardé, statut inchangé",
              r.returncode == 0 and vix_new() and (work / "status_data.js").read_bytes() == st0, r.stdout[-600:] + r.stderr[-600:])
        check("contrôle allé au bout : handled=true", "handled=true" in out.read_text())

        fresh()
        write(work / "btc_data.js", [b for b in read(work / "btc_data.js") if b[0] <= (day - timedelta(days=70)).isoformat()])
        r, st = run()
        check("BTC muet : échec signalé (code 1, handled)", r.returncode == 1 and "handled=true" in out.read_text(), r.stderr[-600:])
        check("BTC muet : BTC revenu à la version du dépôt", committed("btc_data.js"))
        check("BTC muet : BTC « en échec », raison et date publiée exactes",
              st["btc"]["ok"] is False and "btc" in st["btc"]["error"] and st["btc"]["last"] == read(work / "btc_data.js")[-1][0], st["btc"])
        check("BTC muet : QQQ / IWM du jour publiés", all(read(work / "prices_data.js")[n][-1][0] == day.isoformat() for n in ("QQQ", "IWM")) and st["prices"]["ok"])
        check("BTC muet : VIX du jour publié et ✓ exact", vix_new() and st["vix"]["ok"] and st["vix"]["last"] == day.isoformat())
        check("BTC muet : aucune autre source en échec", [k for k, s in st.items() if not s["ok"]] == ["btc"])

        fresh()                                         # l'inverse : Yahoo muet, BTC du jour publié
        p = read(work / "prices_data.js")
        write(work / "prices_data.js", {n: [b for b in p[n] if b[0] <= (day - timedelta(days=70)).isoformat()] for n in ("QQQ", "IWM")})
        rows = read(work / "btc_data.js")
        write(work / "btc_data.js", rows + [[day.isoformat(), *rows[-1][1:]]])
        r, st = run()
        check("Yahoo muet : QQQ / IWM rétablis et seuls en échec, BTC du jour publié",
              committed("prices_data.js") and [k for k, s in st.items() if not s["ok"]] == ["prices"] and read(work / "btc_data.js")[-1][0] == day.isoformat(), st)

        fresh()
        (work / "sectors_data.js").write_text("window.SECTORS = {tronqué")
        (work / "tv_breadth_data.js").write_text("window.TV_BREADTH = {tronqué")
        git("rm", "-q", "--cached", "tv_breadth_data.js"), git("commit", "-qm", "sans relevé TradingView")
        r, st = run()
        check("fichier corrompu : rétabli, VIX publié", committed("sectors_data.js") and not st["sectors"]["ok"] and vix_new(), r.stderr[-600:])
        check("fichier corrompu sans version précédente : retiré", not (work / "tv_breadth_data.js").exists() and st["tv_breadth"]["last"] is None)
        git("reset", "-q", "--hard", "HEAD~1")

        fresh()
        write(work / "industries_data.js", {"asof": day.isoformat(), "sectors": [], "industries": []})
        (work / "industries" / "intrus.js").write_text("x")
        r, st = run()
        same = {q.name: q.read_bytes() for q in (work / "industries").glob("*")} == {q.name: q.read_bytes() for q in (snap / "industries").glob("*")}
        check("fichiers générés invalides : copie d'avant remise en bloc, VIX publié",
              same and (work / "industries_data.js").read_bytes() == (snap / "industries_data.js").read_bytes() and not st["industries"]["ok"] and vix_new(), r.stderr[-600:])

        fresh()                                         # Stockbee arrêté : fichier inchangé et trop ancien ; statut déjà en échec
        sb = read(work / "stockbee_data.js")
        sb["rows"] = [x for x in sb["rows"] if x[0] <= (day - timedelta(days=70)).isoformat()]
        write(work / "stockbee_data.js", sb)
        git("add", "stockbee_data.js"), git("commit", "-qm", "Stockbee arrêté")
        s0 = read(work / "status_data.js")
        s0["sources"]["stockbee"].update(ok=False, error="raison du robot")
        write(work / "status_data.js", s0)
        r, st = run()
        check("Stockbee arrêté : lui seul en échec, sa raison gardée, le reste avance",
              [k for k, s in st.items() if not s["ok"]] == ["stockbee"] and st["stockbee"]["error"] == "raison du robot"
              and st["stockbee"]["last"] == sb["rows"][-1][0] and vix_new(), (st["stockbee"], r.stdout[-900:]))
        git("reset", "-q", "--hard", "HEAD~1")

        fresh()
        sh = read(work / "short_data.js")
        sh["updated"] = (day - timedelta(days=90)).isoformat() + "T00:00:00+00:00"
        write(work / "short_data.js", sh)
        kept = (work / "short_data.js").read_bytes()
        r, st = run()
        check("passage séparé trop ancien : signalé, jamais annulé, sans faux échec ailleurs",
              r.returncode == 1 and "::warning::short" in r.stdout and (work / "short_data.js").read_bytes() == kept and all(s["ok"] for s in st.values()) and vix_new(), r.stdout[-600:])

        fresh()
        (work / "status_data.js").write_text("window.STATUS = {tronqué")
        r, _ = (subprocess.run([sys.executable, "-c", RUNNER, day.isoformat(), str(snap)], cwd=work, capture_output=True, text=True,
                               env={**os.environ, "GITHUB_OUTPUT": str(out)}), None)
        check("contrôle planté : pas de handled=true, le filet de sécurité prend le relais", r.returncode != 0 and "handled" not in out.read_text())

    sys.path.insert(0, str(ROOT))
    import mmconfig
    steps = mmconfig.steps
    mmconfig.steps = lambda: [*steps(), {**steps()[0], "name": "x", "restore": ["x_data.js"], "output": "x_data.js"}]
    errs = [e for e in mmconfig.check() if "x_data.js" in e and "update.yml" in e]
    mmconfig.steps = steps
    check("--check : nouvelle source oubliée dans update.yml détectée (enregistrement et annulation)", len(errs) == 2, errs)

    wf = (ROOT / ".github" / "workflows" / "update.yml").read_text()
    step = lambda name: re.search(r"- name: " + re.escape(name) + r".*?(?=\n      - |\Z)", wf, re.S)
    cancel = step("Annuler tout le passage")
    check("update.yml : contrôle source par source, avant l'enregistrement",
          'python publish_guard.py "$RUNNER_TEMP/generes"' in wf and wf.index("publish_guard.py \"") < wf.index("bash ci/publier.sh"))
    check("update.yml : annulation générale réservée au plantage du contrôle, statut compris",
          bool(cancel) and "outputs.handled != 'true'" in cancel[0] and "status_data.js" in cancel[0])
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
