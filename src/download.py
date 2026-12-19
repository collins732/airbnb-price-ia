"""Étape 1 – Collecte : télécharge tous les listings.csv.gz disponibles sur Inside Airbnb
pour Bordeaux, Lyon, Paris et le Pays Basque, pour toutes les dates publiées
(données courantes + archives des 12 derniers mois visibles sur la page « get the data »).

Usage :  python src/download.py
Résultat : data/raw/<ville>/<date>/listings.csv.gz
"""
import re
import sys
from pathlib import Path

import requests

PAGE = "https://insideairbnb.com/get-the-data/"
VILLES = ["bordeaux", "lyon", "paris", "pays-basque"]
RAW = Path(__file__).resolve().parents[1] / "data" / "raw"

# ex : https://data.insideairbnb.com/france/nouvelle-aquitaine/bordeaux/2026-09-17/data/listings.csv.gz
MOTIF = re.compile(
    r"https://data\.insideairbnb\.com/france/[^/\"]+/(?P<ville>[\w-]+)/(?P<date>\d{4}-\d{2}-\d{2})/data/listings\.csv\.gz"
)


def lister_fichiers():
    """Lit la page Inside Airbnb et renvoie {(ville, date): url} pour nos 4 villes."""
    html = requests.get(PAGE, timeout=60).text
    trouves = {}
    for m in MOTIF.finditer(html):
        if m["ville"] in VILLES:
            trouves[(m["ville"], m["date"])] = m.group(0)
    return dict(sorted(trouves.items()))


def telecharger(url, dest):
    if dest.exists() and dest.stat().st_size > 0:
        return "déjà présent"
    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=300) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(".part")
        with open(tmp, "wb") as f:
            for bloc in r.iter_content(1 << 20):
                f.write(bloc)
        tmp.rename(dest)
    return f"{dest.stat().st_size / 1e6:.1f} Mo"


if __name__ == "__main__":
    fichiers = lister_fichiers()
    if not fichiers:
        sys.exit("Aucun fichier trouvé : la page Inside Airbnb a peut-être changé.")
    print(f"{len(fichiers)} fichiers trouvés")
    for (ville, date), url in fichiers.items():
        etat = telecharger(url, RAW / ville / date / "listings.csv.gz")
        print(f"  {ville:12s} {date}  {etat}")
