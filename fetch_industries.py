#!/usr/bin/env python3
"""Vue « TradingView » de l'onglet Secteurs : secteurs -> industries -> actions, chaque niveau classé par TI65 (dans le navigateur).

Classification : secteur du scanner public TradingView (sans compte ni clé) ; groupe = config/groups.toml à la place de son
industrie depuis le 10/11/2026 (regroup : liste validée, sinon groupe provisoire, colonne ga de tickers_data.js).
Clôtures : historique Polygon du cache (fetch_history.py, lancé avant par le workflow), ajustées des splits comme breadth_own.py.
Le soir (--soir, postmarket.yml, 22/12/2026) : la séance du jour, que Polygon ne publie que dans la nuit, est ajoutée au cache avec
les cours du screener TradingView (breadth_soir.merge) ; mêmes calculs, payload marqué prov = true. Elle est gardée tant que le
cache Polygon n'a pas la séance, puis recalculée depuis Polygon (marque retirée).
Actions retenues : filtres de config/industries.toml (sous-type, bourses, prix, volume moyen, capitalisation).
Indice d'un secteur / d'une industrie (équipondéré par action) : base 100, puis × (1 + moyenne des variations du jour des
titres cotés la veille et le jour, chacune plafonnée à ±daily_return_clip). La composition est celle du jour du calcul.

Sorties :
  industries_data.js         window.INDUSTRIES = {asof, dates, sectors:[{k, n, c, b, rv}], industries:[{k, sec, f, n, c, b, rv}],
                             stocks:{n, b, c, rv}} (stocks : toutes les actions retenues : % au TI65 > 1, indice équipondéré
                             = le marché de la carte de rotation ; rv = volume en dollars relatif, config/industries.toml [volume])
                             k = nom TradingView, n = titres retenus, c = indice (aligné sur dates ; affiché en courbe de
                             tendance, pas en bougies), b = % des titres dont le
                             TI65 dépasse 1 (null si moins de min_members titres ont un TI65), f = fichier de l'industrie.
                             Groupes actifs (refonte du 27/10/2026, config/industries.toml [leaders]) : industries[].l = leaders
                             par séance (actions à +gain_pct % sur `sessions` séances), industries[].g = grappe par séance
                             (« 1 » / « 0 ») ; stocks.l / stocks.v = leaders / actions mesurables de tout l'univers retenu ;
                             themes:[{k, etf, m (actions retenues), n, c, b, l, h (moitié du panier leader : « 1 » / « 0 »)}]
                             (config/themes.toml) ; leaders = {start, days:[[[symbole, index de l'industrie, gain % sur
                             `sessions` séances]]]} pour les list_sessions dernières séances (days[i] = séance dates[start + i]).
                             nine = {start, days:[[[symbole, index de l'industrie]]]} : breakouts 9M des actions retenues à
                             chaque séance (scan de config/sources.toml [tv_breadth.breakouts], cache Polygon ; 31/10/2026).
  industries/<f>.js          window.TV_STOCKS[<f>] = {asof, dates, vu (unité des volumes), rows:[[symbole, nom, cap, [clôtures], [volumes / vu],
                             [ouvertures], [plus hauts], [plus bas]]]} (les trois derniers : seulement si le cache a l'OHLC)
                             (dernières stock_sessions séances ; chargé par le navigateur à l'ouverture de l'industrie).
  industries/<f>--hors.js    mêmes colonnes, actions hors filtres de l'industrie (publish_all) : graphique de leur fiche.
  tickers_data.js            window.TICKERS = {asof, scan, fallback, secs, inds:[[nom, secteur, fichier hors filtres]], cols, rows} :
                             toutes les actions ordinaires
                             US du scanner (retenues ou non) avec secteur, industrie, capitalisation, flottant, TI65 (onglet
                             Tickers, chargé à l'ouverture). Sert aussi de composition publiée : une séance déjà publiée la
                             reprend (TradingView non réinterrogé) et, si TradingView ne répond pas, la dernière composition
                             connue est reprise avec les clôtures du jour (fallback = true, scan = date de cette composition).
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import mmconfig

HERE = Path(__file__).resolve().parent
OUT = HERE / "industries_data.js"
CFG = mmconfig.load("industries")
TI = mmconfig.load("display")["ti65"]
LD = CFG["leaders"]
FOLDER = HERE / CFG["output"]["folder"]
TICKERS_OUT = HERE / CFG["output"]["tickers_file"]
TK_COLS = ["s", "n", "ind", "cap", "flt", "kept", "ti", "ti_prev", "rank_ind", "c", "av", "adr", "tvi", "ga"]
GR = mmconfig.load("groups")
DESCRIPTIONS = HERE / GR["descriptions"]["file"]   # descriptions Polygon des actions non classées (fetch_descriptions.py)
ADR = mmconfig.load("display")["adr"]           # ADR des actions (toutes les listes de tickers du dashboard)
TV_COLS = ["name", "description", "exchange", "subtype", "sector", "industry", "market_cap_basic", "float_shares_outstanding"]


def scan_tradingview():
    """[{name, description, exchange, subtype, sector, industry, market_cap_basic}] : toutes les actions US des bourses retenues."""
    from fetch_postmarket import scan            # même client (en-têtes, essais) que le scan post-market
    u = CFG["universe"]
    raw = scan({"columns": TV_COLS, "markets": [u["market"]], "range": [0, u["scan_limit"]],
                "filter": [{"left": "type", "operation": "equal", "right": u["type"]},
                           {"left": "exchange", "operation": "in_range", "right": u["exchanges"]}]})
    if len(raw) >= u["scan_limit"]:              # liste peut-être tronquée : composition fausse, on garde l'ancienne
        sys.exit(f"TradingView : {len(raw)} lignes = limite scan_limit atteinte (config/industries.toml) ; fichiers non modifiés.")
    return [dict(zip(TV_COLS, item["d"])) for item in raw] + scan_adrs(scan)


def add_new_adrs(rows, scan=None):
    """Composition reprise d'une séance déjà publiée + ADR ajoutés depuis à la liste : visibles au passage suivant, sans attendre
    la prochaine séance. Rien à ajouter : aucune requête. TradingView muet : composition inchangée."""
    u, known = CFG["universe"], {r["name"] for r in rows}
    new = [t for t in u["adrs"] if t not in known]
    if not new:
        return rows
    try:
        if scan is None:
            from fetch_postmarket import scan
        return rows + scan_adrs(scan, {**u, "adrs": new})
    except RuntimeError as e:
        print(f"::warning::ADR {', '.join(new)} non ajoutés : {e}")
        return rows


def scan_adrs(scan, u=CFG["universe"]):
    """Lignes des ADR choisis ([universe] adrs), au sous-type des actions retenues : traités ensuite comme elles (mêmes seuils)."""
    if not u["adrs"]:
        return []
    raw = scan({"columns": TV_COLS, "markets": [u["market"]], "range": [0, u["scan_limit"]],
                "filter": [{"left": "type", "operation": "equal", "right": u["adr_type"]},
                           {"left": "exchange", "operation": "in_range", "right": u["exchanges"]},
                           {"left": "name", "operation": "in_range", "right": u["adrs"]}]})
    rows = [{**dict(zip(TV_COLS, item["d"])), "subtype": u["subtype"]} for item in raw]
    missing = sorted(set(u["adrs"]) - {r["name"] for r in rows})
    if missing:                                  # radié, renommé ou devenu action ordinaire : liste à corriger, le reste continue
        print(f"::warning::ADR de config/industries.toml introuvables sur TradingView : {', '.join(missing)}")
    return rows


def series(dates, history, universe, splits):
    """(close, vol, ohlc) alignés sur dates, ajustés des splits (ajustement arrière) : close = {ticker: [clôture | None]},
    vol = {ticker: [volume | None]}, ohlc = {ticker: ([ouverture], [plus haut], [plus bas])} (None si la séance en cache
    n'a pas d'OHLC : cache d'avant l'ajout, voir fetch_history.py)."""
    n, close, vol, ohlc = len(dates), {}, {}, {}
    for k, d in enumerate(dates):
        for t, row in history[d].items():
            c, v = row[0], row[1]
            if t in universe and c and c > 0:
                close.setdefault(t, [None] * n)[k] = c
                vol.setdefault(t, [None] * n)[k] = v
                if len(row) >= 5 and all(x and x > 0 for x in row[2:5]):
                    o, h, l = ohlc.setdefault(t, ([None] * n, [None] * n, [None] * n))
                    o[k], h[k], l[k] = row[2], row[3], row[4]
    index = {d: k for k, d in enumerate(dates)}
    for s, by_ticker in splits.items():
        if s not in index:
            continue
        for t, r in by_ticker.items():
            if t in close and r and r > 0:
                for k in range(index[s]):
                    if close[t][k] is not None:
                        close[t][k] /= r
                        vol[t][k] = vol[t][k] * r if vol[t][k] is not None else None
                    for arr in ohlc.get(t, ()):
                        if arr[k] is not None:
                            arr[k] /= r
    return close, vol, ohlc


def load_descriptions(path=None):
    """{symbole: {d: description, at: date}} lu dans le cache (fetch_descriptions.py) ; {} s'il manque."""
    try:
        return json.loads(Path(path or DESCRIPTIONS).read_text())
    except (OSError, ValueError):
        return {}


