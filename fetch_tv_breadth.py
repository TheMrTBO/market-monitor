#!/usr/bin/env python3
"""Breadth relevé sur le screener public TradingView (sans compte ni clé) -> tv_breadth_data.js : T2108 et ±4 % du jour.

T2108 = part (en %) des actions dont la clôture dépasse leur moyenne mobile simple 40 jours (champ SMA40 du screener,
clôture du jour incluse). ±4 % = formule TC2000 de breadth_own.count_breadth, appliquée telle quelle (même fonction) aux
champs close / close[1] / volume / volume[1] du screener (déjà ajustés des splits) : disponible le soir même, alors que
Polygon ne publie la séance que le lendemain matin (décision du 20/10/2026 ; 19/10 : TradingView +161 / −173, Polygon
+161 / −172). Univers : config/sources.toml [tv_breadth] (actions ordinaires NYSE / Nasdaq / AMEX).
TradingView ne fournit aucun historique de cet agrégat : la série se construit un relevé par séance, et sert de seconde
source maison, comparée à Stockbee (et au calcul Polygon de breadth_own.py) dans le dashboard.

Séance relevée = date (heure de New York) de la bougie journalière en cours dans le screener (champ `time`), donc juste
même un jour férié. Le relevé n'est retenu que hors séance régulière (champ `current_session`) et au moins
`delay_minutes` après la clôture (données différées de 15 min sans compte) ; sinon le script ne touche à rien.
Un nouveau relevé de la même séance remplace le précédent ; les séances déjà relevées sont toutes conservées.

Même relevé, liste « 9M +4 % » de l'onglet Secteurs (scan TC2000 de l'utilisateur, config/sources.toml
[tv_breadth.breakouts], exception au gel du 27/10/2026) : tickers par séance (clé `breakouts`), `keep_sessions` séances gardées.
Repères de chaque titre (demande de l'utilisateur du 31/10/2026, tests hors dépôt 2008-2025) : position de la clôture dans la
bougie, range du jour ÷ ADR TradingView et ÷ range de la veille, performance de la semaine ; mêmes colonnes du même relevé
(aucune requête de plus). Valeurs brutes : les seuils (bougie forte, étendu) sont dans la config et appliqués par le front.

Lancé par update_all.py (update.yml) et, pour l'avoir dès la fin de séance, par postmarket.yml.
Usage : python fetch_tv_breadth.py
"""
import json
import statistics
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import mmconfig
from breadth_own import count_breadth       # formule TC2000 (une seule définition, voir breadth_own.py)

HERE = Path(__file__).resolve().parent
OUT = HERE / "tv_breadth_data.js"
MARKET = mmconfig.load("market")
CFG = mmconfig.load("sources")["tv_breadth"]
NY = ZoneInfo(MARKET["timezone"])
BO = CFG["breakouts"]
COLUMNS = ["date", "t2108", "n", "up4", "down4"]   # n = actions avec clôture et SMA40 ; up4 / down4 : ±4 % du jour (TC2000)
# liste 9M +4 % : % du jour, volume, volume ÷ veille, clôture × volume ($) ; puis repères (31/10/2026) : pos = clôture dans la
# bougie du jour (0 = plus bas, 100 = plus haut), rr = range du jour ÷ ADR TradingView (moyenne 14 j de plus haut − plus bas),
# rp = range du jour ÷ range de la veille (en % du plus bas), w = performance de la semaine (Perf.W, %)
# kind = s (action ordinaire), d (ADR), e (ETF ou autre fonds) ; ep = EP probable du soir (1 / 0, None sans moyenne de volume)
BO_COLUMNS = ["ticker", "pct", "volume", "vol_ratio", "dvol", "pos", "rr", "rp", "w", "kind", "ep"]
SCAN_COLS = ["close", f"SMA{CFG['sma']}", "subtype", "time", "current_session", "close[1]", "volume", "volume[1]", "name", "type", "exchange",
             "high", "low", "high[1]", "low[1]", "ADR", "Perf.W", f"average_volume_{BO['ep_avg_sessions']}d_calc", "market_cap_basic", "open"]


def load_existing(path):
    try:
        text = Path(path).read_text()
        return {r[0]: r for r in json.loads(text[text.index("=") + 1:].strip().rstrip(";"))["rows"]}
    except (OSError, ValueError, KeyError, IndexError):
        return {}


def load_breakouts(path):
    """{séance: [[ticker, pct, volume, vol_ratio, …], ...]} déjà publiés (fichier d'avant la liste : {})."""
    try:
        text = Path(path).read_text()
        return json.loads(text[text.index("=") + 1:].strip().rstrip(";")).get("breakouts", {})
    except (OSError, ValueError, AttributeError):
        return {}


