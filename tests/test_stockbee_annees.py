#!/usr/bin/env python3
"""Test : passage d'année de Stockbee (fetch_stockbee.py) sans intervention, sans réseau (réponses du Google Sheet simulées).

Onglet 2027 trouvé dans la liste publique, puis 2028 ; onglet pas encore ouvert, page en panne, colonnes changées : les années
connues restent publiées ; année en cours déjà connue : aucune requête en plus ; mmconfig.py --check ne dépend plus de la date.
"""
import contextlib
import io
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
try:
    import requests  # noqa: F401
except ImportError:                       # CI : aucune dépendance installée
    requests = types.ModuleType("requests")
    requests.RequestException = type("RequestException", (OSError,), {})
    sys.modules["requests"] = requests
import fetch_stockbee as fs      # noqa: E402
import mmconfig                  # noqa: E402

fails = 0
HEAD = "Date,Up 4,Down 4,5 day ratio,10 day  ratio ,a,b,c,d,e,f,g,h,Universe,T2108,S&P\n"


def check(label, ok, info=""):
    global fails
    print(("ok     " if ok else "ECHEC  ") + label + ("" if ok else f" : {info}"))
    fails += not ok


def tab(name, gid):                       # même écriture que la page publique du Sheet (relevée le 23/12/2026)
    return (f'items.push({{name: "{name}", pageUrl: "https:\\/\\/docs.google.com\\/spreadsheets\\/d\\/x\\/pubhtml\\/sheet?headers\\x3dfalse&gid={gid}", '
            f'gid: "{gid}",initialSheet: ("{gid}" == gid)}});')


class Resp:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        pass


def play(year, tabs, csvs, down=False):
    """Lance new_tabs(year) avec un Sheet simulé ; renvoie (résultat, nombre de requêtes, journal)."""
    calls = []

    def get(url, params=None, timeout=None):
        calls.append(url)
        if url.endswith("/pubhtml"):
            if down:
                raise fs.requests.RequestException("hors ligne")
            return Resp("".join(tab(*t) for t in tabs))
        return Resp(csvs[params["gid"]])
    old, fs.requests.get = getattr(fs.requests, "get", None), get
    log = io.StringIO()
    try:
        with contextlib.redirect_stdout(log):
            return fs.new_tabs(year), len(calls), log.getvalue()
    finally:
        fs.requests.get = old


fs.GIDS = {2025: 25, 2026: 26}
base = [("2026", 26), ("Chart 2026", 926), ("2025", 25), ("Copy of 2008 reformatted", 8)]
row = lambda d: f"{d},1,2,3,4,5,6,7,8,9,10,11,12,6500,50,6000\n"
ok26 = {26: HEAD + row("12/31/2026")}

check("liste des onglets : années seules (ni graphiques ni copies)", fs.list_tabs("".join(tab(*t) for t in base)) == {2026: 26, 2025: 25})
got, n, _ = play(2026, base, ok26)
check("année en cours connue : aucune requête en plus", got == {} and n == 0)
got, _, log = play(2027, base, ok26)
check("1er janvier 2027, onglet pas encore ouvert : signalé, pas bloquant", got == {} and "2027 pas encore ouvert" in log, log)
got, _, _ = play(2027, [("2027", 27), *base], {**ok26, 27: HEAD.replace("Up 4", "UP  4 ") + row("1/4/2027")})
check("onglet 2027 trouvé (espaces et casse ignorés)", got == {2027: 27}, got)
got, _, _ = play(2028, [("2028", 28), ("2027", 27), *base], {**ok26, 27: HEAD, 28: HEAD})
check("2028 : 2027 et 2028 trouvés sans toucher à la configuration", got == {2027: 27, 2028: 28}, got)
got, _, log = play(2027, [("2027", 27), *base], {**ok26, 27: HEAD.replace("Up 4", "Autre chose")})
check("colonnes changées : onglet refusé et signalé", got == {} and "colonnes differentes" in log, log)
got, _, log = play(2027, base, ok26, down=True)
check("liste injoignable : années connues gardées", got == {} and "impossible" in log, log)

got, _, log = play(2027, [("Feuille", 1)], ok26)
check("page Google modifiée : message exact, années connues gardées", got == {} and "liste des onglets illisible" in log, log)

real = mmconfig.datetime


class Future(real):
    @classmethod
    def now(cls, tz=None):
        return real.now(tz).replace(year=2028, month=1, day=3)


mmconfig.datetime = Future
check("mmconfig --check valide en janvier 2028", mmconfig.check() == [], mmconfig.check())
mmconfig.datetime = real
sys.exit(1 if fails else 0)