def regroup(tv_rows, descriptions=None, valid=None, rules=None, pct=GR["auto"]["min_share_pct"]):
    """Lignes du scanner avec le groupe de l'onglet Secteurs à la place de l'industrie TradingView (10/11/2026) :
    industry = groupe, tv_industry = industrie TradingView d'origine, group_auto = groupe provisoire. Groupe : liste validée
    (config/groups.toml [groups]) ; sinon 1. première règle [[auto.rule]] trouvée dans la description, 2. groupe le plus
    fréquent parmi les actions validées de la même industrie TradingView (au moins pct % d'entre elles), 3. industrie TradingView. Idempotent (tv_industry gardée)."""
    valid = mmconfig.groups() if valid is None else valid
    rules = mmconfig.auto_rules() if rules is None else rules
    descriptions = descriptions or {}
    tvi = lambda r: r.get("tv_industry") or r.get("industry")
    votes = defaultdict(Counter)
    for r in tv_rows:
        if r.get("name") in valid and tvi(r):
            votes[tvi(r)][valid[r["name"]]] += 1
    major = {}
    for ind, c in votes.items():
        g, k = c.most_common(1)[0]
        if 100 * k >= pct * sum(c.values()):
            major[ind] = g
    out = []
    for r in tv_rows:
        t, ind = r.get("name"), tvi(r)
        if t in valid:
            g, auto = valid[t], False
        else:
            d = (descriptions.get(t) or {}).get("d") or ""
            g = next((name for name, rx in rules if d and rx.search(d)), None) or major.get(ind) or ind
            auto = True
        out.append({**r, "industry": g, "tv_industry": ind, "group_auto": auto})
    return out


