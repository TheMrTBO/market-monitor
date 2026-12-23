#!/usr/bin/env python3
"""Test : vue TradingView de l'onglet Secteurs (fetch_industries.py), sur des données fabriquées, sans réseau.

Vérifie : ajustement des splits, filtres des actions retenues, indice équipondéré (variations moyennes chaînées, plafond),
TI65 et % de titres au-dessus de 1, fichiers écrits (un par industrie, fichiers disparus retirés, fichier inchangé non
réécrit) et contrôle de cohérence (validate_data.check_industries).
"""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import fetch_industries as fi    # noqa: E402
import validate_data             # noqa: E402

checks = {}


def check(label, cond):
    checks[label] = bool(cond)


# --- 80 séances ouvrées ; 8 actions dans 2 secteurs, 3 industries
d0 = date(2026, 6, 1)
dates = []
while len(dates) < 80:
    if d0.weekday() < 5:
        dates.append(d0.isoformat())
    d0 += timedelta(days=1)
n = len(dates)
price = {
    "AAA": [10 * 1.01 ** k for k in range(n)],                # +1 %/jour
    "BBB": [20 * 0.99 ** k for k in range(n)],                # -1 %/jour
    "CCC": [50.0] * n,                                        # stable
    "DDD": [30.0] * n,
    "EEE": [40.0] * n,
    "SPL": [100.0] * 40 + [50.0] * 40,                        # split 2-pour-1 à la séance 40 : stable une fois ajusté
    "PNY": [0.5] * n,                                         # prix sous min_price (1 $ depuis le 02/12/2026) : écarté
    "JMP": [10.0] * 50 + [40.0] * 30,                         # +300 % en un jour : plafonné à +50 % dans l'indice
}
history = {d: {t: [p[k], 500_000] for t, p in price.items()} for k, d in enumerate(dates)}
for k, d in enumerate(dates[60:], 60):                     # OHLC sur les 20 dernières séances seulement (cache en transition)
    for t, p in price.items():
        c = p[k]
        history[d][t] = [c, 500_000, c * 0.99, c * 1.03, c * 0.97]
history[dates[10]]["DDD"] = [30.0, 500]                      # un jour de faible volume ne suffit pas à l'écarter
for k in range(n - 50, n):
    history[dates[k]]["EEE"] = [40.0, 1_000]                  # volume moyen 50 j trop faible : écarté
splits = {dates[40]: {"SPL": 2.0}}
universe = set(price)
close, vol, ohlc = fi.series(dates, history, universe, splits)
check("split : clôtures avant le split divisées par le ratio", close["SPL"][0] == 50.0 and close["SPL"][-1] == 50.0)
check("split : volumes avant le split multipliés par le ratio", vol["SPL"][0] == 1_000_000)
check("OHLC lu seulement où il existe", ohlc["AAA"][0][59] is None and abs(ohlc["AAA"][1][70] - close["AAA"][70] * 1.03) < 1e-9)

cap = 1e9
tv = [
    {"name": "AAA", "description": "Alpha", "subtype": "common", "sector": "Tech", "industry": "Soft", "market_cap_basic": cap},
    {"name": "BBB", "description": "Bravo", "subtype": "common", "sector": "Tech", "industry": "Soft", "market_cap_basic": cap},
    {"name": "CCC", "description": "Charlie", "subtype": "common", "sector": "Tech", "industry": "Soft", "market_cap_basic": cap},
    {"name": "JMP", "description": "Jump", "subtype": "common", "sector": "Tech", "industry": "Chips & Co", "market_cap_basic": cap},
    {"name": "SPL", "description": "Split", "subtype": "common", "sector": "Tech", "industry": "Chips/Co", "market_cap_basic": cap},
    {"name": "DDD", "description": "Delta", "subtype": "common", "sector": "Finance", "industry": "Banks", "market_cap_basic": cap},
    {"name": "EEE", "description": "Echo", "subtype": "common", "sector": "Finance", "industry": "Banks", "market_cap_basic": cap},
    {"name": "PNY", "description": "Penny", "subtype": "common", "sector": "Finance", "industry": "Banks", "market_cap_basic": cap},
    {"name": "SML", "description": "Small", "subtype": "common", "sector": "Finance", "industry": "Banks", "market_cap_basic": 1e8},
    {"name": "PRF", "description": "Pref", "subtype": "preferred", "sector": "Finance", "industry": "Banks", "market_cap_basic": cap},
]
close["SML"], vol["SML"] = [10.0] * n, [500_000] * n
members = fi.select(tv, close, vol)
kept = sorted(m["s"] for m in members)
check("filtres : prix, volume moyen, capitalisation, sous-type", kept == ["AAA", "BBB", "CCC", "DDD", "JMP", "SPL"])
exm = lambda names, **kw: sorted(m["s"] for m in fi.select(tv, close, vol, {**fi.CFG["universe"], "exempt": names, **kw}))
check("exceptions : prix et capitalisation levés pour elles seules", exm(["PNY", "SML"]) == sorted(kept + ["PNY", "SML"]) and exm(["SML"]) == sorted(kept + ["SML"]))
check("exceptions : volume moyen toujours exigé", exm(["PNY", "SML"], min_avg_volume=10**12) == [])

