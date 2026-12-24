#!/usr/bin/env python3
"""Années passées de l'onglet Secteurs (menu « Période » de la frise, 23/12/2026) : même vue que industries_data.js, figée sur
une année civile. Lancé à la main, une fois par an (jamais par le robot) ; les fichiers sont commités.

Calculs : fetch_industries.compute (indices, TI65, leaders, thèmes, 9M : mêmes règles et mêmes seuils que la vue du jour).
Cours : Yahoo (yfinance, ajustés des splits, pas des dividendes), accord de l'utilisateur du 23/12/2026 : le plan gratuit
Polygon ne remonte qu'à 2 ans. Une seule source sur toute l'année, pour ne pas créer de faux écart à la jonction de deux sources.
Composition : actions retenues et groupes de tickers_data.js au moment du calcul, appliqués à l'année (comme la vue du jour sur
son historique) ; actions pas encore cotées cette année-là : absentes ; sociétés disparues depuis : absentes.

Sorties (config/display.toml [sectors.period] folder) :
  archives/<année>.js            window.SECTEURS_ANNEES[<année>] = même format que window.INDUSTRIES ; f = "<année>/<groupe>"
  archives/suite.js              window.SECTEURS_SUITE : chiffres des cases par séance, toutes années à la suite (courbes et jauges
                                 12 mois prolongées avant le début d'une année) ; refait à chaque lancement
  archives/<année>/<groupe>.js   window.TV_STOCKS["<année>/<groupe>"] : cours par action (année + recul du TI65)

Usage : python generated.py fetch --force ; ../tradingview-bot/venv/bin/python archive_secteurs.py 2025 [2024 …]
        … archive_secteurs.py --suite     (archives/suite.js seul)
Puis : ajouter l'année à [sectors.period] archives ; python mmconfig.py --js --check.
"""
import json
import math
import pickle
import shutil
import sys
from datetime import date, timedelta
from pathlib import Path

import fetch_industries as fi
import mmconfig

HERE = Path(__file__).resolve().parent
PERIOD = mmconfig.load("display")["sectors"]["period"]
OUT = HERE / PERIOD["folder"]
CACHE = HERE / "cache" / "archive_secteurs"          # cours téléchargés (hors dépôt), un fichier par année et par lot
FIELDS = ("Open", "High", "Low", "Close", "Volume")
ARC = mmconfig.load("sources")["archive"]            # lots, garde-fous, regroupements oubliés
BATCH = ARC["batch"]
AC = mmconfig.load("display")["sectors"]["actifs"]
WARMUP = fi.TI["long"] - 1 + AC["fresh_sessions"] + AC["neuf_window"]   # recul : TI65 puis fenêtre du « neuf », dès la 1re séance


def kept_members(path=None):
    """Actions retenues de tickers_data.js : [{s, n, sec, ind, cap}] (groupes déjà appliqués)."""
    text = Path(path or fi.TICKERS_OUT).read_text()
    d = json.loads(text[text.index("=") + 1:].strip().rstrip(";"))
    c = {k: i for i, k in enumerate(d["cols"])}
    return [{"s": r[c["s"]], "n": r[c["n"]], "cap": r[c["cap"]], "ind": d["inds"][r[c["ind"]]][0],
             "sec": d["secs"][d["inds"][r[c["ind"]]][1]]} for r in d["rows"] if r[c["kept"]]]


def download(year, tickers):
    """{ticker: {date: (o, h, l, c, v)}} de Yahoo, recul compris. Reprenable : un lot déjà téléchargé n'est pas redemandé."""
    import yfinance as yf
    from yfinance.data import YfData
    # un titre pas encore coté cette année-là répond par une erreur : yfinance basculait alors toutes les requêtes suivantes vers la page
    # de consentement de Yahoo, et le lot revenait vide (23/12/2026). On reste sur l'accès simple : ni consentement, ni bascule.
    YfData()._set_cookie_strategy = lambda *a, **k: None
    start, end = date(year, 1, 1) - timedelta(days=int(WARMUP * 1.6)), date(year + 1, 1, 1)
    folder = CACHE / str(year)
    folder.mkdir(parents=True, exist_ok=True)
    out = {}
    for i in range(0, len(tickers), BATCH):
        part = tickers[i:i + BATCH]
        p = folder / f"{i:05d}.pkl"
        got = pickle.loads(p.read_bytes()) if p.exists() else None
        if not got or got["tickers"] != part:
            x = yf.download([t.replace(".", "-") for t in part], start=start.isoformat(), end=end.isoformat(), auto_adjust=False,
                            progress=False, threads=True, group_by="column")
            days = [str(d)[:10] for d in x.index]
            rows = {}
            for t in part:
                y = t.replace(".", "-")
                if ("Close", y) in x.columns:
                    cols = [x[f][y].tolist() for f in FIELDS]
                    rows[t] = {d: v for d, *v in zip(days, *cols) if v[3] == v[3] and v[3] > 0}   # clôture absente (NaN) : pas de séance
            check_batch(part, rows)
            got = {"tickers": part, "rows": rows}
            p.write_bytes(pickle.dumps(got))
            print(f"{min(i + BATCH, len(tickers))} / {len(tickers)} tickers", flush=True)
        out.update(got["rows"])
    return out