def select(tv_rows, close, vol, cfg=CFG["universe"]):
    """Actions retenues : [{s, n, sec, ind, cap}] (dernière clôture brute ≥ min_price, volume moyen, capitalisation, sous-type).
    Les titres de cfg["exempt"] échappent aux seuils de prix et de capitalisation, pas au volume moyen."""
    out = []
    m = cfg["avg_volume_sessions"]
    for r in tv_rows:
        t = r.get("name")
        if r.get("subtype") != cfg["subtype"] or t not in close or not r.get("sector") or not r.get("industry"):
            continue
        last = close[t][-1]
        vs = [v for v in vol[t][-m:] if v is not None]
        if last is None or not vs or sum(vs) / len(vs) < cfg["min_avg_volume"]:
            continue
        if t not in cfg["exempt"] and (last < cfg["min_price"] or (r.get("market_cap_basic") or 0) < cfg["min_market_cap"]):
            continue
        out.append({"s": t, "n": r.get("description") or t, "sec": r["sector"], "ind": r["industry"], "cap": r.get("market_cap_basic")})
    return out


def build_index(members, close, n, clip=CFG["index"]["daily_return_clip"], base=CFG["index"]["base"]):
    """Indice équipondéré : base, puis × (1 + moyenne des variations plafonnées des titres cotés la veille et le jour)."""
    out, idx = [None] * n, float(base)
    for k in range(n):
        if k:
            rets = []
            for t in members:
                a, b = close[t][k - 1], close[t][k]
                if a and b:
                    rets.append(max(-clip, min(clip, b / a - 1)))
            if rets:
                idx *= 1 + sum(rets) / len(rets)
        out[k] = idx
    return out


def dollar_volume_rel(members, close, vol, n, short=CFG["volume"]["short"], long=CFG["volume"]["long"]):
    """Volume en dollars relatif, séance par séance : moyenne des `short` dernières séances ÷ moyenne des `long` dernières
    (cours × volume ajustés des splits : le produit ne dépend pas des splits). None tant que la fenêtre longue n'est pas pleine."""
    dv = [sum(close[t][k] * vol[t][k] for t in members if close[t][k] and vol[t][k]) for k in range(n)]
    out = []
    for k in range(n):
        lw = dv[k - long + 1:k + 1] if k >= long - 1 else None
        out.append(round((sum(dv[k - short + 1:k + 1]) / short) / (sum(lw) / long), 2) if lw and sum(lw) > 0 else None)
    return out


def adr(hl, end, n=ADR["sessions"]):
    """ADR (average daily range) à l'index end : 100 × (moyenne des n dernières séances de plus haut ÷ plus bas − 1), arrondi
    à 0,01 ; None sans OHLC ou si l'une des n séances manque. hl = (plus hauts, plus bas) alignés sur les séances."""
    if not hl or end < n - 1:
        return None
    h, l = hl
    w = [(h[k], l[k]) for k in range(end - n + 1, end + 1)]
    if any(a is None or b is None or not b > 0 for a, b in w):
        return None
    return round(100 * (sum(a / b for a, b in w) / n - 1), 2)


def ti65(c, end, short=TI["short"], long=TI["long"]):
    """Moyenne des `short` dernières clôtures ÷ moyenne des `long` dernières, à l'index end ; None s'il en manque une."""
    if end < long - 1:
        return None
    w = c[end - long + 1:end + 1]
    if any(v is None for v in w):
        return None
    return (sum(w[-short:]) / short) / (sum(w) / long)


def ti65_series(c):
    """TI65 à chaque séance (None tant que la fenêtre n'est pas complète) ; mêmes valeurs que ti65(c, k), en un passage."""
    return [ti65(c, k) for k in range(len(c))]