idx = fi.build_index(["AAA", "BBB"], close, n)
exp = 100.0
for _ in range(1, n):
    exp *= 1 + (0.01 - 0.01) / 2
check("indice équipondéré : moyenne des variations (+1 % et -1 % -> 100)", abs(idx[-1] - exp) < 1e-9 and idx[0] == 100)
j = fi.build_index(["JMP"], close, n)
check("plafond : +300 % compté +50 %", abs(j[50] / j[49] - 1.5) < 1e-9)
check("indice : titre absent un jour ignoré ce jour-là", fi.build_index(["AAA"], {"AAA": [None] * 5 + close["AAA"][5:]}, n)[5] == 100)

ti_a = fi.ti65(close["AAA"], n - 1)
ref = (sum(close["AAA"][-7:]) / 7) / (sum(close["AAA"][-65:]) / 65)
check("TI65 = moyenne 7 / moyenne 65", abs(ti_a - ref) < 1e-12 and fi.ti65(close["AAA"], 63) is None)
scores = {t: fi.ti65_series(close[t]) for t in ["AAA", "BBB", "CCC"]}
b = fi.breadth(["AAA", "BBB", "CCC"], scores, n, min_members=3)
check("% > 1 : 1 titre sur 3 (AAA monte, BBB baisse, CCC stable)", abs(b[-1] - 33.3) < 0.1 and b[63] is None)

payload, files = fi.compute(dates, close, vol, members, keep=70, ohlc=ohlc)
inds = {i["k"]: i for i in payload["industries"]}
# 9M par séance (31/10/2026) : scan de [tv_breadth.breakouts] sur les actions retenues, depuis le cache (ajusté des splits)
bo = {"pct": 4, "min_volume": 8_900_000, "volume_up": True, "min_price": 0.8, "extended_pct": 20}
c9 = {m["s"]: [10.0] * n for m in members}
v9 = {m["s"]: [1_000_000] * n for m in members}
c9["AAA"][70], v9["AAA"][70] = 10.4, 9_000_000           # +4 % pile, 9 M > veille : retenu
c9["BBB"][71], v9["BBB"][71] = 10.39, 20_000_000         # +3,9 % : non
c9["CCC"][72], v9["CCC"][72] = 11.0, 8_900_000           # volume = 8,9 M (pas strictement au-dessus) : non
c9["DDD"][73], v9["DDD"][73], v9["DDD"][72] = 11.0, 9_000_000, 9_500_000   # volume en baisse sur la veille : non
c9["JMP"][74], c9["JMP"][73], v9["JMP"][74] = 0.79, 0.7, 20_000_000         # +13 % mais clôture < 0,80 $ : non
nn = fi.nine(c9, v9, members, payload["industries"], bo)
hits = {(r[0], k + nn["start"]) for k, day in enumerate(nn["days"]) for r in day}
check("9M par séance : formule du scan TC2000 (seuil +4 % inclus, volume > 8,9 M strict et en hausse, clôture > 0,80 $)",
      hits == {("AAA", 70)} and nn["start"] + len(nn["days"]) == n)
check("9M par séance : industrie de l'action (index des industries publiées)",
      [r for day in nn["days"] for r in day] == [["AAA", [i["k"] for i in payload["industries"]].index("Soft")]])
# bougie forte (01/11/2026) : clôture haute, range >= ADR 14 j ($) et > range de la veille ; repères de [tv_breadth.breakouts]
bq = {**bo, "candle_close_pct": 70, "candle_range_adr": 1.0, "candle_range_prev": 1.0, "adr_sessions": 14, "extended_pct": 20}
o9 = {"AAA": ([None] * n, [c + 0.05 for c in c9["AAA"]], [c - 0.05 for c in c9["AAA"]])}   # ranges de 0,1 $
h, l = o9["AAA"][1], o9["AAA"][2]
h[70], l[70] = 10.45, 10.0                                # range 0,45 $ (> ADR 0,1 et > veille), clôture 10,4 à 89 % : forte
nb = fi.nine(c9, v9, members, payload["industries"], bq, ohlc=o9)
check("9M par séance : bougie forte marquée d'un 1 (clôture haute, range ≥ ADR 14 j et > veille)",
      [r for day in nb["days"] for r in day] == [["AAA", [i["k"] for i in payload["industries"]].index("Soft"), 1]])
