"""Génère notebooks/projet_airbnb.ipynb : la démarche complète, dans l'ordre du sujet."""
from pathlib import Path
import nbformat as nbf

ICI = Path(__file__).parent
cells = []
md = lambda s: cells.append(nbf.v4.new_markdown_cell(s))
code = lambda s: cells.append(nbf.v4.new_code_cell(s.strip()))

md("""# Projet IA – AirBnB : proposer le bon prix pour un logement

**Groupe :** LEMOGO KAMNEN Collins · SIE Prosper SIB

**Villes :** Bordeaux, Lyon, Paris, Pays Basque – toutes les dates publiées par Inside Airbnb.

**Sommaire** : 1. Introduction · 2. Collecte · 3. Prétraitement · 4. Analyse descriptive · 5. Recodage ·
6. Valeurs aberrantes · 7. Séparation entraînement/test, régression simple et multiple, modèles avancés · 8. Conclusion

Ce notebook appelle les mêmes fonctions que les scripts de `src/` : une seule version du code.""")

md("""## 1. Introduction
Un propriétaire qui publie un logement sur Airbnb doit choisir un prix par nuit. Objectif : une IA qui propose ce prix
à partir des caractéristiques du logement (ville, quartier, type, capacité, équipements, avis).""")
code("""
import sys, json
from pathlib import Path
ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd, matplotlib.pyplot as plt
pd.set_option("display.float_format", "{:,.2f}".format)
BLEU, GRIS, ROUGE = "#1F3A5F", "#9DB0C8", "#B4483C"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})
""")

md("""## 2. Collecte des données
`src/download.py` lit la page *Get the data* d'Inside Airbnb, repère avec une expression régulière les liens
`listings.csv.gz` de nos 4 villes (données courantes + archives des 12 derniers mois) et les télécharge dans `data/raw/<ville>/<date>/`.""")
code("""
fichiers = sorted((ROOT / "data" / "raw").glob("*/*/listings.csv.gz"))
pd.DataFrame([{"ville": f.parts[-3], "date": f.parts[-2], "taille (Mo)": round(f.stat().st_size / 1e6, 1)} for f in fichiers])
""")

md("""## 3. Prétraitement des données
`src/prepare.py` : **sélection des colonnes** utiles, **conversion des types** (prix texte → nombre, salles de bain, équipements → 0/1),
**suppression des doublons**, suppression des **annonces sans prix** (la cible ne s'invente pas), **valeurs aberrantes**
(percentiles 1 %–99 % du prix par ville) et **valeurs manquantes** (médianes logiques).""")
code("""
import prepare
prepare.main()
bilan = json.load(open(ROOT / "reports" / "nettoyage.json"))
pd.DataFrame(bilan["fichiers"])
""")
md("La collecte de décembre 2025 ne contient **aucun prix** dans les 4 villes : elle ne peut pas servir à l'apprentissage.")
code("""
df = pd.read_parquet(ROOT / "data" / "processed" / "listings_clean.parquet")
print(df.shape, "| valeurs manquantes restantes :", df.isna().sum().sum())
df.head()
""")

md("## 4. Analyse descriptive des données")
code("""
villes = sorted(df.ville.unique())
display(df.groupby("ville")["price"].describe()[["count", "mean", "25%", "50%", "75%"]])
fig, ax = plt.subplots(figsize=(10, 4))
ax.boxplot([df.loc[df.ville == v, "price"] for v in villes], tick_labels=villes, showfliers=False,
           patch_artist=True, boxprops=dict(facecolor=GRIS), medianprops=dict(color=BLEU, lw=2))
ax.set(title="Prix par nuit selon la ville (sans les points extrêmes)", ylabel="Prix (€)"); plt.show()
""")
code("""
display(df.pivot_table(index="room_type", columns="ville", values="price", aggfunc="median").round(0))
fig, ax = plt.subplots(figsize=(10, 4))
for v, c in zip(villes, [BLEU, GRIS, ROUGE, "#6B7A8F"]):
    s = df[(df.ville == v) & (df.accommodates <= 10)].groupby("accommodates")["price"].median()
    ax.plot(s.index, s.values, marker="o", label=v, color=c)
ax.set(title="Prix médian selon le nombre de voyageurs", xlabel="Voyageurs", ylabel="Prix médian (€)"); ax.legend(); plt.show()
""")
code("""
num = df.select_dtypes("number").drop(columns=["id"])
corr = num.corr(method="spearman")["price"].drop("price").sort_values()
fig, ax = plt.subplots(figsize=(8, 8))
ax.barh(corr.index, corr.values, color=[ROUGE if v < 0 else BLEU for v in corr.values])
ax.set(title="Corrélation de Spearman avec le prix"); plt.show()
""")
md("""**À retenir :** le prix monte avec la capacité (de façon non linéaire), un logement entier coûte environ deux fois
plus qu'une chambre privée, la note des avis influence peu (presque toutes entre 4,5 et 5), les équipements rares
(piscine, climatisation) et la localisation comptent.""")