def breadth(members, scores, n, min_members=CFG["index"]["min_members"]):
    """% des titres dont le TI65 dépasse 1, séance par séance (None si moins de min_members titres ont un TI65).
    scores : {ticker: ti65_series(clôtures)}."""
    out = []
    for k in range(n):
        s = [scores[t][k] for t in members if scores[t][k] is not None]
        out.append(round(100 * sum(x > 1 for x in s) / len(s), 1) if len(s) >= min_members else None)
    return out


def leader_flags(c, gain=LD["gain_pct"], k_=LD["sessions"]):
    """Par séance : 1 si la clôture dépasse d'au moins gain % celle d'il y a k_ séances, 0 sinon, None si l'une manque."""
    g = 1 + gain / 100
    return [None if k < k_ or c[k] is None or c[k - k_] is None or not c[k - k_] > 0 else int(c[k] / c[k - k_] >= g)
            for k in range(len(c))]


def grappe(l, v, l_all, v_all, at_least=LD["grappe_min"], ratio=LD["grappe_ratio"]):
    """« 1 » / « 0 » par séance : au moins `at_least` leaders et une part de leaders ≥ ratio × celle de tout l'univers."""
    return "".join("1" if a >= at_least and b and A and (a / b) / (A / B) >= ratio else "0"
                   for a, b, A, B in zip(l, v, l_all, v_all))


def leaders(dates, close, members, industries, themes=None, keep=LD["list_sessions"]):
    """Compléments « groupes actifs » de industries_data.js : ajoute l et g à chaque industrie (liste `industries` du payload,
    modifiée en place), renvoie ({l, v} de l'univers, [thèmes], {start, days}). Leader = leader_flags ; grappe = grappe() ;
    thème : actions retenues de son panier, indice, largeur et leaders comme une industrie, h = au moins theme_share_pct %
    de ses actions mesurables leaders (et au moins 2 mesurables)."""
    n, k_ = len(dates), LD["sessions"]
    flags = {m["s"]: leader_flags(close[m["s"]]) for m in members}
    count = lambda ts: ([sum(1 for t in ts if flags[t][k] == 1) for k in range(n)],
                        [sum(1 for t in ts if flags[t][k] is not None) for k in range(n)])
    l_all, v_all = count(list(flags))
    by_ind = defaultdict(list)
    for m in members:
        by_ind[m["ind"]].append(m["s"])
    for x in industries:
        l, v = count(by_ind[x["k"]])
        x["l"], x["g"] = l, grappe(l, v, l_all, v_all)
    out_th, kept, scores, share = [], set(flags), {}, LD["theme_share_pct"] / 100
    for t in themes if themes is not None else mmconfig.themes():
        ts = [s for s in t["tickers"] if s in kept]
        l, v = count(ts)
        scores.update({s: ti65_series(close[s]) for s in ts if s not in scores})
        out_th.append({"k": t["name"], "etf": t.get("etf"), "m": ts, "n": len(ts),
                       "c": [None if x is None else round(x, 3) for x in build_index(ts, close, n)] if ts else [],
                       "b": breadth(ts, scores, n), "l": l,
                       "h": "".join("1" if b_ >= 2 and a / b_ >= share else "0" for a, b_ in zip(l, v))})
    ix = {x["k"]: i for i, x in enumerate(industries)}
    ind_of = {m["s"]: ix[m["ind"]] for m in members}
    start = max(k_, n - keep)
    days = [sorted(([s, ind_of[s], round(100 * (close[s][k] / close[s][k - k_] - 1))] for s in flags if flags[s][k] == 1),
                   key=lambda r: (-r[2], r[0])) for k in range(start, n)]
    return {"l": l_all, "v": v_all}, out_th, {"start": start, "days": days}


def strong_candle(t, k, close, ohlc, bo):
    """Bougie forte du jour k (01/11/2026, mêmes repères que le bloc 9M, config/sources.toml [tv_breadth.breakouts]) : clôture à
    au moins candle_close_pct % de la bougie, range >= candle_range_adr x ADR (moyenne des ranges en $ des adr_sessions
    séances d'avant, 14 comme l'ADR TradingView) et range en % > candle_range_prev x celui de la veille (comme le repère rp du relevé
    TradingView). False sans OHLC en cache."""
    if t not in ohlc:
        return False
    na = bo["adr_sessions"]
    if k < na:
        return False
    _, h, l = ohlc[t]
    rs = [None if h[j] is None or l[j] is None else h[j] - l[j] for j in range(k - na, k + 1)]
    if None in rs or close[t][k] is None or not l[k] or not l[k - 1]:
        return False
    rg, adr = rs[-1], sum(rs[:-1]) / na
    rp = (h[k] / l[k] - 1) / (h[k - 1] / l[k - 1] - 1) if h[k - 1] > l[k - 1] else None   # en %, comme le repère rp du relevé
    return (rg > 0 and adr > 0 and rp is not None and 100 * (close[t][k] - l[k]) / rg >= bo["candle_close_pct"]
            and rg >= bo["candle_range_adr"] * adr and rp > bo["candle_range_prev"])