h[70], l[70] = 10.6, 10.0                                 # clôture 10,4 à 67 % de la bougie : faible
nb = fi.nine(c9, v9, members, payload["industries"], bq, ohlc=o9)
check("9M par séance : bougie faible sans marque (clôture sous 70 % de la bougie)", [len(r) for day in nb["days"] for r in day] == [2])
c9e = {k: list(v) for k, v in c9.items()}
c9e["AAA"][65] = 8.0                                     # 10,4 contre 8,0 cinq séances avant : +30 % ≥ 20 % → étendu (repère 2)
ne = fi.nine(c9e, v9, members, payload["industries"], bo)
check("9M par séance : titre étendu marqué 2 (+extended_pct % sur 5 séances), sans OHLC donc sans bougie forte",
      [r for day in ne["days"] for r in day] == [["AAA", [i["k"] for i in payload["industries"]].index("Soft"), 2]])
# EP probable (02/11/2026) : +10 %, volume ≥ 3 × moyenne des 50 séances d'avant, clôture ≥ 1 $ → repère 4
be = {**bo, "ep_pct": 10, "ep_vol_mult": 3, "ep_vol_sessions": 50, "ep_min_price": 1}
c9p = {k: list(v) for k, v in c9.items()}
c9p["AAA"][70] = 11.0                                    # +10 % pile, 9 M ≥ 3 × 1 M : EP
nep = fi.nine(c9p, v9, members, payload["industries"], be)
check("9M par séance : EP probable marquée 4 (+10 %, volume ≥ 3 × moyenne 50 séances d'avant, clôture ≥ 1 $)",
      [r for day in nep["days"] for r in day] == [["AAA", [i["k"] for i in payload["industries"]].index("Soft"), 4]])
v9p = {k: list(v) for k, v in v9.items()}
v9p["AAA"][40:70] = [5_000_000] * 30                     # moyenne 50 séances = 3,4 M : 9 M < 3 × 3,4 M → pas d'EP
nep = fi.nine(c9p, v9p, members, payload["industries"], be)
check("9M par séance : pas d'EP si le volume n'atteint pas 3 × la moyenne d'avant", [len(r) for day in nep["days"] for r in day] == [2])
c9p["AAA"][70] = 10.99                                   # +9,9 % : pas d'EP
nep = fi.nine(c9p, v9, members, payload["industries"], be)
check("9M par séance : pas d'EP sous +10 %", [len(r) for day in nep["days"] for r in day] == [2])
check("9M par séance : publiés dans industries_data.js (clé nine)", "nine" in payload and payload["nine"]["start"] + len(payload["nine"]["days"]) == n)
check("industries et secteurs : effectifs", inds["Soft"]["n"] == 3 and inds["Banks"]["n"] == 1
      and {s["k"]: s["n"] for s in payload["sectors"]} == {"Finance": 1, "Tech": 5})
check("noms de fichiers uniques (Chips & Co / Chips/Co)", len({i["f"] for i in payload["industries"]}) == 4
      and {inds["Chips & Co"]["f"], inds["Chips/Co"]["f"]} == {"chips-co", "chips-co-2"})
soft = files[inds["Soft"]["f"]]
check("fichier d'industrie : 70 dernières séances, une ligne par action", len(soft["dates"]) == 70 and soft["dates"][-1] == dates[-1]
      and [r[0] for r in soft["rows"]] == ["AAA", "BBB", "CCC"] and len(soft["rows"][0][3]) == 70 and soft["rows"][0][4][0] == 500)
check("fichier d'industrie : OHLC des actions (null avant le cache OHLC)", len(soft["rows"][0]) == 8
      and soft["rows"][0][5][0] is None and soft["rows"][0][6][-1] == fi.num(close["AAA"][-1] * 1.03))
check("actions TI65 > 1 : toutes les actions retenues, une valeur par séance",
      payload["stocks"]["n"] == len(members) and len(payload["stocks"]["b"]) == len(dates)
      and payload["stocks"]["b"] == fi.breadth([m["s"] for m in members], {m["s"]: fi.ti65_series(close[m["s"]]) for m in members}, len(dates)))