def check_batch(part, rows, limit=None):
    """Refuse un lot où trop de titres n'ont aucun cours (Yahoo limité) : sinon l'année serait figée avec des trous."""
    limit = ARC["max_missing"] if limit is None else limit
    miss = sum(1 for t in part if not rows.get(t)) / len(part)
    if miss > limit:
        sys.exit(f"Yahoo : {miss:.0%} du lot {part[0]}…{part[-1]} sans cours (limite {limit:.0%}) ; relance plus tard (lots déjà reçus gardés).")


def jumps(raw, limit=None):
    """[(titre, date, rapport)] : clôtures qui varient de plus de × ou ÷ jump_alert d'une séance à l'autre, à vérifier à la main."""
    limit = ARC["jump_alert"] if limit is None else limit
    out = []
    for t, rows in raw.items():
        days = sorted(rows)
        out += [(t, b, round(r, 2)) for a, b in zip(days, days[1:]) for r in [rows[b][3] / rows[a][3]] if r > limit or r < 1 / limit]
    return out


def drop_sessions(raw, drops=None):
    """Retire les séances fausses de Yahoo (config/sources.toml [archive] drop)."""
    for x in ARC["drop"] if drops is None else drops:
        rows = raw.get(x["s"]) or {}
        for d in [d for d in rows if x["from"] <= d <= x["to"]]:
            del rows[d]
    return raw


def fix_splits(raw, fixes=None):
    """Regroupements oubliés par Yahoo (config/sources.toml [archive] split_fixes) : cours × factor, volume ÷ factor."""
    for x in ARC["split_fixes"] if fixes is None else fixes:
        rows, f = raw.get(x["s"]) or {}, x["factor"]
        for d in [d for d in rows if x["from"] <= d <= x["to"]]:
            o, h, l, c, v = rows[d]
            rows[d] = (o * f, h * f, l * f, c * f, v / f)
    return raw


def series(raw, year, min_share=ARC["min_share"]):
    """(dates, close, vol, ohlc) alignés : séances de l'année et WARMUP avant. Séance = jour où au moins min_share des titres
    cotés autour sont cotés (écarte un jour férié rempli par quelques titres)."""
    count = {}
    for rows in raw.values():
        for d in rows:
            count[d] = count.get(d, 0) + 1
    top = max(count.values())
    days = sorted(d for d, n in count.items() if n >= min_share * top and d < f"{year + 1}")
    first = next(i for i, d in enumerate(days) if d >= f"{year}")
    if first < WARMUP:
        sys.exit(f"{year} : recul insuffisant ({first} séances avant l'année, {WARMUP} attendues).")
    dates = days[first - WARMUP:]
    ok = lambda v: v is not None and not math.isnan(v) and v > 0
    close, vol, ohlc = {}, {}, {}
    for t, rows in raw.items():
        r = [rows.get(d) for d in dates]
        if not any(r[WARMUP:]):                      # pas cotée cette année-là
            continue
        close[t] = [v[3] if v else None for v in r]
        vol[t] = [int(v[4]) if v and v[4] == v[4] else None for v in r]
        full = [v if v and all(map(ok, v[:3])) else None for v in r]
        ohlc[t] = tuple([v[j] if v else None for v in full] for j in range(3))
    return dates, close, vol, ohlc


def build(year, members, raw):
    """(payload de archives/<année>.js, {fichier: payload des cours}) au format de fetch_industries.compute."""
    dates, close, vol, ohlc = series(raw, year)
    members = [m for m in members if m["s"] in close]
    n = len(dates) - WARMUP
    payload, files = fi.compute(dates, close, vol, members, keep=n + fi.TI["long"] - 1, ohlc=ohlc)
    lead = payload["leaders"]                        # leaders : séances de l'année seulement
    cut = WARMUP - lead["start"]
    if cut < 0:
        sys.exit(f"{year} : {n} séances, plus que industries.leaders.list_sessions ; leaders incomplets.")
    payload["leaders"] = {"start": WARMUP, "days": lead["days"][cut:]}
    for x in payload["industries"]:
        x["f"] = f"{year}/{x['f']}"
    short = lambda v: None if v is None else float(f"{v:.5g}")   # 5 chiffres significatifs : fichiers plus légers
    for p in files.values():
        p["rows"] = [r[:3] + [[short(v) for v in r[3]], r[4]] + [[short(v) for v in a] for a in r[5:]] for r in p["rows"]]
    payload["year"], payload["src"] = year, "yahoo"
    return payload, {f"{year}/{f}": p for f, p in files.items()}


