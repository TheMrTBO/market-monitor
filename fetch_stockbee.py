#!/usr/bin/env python3
"""Recupere le Market Monitor publie par Stockbee (Pradeep Bonde) : Google Sheet public, un onglet par annee.

Source : https://stockbee.blogspot.com/p/mm.html (iframe vers le Google Sheet publie).
Ecrit : stockbee_market_monitor.csv (colonnes ci-dessous, tri chronologique).
Nouvelle annee : l'onglet absent de config/sources.toml [stockbee] gids est cherche dans la liste publique des onglets du
Sheet (nommes par annee : « 2027 »), et accepte seulement si ses colonnes sont celles des onglets connus.
Donnees tierces : usage personnel, a citer si republiees.
"""
import argparse
import csv
import io
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

import mmconfig

HERE = Path(__file__).resolve().parent
CFG = mmconfig.load("sources")["stockbee"]   # Google Sheet, onglets (annee -> gid), delai : config/sources.toml [stockbee]
SHEET = CFG["sheet"]
GIDS = {int(y): g for y, g in CFG["gids"].items()}
COLUMNS = ["date", "up4", "down4", "ratio5", "ratio10", "up25q", "down25q", "up25m", "down25m",
           "up50m", "down50m", "up13_34d", "down13_34d", "universe", "t2108", "sp500"]


def num(s):
    s = s.strip().replace(",", "")
    try:
        return float(s) if "." in s else int(s)
    except ValueError:
        return None


def get_csv(gid):
    url = f"https://docs.google.com/spreadsheets/d/{SHEET}/pub"
    r = requests.get(url, params={"output": "csv", "gid": gid}, timeout=CFG["timeout"])
    r.raise_for_status()
    return r.text


def header(text):
    """Titres des colonnes lues (ligne « Date »), espaces et casse ignores ; None si la ligne est absente."""
    for line in csv.reader(io.StringIO(text)):
        if line and line[0].strip().lower() == "date":
            return [" ".join(c.lower().split()) for c in line[:len(COLUMNS)]]
    return None


def list_tabs(html):
    """{annee: gid} des onglets nommes par une annee, d'apres la page publique du Sheet."""
    return {int(y): int(g) for y, g in re.findall(r'name: "(\d{4})", pageUrl: "[^"]*", gid: "(\d+)"', html)}


def new_tabs(this_year):
    """{annee: gid} des onglets ouverts apres le dernier onglet connu, jusqu'a l'annee en cours. Jamais bloquant : onglet pas
    encore ouvert, page illisible ou colonnes differentes = annee ignoree, les annees connues restent publiees."""
    last = max(GIDS)
    if this_year <= last:
        return {}
    try:
        r = requests.get(f"https://docs.google.com/spreadsheets/d/{SHEET}/pubhtml", timeout=CFG["timeout"])
        r.raise_for_status()
        tabs, ref, out = list_tabs(r.text), header(get_csv(GIDS[last])), {}
        if last not in tabs:                      # meme l'onglet connu n'est pas lu : la page de Google a change de forme
            print("⚠️ liste des onglets illisible (page Google modifiee ?) : annees connues seules", flush=True)
            return {}
        for year in range(last + 1, this_year + 1):
            if year not in tabs:
                print(f"⚠️ onglet {year} pas encore ouvert par Stockbee", flush=True)
            elif ref is None or header(get_csv(tabs[year])) != ref:
                print(f"⚠️ onglet {year} ignore : colonnes differentes de {last} (a verifier)", flush=True)
            else:
                out[year] = tabs[year]
                print(f"onglet {year} trouve (gid {tabs[year]})", flush=True)
        return out
    except (requests.RequestException, csv.Error) as e:
        print(f"⚠️ recherche des nouveaux onglets impossible ({e.__class__.__name__}) : annees connues seules", flush=True)
        return {}


def fetch_year(year, gid):
    rows = []
    for line in csv.reader(io.StringIO(get_csv(gid))):
        try:
            d = datetime.strptime(line[0].strip(), "%m/%d/%Y").date()
        except (ValueError, IndexError):
            continue  # en-tetes et lignes vides
        vals = [num(x) for x in line[1:16]] + [None] * (15 - len(line[1:16]))
        rows.append([d.isoformat()] + vals)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--from-year", type=int, default=min(GIDS), help="premiere annee (2019 min.)")
    args = ap.parse_args()
    this_year = datetime.now(ZoneInfo(mmconfig.load("market")["timezone"])).year
    gids = {**GIDS, **new_tabs(this_year)}
    rows = []
    for year in sorted(gids):
        if year >= args.from_year:
            got = fetch_year(year, gids[year])
            print(f"{year}: {len(got)} seances", flush=True)
            rows += got
    if not rows:
        sys.exit("Aucune donnee recuperee.")
    # les onglets se chevauchent autour du nouvel an : on garde la derniere occurrence de chaque date
    rows = sorted({r[0]: r for r in rows}.values(), key=lambda r: r[0])
    out = HERE / "stockbee_market_monitor.csv"
    with out.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows(rows)
    # meme contenu pour le dashboard : un .js se charge en double-clic (pas de fetch, donc pas de blocage file://)
    js = HERE / "stockbee_data.js"
    js.write_text("window.STOCKBEE = " + json.dumps({"columns": COLUMNS, "rows": rows}, separators=(",", ":")) + ";\n")
    print(f"Ecrit : {out.name} et {js.name} ({len(rows)} seances, {rows[0][0]} -> {rows[-1][0]})")


if __name__ == "__main__":
    main()