def nine(close, vol, members, industries, bo=None, ohlc=None):
    """Breakouts 9M de chaque séance (31/10/2026, demande de l'utilisateur : historique des 9M par groupe) : actions retenues qui
    passent le scan TC2000 de config/sources.toml [tv_breadth.breakouts] (C / C1 >= 1 + pct / 100, V > min_volume, V > V1 si
    volume_up, C > min_price), sur les clôtures et volumes ajustés des splits du cache Polygon. La liste TradingView du soir
    n'a pas d'historique ; celle-ci couvre toute la fenêtre. Renvoie {start, days : [[[symbole, index de l'industrie(, repères)], ...]]}
    (days[i] = séance dates[start + i]) ; repères (01/11/2026), absents s'ils valent 0 : 1 = bougie forte (strong_candle : le vert du
    tableau par zone), 2 = étendu (+extended_pct % sur 5 séances, comme Perf.W) ; historique de la case « 9M à regarder » ;
    4 = EP probable (02/11/2026 : +ep_pct %, volume ≥ ep_vol_mult × moyenne des ep_vol_sessions séances d'avant, clôture
    ≥ ep_min_price ; repère de la grille de convergence et du bloc 9M)."""
    bo = bo or mmconfig.load("sources")["tv_breadth"]["breakouts"]
    ohlc = ohlc or {}
    up, mv, vu, mp = 1 + bo["pct"] / 100, bo["min_volume"], bo["volume_up"], bo["min_price"]
    ix = {x["k"]: i for i, x in enumerate(industries)}
    n = len(next(iter(close.values()))) if close else 0
    hit = lambda t, k: (None not in (close[t][k], close[t][k - 1], vol[t][k], vol[t][k - 1]) and close[t][k - 1] > 0
                        and close[t][k] / close[t][k - 1] >= up and vol[t][k] > mv and (vol[t][k] > vol[t][k - 1] or not vu)
                        and close[t][k] > mp)
    ext = lambda t, k: k >= 5 and close[t][k - 5] and close[t][k] / close[t][k - 5] >= 1 + bo["extended_pct"] / 100

    def ep(t, k):                                      # EP probable (02/11/2026) : hausse ep_pct %, volume ≥ ep_vol_mult × moyenne
        if "ep_pct" not in bo:                         # des ep_vol_sessions séances d'avant, clôture ≥ ep_min_price
            return False
        w = [v for v in vol[t][max(0, k - bo["ep_vol_sessions"]):k] if v is not None]
        return (len(w) == bo["ep_vol_sessions"] and close[t][k] / close[t][k - 1] >= 1 + bo["ep_pct"] / 100
                and vol[t][k] >= bo["ep_vol_mult"] * sum(w) / len(w) and close[t][k] >= bo["ep_min_price"])
    flags = lambda t, k: (1 if strong_candle(t, k, close, ohlc, bo) else 0) | (2 if ext(t, k) else 0) | (4 if ep(t, k) else 0)
    row = lambda m, k: [m["s"], ix[m["ind"]]] + ([flags(m["s"], k)] if flags(m["s"], k) else [])
    days = [sorted(row(m, k) for m in members if hit(m["s"], k)) for k in range(1, n)]
    return {"start": 1, "days": days}


def slug(name, taken):
    """Nom de fichier d'une industrie : minuscules, chiffres, tirets ; unique."""
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "industrie"
    s, i = base, 2
    while s in taken:
        s, i = f"{base}-{i}", i + 1
    taken.add(s)
    return s


def num(v):
    """Clôture compacte (6 chiffres significatifs) ; None conservé."""
    return None if v is None or (isinstance(v, float) and math.isnan(v)) else float(f"{v:.6g}")


def stock_row(t, name, cap, close, vol, ohlc, lo, unit):
    """[symbole, nom, cap, clôtures, volumes / unit, (ouvertures, plus hauts, plus bas si l'OHLC est en cache)]."""
    return [t, name, int(cap) if cap else None, [num(v) for v in close[t][lo:]],
            [None if v is None else round(v / unit) for v in vol[t][lo:]],
            *([num(v) for v in arr[lo:]] for arr in ohlc.get(t, ()))]


def extras(dates, close, vol, ohlc, tv_rows, members, keep=CFG["output"]["stock_sessions"]):
    """Fichiers des actions hors filtres ({fichier: payload}, {industrie: fichier}) : mêmes colonnes que les fichiers
    d'industrie, chargés seulement pour la fiche d'une de ces actions (onglet Tickers). Actions sans cours : rien."""
    if not CFG["output"]["publish_all"]:
        return {}, {}
    kept, lo, unit = {m["s"] for m in members}, max(0, len(dates) - keep), CFG["output"]["volume_unit"]
    by_ind = defaultdict(list)
    for r in universe_rows(tv_rows):
        if r["name"] not in kept and r["name"] in close:
            by_ind[r["industry"]].append(r)
    files, names, taken = {}, {}, set()
    for ind, rs in sorted(by_ind.items()):
        f = slug(ind, taken) + CFG["output"]["extra_suffix"]   # « -- » n'apparaît jamais dans un nom d'industrie (slug)
        names[ind] = f
        files[f] = {"asof": dates[-1], "dates": dates[lo:], "vu": unit,
                    "rows": [stock_row(r["name"], r.get("description") or r["name"], r.get("market_cap_basic"), close, vol, ohlc, lo, unit)
                             for r in sorted(rs, key=lambda r: r["name"])]}
    return files, names


