#!/usr/bin/env python3
"""Telecharge les bougies daily du BTC et ecrit btc_data.js pour le dashboard.

Source a part de QQQ / IWM (fetch_prices.py) depuis le 23/12/2026 : une panne de Coinbase ne bloque plus Yahoo, et inversement.
Sources (--source) :
  coinbase (defaut) API publique de Coinbase Exchange (BTC-USD, sans cle, historique long).
  binance           refuse depuis les serveurs americains (GitHub Actions) ; Kraken ne renvoie que ~720 bougies.
  polygon           X:BTCUSD (cle POLYGON_API_KEY) ; le plan gratuit est limite a 2 ans d'historique.

Sortie : window.BTC = [[date, open, high, low, close, volume], ...]. Le BTC cote 7 j/7 : la bougie du jour (UTC) est partielle,
elle est remplacee au passage suivant.
"""
import argparse
import json
import os
import sys
import time
from datetime import date, datetime, time as dtime, timedelta, timezone
from pathlib import Path

import requests

import fetch_data as fd  # client Polygon (cadence, 429, 403) et parseurs de bougies Polygon / Binance

HERE = Path(__file__).resolve().parent
OUT = HERE / "btc_data.js"
COINBASE = "https://api.exchange.coinbase.com/products/BTC-USD/candles"


def coinbase_candles(start, end):
    """Bougies daily BTC-USD de Coinbase Exchange (API publique) : fenetres de 299 jours (limite : 300 bougies par appel).
    Lignes renvoyees : [time, low, high, open, close, volume], plus recentes d'abord, jours sans echange omis."""
    out = {}
    cur = datetime.combine(start, dtime.min, timezone.utc)
    stop = datetime.combine(end, dtime.min, timezone.utc)
    while cur < stop:
        nxt = min(cur + timedelta(days=299), stop)
        for attempt in range(4):
            r = requests.get(COINBASE, params={"granularity": 86400, "start": cur.isoformat(), "end": nxt.isoformat()},
                             headers={"User-Agent": "market-monitor/1.0"}, timeout=30)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 * (attempt + 1))
                continue
            r.raise_for_status()
            break
        else:
            raise RuntimeError("Coinbase : trop d'echecs successifs")
        for t, low, high, op, close, vol in r.json():
            d = datetime.fromtimestamp(t, timezone.utc).date().isoformat()
            out[d] = {"time": d, "open": float(op), "high": float(high), "low": float(low), "close": float(close), "volume": float(vol)}
        cur = nxt
        time.sleep(0.4)                       # reste loin de la limite publique (10 requetes / s)
    return [out[d] for d in sorted(out)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", choices=("coinbase", "binance", "polygon"), default="coinbase")
    ap.add_argument("--start", default="2019-01-01", help="premiere date (2019-01-01 : marge pour les MM longues des 2020)")
    ap.add_argument("--rate", type=float, default=5, help="Polygon : appels/min (5 = plan gratuit, 0 = illimite)")
    args = ap.parse_args()
    start, end = date.fromisoformat(args.start), date.today() + timedelta(days=1)
    if args.source == "coinbase":
        bars = coinbase_candles(start, end)
    elif args.source == "binance":
        bars = fd.binance_candles(start, end)
    else:
        fd.load_env()
        key = os.environ.get("POLYGON_API_KEY")
        if not key:
            sys.exit("Cle API manquante : definis POLYGON_API_KEY (voir fetch_data.py).")
        try:
            bars = fd.polygon_candles(fd.Polygon(key, args.rate), "X:BTCUSD", start, end)
        except fd.PlanError as e:
            sys.exit(f"BTC : acces refuse par ton plan Polygon ({e})")
    if not bars:                              # on n'ecrase pas les anciennes donnees avec une serie vide
        sys.exit(f"BTC : serie vide, {OUT.name} non modifie.")
    rows = [[b["time"], b["open"], b["high"], b["low"], b["close"], b["volume"]] for b in bars]
    OUT.write_text("window.BTC = " + json.dumps(rows, separators=(",", ":")) + ";\n")
    print(f"BTC: {len(rows)} bougies (depuis {rows[0][0]})")
    print(f"Ecrit : {OUT.name} ({args.source})")


if __name__ == "__main__":
    main()
