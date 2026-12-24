#!/usr/bin/env python3
"""Archives de l'onglet Secteurs (archive_secteurs.py), sans réseau : alignement des cours, format, puis contrôle des fichiers
publiés (archives/<année>.js et cours par action) avec les règles de validate_data.check_industries."""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import archive_secteurs as ar
import mmconfig
import validate_data as vd

bad = 0


def ok(label, cond, extra=""):
    global bad
    bad += not cond
    print(("ok     " if cond else "ECHEC  ") + label + (f" : {extra}" if extra != "" else ""))


def load(path):
    t = Path(path).read_text()
    return json.loads(t[t.index("] = ") + 4:].strip().rstrip(";"))


# cours fictifs : 400 jours ouvrés ; A et B toute la période, C cotée après l'année, un jour férié rempli par A seule
days, d = [], date(2023, 7, 3)
while d < date(2025, 2, 1):
    if d.weekday() < 5 and d.day != 25 and d != date(2024, 7, 4):   # le 25 de chaque mois tient lieu de jours fériés (≈ 252 séances par an)
        days.append(d.isoformat())
    d += timedelta(days=1)
bar = lambda c: (c, c * 1.02, c * 0.98, c, 1_000_000)
raw = {t: {x: bar(10 + i * 0.05) for i, x in enumerate(days)} for t in ("A", "B", "D")}
raw["A"]["2024-07-04"] = bar(15)
raw["C"] = {x: bar(20) for x in days if x >= "2025"}
nan = float("nan")
raw["B"][days[200]] = (nan, nan, nan, 20.0, nan)
dates, close, vol, ohlc = ar.series(raw, 2024, min_share=0.5)
ok("séances : recul puis année seule, jour férié écarté", dates[ar.WARMUP][:4] == "2024" and dates[ar.WARMUP - 1][:4] == "2023"
   and dates[-1][:4] == "2024" and "2024-07-04" not in dates, f"{dates[0]} -> {dates[-1]}")
ok("action cotée après l'année : absente", set(close) == {"A", "B", "D"})
k = dates.index(days[200])
ok("séance sans OHLC ni volume : clôture gardée, reste vide", close["B"][k] == 20 and vol["B"][k] is None and ohlc["B"][1][k] is None)
M = [{"s": s, "n": s, "cap": 1e9, "sec": "X", "ind": "G"} for s in ("A", "B", "C", "D")]
p, files = ar.build(2024, M, raw)
ok("fichier de l'année : préfixe, leaders de l'année seulement", p["industries"][0]["f"] == "2024/g" and list(files) == ["2024/g"]
   and p["leaders"]["start"] == ar.WARMUP and p["leaders"]["start"] + len(p["leaders"]["days"]) == len(p["dates"]) and p["stocks"]["n"] == 3)
with tempfile.TemporaryDirectory() as tmp:
    ar.write(2024, p, files, tmp)
    ok("écriture relue à l'identique", load(Path(tmp) / "2024.js") == json.loads(json.dumps(p)) and load(Path(tmp) / "2024" / "g.js")["rows"][0][0] == "A")

# suite des cases (archives/suite.js) : largeur et rotation recomptées à part sur un petit exemple
tl = ar.tiles({"dates": [f"d{i:03}" for i in range(ar.WARMUP + 3)], "stocks": {"b": [50.0] * (ar.WARMUP + 3)},
               "industries": [{"n": 3, "c": [100 + i for i in range(ar.WARMUP + 3)]}, {"n": 3, "c": [500 - i for i in range(ar.WARMUP + 3)]},
                              {"n": 1, "c": [100 + i for i in range(ar.WARMUP + 3)]},
                              {"n": 5, "c": [500 - i for i in range(ar.WARMUP)] + [2000] * 3}],
               "sectors": [{"n": 9, "c": [100 + i for i in range(ar.WARMUP + 3)]}]})
ok("suite des cases : séances de l'année, groupes trop petits écartés, rotation nette", tl == [[f"d{ar.WARMUP + i:03}", 2, 3, 1, 1, 1, 50.0] for i in range(3)], tl)

fx = ar.fix_splits({"A": {"2023-12-04": (1, 2, 0.5, 1, 200), "2023-12-05": (20, 21, 19, 20, 10)}},
                   [{"s": "A", "from": "2000-01-01", "to": "2023-12-04", "factor": 20}, {"s": "Z", "from": "2000", "to": "2030", "factor": 2}])