def compute(dates, close, vol, members, keep=CFG["output"]["stock_sessions"], ohlc=None, themes=None):
    """(payload de industries_data.js, {fichier: payload de industries/<fichier>.js}). Un indice : c (courbe de tendance :
    pas de bougie, un indice équipondéré n'a pas de vrai plus haut / plus bas) ; une action : [symbole, nom, cap, clôtures,
    volumes k, ouvertures, plus hauts, plus bas] (bougies ; OHLC seulement s'il est en cache)."""
    ohlc, unit = ohlc or {}, CFG["output"]["volume_unit"]
    n = len(dates)
    by_sec, by_ind, secs_of = defaultdict(list), defaultdict(list), defaultdict(Counter)
    for m in members:
        by_sec[m["sec"]].append(m["s"])
        by_ind[m["ind"]].append(m)
        secs_of[m["ind"]][m["sec"]] += 1
    # secteur d'un groupe = secteur TradingView le plus fréquent de ses actions (égalité : ordre alphabétique)
    sec_of = {k: min(c.items(), key=lambda kv: (-kv[1], kv[0]))[0] for k, c in secs_of.items()}
    scores = {m["s"]: ti65_series(close[m["s"]]) for m in members}
    rnd = lambda xs: [None if v is None else round(v, 3) for v in xs]
    sectors = [{"k": s, "n": len(ts), "c": rnd(build_index(ts, close, n)), "b": breadth(ts, scores, n),
                "rv": dollar_volume_rel(ts, close, vol, n)} for s, ts in sorted(by_sec.items())]
    industries, files, taken = [], {}, set()
    lo = max(0, n - keep)
    for ind, ms in sorted(by_ind.items()):
        ts, f = [m["s"] for m in ms], slug(ind, taken)
        industries.append({"k": ind, "sec": sec_of[ind], "f": f, "n": len(ts),
                           "c": rnd(build_index(ts, close, n)), "b": breadth(ts, scores, n), "rv": dollar_volume_rel(ts, close, vol, n)})
        rows = [stock_row(m["s"], m["n"], m["cap"], close, vol, ohlc, lo, unit) for m in sorted(ms, key=lambda m: m["s"])]
        files[f] = {"asof": dates[-1], "dates": dates[lo:], "vu": unit, "rows": rows}
    # toutes les actions retenues : % au TI65 > 1 à chaque séance (case « Actions TI65 > 1 » de l'onglet Secteurs ; agrégat
    # calculé ici pour que le navigateur n'ait pas à charger les fichiers de toutes les industries)
    # c : indice équipondéré de toutes les actions retenues = le « marché » de la carte de rotation (force relative des secteurs)
    every = [m["s"] for m in members]
    stocks = {"n": len(members), "b": breadth(every, scores, n), "c": rnd(build_index(every, close, n)),
              "rv": dollar_volume_rel(every, close, vol, n)}
    lv, themes, lead = leaders(dates, close, members, industries, themes)   # groupes actifs (refonte du 27/10/2026)
    stocks.update(lv)
    return {"asof": dates[-1], "dates": dates, "sectors": sectors, "industries": industries, "stocks": stocks,
            "themes": themes, "leaders": lead, "nine": nine(close, vol, members, industries, ohlc=ohlc)}, files


def universe_rows(tv_rows, cfg=CFG["universe"]):
    """Actions ordinaires du scanner avec secteur et industrie (l'univers de l'onglet Tickers, retenues ou non)."""
    return [r for r in tv_rows if r.get("subtype") == cfg["subtype"] and r.get("name") and r.get("sector") and r.get("industry")]


def published_universe(path=None):
    """(date de séance du scan, [lignes au format du scanner]) relues dans tickers_data.js, ou (None, None)."""
    try:
        text = Path(path or TICKERS_OUT).read_text()
        d = json.loads(text[text.index("=") + 1:].strip().rstrip(";"))
        col = {k: i for i, k in enumerate(d["cols"])}
        tvi = lambda r: d["tvinds"][r[col["tvi"]]] if "tvi" in col and d.get("tvinds") and r[col["tvi"]] is not None else None
        rows = [{"name": r[col["s"]], "description": r[col["n"]], "subtype": CFG["universe"]["subtype"],
                 "industry": tvi(r) or d["inds"][r[col["ind"]]][0], "sector": d["secs"][d["inds"][r[col["ind"]]][1]],
                 "market_cap_basic": r[col["cap"]], "float_shares_outstanding": r[col["flt"]]} for r in d["rows"]]
        return (d["scan"], rows) if rows else (None, None)
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return None, None