rvs = payload["stocks"]["rv"]
dvs = [sum(close[m["s"]][k] * vol[m["s"]][k] for m in members if close[m["s"]][k] and vol[m["s"]][k]) for k in range(len(dates))]
k = len(dates) - 1
exp_rv = round((sum(dvs[k - 4:k + 1]) / 5) / (sum(dvs[k - 49:k + 1]) / 50), 2)
check("volume en dollars relatif : 5 dernières séances ÷ 50 dernières (None avant 50 séances), secteurs et industries aussi",
      rvs[-1] == exp_rv and rvs[48] is None and rvs[49] is not None and all(len(x["rv"]) == len(dates) for x in payload["sectors"] + payload["industries"]))
check("marché de la carte de rotation : indice équipondéré de toutes les actions retenues",
      payload["stocks"]["c"] == [None if v is None else round(v, 3) for v in fi.build_index([m["s"] for m in members], close, len(dates))])
check("indices : courbe seulement (pas de bougie d'indice)", all("o" not in x for x in payload["sectors"] + payload["industries"]))
# --- groupes actifs (refonte du 27/10/2026) : leaders (+25 % sur 21 séances), grappe, thèmes, liste des leaders
fl = fi.leader_flags(close["JMP"])
check("leader : +25 % sur 21 séances (JMP ×4 à la séance 50, plus leader 21 séances après) ; AAA +23 % : non ; avant 21 séances : None",
      fl[50] == 1 and fl[70] == 1 and fl[71] == 0 and fl[49] == 0 and fl[10] is None and set(fi.leader_flags(close["AAA"])[21:]) == {0})
chips = inds["Chips & Co"]
check("leaders par industrie et de l'univers, une valeur par séance",
      chips["l"][50] == 1 and chips["l"][49] == 0 and len(chips["l"]) == len(dates) and payload["stocks"]["l"][60] == 1
      and payload["stocks"]["v"][60] == len(members) and payload["stocks"]["v"][5] == 0)
check("grappe : au moins grappe_min leaders et part ≥ grappe_ratio × celle de l'univers (« 1 » / « 0 » par séance)",
      fi.grappe([3, 3, 2], [10, 10, 2], [6, 3, 2], [100, 10, 100]) == "100" and fi.grappe([3], [10], [0], [0]) == "0"
      and set(chips["g"]) == {"0"} and len(chips["g"]) == len(dates))
lead = payload["leaders"]
ix_chips = [i["k"] for i in payload["industries"]].index("Chips & Co")
check("liste des leaders : list_sessions dernières séances (pas avant `sessions`), [symbole, industrie, gain %]",
      lead["start"] == max(fi.LD["sessions"], len(dates) - fi.LD["list_sessions"]) and lead["start"] + len(lead["days"]) == len(dates)
      and lead["days"][60 - lead["start"]] == [["JMP", ix_chips, 300]] and lead["days"][-1] == [])
_, th, _ = fi.leaders(dates, close, members, [dict(x) for x in payload["industries"]],
                      themes=[{"name": "Thème", "tickers": ["AAA", "JMP", "ZZZ", "PNY"], "etf": "XLK"}])
t0 = th[0]
check("thème : actions retenues seulement, indice et leaders comme une industrie, signal = moitié du panier leader",
      t0["m"] == ["AAA", "JMP"] and t0["n"] == 2 and t0["etf"] == "XLK" and len(t0["c"]) == len(dates) and t0["c"][0] == 100
      and t0["h"][60] == "1" and t0["h"][75] == "0" and t0["l"][60] == 1 and all(v is None for v in t0["b"]))
check("thèmes de la config : un par entrée de config/themes.toml", [t["k"] for t in payload["themes"]] == [t["name"] for t in fi.mmconfig.themes()])
_, f2 = fi.compute(dates, close, vol, members, keep=70)
check("sans OHLC en cache : pas de colonnes OHLC pour les actions", len(f2[inds["Soft"]["f"]]["rows"][0]) == 5)