def write(year, payload, files, out=None):
    out = Path(out or OUT)
    js = lambda o: json.dumps(o, separators=(",", ":"), ensure_ascii=False)
    if (out / str(year)).is_dir():
        shutil.rmtree(out / str(year))               # recalcul : l'ancienne version de cette année, produite par ce script
    (out / str(year)).mkdir(parents=True)
    for f, p in files.items():
        (out / f"{f}.js").write_text(f"(window.TV_STOCKS = window.TV_STOCKS || {{}})[{json.dumps(f)}] = {js(p)};\n")
    (out / f"{year}.js").write_text(f'(window.SECTEURS_ANNEES = window.SECTEURS_ANNEES || {{}})["{year}"] = {js(payload)};\n')


def tiles(payload):
    """Chiffres des cases de l'onglet Secteurs pour les séances de l'année du payload, mêmes règles que la page (secKpiData) :
    [date, groupes > 1, groupes, secteurs > 1, secteurs, rotation nette, % d'actions > 1]."""
    least, back = fi.CFG["index"]["min_members"], mmconfig.load("display")["sectors"]["kpis"]["rotation_window"]
    ind, sec = ([fi.ti65_series(x["c"]) for x in payload[k] if x["n"] >= least] for k in ("industries", "sectors"))
    out = []
    for e in range(WARMUP, len(payload["dates"])):
        count = lambda L: [sum(s[e] is not None and s[e] > 1 for s in L), sum(s[e] is not None for s in L)]
        pairs = [(s[e - back], s[e]) for s in ind if s[e - back] is not None and s[e] is not None]
        net = sum(a <= 1 < b for a, b in pairs) - sum(b <= 1 < a for a, b in pairs)
        out.append([payload["dates"][e], *count(ind), *count(sec), net if pairs else None, payload["stocks"]["b"][e]])
    return out


def read_year(year, out=None):
    text = (Path(out or OUT) / f"{year}.js").read_text()
    return json.loads(text[text.index("] = ") + 4:].strip().rstrip(";"))


def prices(year, members):
    return fix_splits(drop_sessions(download(year, sorted(m["s"] for m in members))))


def write_suite(out=None):
    """archives/suite.js : années archivées lues sur disque ; celles d'avant (suite_from) reprises du fichier actuel, sinon calculées
    depuis Yahoo, sans archive complète (supprimer archives/suite.js pour les recalculer). Une année manquante entre deux autres arrête tout."""
    out, rows = Path(out or OUT), []
    path, done = out / f"{PERIOD['suite']}.js", [y for y in range(PERIOD["suite_from"], date.today().year) if (out / f"{y}.js").exists()]
    if not done:
        sys.exit("suite : aucune année archivée")
    old = json.loads(path.read_text().split(" = ", 1)[1].strip().rstrip(";"))["rows"] if path.exists() else []
    for y in range(PERIOD["suite_from"], max(done) + 1):
        kept = [r for r in old if r[0][:4] == str(y)]
        if y in done:
            rows += tiles(read_year(y, out))
        elif y > min(done):
            sys.exit(f"suite : archive {y} manquante entre {min(done)} et {max(done)} (python archive_secteurs.py {y})")
        elif kept:
            rows += kept
        else:
            members = kept_members()
            rows += tiles(build(y, members, prices(y, members))[0])
    path.write_text("window.SECTEURS_SUITE = " + json.dumps(
        {"cols": ["d", "indUp", "indN", "secUp", "secN", "rot", "stk"], "rows": rows}, separators=(",", ":")) + ";\n")
    print(f"suite : {len(rows)} séances ({rows[0][0]} -> {rows[-1][0]})")


def main(argv):
    if argv == ["--suite"]:
        return write_suite()
    years = [int(a) for a in argv if a.isdigit() and len(a) == 4]
    if not years or any(y >= date.today().year for y in years):
        sys.exit("Usage : python archive_secteurs.py <année terminée> [<année> …]")
    members = kept_members()
    for y in years:
        raw = prices(y, members)
        for t, d, r in jumps(raw):
            print(f"  saut à vérifier : {t} {d} ×{r}")
        payload, files = build(y, members, raw)
        write(y, payload, files)
        print(f"{y} : {payload['stocks']['n']} actions sur {len(members)}, {len(payload['industries'])} groupes, "
              f"{len(payload['leaders']['days'])} séances ({payload['dates'][WARMUP]} -> {payload['asof']})")
    write_suite()


if __name__ == "__main__":
    main(sys.argv[1:])