def write_js(rows, scanned, path, breakouts=None):
    rows = [list(r) + [None] * (len(COLUMNS) - len(r)) for r in rows]   # lignes d'avant le ±4 % (3 colonnes) : complétées
    payload = {"columns": COLUMNS, "rows": rows, "asof": rows[-1][0] if rows else None, "scanned": scanned,
               "bo_columns": BO_COLUMNS, "breakouts": breakouts or {}}
    Path(path).write_text("window.TV_BREADTH = " + json.dumps(payload, separators=(",", ":")) + ";\n")


def common(r):
    """Action ordinaire des bourses de [tv_breadth] (T2108, ±4 %) ; colonnes absentes (réponse d'avant) : sous-type seul."""
    return (r.get("subtype") == CFG["subtype"] and r.get("type") in (None, CFG["type"])
            and r.get("exchange") in (None, *CFG["exchanges"]))


def extra(r):
    """ADR, ETF… ajoutés à la liste 9M seulement ([tv_breadth.breakouts] extra : "type" ou "type/sous-type")."""
    return r.get("type") in BO["extra"] or f"{r.get('type')}/{r.get('subtype')}" in BO["extra"]


def measure(items, now_utc):
    """(séance, t2108, n) du relevé, ou (None, raison) s'il ne doit pas être retenu. items = lignes `d` du screener."""
    rows = [dict(zip(SCAN_COLS, d)) for d in items]                         # champs absents d'une réponse : None
    rows = [r for r in rows if common(r)]                                   # ADR, ETF, CBOE (liste 9M seulement) : exclus
    if len(rows) < CFG["min_stocks"]:
        return None, f"{len(rows)} actions seulement (minimum {CFG['min_stocks']})"
    status = Counter(r["current_session"] for r in rows).most_common(1)[0][0]
    if status not in CFG["sessions_ok"]:
        return None, f"état « {status} » (relevé seulement hors séance régulière)"
    bar = statistics.median(r["time"] for r in rows if r["time"])          # ouverture de la bougie journalière en cours (UTC)
    day = datetime.fromtimestamp(bar, timezone.utc).astimezone(NY).date()
    close_at = datetime(day.year, day.month, day.day, int(MARKET["close_hour"]), round(MARKET["close_hour"] % 1 * 60), tzinfo=NY)
    if now_utc < close_at + timedelta(minutes=CFG["delay_minutes"]):
        return None, f"séance du {day} pas encore close (+{CFG['delay_minutes']} min de différé)"
    sma = f"SMA{CFG['sma']}"
    valid = [r for r in rows if r["close"] is not None and r.get(sma) is not None]
    above = sum(r["close"] > r[sma] for r in valid)
    # ±4 % : clé = rang de la ligne (le screener ne répète pas un symbole) ; titres sans clôture ou volume de la veille ignorés
    full = {i: r for i, r in enumerate(rows) if None not in (r["close"], r.get("close[1]"), r.get("volume"), r.get("volume[1]"))}
    up4, down4 = count_breadth({i: [r["close"], r["volume"]] for i, r in full.items()},
                               {i: [r["close[1]"], r["volume[1]"]] for i, r in full.items()}, set(full), {}) if full else (None, None)
    return day.isoformat(), (round(100 * above / len(valid), 2), len(valid), up4, down4)


def marks(r):
    """Repères bruts d'un titre (colonnes pos, rr, rp, w de BO_COLUMNS) ; None quand un champ manque ou n'a pas de sens."""
    c, h, l, h1, l1, a, w = (r.get(k) for k in ("close", "high", "low", "high[1]", "low[1]", "ADR", "Perf.W"))
    ok = lambda *v: None not in v
    pos = round(100 * (c - l) / (h - l)) if ok(c, h, l) and h > l else None
    rr = round((h - l) / a, 2) if ok(h, l, a) and a > 0 else None
    rp = round((h / l - 1) / (h1 / l1 - 1), 2) if ok(h, l, h1, l1) and l > 0 and l1 > 0 and h1 > l1 else None
    return [pos, rr, rp, round(w, 1) if w is not None else None]


THEME_TICKERS = {t for th in mmconfig.themes() for t in th.get("tickers", [])}


def kind(r):
    """Type du titre de la liste 9M : s = action ordinaire, d = ADR, e = ETF ou autre fonds (bloc 9M : rangés à part, 02/11/2026)."""
    return "d" if r.get("type") == "dr" else "e" if r.get("type") == "fund" else "s"