def tickers(dates, close, vol, tv_rows, members, scan, fallback, extra_names=None, ohlc=None):
    """Payload de tickers_data.js : une ligne par action de l'univers (cols = TK_COLS)."""
    rows = universe_rows(tv_rows)
    by_ind = defaultdict(list)
    for r in rows:
        by_ind[r["industry"]].append(r["sector"])
    inds = sorted(by_ind)
    secs = sorted({max(set(v), key=v.count) for v in by_ind.values()})
    ind_ix = {k: i for i, k in enumerate(inds)}
    tvinds = sorted({r["tv_industry"] for r in rows if r.get("tv_industry")})
    tvi_ix = {k: i for i, k in enumerate(tvinds)}
    n, delta = len(dates), TI["delta"]
    kept = {m["s"]: m for m in members}
    score = {t: ti65(close[t], n - 1) for t in {r["name"] for r in rows} if t in close}
    rank = {}
    members_by_ind = defaultdict(list)
    for m in members:
        members_by_ind[m["ind"]].append(m["s"])
    for ind, ts in members_by_ind.items():               # rang du TI65 de l'action parmi les actions retenues de son industrie
        ordered = sorted((t for t in ts if score.get(t) is not None), key=lambda t: (-score[t], t))
        rank.update({t: i + 1 for i, t in enumerate(ordered)})
    m_avg = CFG["universe"]["avg_volume_sessions"]
    out = []
    for r in sorted(rows, key=lambda r: r["name"]):
        t, c = r["name"], close.get(r["name"])
        vs = [v for v in (vol.get(t) or [])[-m_avg:] if v is not None]
        out.append([t, r.get("description") or t, ind_ix[r["industry"]],
                    int(r["market_cap_basic"]) if r.get("market_cap_basic") else None,
                    int(r["float_shares_outstanding"]) if r.get("float_shares_outstanding") else None,
                    1 if t in kept else 0,
                    None if score.get(t) is None else round(score[t], 4),
                    None if not c or ti65(c, n - 1 - delta) is None else round(ti65(c, n - 1 - delta), 4),
                    rank.get(t), num(c[-1]) if c and c[-1] else None, round(sum(vs) / len(vs)) if vs else None,
                    adr((ohlc or {}).get(t, (None, None, None))[1:] if (ohlc or {}).get(t) else None, n - 1),
                    tvi_ix.get(r.get("tv_industry")), 1 if r.get("group_auto") else 0])
    return {"asof": dates[-1], "scan": scan, "fallback": fallback, "secs": secs,
            "inds": [[k, secs.index(max(set(by_ind[k]), key=by_ind[k].count)), (extra_names or {}).get(k)] for k in inds],
            "tvinds": tvinds, "cols": TK_COLS, "rows": out}


def composition(asof, scan, prev, scanner=None):
    """(lignes du scanner, date du scan, secours ?) pour la séance asof. Séance déjà publiée (scan == asof) : composition
    reprise sans interroger TradingView. Sinon nouveau scan ; s'il échoue (muet, vide, liste tronquée), la dernière
    composition publiée est reprise (secours) ; sans composition publiée, arrêt (fichiers non modifiés)."""
    if prev and scan == asof:
        print(f"Séance {asof} déjà publiée : composition reprise ({len(prev)} actions), TradingView non interrogé")
        return prev, scan, False
    try:
        tv = (scanner or scan_tradingview)()
        if not tv:
            raise RuntimeError("aucune action reçue")
        return tv, asof, False
    except (RuntimeError, SystemExit) as e:          # TradingView muet ou liste tronquée : secours
        if not prev:
            sys.exit(f"TradingView : {e} ; aucune composition publiée à reprendre, fichiers non modifiés.")
        print(f"⚠ TradingView : {e} ; secours : composition du {scan} reprise avec les clôtures du {asof}")
        return prev, scan, True


def write(payload, files, tk=None):
    """Écrit industries_data.js, un fichier par industrie (retire ceux d'industries disparues) et tickers_data.js."""
    FOLDER.mkdir(exist_ok=True)
    for f, p in files.items():
        text = f"(window.TV_STOCKS = window.TV_STOCKS || {{}})[{json.dumps(f)}] = " + json.dumps(p, separators=(",", ":"), ensure_ascii=False) + ";\n"
        path = FOLDER / f"{f}.js"
        if not path.exists() or path.read_text() != text:      # fichier inchangé : pas de réécriture (pas de commit inutile)
            path.write_text(text)
    for old in FOLDER.glob("*.js"):
        if old.stem not in files:
            old.unlink()
    OUT.write_text("window.INDUSTRIES = " + json.dumps(payload, separators=(",", ":"), ensure_ascii=False) + ";\n")
    if tk is not None:
        TICKERS_OUT.write_text("window.TICKERS = " + json.dumps(tk, separators=(",", ":"), ensure_ascii=False) + ";\n")


