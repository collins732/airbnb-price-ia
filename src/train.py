"""Étape 3 – IA : entraîne et compare plusieurs modèles de prédiction du prix par nuit.

Usage :  python src/train.py
Résultats :
  models/model.joblib        meilleur modèle (pipeline complet : encodage + modèle)
  models/model_bas.joblib    modèle quantile 5 %  (bas de la fourchette)
  models/model_haut.joblib   modèle quantile 95 % (haut de la fourchette)
  reports/metrics.json       scores de tous les modèles
  reports/figures/*.png      graphiques pour les slides
"""
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer, TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "reports" / "figures"
BLEU, GRIS, ROUGE = "#1F3A5F", "#9DB0C8", "#B4483C"
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False, "font.size": 11})
SEED = 42

CAT = ["ville", "quartier", "room_type", "property_type"]
NUM = ["latitude", "longitude", "accommodates", "bedrooms", "beds", "bathrooms", "bathroom_shared",
       "nb_equipements", "wifi", "cuisine", "climatisation", "lave_linge", "lave_vaisselle", "parking",
       "ascenseur", "piscine", "balcon_terrasse", "vue_mer", "minimum_nights", "availability_365",
       "number_of_reviews", "reviews_per_month", "has_reviews", "review_scores_rating",
       "review_scores_cleanliness", "review_scores_location", "review_scores_value",
       "host_is_superhost", "host_listings_count", "mois"]


def encodeur(scale):
    """Catégories -> one-hot ; numériques -> standardisées (modèles linéaires) ou brutes (arbres)."""
    num = StandardScaler() if scale else "passthrough"
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", min_frequency=20, sparse_output=False), CAT),
        ("num", num, NUM),
    ])


def log_cible(modele):
    """Le modèle apprend log(1+prix) puis la prédiction est remise en euros."""
    return TransformedTargetRegressor(regressor=modele, func=np.log1p, inverse_func=np.expm1)


def scores(nom, y_test, pred, y_train, pred_train):
    return {"modele": nom,
            "r2_test": round(r2_score(y_test, pred), 3),
            "rmse_test": round(mean_squared_error(y_test, pred) ** 0.5, 1),
            "mae_test": round(mean_absolute_error(y_test, pred), 1),
            "mape_test": round(float(np.median(np.abs(pred - y_test) / y_test)) * 100, 1),
            "r2_train": round(r2_score(y_train, pred_train), 3)}


