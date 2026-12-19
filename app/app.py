"""Web App – Estimation du prix d'un logement Airbnb (Bordeaux, Lyon, Paris, Pays Basque).

Lancer :  streamlit run app/app.py
"""
import json
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Estimation prix Airbnb", layout="wide")

TYPES_CHAMBRE = {"Logement entier": "Entire home/apt", "Chambre privée": "Private room",
                 "Chambre partagée": "Shared room", "Chambre d'hôtel": "Hotel room"}
EQUIPEMENTS = {"wifi": "Wifi", "cuisine": "Cuisine", "climatisation": "Climatisation",
               "lave_linge": "Lave-linge", "lave_vaisselle": "Lave-vaisselle", "parking": "Parking",
               "ascenseur": "Ascenseur", "piscine": "Piscine", "balcon_terrasse": "Balcon / terrasse",
               "vue_mer": "Vue mer"}


@st.cache_resource
def charger_modeles():
    m = ROOT / "models"
    return joblib.load(m / "model.joblib"), joblib.load(m / "model_bas.joblib"), joblib.load(m / "model_haut.joblib")


@st.cache_data
def charger_donnees():
    df = pd.read_parquet(ROOT / "data" / "processed" / "listings_clean.parquet")
    quartiers = pd.read_csv(ROOT / "data" / "processed" / "quartiers.csv")
    metrics = json.load(open(ROOT / "reports" / "metrics.json"))
    bilan = json.load(open(ROOT / "reports" / "nettoyage.json"))
    return df, quartiers, metrics, bilan


df, quartiers, metrics, bilan = charger_donnees()
modele, modele_bas, modele_haut = charger_modeles()
FEATURES = metrics["features"]["cat"] + metrics["features"]["num"]

st.sidebar.title("Prix Airbnb")
page = st.sidebar.radio("Navigation", ["Estimer un prix", "Explorer le marché", "Le modèle d'IA"])
st.sidebar.caption("Données : Inside Airbnb (CC BY 4.0) – Bordeaux, Lyon, Paris, Pays Basque.")

# ======================================================================
if page == "Estimer un prix":
    st.title("Quel prix proposer pour votre logement ?")
    st.write("Renseignez les caractéristiques du logement : l'IA propose un prix par nuit "
             "à partir de plusieurs dizaines de milliers d'annonces réelles.")

    c1, c2, c3 = st.columns(3)
    with c1:
        st.subheader("Localisation")
        ville = st.selectbox("Ville", sorted(df["ville"].unique()))
        qv = quartiers[quartiers["ville"] == ville].sort_values("nb_annonces", ascending=False)
        quartier = st.selectbox("Quartier", qv["quartier"])
        types_ok = [k for k, v in TYPES_CHAMBRE.items() if v in df["room_type"].unique()]
        type_chambre = st.selectbox("Type de location", types_ok)
        types_bien = sorted(df.loc[df["room_type"] == TYPES_CHAMBRE[type_chambre], "property_type"].unique())
        defaut = "Entire rental unit" if "Entire rental unit" in types_bien else types_bien[0]
        type_bien = st.selectbox("Type de bien", types_bien, index=types_bien.index(defaut))
    with c2:
        st.subheader("Caractéristiques")
        voyageurs = st.slider("Nombre de voyageurs", 1, 16, 4)
        chambres = st.slider("Chambres", 0, 8, 2)
        lits = st.slider("Lits", 1, 12, 2)
        sdb = st.select_slider("Salles de bain", [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 4.0], value=1.0)
        sdb_partagee = st.checkbox("Salle de bain partagée")
        min_nuits = st.number_input("Nuits minimum", 1, 365, 2)
    with c3:
        st.subheader("Équipements")
        choix = {k: st.checkbox(v, value=k in ("wifi", "cuisine")) for k, v in EQUIPEMENTS.items()}
        nb_equip = st.slider("Nombre total d'équipements", 5, 80, 30,
                             help="Sur Airbnb, une annonce moyenne liste environ 30 équipements.")

    # valeurs « typiques » (médianes de la ville) pour ce que l'utilisateur ne renseigne pas
    ref = df[df["ville"] == ville]
    ligne = ref[metrics["features"]["num"]].median().to_dict()
    q = qv.set_index("quartier").loc[quartier]
    ligne.update({
        "ville": ville, "quartier": quartier, "room_type": TYPES_CHAMBRE[type_chambre], "property_type": type_bien,
        "latitude": q["latitude"], "longitude": q["longitude"], "accommodates": voyageurs, "bedrooms": chambres,
        "beds": lits, "bathrooms": sdb, "bathroom_shared": int(sdb_partagee), "nb_equipements": nb_equip,
        "minimum_nights": min_nuits, "mois": 9, **{k: int(v) for k, v in choix.items()},
    })
    X = pd.DataFrame([ligne])[FEATURES]

    prix = float(modele.predict(X)[0])
    bas, haut = sorted([float(modele_bas.predict(X)[0]), float(modele_haut.predict(X)[0])])
    bas, haut = min(bas, prix), max(haut, prix)

    st.divider()
    r1, r2, r3 = st.columns(3)
    r1.metric("Prix conseillé", f"{prix:.0f} € / nuit")
    r2.metric("Fourchette du marché", f"{bas:.0f} – {haut:.0f} €")
    r3.metric(f"Prix médian à {quartier}", f"{q['prix_median']:.0f} €",
              delta=f"{prix - q['prix_median']:+.0f} € vs quartier", delta_color="off")

    similaires = ref[(ref["quartier"] == quartier) & (ref["room_type"] == TYPES_CHAMBRE[type_chambre])
                     & (ref["accommodates"].between(voyageurs - 1, voyageurs + 1))]
    if len(similaires) >= 5:
        st.caption(f"{len(similaires)} annonces comparables dans ce quartier (même type, ±1 voyageur) : "
                   f"prix médian {similaires['price'].median():.0f} €, "
                   f"50 % entre {similaires['price'].quantile(.25):.0f} et {similaires['price'].quantile(.75):.0f} €.")
    st.info(f"La fourchette contient environ {metrics['couverture_fourchette']:.0%} des prix réels observés sur le jeu de test. "
            "Le prix réel dépend aussi de la saison, des photos et du standing, que les données ne décrivent pas.")

