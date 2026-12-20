# Prédire le prix d'une nuit Airbnb

Projet de groupe – cours **IA – Machine Learning**, IPSSI, M2 Data & IA.

**Groupe :** LEMOGO KAMNEN Collins · SIE Prosper SIB

Une IA qui propose le prix par nuit d'un logement Airbnb à partir de ses caractéristiques
(ville, quartier, type, capacité, équipements…), entraînée sur les données publiques
[Inside Airbnb](https://insideairbnb.com/get-the-data/) de **Bordeaux, Lyon, Paris, Pays Basque**, pour toutes les dates publiées.

| | |
|---|---|
| Annonces brutes | 397 647 (16 fichiers) |
| Annonces après nettoyage | 188 328 (86 075 logements différents) |
| Meilleur modèle | **Gradient Boosting – log(prix)** |
| R² sur le jeu de test | **0,699** |
| Erreur moyenne (MAE) | **62,3 € par nuit** |
| Fourchette de prix proposée | contient 86 % des vrais prix |

## Présentation

- Vidéo (15 min) : [`video/Presentation_Projet_IA_AirBnB.mp4`](video/Presentation_Projet_IA_AirBnB.mp4)
- Slides : [`slides/Projet_IA_AirBnB.pptx`](slides/Projet_IA_AirBnB.pptx) · [PDF](slides/Projet_IA_AirBnB.pdf)
- Script de narration : [`slides/script_narration.md`](slides/script_narration.md)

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
| Bordeaux | 2025-12-22 | 12 180 | 0 |
| Bordeaux | 2026-03-25 | 6 822 | 6 554 |
| Bordeaux | 2026-06-22 | 12 217 | 8 413 |
| Bordeaux | 2026-09-17 | 12 063 | 7 722 |
| Lyon | 2025-12-22 | 9 800 | 0 |
| Lyon | 2026-03-25 | 4 403 | 4 230 |
| Lyon | 2026-06-22 | 9 317 | 5 427 |
| Lyon | 2026-09-17 | 9 201 | 5 069 |
| Paris | 2025-12-13 | 82 045 | 0 |
| Paris | 2026-03-21 | 38 075 | 35 948 |
| Paris | 2026-06-16 | 77 679 | 48 402 |
| Paris | 2026-09-16 | 77 149 | 43 537 |
| Pays Basque | 2025-12-25 | 11 311 | 0 |
| Pays Basque | 2026-03-26 | 11 519 | 8 912 |
| Pays Basque | 2026-06-23 | 12 081 | 9 600 |
| Pays Basque | 2026-09-19 | 11 785 | 8 358 |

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
| Régression linéaire simple (voyageurs) | 0,266 | 120,0 € | 189,7 € | 0,272 |
| Régression linéaire multiple | 0,504 | 93,2 € | 156,0 € | 0,535 |
| Régression linéaire multiple – log(prix) | 0,385 | 82,2 € | 173,7 € | 0,461 |
| Random Forest – log(prix) | 0,663 | 66,0 € | 128,5 € | 0,852 |
| Gradient Boosting – log(prix) | 0,699 | 62,3 € | 121,5 € | 0,785 |

Données : Inside Airbnb, licence CC BY 4.0.
