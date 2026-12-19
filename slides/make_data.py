"""Prépare les chiffres utilisés par les slides (slides/deck_data.json)."""
import json
from pathlib import Path
import pandas as pd
ROOT = Path(__file__).resolve().parents[1]
df = pd.read_parquet(ROOT / "data/processed/listings_clean.parquet")
m = json.load(open(ROOT / "reports/metrics.json")); b = json.load(open(ROOT / "reports/nettoyage.json"))
villes = sorted(df.ville.unique())
cap = df[df.accommodates <= 8].pivot_table(index="accommodates", columns="ville", values="price", aggfunc="median")
room = df.pivot_table(index="room_type", columns="ville", values="price", aggfunc="median")
q = df.groupby(["ville", "quartier"])["price"].agg(["size", "median"]).query("size >= 50")
extremes = {v: {"bas": [q.loc[v]["median"].idxmin().replace("Mdoc", "Médoc"), float(q.loc[v]["median"].min())],
                "haut": [q.loc[v]["median"].idxmax().replace("Mdoc", "Médoc"), float(q.loc[v]["median"].max())]} for v in villes}
data = {
  "villes": villes,
  "nb_fichiers": len(b["fichiers"]), "fichiers": b["fichiers"],
  "lignes_brutes": b["lignes_brutes"], "sans_prix": b["sans_prix"], "aberrantes": b["aberrantes_supprimees"],
  "lignes_finales": b["lignes_finales"], "annonces_uniques": b["annonces_uniques"], "bornes": b["bornes_prix"],
  "prix_median_ville": {v: float(df[df.ville == v].price.median()) for v in villes},
  "nb_ville": {v: int((df.ville == v).sum()) for v in villes},
  "cap_labels": [str(i) for i in cap.index], "cap": {v: [round(float(x), 0) for x in cap[v].fillna(0)] for v in villes},
  "room": {r: {v: (None if pd.isna(room.loc[r, v]) else float(room.loc[r, v])) for v in villes} for r in room.index},
  "extremes": extremes,
  "metrics": m,
  "n_features": len(m["features"]["cat"]) + len(m["features"]["num"]),
  "fichiers_sans_prix": [f for f in b["fichiers"] if f["avec_prix"] == 0],
}
json.dump(data, open(ROOT / "slides/deck_data.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps({k: data[k] for k in ["villes","lignes_brutes","sans_prix","lignes_finales","prix_median_ville","extremes","fichiers_sans_prix"]}, ensure_ascii=False, indent=1))
