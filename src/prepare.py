"""Étape 2 – Prétraitement : nettoie et fusionne tous les fichiers listings.csv.gz
(toutes villes, toutes dates) en un seul jeu exploitable par une IA.

Usage :  python src/prepare.py
Résultats :
  data/processed/listings_clean.parquet   jeu propre (1 ligne = 1 annonce à une date)
  data/processed/quartiers.csv            infos par quartier (utilisées par la Web App)
  reports/nettoyage.json                  bilan chiffré du nettoyage
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "processed"
NOMS_VILLES = {"bordeaux": "Bordeaux", "lyon": "Lyon", "paris": "Paris", "pays-basque": "Pays Basque"}

# équipements recherchés dans la colonne « amenities » -> indicateurs 0/1
EQUIPEMENTS = {
    "wifi": r"wifi",
    "cuisine": r"\"kitchen\"",
    "climatisation": r"air conditioning|central air",
    "lave_linge": r"\"washer|washer\"",
    "lave_vaisselle": r"dishwasher",
    "parking": r"parking",
    "ascenseur": r"elevator",
    "piscine": r"pool(?! table)",
    "balcon_terrasse": r"balcony|patio|terrace",
    "vue_mer": r"sea view|beach view|ocean view|beachfront|waterfront",
}
NOTES = ["review_scores_rating", "review_scores_cleanliness", "review_scores_location", "review_scores_value"]


def nettoyer_fichier(path, ville, date):
    """Sélection des colonnes utiles + conversion des types pour UN fichier."""
    df = pd.read_csv(path, low_memory=False)
    n0 = len(df)
    out = pd.DataFrame({"id": df["id"], "ville": NOMS_VILLES[ville], "date": pd.to_datetime(date)})

    # cible : prix "$1,234.00" -> 1234.0
    out["price"] = pd.to_numeric(df["price"].astype(str).str.replace(r"[$,€\s]", "", regex=True), errors="coerce")

    out["quartier"] = df["neighbourhood_cleansed"].astype(str).str.strip()
    out["room_type"] = df["room_type"]
    out["property_type"] = df["property_type"]
    for c in ["latitude", "longitude", "accommodates", "bedrooms", "beds", "minimum_nights",
              "availability_365", "number_of_reviews", "reviews_per_month", "host_listings_count"] + NOTES:
        out[c] = pd.to_numeric(df[c], errors="coerce") if c in df else np.nan

    # salles de bain : "1.5 shared baths" -> 1.5 + indicateur partagée
    txt = df.get("bathrooms_text", pd.Series(index=df.index, dtype=str)).astype(str).str.lower()
    out["bathrooms"] = txt.str.extract(r"(\d+\.?\d*)")[0].astype(float)
    out.loc[txt.str.contains("half") & out["bathrooms"].isna(), "bathrooms"] = 0.5
    if "bathrooms" in df and df["bathrooms"].notna().any():
        out["bathrooms"] = out["bathrooms"].fillna(pd.to_numeric(df["bathrooms"], errors="coerce"))
    out["bathroom_shared"] = txt.str.contains("shared").astype(int)

    # booléen t/f -> 1/0
    out["host_is_superhost"] = df["host_is_superhost"].map({"t": 1, "f": 0})

    # équipements : nombre total + indicateurs des plus utiles
    am = df["amenities"].fillna("[]").str.lower()
    out["nb_equipements"] = am.str.count('",') + (am != "[]").astype(int)
    for nom, motif in EQUIPEMENTS.items():
        out[nom] = am.str.contains(motif, regex=True).astype(int)

    return out, n0


def main():
    fichiers = sorted(RAW.glob("*/*/listings.csv.gz"))
    if not fichiers:
        raise SystemExit("Aucun fichier dans data/raw : lancez d'abord python src/download.py")

    morceaux, bilan = [], {"fichiers": []}
    for f in fichiers:
        ville, date = f.parts[-3], f.parts[-2]
        d, n0 = nettoyer_fichier(f, ville, date)
        morceaux.append(d)
        nb_prix = int(d["price"].notna().sum())
        bilan["fichiers"].append({"ville": NOMS_VILLES[ville], "date": date, "lignes": n0, "avec_prix": nb_prix})
        print(f"{ville:12s} {date}  {n0:6d} annonces  dont {nb_prix:6d} avec un prix")
    df = pd.concat(morceaux, ignore_index=True)
    bilan["lignes_brutes"] = len(df)

    # doublons : même annonce présente deux fois dans le même fichier
    avant = len(df)
    df = df.drop_duplicates(subset=["id", "date"])
    bilan["doublons_supprimes"] = avant - len(df)

    # annonces sans prix = annonces inactives -> on ne peut pas inventer la cible
    bilan["sans_prix"] = int(df["price"].isna().sum())
    df = df[df["price"].notna() & (df["price"] > 0)]

    # valeurs aberrantes : percentiles 1 % / 99 % du prix PAR VILLE, minimum de nuits <= 365
    avant = len(df)
    bornes = df.groupby("ville")["price"].quantile([0.01, 0.99]).unstack()
    df = df.join(bornes, on="ville")
    df = df[df["price"].between(df[0.01], df[0.99])].drop(columns=[0.01, 0.99])
    df = df[(df["minimum_nights"].isna()) | (df["minimum_nights"] <= 365)]
    df = df[df["accommodates"].between(1, 16)]
    bilan["aberrantes_supprimees"] = avant - len(df)
    bilan["bornes_prix"] = {v: [round(b[0.01], 1), round(b[0.99], 1)] for v, b in bornes.iterrows()}

    # valeurs manquantes
    df["has_reviews"] = (df["number_of_reviews"].fillna(0) > 0).astype(int)
    df["reviews_per_month"] = df["reviews_per_month"].fillna(0)
    df["number_of_reviews"] = df["number_of_reviews"].fillna(0)
    for c in NOTES:
        df[c] = df[c].fillna(df.groupby("ville")[c].transform("median"))
    for c in ["bedrooms", "beds", "bathrooms"]:
        df[c] = df[c].fillna(df.groupby("accommodates")[c].transform("median")).fillna(df[c].median())
    for c in ["minimum_nights", "availability_365", "host_listings_count", "host_is_superhost"]:
        df[c] = df[c].fillna(df[c].median())

    # recodage : types de logement rares regroupés dans « Other »
    top = df["property_type"].value_counts()
    df["property_type"] = df["property_type"].where(df["property_type"].isin(top[top >= 300].index), "Other")
    df["mois"] = df["date"].dt.month

    df = df.reset_index(drop=True)
    bilan["lignes_finales"] = len(df)
    bilan["annonces_uniques"] = int(df["id"].nunique())
    bilan["manquants_restants"] = int(df.isna().sum().sum())

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / "listings_clean.parquet", index=False)

    quartiers = (df.groupby(["ville", "quartier"])
                   .agg(latitude=("latitude", "median"), longitude=("longitude", "median"),
                        nb_annonces=("id", "size"), prix_median=("price", "median"))
                   .reset_index())
    quartiers.to_csv(OUT / "quartiers.csv", index=False)

    (ROOT / "reports").mkdir(exist_ok=True)
    json.dump(bilan, open(ROOT / "reports" / "nettoyage.json", "w"), indent=2, ensure_ascii=False, default=str)
    print(json.dumps({k: v for k, v in bilan.items() if k != "fichiers"}, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