ok("regroupement oublié par Yahoo : cours et volume remis à l'échelle, séances suivantes intactes",
   fx["A"] == {"2023-12-04": (20, 40, 10, 20, 10), "2023-12-05": (20, 21, 19, 20, 10)})
ok("séances fausses retirées, les autres gardées", ar.drop_sessions({"A": {"1": 1, "2": 2, "3": 3}}, [{"s": "A", "from": "1", "to": "2"}, {"s": "Z", "from": "1", "to": "2"}]) == {"A": {"3": 3}})


def refused(part, rows):
    try:
        ar.check_batch(part, rows, limit=0.25)
    except SystemExit:
        return True
    return False


ok("lot Yahoo troué refusé, lot normal accepté", refused(list("ABCD"), {"A": {"d": 1}, "B": {"d": 1}}) and not refused(list("ABCD"), dict.fromkeys("ABC", {"d": 1})))
q = lambda c: (c, c, c, c, 1)
ok("saut de cours signalé dans les deux sens, mouvement normal ignoré",
   ar.jumps({"A": {"1": q(1), "2": q(20)}, "B": {"1": q(20), "2": q(1)}, "C": {"1": q(1), "2": q(2)}}, limit=4) == [("A", "2", 20.0), ("B", "2", 0.05)])

per = mmconfig.load("display")["sectors"]["period"]
for y in per["archives"]:
    a = load(ROOT / per["folder"] / f"{y}.js")
    asof = date.fromisoformat(a["asof"])
    errs = [e for e in vd.check_industries(a, asof + timedelta(days=1), ROOT / per["folder"])
            if mmconfig.load("industries")["output"]["tickers_file"] not in e and "hors filtres" not in e]   # index Tickers et actions hors filtres : vue du jour seulement
    n = sum(x[:4] == str(y) for x in a["dates"])
    ok(f"archive {y} valide", not errs and 249 <= n <= 253 and asof.month == 12 and asof.day >= 28, errs or f"{n} séances, {a['stocks']['n']} actions")
    on_disk = {f"{y}/{f.stem}" for f in (ROOT / per["folder"] / str(y)).glob("*.js")}
    ok(f"archive {y} : un fichier de cours par groupe", on_disk == {i["f"] for i in a["industries"]}, len(on_disk))
with tempfile.TemporaryDirectory() as tmp:      # suite : année d'avant reprise du fichier, trou au milieu refusé
    keep, ar.PERIOD = ar.PERIOD, {**ar.PERIOD, "suite_from": 2022, "archives": [2025, 2023]}
    old = [["2022-12-30", 1, 2, 1, 2, 0, 50.0]]
    (Path(tmp) / "suite.js").write_text("window.SECTEURS_SUITE = " + json.dumps({"rows": old}) + ";")
    for y in (2023, 2024):
        ar.write(y, {**p, "dates": [d.replace("2024", str(y)) for d in p["dates"]]}, {}, tmp)
    ar.write_suite(tmp)
    got = json.loads((Path(tmp) / "suite.js").read_text().split(" = ", 1)[1].strip().rstrip(";"))["rows"]
    ok("suite : année sans archive reprise sans réseau, puis les archives", got[0] == old[0] and {r[0][:4] for r in got} == {"2022", "2023", "2024"})
    ar.write(2025, p, {}, tmp)
    (Path(tmp) / "2024.js").unlink()
    try:
        ar.write_suite(tmp)
        hole = False
    except SystemExit:
        hole = True
    ok("suite : année manquante au milieu refusée", hole)
    ar.PERIOD = keep
su = json.loads((ROOT / per["folder"] / f"{per['suite']}.js").read_text().split(" = ", 1)[1].strip().rstrip(";"))
ds = [r[0] for r in su["rows"]]
years = range(per["suite_from"], max(per["archives"]) + 1)
ok("suite publiée : toutes les années, dates croissantes sans doublon", ds == sorted(set(ds)) and all(249 <= sum(d[:4] == str(y) for d in ds) <= 253 for y in years), len(ds))
ok("suite publiée : valeurs plausibles", all(0 <= r[1] <= r[2] and r[2] > 150 and 0 <= r[3] <= r[4] and abs(r[5]) <= r[2] and 0 <= r[6] <= 100 for r in su["rows"]))
last = max(per["archives"])
ok(f"suite publiée = archive {last} recalculée", [r for r in su["rows"] if r[0][:4] == str(last)] == ar.tiles(ar.read_year(last)))
sys.exit(1 if bad else 0)
