#!/usr/bin/env python3
"""Telecharge les bougies daily de QQQ et IWM et ecrit prices_data.js pour le dashboard (BTC : fetch_btc.py).

Sources (--source) :
  free     (defaut) Yahoo Finance via yfinance (gratuit, sans cle, historique long).
  polygon           Polygon.io / Massive (cle POLYGON_API_KEY) ; le plan gratuit est limite a 2 ans d'historique.

Les prix sont ceux de la seance (non ajustes des dividendes), comme dans Polygon.
Le debut par defaut (2019-01-01) laisse de la marge pour calculer les moyennes mobiles longues des 2020.
"""
import argparse
import json
import math
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import mmconfig
import yahoo_holes
import fetch_data as fd  # client Polygon (cadence, 429, 403) et parseur de ses bougies

HERE = Path(__file__).resolve().parent
OUT = HERE / "prices_data.js"
SYMBOLS = ("QQQ", "IWM")


def yahoo_candles(symbol, start):
    """Bougies daily de Yahoo Finance : [{time, open, high, low, close, volume}], tri chronologique."""
    try:
        import yfinance as yf
    except ImportError:
        sys.exit("Le module yfinance manque : pip install -r requirements.txt (dans le venv du projet).")
    df = yf.Ticker(symbol).history(start=start.isoformat(), interval="1d", auto_adjust=False)
    out = []
    for ts, r in df.iterrows():
        vals = [r["Open"], r["High"], r["Low"], r["Close"]]
        if any(v is None or (isinstance(v, float) and math.isnan(v)) for v in vals):
            continue  # seance sans cotation
        out.append({"time": ts.date().isoformat(), "open": round(float(vals[0]), 4), "high": round(float(vals[1]), 4),
                    "low": round(float(vals[2]), 4), "close": round(float(vals[3]), 4), "volume": float(r["Volume"] or 0)})
    return out


def session_still_open(day_iso):
    """Vrai si `day_iso` est aujourd'hui a New York et que la seance n'est pas finie (avant 16 h) : sa bougie est partielle,
    on ne l'enregistre pas (un passage du workflow pendant la seance ecrivait une bougie du jour incomplete)."""
    from zoneinfo import ZoneInfo
    m = mmconfig.load("market")
    t = datetime.now(ZoneInfo(m["timezone"]))
    return day_iso == t.date().isoformat() and t.hour < m["close_hour"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=("free", "polygon"), default="free")
    ap.add_argument("--start", default="2019-01-01", help="premiere date (2019-01-01 : marge pour les MM longues des 2020)")
    ap.add_argument("--rate", type=float, default=5, help="Polygon : appels/min (5 = plan gratuit, 0 = illimite)")
    args = ap.parse_args()
    start, end = date.fromisoformat(args.start), date.today() + timedelta(days=1)

    api = None
    if args.source == "polygon":
        fd.load_env()
        key = os.environ.get("POLYGON_API_KEY")
        if not key:
            sys.exit("Cle API manquante : definis POLYGON_API_KEY (voir fetch_data.py).")
        api = fd.Polygon(key, args.rate)

    out, before = {}, yahoo_holes.load_js(OUT) or {}
    for name in SYMBOLS:
        try:
            if args.source == "free":
                bars = yahoo_candles(name, start)
            else:
                bars = fd.polygon_candles(api, name, start, end)
        except fd.PlanError as e:
            print(f"{name}: acces refuse par ton plan Polygon ({e})")
            bars = []
        if bars and session_still_open(bars[-1]["time"]):   # pas de bougie du jour avant la cloture
            bars = bars[:-1]
        # format compact : [date, open, high, low, close, volume]
        out[name] = [[b["time"], b["open"], b["high"], b["low"], b["close"], b["volume"]] for b in bars]
        old = {r[0]: r for r in before.get(name) or []}
        kept = yahoo_holes.missing_sessions({r[0]: r[4] for r in out[name]}, {d: r[4] for d, r in old.items()})
        if kept:                              # oubli de la source : la seance deja enregistree est gardee
            print(f"{name}: seances absentes de la source, gardees : {', '.join(kept)}")
            out[name] = sorted(out[name] + [old[d] for d in kept])
        first = out[name][0][0] if out[name] else "-"
        print(f"{name}: {len(out[name])} bougies (depuis {first})", flush=True)

    empty = [n for n, v in out.items() if not v]
    if empty:                                 # on n'ecrase pas les anciennes donnees avec une serie vide
        sys.exit(f"Series vides ({', '.join(empty)}) : {OUT.name} non modifie.")
    OUT.write_text("window.PRICES = " + json.dumps(out, separators=(",", ":")) + ";\n")
    print(f"Ecrit : {OUT.name} ({'yahoo' if args.source == 'free' else 'polygon'})")


if __name__ == "__main__":
    main()