with tempfile.TemporaryDirectory() as tmp:
    fi.OUT, fi.FOLDER, fi.TICKERS_OUT = Path(tmp) / "industries_data.js", Path(tmp) / "industries", Path(tmp) / "tickers_data.js"
    fi.FOLDER.mkdir()
    (fi.FOLDER / "ancienne-industrie.js").write_text("x")
    fi.write(payload, files)
    names = sorted(p.name for p in fi.FOLDER.glob("*.js"))
    check("écriture : un fichier par industrie, industrie disparue retirée", names == sorted(f + ".js" for f in files))
    p = fi.FOLDER / (inds["Soft"]["f"] + ".js")
    p.touch()
    t0 = p.stat().st_mtime_ns
    fi.write(payload, files)
    check("fichier inchangé : pas réécrit", p.stat().st_mtime_ns == t0)
    tk = fi.tickers(dates, close, vol, tv, members, dates[-1], False, ohlc=ohlc)
    fi.write(payload, files, tk)
    col = {k: i for i, k in enumerate(tk["cols"])}
    row = {r[0]: r for r in tk["rows"]}
    check("index des tickers : toutes les actions ordinaires, retenues ou non", sorted(row) == sorted(
          r["name"] for r in tv if r["subtype"] == "common") and row["PNY"][col["kept"]] == 0 and row["AAA"][col["kept"]] == 1)
    check("index des tickers : TI65, rang dans l'industrie, industrie → secteur",
          abs(row["AAA"][col["ti"]] - round(fi.ti65(close["AAA"], n - 1), 4)) < 1e-9 and row["AAA"][col["rank_ind"]] == 1
          and tk["secs"][tk["inds"][row["DDD"][col["ind"]]][1]] == "Finance" and row["PNY"][col["rank_ind"]] is None)
    nA = fi.ADR["sessions"]
    hA, lA = ohlc["AAA"][1], ohlc["AAA"][2]
    expA = round(100 * (sum(hA[k] / lA[k] for k in range(n - nA, n)) / nA - 1), 2)
    check("index des tickers : ADR " + str(nA) + " j = 100 × (moyenne(haut ÷ bas) − 1) ; sans OHLC : None",
          row["AAA"][col["adr"]] == expA and fi.adr(None, n - 1) is None and fi.adr(ohlc["AAA"][1:], 10) is None)
    scan_d, rows_back = fi.published_universe()
    check("composition publiée relue (date du scan, mêmes actions)", scan_d == dates[-1]
          and sorted(r["name"] for r in rows_back) == sorted(row) and sorted(m["s"] for m in fi.select(rows_back, close, vol)) == kept)
    check("index illisible : pas de composition", fi.published_universe(Path(tmp) / "absent.js") == (None, None))
    xf, xn = fi.extras(dates, close, vol, ohlc, tv, members, keep=70)
    check("actions hors filtres : un fichier par industrie, suffixe --hors, actions sans cours exclues",
          xn.get("Banks", "").endswith(fi.CFG["output"]["extra_suffix"]) and [r[0] for r in xf[xn["Banks"]]["rows"]] == ["EEE", "PNY", "SML"]
          and "PRF" not in str(xf) and all("AAA" != r[0] for f in xf.values() for r in f["rows"]))
    tk2 = fi.tickers(dates, close, vol, tv, members, dates[-1], False, xn)
    check("index des tickers : fichier hors filtres de l'industrie", dict((i[0], i[2]) for i in tk2["inds"])["Banks"] == xn["Banks"])
    def boom():
        raise RuntimeError("TradingView injoignable")
    called = []
    check("même séance : composition reprise, TradingView non interrogé",
          fi.composition(dates[-1], dates[-1], rows_back, scanner=lambda: called.append(1) or tv) == (rows_back, dates[-1], False) and not called)
    check("nouvelle séance : nouveau scan", fi.composition("2099-01-02", dates[-1], rows_back, scanner=lambda: tv) == (tv, "2099-01-02", False))
    check("TradingView muet : secours = dernière composition, signalé", fi.composition("2099-01-02", dates[-1], rows_back, scanner=boom)
          == (rows_back, dates[-1], True))
    try:
        fi.composition("2099-01-02", None, None, scanner=boom); stopped = False
    except SystemExit:
        stopped = True
    check("TradingView muet sans composition publiée : arrêt, fichiers non modifiés", stopped)
    text = p.read_text()
    check("format : window.TV_STOCKS[<fichier>]", text.startswith('(window.TV_STOCKS = window.TV_STOCKS || {})["soft"] = '))
    data = json.loads(fi.OUT.read_text().split("=", 1)[1].strip().rstrip(";"))
    f = dict(validate_data.fresh("industries"), min_sectors=2, min_industries=4, min_stocks=6)
    validate_data.fresh = lambda name: f                      # seuils réduits aux données fabriquées
    today = date.fromisoformat(dates[-1])
    check("contrôle : fichiers valides acceptés", validate_data.check_industries(data, today, fi.FOLDER) == [])
    ok_nine = json.loads(json.dumps(data))
    ok_nine["nine"]["days"][-1] = [["AAA", 0, 5]]                                # bougie forte + EP (1 | 4)
    bad_nine = json.loads(json.dumps(data))
    bad_nine["nine"]["days"][-1] = [["AAA", 0, 8]]                               # repère inconnu
    check("contrôle : repère EP (4) accepté dans les 9M par séance, repère inconnu refusé",
          validate_data.check_industries(ok_nine, today, fi.FOLDER) == []
          and any("9M par séance" in e for e in validate_data.check_industries(bad_nine, today, fi.FOLDER)))
    p.unlink()
    errs = validate_data.check_industries(data, today, fi.FOLDER)
    check("contrôle : fichier d'industrie manquant refusé", any("fichier(s) d'industrie" in e for e in errs))
    data["sectors"][0]["c"][3] = None
    check("contrôle : indice incomplet refusé", any("incomplet" in e for e in validate_data.check_industries(data, today)))
    data["leaders"]["days"][-11] = [["JMP", 99, 300]]
    check("contrôle : liste des leaders incohérente (industrie inconnue) refusée",
          any("groupes actifs" in e for e in validate_data.check_industries(data, today)))

