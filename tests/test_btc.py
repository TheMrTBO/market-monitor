#!/usr/bin/env python3
"""BTC à part de QQQ / IWM (fetch_btc.py, fetch_prices.py), sans réseau ni dépendance (requests et yfinance simulés) :
  - Coinbase répond : btc_data.js écrit, trié, sans doublon ; prices_data.js pas touché ;
  - Coinbase en panne (500) ou série vide : code d'erreur, btc_data.js inchangé ;
  - Yahoo répond : prices_data.js ne contient que QQQ et IWM, sans aucun appel à Coinbase.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
fails = 0

REQUESTS = """
import os
from datetime import datetime
class RequestException(Exception): pass
class HTTPError(RequestException): pass
class R:
    def __init__(s, code, rows): s.status_code, s.rows = code, rows
    def json(s): return s.rows
    def raise_for_status(s):
        if s.status_code >= 400: raise HTTPError(str(s.status_code))
def get(url, params=None, **k):
    mode = os.environ["MODE"]
    if mode == "interdit": raise SystemExit("appel reseau inattendu : " + url)
    if mode == "panne": return R(500, None)
    if mode == "vide": return R(200, [])
    a, b = (int(datetime.fromisoformat(params[x]).timestamp()) for x in ("start", "end"))
    return R(200, [[t, 1.0, 4.0, 2.0, 3.0, 5.0] for t in range(b, a - 1, -86400)])   # récentes d'abord, bornes en double
"""
YF = """
class TS:
    def __init__(s, d): s.d = d
    def date(s):
        from datetime import date
        return date.fromisoformat(s.d)
class DF:
    def iterrows(s): return iter([(TS(d), {"Open": 2, "High": 4, "Low": 1, "Close": 3, "Volume": 9}) for d in ("2026-01-05", "2026-01-06")])
class Ticker:
    def __init__(s, n): pass
    def history(s, **k): return DF()
"""


def check(label, ok, info=""):
    global fails
    print(("ok     " if ok else "ECHEC  ") + label + ("" if ok else f" : {info}"))
    fails += not ok


def read(p):
    t = p.read_text()
    return json.loads(t[t.index("=") + 1:].strip().rstrip(";"))


with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)
    for f in ("fetch_btc.py", "fetch_prices.py", "fetch_data.py", "mmconfig.py", "yahoo_holes.py"):
        shutil.copy(ROOT / f, work / f)
    shutil.copytree(ROOT / "config", work / "config")
    (work / "requests.py").write_text(REQUESTS)
    (work / "yfinance.py").write_text(YF)
    btc, prices = work / "btc_data.js", work / "prices_data.js"
    prices.write_text("temoin")

    def run(script, mode):
        code = f"import time, runpy\ntime.sleep = lambda s: None\nrunpy.run_path({script!r}, run_name='__main__')"
        return subprocess.run([sys.executable, "-c", code], cwd=work, capture_output=True, text=True, timeout=60,
                              env={"PATH": "/usr/bin:/bin", "MODE": mode, "PYTHONPATH": str(work)})

    r = run("fetch_btc.py", "ok")
    rows = read(btc) if btc.exists() else []
    days = [b[0] for b in rows]
    check("Coinbase répond : série depuis 2019, triée, sans doublon", r.returncode == 0 and days[:1] == ["2019-01-01"] and days == sorted(set(days)), r.stderr[-400:])
    check("colonnes [date, o, h, l, c, v] dans le bon ordre", rows and rows[0][1:] == [2.0, 4.0, 1.0, 3.0, 5.0], rows[:1])
    check("prices_data.js pas touché par le BTC", prices.read_text() == "temoin")
    kept = btc.read_bytes()
    for mode in ("panne", "vide"):
        r = run("fetch_btc.py", mode)
        check(f"Coinbase « {mode} » : erreur signalée, btc_data.js inchangé", r.returncode != 0 and btc.read_bytes() == kept, r.stdout[-300:])
    r = run("fetch_prices.py", "interdit")
    check("Yahoo répond, Coinbase jamais appelé : QQQ et IWM seulement", r.returncode == 0 and list(read(prices)) == ["QQQ", "IWM"], r.stderr[-400:])

sys.exit(1 if fails else 0)