# ======================================================================
elif page == "Explorer le marché":
    st.title("Le marché Airbnb par ville")
    ville = st.selectbox("Ville", sorted(df["ville"].unique()))
    d = df[df["ville"] == ville]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Annonces (toutes dates)", f"{len(d):,}".replace(",", " "))
    k2.metric("Logements différents", f"{d['id'].nunique():,}".replace(",", " "))
    k3.metric("Prix médian", f"{d['price'].median():.0f} €")
    k4.metric("Logements entiers", f"{(d['room_type'] == 'Entire home/apt').mean():.0%}")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Prix médian par quartier")
        pq = d.groupby("quartier")["price"].agg(["median", "size"])
        pq = pq[pq["size"] >= 30]["median"].sort_values(ascending=False).head(20)
        st.bar_chart(pq, horizontal=True, color="#1F3A5F")
    with c2:
        st.subheader("Prix médian par nombre de voyageurs")
        st.bar_chart(d[d["accommodates"] <= 10].groupby("accommodates")["price"].median(), color="#1F3A5F")
        st.subheader("Évolution selon la date de collecte")
        st.line_chart(d.groupby(d["date"].dt.strftime("%Y-%m"))["price"].median(), color="#1F3A5F")

    st.subheader("Carte des annonces")
    st.map(d.sample(min(3000, len(d)), random_state=0), latitude="latitude", longitude="longitude",
           size=20, color="#1F3A5F")

    st.subheader("Prix médian par type de logement")
    st.dataframe(d.groupby("room_type")["price"].agg(nombre="size", prix_median="median").round(0),
                 use_container_width=True)

# ======================================================================
else:
    st.title("Le modèle d'IA")
    st.markdown(f"""
**Démarche** : nettoyage de **{bilan['lignes_brutes']:,}** annonces brutes → **{bilan['lignes_finales']:,}** annonces exploitables,
puis comparaison de 5 modèles sur un jeu de test de **{metrics['n_test']:,}** annonces jamais vues pendant l'entraînement
(séparation par logement : un même logement ne peut pas être à la fois en entraînement et en test).
""".replace(",", " "))
    res = pd.DataFrame(metrics["resultats"]).set_index("modele")
    res.columns = ["R² test", "RMSE (€)", "MAE (€)", "Erreur médiane (%)", "R² entraînement"]
    st.dataframe(res, use_container_width=True)
    st.success(f"Modèle retenu : **{metrics['meilleur']}**")
    figs = ROOT / "reports" / "figures"
    c1, c2 = st.columns(2)
    c1.image(str(figs / "comparaison_modeles.png"))
    c2.image(str(figs / "importance_variables.png"))
    c1.image(str(figs / "regression_simple.png"))
    c2.image(str(figs / "predit_vs_reel.png"))
    st.subheader("Bilan du nettoyage")
    st.dataframe(pd.DataFrame(bilan["fichiers"]), use_container_width=True)