# --- scanner TradingView : paramètres de la config ; liste qui atteint scan_limit (tronquée) refusée
import types
seen = {}
fake = types.ModuleType("fetch_postmarket")
is_adr = lambda payload: payload["filter"][0]["right"] == fi.CFG["universe"]["adr_type"]
adr_name = fi.CFG["universe"]["adrs"][0]
def fake_scan(payload):
    if is_adr(payload):
        seen["adr"] = payload
        return [{"d": [adr_name, "Certificat", "NASDAQ", "", "Tech", "Soft", 1e9]}]
    return seen.setdefault("p", payload) and [{"d": ["AAA", "Alpha", "NYSE", "common", "Tech", "Soft", 1e9]}]
fake.scan = fake_scan
sys.modules["fetch_postmarket"] = fake
u = fi.CFG["universe"]
rows = fi.scan_tradingview()
check("scanner : marché, type, bourses et limite lus dans config/industries.toml",
      seen["p"]["markets"] == [u["market"]] and seen["p"]["range"] == [0, u["scan_limit"]]
      and seen["p"]["filter"][0]["right"] == u["type"] and seen["p"]["filter"][1]["right"] == u["exchanges"] and rows[0]["name"] == "AAA")
check("scanner : seuls les ADR choisis sont demandés, puis traités comme des actions ordinaires",
      seen["adr"]["filter"][2] == {"left": "name", "operation": "in_range", "right": u["adrs"]}
      and [(r["name"], r["subtype"]) for r in rows] == [("AAA", u["subtype"]), (adr_name, u["subtype"])]
      and [r["name"] for r in fi.universe_rows(rows)] == ["AAA", adr_name])
check("scanner : liste d'ADR vide, aucune requête", fi.scan_adrs(None, {**u, "adrs": []}) == [])
ask = []
def new_scan(payload):
    ask.append(payload["filter"][2]["right"])
    return [{"d": [t, t, "NYSE", "", "Tech", "Soft", 1e9]} for t in ask[-1]]
def mute(payload):
    raise RuntimeError("TradingView injoignable")
got = fi.add_new_adrs([{"name": adr_name}], new_scan)
check("composition reprise : seuls les ADR nouveaux de la liste sont demandés et ajoutés",
      ask == [u["adrs"][1:]] and {r["name"] for r in got} == set(u["adrs"]) and fi.add_new_adrs(got, mute) is got)
check("composition reprise : TradingView muet, composition inchangée", fi.add_new_adrs([{"name": adr_name}], mute) == [{"name": adr_name}])
fake.scan = lambda payload: [{"d": ["T%d" % i, "", "NYSE", "common", "S", "I", 1e9]} for i in range(u["scan_limit"])]
try:
    fi.scan_tradingview(); truncated = False
except SystemExit:
    truncated = True
check("scanner : liste tronquée (limite atteinte) refusée, fichiers non modifiés", truncated)
del sys.modules["fetch_postmarket"]