def published(path=None):
    """(dernière séance, provisoire ?) de industries_data.js publié ; (None, False) s'il manque ou est illisible."""
    try:
        text = Path(path or OUT).read_text()
        d = json.loads(text[text.index("=") + 1:].strip().rstrip(";"))
        return d["asof"], bool(d.get("prov"))
    except (OSError, ValueError, KeyError, TypeError):
        return None, False


def needed():
    """Séance du dernier relevé TradingView plus récente que celle publiée (postmarket.yml : sinon, rien à calculer le soir)."""
    from fetch_tv_breadth import OUT as TV_OUT, load_existing
    days, (asof, _) = sorted(load_existing(TV_OUT)), published()
    return bool(days) and asof is not None and days[-1] > asof


def add_evening(dates, history, universe, splits):
    """(dates, history, splits) complétés de la séance du jour relevée sur TradingView ; None si rien à ajouter (motif affiché)."""
    from datetime import datetime, timezone
    import breadth_soir as bs
    import fetch_tv_breadth as tb
    items = tb.screener()
    day, res = tb.measure(items, datetime.now(timezone.utc))
    if day is None:
        print(f"Secteurs du soir : rien à calculer ({res}).")
        return None
    if (published()[0] or "") >= day:
        print(f"Secteurs du soir : séance {day} déjà publiée.")
        return None
    try:
        today, today_splits = bs.merge(day, bs.snapshot(items, CFG["universe"]["adrs"]), dates, history, universe)
    except bs.Stale as e:
        print(f"::warning::Secteurs du soir impossible : {e}. La séance attendra le calcul Polygon de la nuit.")
        return None
    return dates + [day], {**history, day: today}, {**splits, day: today_splits}


def main():
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rescan", action="store_true", help="réinterroger TradingView même si la séance est déjà publiée")
    ap.add_argument("--soir", action="store_true", help="ajouter la séance du jour, provisoire (cours TradingView)")
    ap.add_argument("--needed", action="store_true", help="écrit needed=true|false (sortie GitHub Actions) et s'arrête")
    args = ap.parse_args()
    if args.needed:
        print(f"needed={'true' if needed() else 'false'}")
        return
    import fetch_data as fd                       # importe requests : seulement si on exécute le calcul
    import fetch_history as fh
    dates, history = fh.load_history()
    asof, prov = published()
    if not args.soir and prov and dates and asof > dates[-1]:   # Polygon n'a pas encore la séance : celle du soir reste publiée
        print(f"Séance {asof} provisoire gardée (cache Polygon : {dates[-1]}).")
        return
    try:
        universe = set(json.loads(fd.UNIVERSE_FILE.read_text())["tickers"])
    except (OSError, ValueError, KeyError):
        sys.exit("Univers introuvable (cache/universe.json) : lance python fetch_history.py.")
    universe |= set(CFG["universe"]["adrs"])       # l'univers Polygon ne contient que les actions ordinaires (CS)
    splits = fh.load_splits_file()
    if args.soir:
        got = add_evening(dates, history, universe, splits)
        if got is None:
            return
        dates, history, splits = got
    dates = dates[-CFG["output"]["sessions"]:]    # le cache peut être plus long (breadth maison) : fenêtre de la vue TradingView
    need = TI["long"] + TI["delta"]               # un TI65 aujourd'hui et il y a `delta` séances (colonne Δ)
    if len(dates) < need:
        sys.exit(f"Historique insuffisant : {len(dates)} séances en cache (minimum {need}). Lance python fetch_history.py.")
    close, vol, ohlc = series(dates, history, universe, splits)
    tv, scan, fallback = composition(dates[-1], *((None, None) if args.rescan else published_universe()))
    tv = add_new_adrs(tv)
    tv = regroup(tv, load_descriptions())          # groupes de config/groups.toml à la place des industries TradingView
    members = select(tv, close, vol)
    payload, files = compute(dates, close, vol, members, ohlc=ohlc)
    payload["comp"] = {"asof": scan, "fallback": fallback}     # date de la composition (secours si TradingView a échoué)
    if args.soir:
        payload["prov"] = True                     # séance du jour sur les cours TradingView, jusqu'au calcul Polygon
    extra_files, extra_names = extras(dates, close, vol, ohlc, tv, members)
    files.update(extra_files)
    tk = tickers(dates, close, vol, tv, members, scan, fallback, extra_names, ohlc)
    write(payload, files, tk)
    ranked = sum(i["n"] >= CFG["index"]["min_members"] for i in payload["industries"])
    print(f"{len(tk['rows'])} actions dans l'index, {len(members)} retenues : {len(payload['sectors'])} secteurs, "
          f"{len(payload['industries'])} industries ({ranked} classables), {len(dates)} séances ({dates[0]} -> {dates[-1]})")
    print(f"Écrit : {OUT.name}, {TICKERS_OUT.name} et {len(files)} fichiers dans {FOLDER.name}/")


if __name__ == "__main__":
    main()