def main():
    df = pd.read_parquet(ROOT / "data" / "processed" / "listings_clean.parquet")
    X, y = df[CAT + NUM], df["price"]

    # séparation 80/20 PAR ANNONCE : une même annonce (vue à plusieurs dates)
    # ne peut pas être à la fois dans l'entraînement et dans le test -> pas de fuite
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    tr, te = next(gss.split(X, y, groups=df["id"]))
    X_tr, X_te, y_tr, y_te = X.iloc[tr], X.iloc[te], y.iloc[tr], y.iloc[te]
    print(f"Entraînement : {len(X_tr)} lignes | Test : {len(X_te)} lignes")

    modeles = {
        "Régression linéaire simple (voyageurs)": None,
        "Régression linéaire multiple": make_pipeline(encodeur(True), LinearRegression()),
        "Régression linéaire multiple – log(prix)": log_cible(make_pipeline(encodeur(True), LinearRegression())),
        "Random Forest – log(prix)": log_cible(make_pipeline(encodeur(False), RandomForestRegressor(
            n_estimators=100, min_samples_leaf=3, max_features=0.5, max_samples=0.5, n_jobs=-1, random_state=SEED))),
        "Gradient Boosting – log(prix)": log_cible(make_pipeline(encodeur(False), HistGradientBoostingRegressor(
            max_iter=800, learning_rate=0.05, max_leaf_nodes=48, min_samples_leaf=20,
            l2_regularization=1.0, random_state=SEED))),
    }

    resultats, ajustes = [], {}
    for nom, m in modeles.items():
        if m is None:  # régression simple sur une seule variable
            m = LinearRegression().fit(X_tr[["accommodates"]], y_tr)
            p, p_tr = m.predict(X_te[["accommodates"]]), m.predict(X_tr[["accommodates"]])
            simple = {"intercept": round(float(m.intercept_), 2), "pente": round(float(m.coef_[0]), 2)}
        else:
            m.fit(X_tr, y_tr)
            # prédictions bornées à [0 ; 10 000 €] : en log, un cas extrême peut sinon « exploser »
            p, p_tr = np.clip(m.predict(X_te), 0, 10000), np.clip(m.predict(X_tr), 0, 10000)
        ajustes[nom] = (m, p)
        r = scores(nom, y_te.values, p, y_tr.values, p_tr)
        resultats.append(r)
        print(f"{nom:45s} R²={r['r2_test']:.3f}  MAE={r['mae_test']:.1f} €  RMSE={r['rmse_test']:.1f} €")

    meilleur = max(resultats, key=lambda r: r["r2_test"])["modele"]
    best, p_best = ajustes[meilleur]
    print("Meilleur modèle :", meilleur)

    # fourchette de prix : deux modèles quantiles (5 % et 95 %)
    q = {}
    for a in (0.05, 0.95):
        mq = log_cible(make_pipeline(encodeur(False), HistGradientBoostingRegressor(
            loss="quantile", quantile=a, max_iter=500, learning_rate=0.05, max_leaf_nodes=48,
            min_samples_leaf=20, random_state=SEED)))
        q[a] = mq.fit(X_tr, y_tr)
    lo, hi = q[0.05].predict(X_te), q[0.95].predict(X_te)
    couverture = float(np.mean((y_te.values >= lo) & (y_te.values <= hi)))
    print(f"Fourchette 5–95 % : {couverture:.0%} des vrais prix tombent dedans")

    # erreur par ville
    par_ville = (pd.DataFrame({"ville": X_te["ville"].values, "y": y_te.values, "p": p_best})
                 .groupby("ville").apply(lambda g: pd.Series({
                     "r2": round(r2_score(g.y, g.p), 3), "mae": round(mean_absolute_error(g.y, g.p), 1),
                     "prix_median": float(g.y.median()), "n": len(g)}), include_groups=False))
    print(par_ville)

    # importance des variables (permutation sur un échantillon du test, en variables d'origine)
    ech = X_te.sample(min(3000, len(X_te)), random_state=SEED)
    imp = permutation_importance(best, ech, y_te.loc[ech.index], n_repeats=5, random_state=SEED,
                                 scoring="neg_mean_absolute_error", n_jobs=-1)
    importance = pd.Series(imp.importances_mean, index=ech.columns).sort_values(ascending=False)
    print(importance.head(12).round(2))

    # ---------- sauvegardes ----------
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump(best, ROOT / "models" / "model.joblib", compress=3)
    joblib.dump(q[0.05], ROOT / "models" / "model_bas.joblib", compress=3)
    joblib.dump(q[0.95], ROOT / "models" / "model_haut.joblib", compress=3)
    json.dump({"resultats": resultats, "meilleur": meilleur, "regression_simple": simple,
               "couverture_fourchette": round(couverture, 3), "n_train": len(X_tr), "n_test": len(X_te),
               "par_ville": par_ville.reset_index().to_dict("records"),
               "importance": importance.round(3).to_dict(),
               "features": {"cat": CAT, "num": NUM}},
              open(ROOT / "reports" / "metrics.json", "w"), indent=2, ensure_ascii=False)

    # ---------- figures ----------
    FIG.mkdir(parents=True, exist_ok=True)
    res = pd.DataFrame(resultats).set_index("modele")

    fig, ax = plt.subplots(figsize=(9, 4.2))
    couleurs = [BLEU if n == meilleur else GRIS for n in res.index]
    ax.barh(res.index, res["r2_test"], color=couleurs)
    for i, v in enumerate(res["r2_test"]):
        ax.text(v + 0.01, i, f"{v:.2f}", va="center")
    ax.set(xlabel="R² sur le jeu de test", xlim=(0, 1), title="Comparaison des modèles")
    ax.invert_yaxis(); fig.tight_layout(); fig.savefig(FIG / "comparaison_modeles.png", dpi=160); plt.close()

    fig, ax = plt.subplots(figsize=(6, 6))
    ax.scatter(y_te, p_best, s=4, alpha=0.25, color=BLEU)
    lim = [0, float(np.percentile(y_te, 99))]
    ax.plot(lim, lim, color=ROUGE, lw=1.5)
    ax.set(xlim=lim, ylim=lim, xlabel="Prix réel (€)", ylabel="Prix prédit (€)", title=f"{meilleur}\nprédit vs réel")
    fig.tight_layout(); fig.savefig(FIG / "predit_vs_reel.png", dpi=160); plt.close()

    top = importance.head(12)[::-1]
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.barh(top.index, top.values, color=BLEU)
    ax.set(xlabel="Hausse de l'erreur moyenne (€) si on « mélange » la variable", title="Variables les plus importantes")
    fig.tight_layout(); fig.savefig(FIG / "importance_variables.png", dpi=160); plt.close()

    sm = ajustes["Régression linéaire simple (voyageurs)"][0]
    fig, ax = plt.subplots(figsize=(8, 5))
    rng = np.random.default_rng(SEED)
    ax.scatter(X_te["accommodates"] + rng.uniform(-.2, .2, len(X_te)), y_te, s=4, alpha=0.2, color=GRIS)
    xs = np.arange(1, 17)
    ax.plot(xs, sm.intercept_ + sm.coef_[0] * xs, color=ROUGE, lw=2)
    ax.set(xlabel="Nombre de voyageurs", ylabel="Prix (€)", ylim=(0, 800),
           title=f"Régression simple : prix = {sm.intercept_:.0f} + {sm.coef_[0]:.1f} × voyageurs")
    fig.tight_layout(); fig.savefig(FIG / "regression_simple.png", dpi=160); plt.close()
    print("Modèles et figures sauvegardés.")


if __name__ == "__main__":
    main()
