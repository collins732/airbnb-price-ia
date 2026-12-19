"""Génère README.md à partir des vrais résultats (reports/*.json)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
M = json.load(open(ROOT / "reports/metrics.json"))
B = json.load(open(ROOT / "reports/nettoyage.json"))
villes = sorted({f["ville"] for f in B["fichiers"]})
n = lambda x, d=0: f"{x:,.{d}f}".replace(",", " ").replace(".", ",")

tab = "\n".join(f"| {r['modele']} | {n(r['r2_test'], 3)} | {n(r['mae_test'], 1)} € | {n(r['rmse_test'], 1)} € | {n(r['r2_train'], 3)} |"
                for r in M["resultats"])
fich = "\n".join(f"| {f['ville']} | {f['date']} | {n(f['lignes'])} | {n(f['avec_prix'])} |" for f in B["fichiers"])
best = next(r for r in M["resultats"] if r["modele"] == M["meilleur"])

README = f"""# Prédire le prix d'une nuit Airbnb

Projet de groupe – cours **IA – Machine Learning**, IPSSI, M2 Data & IA.

**Groupe :** LEMOGO KAMNEN Collins · SIE Prosper SIB

Une IA qui propose le prix par nuit d'un logement Airbnb à partir de ses caractéristiques
(ville, quartier, type, capacité, équipements…), entraînée sur les données publiques
[Inside Airbnb](https://insideairbnb.com/get-the-data/) de **{", ".join(villes)}**, pour toutes les dates publiées.

| | |
|---|---|
| Annonces brutes | {n(B['lignes_brutes'])} ({len(B['fichiers'])} fichiers) |
| Annonces après nettoyage | {n(B['lignes_finales'])} ({n(B['annonces_uniques'])} logements différents) |
| Meilleur modèle | **{M['meilleur']}** |
| R² sur le jeu de test | **{n(best['r2_test'], 3)}** |
| Erreur moyenne (MAE) | **{n(best['mae_test'], 1)} € par nuit** |
| Fourchette de prix proposée | contient {n(M['couverture_fourchette'] * 100)} % des vrais prix |

## Contenu du repo

```
src/download.py     1. collecte : télécharge tous les listings.csv.gz (4 villes, toutes les dates)
src/prepare.py      2. prétraitement : sélection, doublons, manquants, types, aberrantes, recodage
src/train.py        3. IA : 5 modèles comparés, sauvegarde du meilleur + modèles de fourchette
app/app.py          4. Web App Streamlit (estimation, exploration du marché, explication du modèle)
notebooks/          démarche complète pas à pas (projet_airbnb.ipynb)
models/             modèles entraînés (.joblib)
reports/            métriques (JSON) et graphiques
slides/             présentation (.pptx / .pdf)
data/processed/     jeu de données propre (parquet)
```

## Lancer le projet

```bash
pip install -r requirements.txt
python src/download.py      # ~ 1 min, données dans data/raw/ (non versionnées, trop lourdes)
python src/prepare.py       # nettoyage -> data/processed/
python src/train.py         # entraînement -> models/ et reports/
streamlit run app/app.py    # Web App sur http://localhost:8501
```

Le jeu propre et les modèles sont déjà dans le repo : `streamlit run app/app.py` fonctionne directement après `pip install`.

## Données collectées

| Ville | Date de collecte | Annonces | Avec un prix |
|---|---|---|---|
{fich}

La collecte de décembre 2025 ne contient aucun prix : elle n'est pas utilisable pour entraîner l'IA.

## Choix principaux

- **Annonces sans prix supprimées** plutôt que remplies : le prix est la cible, l'inventer fausserait l'apprentissage.
- **Valeurs aberrantes** : on garde les prix entre les percentiles 1 % et 99 % **de chaque ville** (un prix normal à Paris ne l'est pas ailleurs).
- **Valeurs manquantes** remplies de façon logique : notes → médiane de la ville (+ indicateur « a des avis »), chambres/lits → médiane à capacité égale.
- **Séparation entraînement / test par logement** (`GroupShuffleSplit` sur l'identifiant) : un même logement, présent à plusieurs dates, n'est jamais à la fois en entraînement et en test.
- **Cible en log** : le modèle apprend log(1 + prix), puis la prédiction est remise en euros.
- **Pipeline scikit-learn** (encodage + modèle) : exactement le même traitement à l'entraînement, en test et dans la Web App.

## Résultats (jeu de test, logements jamais vus)

| Modèle | R² test | MAE | RMSE | R² entraînement |
|---|---|---|---|---|
{tab}

Données : Inside Airbnb, licence CC BY 4.0.
"""
(ROOT / "README.md").write_text(README, encoding="utf-8")
print("README.md écrit")