# séance du soir (--soir, 22/12/2026) : cours TradingView ajoutés au cache Polygon, mêmes résultats que Polygon ; gardée tant que
# le cache n'a pas la séance, puis recalculée (marque prov retirée)
def soir_test():
    import random
    import types as _t
    from datetime import timedelta
    sys.modules.setdefault("requests", _t.ModuleType("requests"))
    import breadth_soir as bs, fetch_data as fd, fetch_history as fh, fetch_tv_breadth as tb
    rng, N = random.Random(1), 90
    ds, d0 = [], date(2026, 6, 1)
    while len(ds) < N:
        if d0.weekday() < 5:
            ds.append(d0.isoformat())
        d0 += timedelta(days=1)
    names = [f"S{i:02d}" for i in range(29)] + [adr_name]   # l'ADR n'est pas dans l'univers Polygon (u.json)
    hist, px = {x: {} for x in ds}, {t: 20.0 for t in names}
    for x in ds:
        for i, t in enumerate(names):
            px[t] *= 1 + rng.uniform(-.04, .04) + (.012 if i % 3 == 0 else 0)
            c = round(px[t], 4)
            hist[x][t] = [c, 2_000_000 + 1000 * rng.randrange(900), round(c * .99, 4), round(c * 1.02, 4), round(c * .97, 4)]
    D, cached = ds[-1], ds[:-1]
    comp_rows = [{"name": t, "description": t, "exchange": "NYSE", "subtype": "common", "sector": "Tech", "industry": f"I{i % 3}",
                  "market_cap_basic": 5e9, "float_shares_outstanding": 1e8} for i, t in enumerate(names)]
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        keep = {(m, k): getattr(m, k) for m, k in ((fi, "OUT"), (fi, "TICKERS_OUT"), (fi, "FOLDER"), (fi, "DESCRIPTIONS"), (fi, "scan_tradingview"),
                (tb, "OUT"), (tb, "screener"), (tb, "measure"), (fd, "UNIVERSE_FILE"), (fh, "load_history"), (fh, "load_splits_file"))}
        argv, all_adrs = sys.argv, fi.CFG["universe"]["adrs"]
        fi.CFG["universe"]["adrs"] = [adr_name]
        try:
            fi.OUT, fi.TICKERS_OUT, fi.FOLDER, fi.DESCRIPTIONS = tmp / "industries_data.js", tmp / "tickers_data.js", tmp / "industries", tmp / "x.json"
            tb.OUT, fd.UNIVERSE_FILE = tmp / "tv.js", tmp / "u.json"
            fd.UNIVERSE_FILE.write_text(json.dumps({"tickers": names[:-1]}))
            fi.scan_tradingview = lambda: comp_rows
            fh.load_history, fh.load_splits_file = lambda: (list(cached), {x: hist[x] for x in cached}), lambda: {}
            prev = hist[ds[-2]]
            tb.screener = lambda: [[{"name": t, "close": r[0], "volume": r[1], "open": r[2], "high": r[3], "low": r[4], "close[1]": prev[t][0],
                                     "subtype": "" if t == adr_name else tb.CFG["subtype"], "type": "dr" if t == adr_name else tb.CFG["type"],
                                     "exchange": tb.CFG["exchanges"][0]}.get(k) for k in tb.SCAN_COLS]
                                   for t, r in hist[D].items()]
            tb.measure = lambda items, now: (D, (50, 30, 1, 1))
            tb.write_js([[D, 41.0, 5000, 7, 3]], None, tb.OUT)
            run = lambda *a: (setattr(sys, "argv", ["x", *a]), fi.main())
            read = lambda: json.loads(fi.OUT.read_text().split("=", 1)[1].strip().rstrip(";"))
            run()
            check("ADR choisi : retenu sans être dans l'univers Polygon",
                  any(r[0] == adr_name and r[fi.TK_COLS.index("kept")] == 1
                      for r in json.loads(fi.TICKERS_OUT.read_text().split("=", 1)[1].strip().rstrip(";"))["rows"]))
            check("soir : séance de la veille publiée, calcul nécessaire", read()["asof"] == ds[-2] and fi.needed())
            run("--soir")
            ev = read()
            stocks = {p.name: p.read_text() for p in fi.FOLDER.glob("*.js")}
            tk_ev = json.loads(fi.TICKERS_OUT.read_text().split("=", 1)[1].strip().rstrip(";"))
            check("soir : ADR choisi retenu, avec la clôture du jour", any(
                r[0] == adr_name and r[fi.TK_COLS.index("kept")] == 1 and r[fi.TK_COLS.index("c")] == hist[D][adr_name][0] for r in tk_ev["rows"]))
            check("soir : séance du jour, marquée provisoire, plus rien à calculer", ev["asof"] == D and ev.get("prov") is True and not fi.needed())
            before = fi.OUT.read_text()
            run()
            check("soir : mise à jour avant Polygon, séance provisoire gardée", fi.OUT.read_text() == before)
            run("--soir")
            check("soir : second passage, fichier identique", fi.OUT.read_text() == before)
            cached.append(D)
            run()
            mo = read()
            check("nuit : recalcul Polygon, marque retirée", mo["asof"] == D and "prov" not in mo)
            ev.pop("prov")
            check("soir = nuit à cours égaux (leaders, indices, TI65, bougies)", ev == mo and len(mo["leaders"]["days"][-1]) > 0
                  and stocks == {p.name: p.read_text() for p in fi.FOLDER.glob("*.js")})
            del cached[-2:]                                       # cache en retard d'une séance : refus, rien n'est écrit
            tb.measure = lambda items, now: ("2099-01-02", (50, 30, 1, 1))
            before = fi.OUT.read_text()
            run("--soir")
            check("soir : cache pas à la veille, rien n'est écrit", fi.OUT.read_text() == before)
        finally:
            fi.CFG["universe"]["adrs"] = all_adrs
            sys.argv = argv
            for (m, k), v in keep.items():
                setattr(m, k, v)