def ep_evening(r, pct):
    """EP probable du soir (02/11/2026), même règle que le repère 4 du matin (fetch_industries.nine) : hausse ≥ ep_pct %, volume ≥
    ep_vol_mult × la moyenne des séances d'avant, clôture ≥ ep_min_price ; la moyenne TradingView (ep_avg_sessions séances) compte le
    jour même : retirée. Actions ordinaires seulement, capitalisation ≥ ep_min_cap sauf titres des thèmes suivis (choix du 02/11).
    Vérifié sur le 30/10/2026 : mêmes EP que le calcul du lendemain matin (GPN, FMC). None si la moyenne manque."""
    a, v, c, cap, n = r.get(f"average_volume_{BO['ep_avg_sessions']}d_calc"), r.get("volume"), r.get("close"), r.get("market_cap_basic"), BO["ep_avg_sessions"]
    if not common(r):
        return 0
    if None in (a, v, c) or a <= 0 or n * a <= v:
        return None
    before = (n * a - v) / (n - 1)
    return int(pct >= BO["ep_pct"] and v >= BO["ep_vol_mult"] * before and c >= BO["ep_min_price"]
               and ((cap or 0) >= BO["ep_min_cap"] or r.get("name") in THEME_TICKERS))


def breakouts(items):
    """Liste 9M +4 % d'un relevé (formule TC2000 de l'utilisateur, seuils dans [tv_breadth.breakouts]) : lignes BO_COLUMNS,
    du plus fort volume en dollars au plus faible (sort = "dvol") ou de la plus forte hausse (sort = "pct"). Titres sans clôture,
    volume ou ticker de la veille ignorés (comme le ±4 %)."""
    out = []
    for d in items:
        r = dict(zip(SCAN_COLS, d))
        c, c1, v, v1, sym = (r.get(k) for k in ("close", "close[1]", "volume", "volume[1]", "name"))
        if not (common(r) or extra(r)) or None in (c, c1, v, v1, sym) or c1 <= 0:
            continue
        if (c / c1 >= (100 + BO["pct"]) / 100 and v > BO["min_volume"] and (v > v1 or not BO["volume_up"])
                and c > BO["min_price"]):
            pct = round(100 * (c / c1 - 1), 2)
            out.append([sym, pct, int(v), round(v / v1, 2) if v1 > 0 else None, int(round(c * v)), *marks(r), kind(r), ep_evening(r, pct)])
    return sorted(out, key=lambda x: (-x[4], x[0]) if BO["sort"] == "dvol" else (-x[1], x[0]))


def screener():
    """Lignes `d` du screener (colonnes SCAN_COLS) : actions ordinaires, ADR et ETF des bourses de [tv_breadth] (+ CBOE).
    Aussi lu par breadth_soir.py (clôtures du jour). Limite scan_limit atteinte = liste peut-être tronquée : arrêt."""
    from fetch_postmarket import scan            # même client (en-têtes, essais) que le scan post-market
    raw = scan({"columns": SCAN_COLS, "markets": [CFG["market"]], "range": [0, CFG["scan_limit"]],
                "filter": [{"left": "type", "operation": "in_range", "right": [CFG["type"], *{t.split("/")[0] for t in BO["extra"]}]},
                           {"left": "exchange", "operation": "in_range", "right": [*CFG["exchanges"], *BO["extra_exchanges"]]}]})
    if len(raw) >= CFG["scan_limit"]:
        sys.exit(f"TradingView : {len(raw)} lignes = limite scan_limit atteinte (config/sources.toml) ; fichier non modifié.")
    return [x["d"] for x in raw]


def main():
    now = datetime.now(timezone.utc)
    existing = load_existing(OUT)          # OUT lu à l'appel (les tests le redirigent vers un dossier temporaire)
    lists = load_breakouts(OUT)
    items = screener()
    day, res = measure(items, now)
    if day is None:
        print(f"T2108 TradingView : rien à relever ({res}).")
        if not OUT.exists():                     # premier passage hors fenêtre : fichier vide, pour que le site le charge
            write_js([], None, OUT)
        return
    row, bo = [day, *res], breakouts(items)
    if existing.get(day) == row and lists.get(day) == bo:   # relevé identique : fichier inchangé (pas de commit à chaque passage)
        print(f"T2108 TradingView : séance {day} déjà relevée à l'identique ({res[0]} %).")
        return
    existing[day], lists[day] = row, bo
    lists = {d: lists[d] for d in sorted(lists)[-BO["keep_sessions"]:]}
    write_js([existing[d] for d in sorted(existing)], now.isoformat(timespec="seconds"), OUT, lists)
    print(f"Ecrit : {OUT.name} | séance {day} : T2108 {res[0]} % sur {res[1]} actions, ±4 % +{res[2]} / -{res[3]} ({len(existing)} séances)"
          f" | {BO['label']} : {len(bo)} ({', '.join(x[0] for x in bo[:10])}{' …' if len(bo) > 10 else ''})")


if __name__ == "__main__":
    main()