md("""## 5. Recodage des colonnes
Variables catégorielles (ville, quartier, type de location, type de bien) → **one-hot** (modalités rares regroupées) ;
types de bien rares regroupés dans « Other » ; booléens t/f → 1/0 ; cible en **log(1 + prix)** pour les modèles avancés.""")
code("""
import train
print("Catégorielles :", train.CAT)
print("Numériques :", len(train.NUM), "variables")
df["property_type"].value_counts()
""")

md("## 6. Gestion des valeurs aberrantes")
code("""
print(pd.DataFrame(bilan["bornes_prix"], index=["min (€)", "max (€)"]).T)
print("Annonces supprimées comme aberrantes :", bilan["aberrantes_supprimees"])
""")

md("""## 7. Séparation entraînement / test et modélisation
Séparation 80/20 **par logement** (`GroupShuffleSplit` sur `id`) : un même logement, présent à plusieurs dates,
n'est jamais à la fois en entraînement et en test.""")
code("""
from sklearn.model_selection import GroupShuffleSplit
from sklearn.linear_model import LinearRegression
from sklearn.metrics import r2_score, mean_absolute_error
tr, te = next(GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(df, groups=df["id"]))
train_df, test_df = df.iloc[tr], df.iloc[te]
print("Logements en commun entre train et test :", len(set(train_df.id) & set(test_df.id)))
# 7.a régression linéaire simple
reg = LinearRegression().fit(train_df[["accommodates"]], train_df["price"])
p = reg.predict(test_df[["accommodates"]])
print(f"prix = {reg.intercept_:.1f} + {reg.coef_[0]:.1f} x voyageurs | R² test = {r2_score(test_df.price, p):.3f} | MAE = {mean_absolute_error(test_df.price, p):.1f} €")
""")
md("### 7.b Régression linéaire multiple et modèles avancés (`src/train.py`)")
code("""
metrics = json.load(open(ROOT / "reports" / "metrics.json"))
display(pd.DataFrame(metrics["resultats"]).set_index("modele"))
display(pd.DataFrame(metrics["par_ville"]))
from IPython.display import Image
for f in ["comparaison_modeles", "regression_simple", "predit_vs_reel", "importance_variables"]:
    display(Image(str(ROOT / "reports" / "figures" / f"{f}.png"), width=650))
""")
md("### 7.c Prix proposé pour un nouveau logement")
code("""
import joblib
modele = joblib.load(ROOT / "models" / "model.joblib")
bas, haut = joblib.load(ROOT / "models" / "model_bas.joblib"), joblib.load(ROOT / "models" / "model_haut.joblib")
quartiers = pd.read_csv(ROOT / "data" / "processed" / "quartiers.csv")
for ville in villes:
    q = quartiers[quartiers.ville == ville].sort_values("nb_annonces").iloc[-1]
    ligne = df[df.ville == ville][train.NUM].median().to_dict()
    ligne.update(ville=ville, quartier=q.quartier, room_type="Entire home/apt", property_type="Entire rental unit",
                 latitude=q.latitude, longitude=q.longitude, accommodates=4, bedrooms=2, beds=2, bathrooms=1)
    X = pd.DataFrame([ligne])[train.CAT + train.NUM]
    print(f"{ville:12s} | {q.quartier:35s} | T3 4 voyageurs : {modele.predict(X)[0]:.0f} € (fourchette {bas.predict(X)[0]:.0f}–{haut.predict(X)[0]:.0f} €)")
""")
md("""## 8. Conclusion
Le **Gradient Boosting** (cible en log) est le meilleur modèle : il capte les effets non linéaires et les interactions
(quartier × taille) que la régression linéaire ne peut pas représenter. Limites : photos, standing et saisonnalité ne sont pas
dans les données ; le prix est le prix affiché, pas le prix payé. Pistes : texte des annonces, distance aux lieux touristiques,
réentraînement à chaque collecte.""")

nb = nbf.v4.new_notebook(); nb.cells = cells
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, ICI / "projet_airbnb.ipynb")
print("ok")