soir_test()

# groupes de l'onglet Secteurs (config/groups.toml, 10/11/2026) : liste validée, puis description, puis groupe le plus fréquent
# de l'industrie TradingView, puis industrie TradingView ; idempotent (relecture de la composition publiée)
import re as _re
tvr = [{"name": "AAA", "industry": "Semis TV", "sector": "Tech"}, {"name": "BBB", "industry": "Semis TV", "sector": "Tech"},
       {"name": "CCC", "industry": "Semis TV", "sector": "Tech"}, {"name": "QQQX", "industry": "Logiciel TV", "sector": "Tech"},
       {"name": "NEW", "industry": "Semis TV", "sector": "Tech"}, {"name": "ODD", "industry": "Inconnue TV", "sector": "Tech"}]
val = {"AAA": "Optique", "BBB": "Optique", "CCC": "Mémoire"}
rul = [("Quantique", _re.compile("quantum", _re.I))]
g = {r["name"]: r for r in fi.regroup(tvr, {"QQQX": {"d": "Post-quantum encryption"}}, val, rul, pct=50)}
check("groupes : liste validée d'abord, groupe non provisoire", g["AAA"]["industry"] == "Optique" and not g["AAA"]["group_auto"]
      and g["CCC"]["industry"] == "Mémoire" and g["AAA"]["tv_industry"] == "Semis TV")
check("groupes : règle de description (BTQ « post-quantum » → Quantique), provisoire", g["QQQX"]["industry"] == "Quantique" and g["QQQX"]["group_auto"])
check("groupes : sans description, groupe le plus fréquent de l'industrie TradingView (2 / 3 ≥ 50 %)", g["NEW"]["industry"] == "Optique" and g["NEW"]["group_auto"])
check("groupes : industrie sans action validée → industrie TradingView, provisoire", g["ODD"]["industry"] == "Inconnue TV" and g["ODD"]["group_auto"])
g2 = {r["name"]: r for r in fi.regroup(list(g.values()), {}, val, rul, pct=50)}
check("groupes : idempotent (industrie TradingView gardée)", g2["NEW"]["industry"] == "Optique" and g2["ODD"]["tv_industry"] == "Inconnue TV")
check("groupes : seuil non atteint (2 / 3 < 80 %) → industrie TradingView",
      {r["name"]: r for r in fi.regroup(tvr, {}, val, rul, pct=80)}["NEW"]["industry"] == "Semis TV")

# descriptions Polygon (fetch_descriptions.py) : actions non validées, retenues d'abord puis par capitalisation ; cache récent écarté
import fetch_descriptions as fdesc
from datetime import date as _date
tk = {"cols": ["s", "kept", "cap"], "rows": [["VAL", 1, 9e9], ["HORS", 0, 5e9], ["PETIT", 1, 1e8], ["GROS", 1, 8e9], ["VU", 1, 7e9], ["VIEUX", 0, 9e9]]}
cache = {"VU": {"d": "x", "at": "2026-11-01"}, "VIEUX": {"d": "", "at": "2024-01-01"}}
check("descriptions : non validées, retenues d'abord (cap décroissante), cache récent écarté, ancien relu",
      fdesc.candidates(tk, cache, {"VAL"}, _date(2026, 11, 10), refresh_days=365) == ["GROS", "PETIT", "VIEUX", "HORS"])

for label, good in checks.items():
    print(("ok     " if good else "ECHEC  ") + label)
sys.exit(0 if all(checks.values()) else 1)
