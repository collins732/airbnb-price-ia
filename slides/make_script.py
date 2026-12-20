"""Génère le script de narration (slides/script_narration.md) à partir des vrais résultats.
Chaque séquence = un fichier audio ElevenLabs (seq01.mp3, seq02.mp3, ...).
Les lignes [ÉCRAN] disent ce qu'on voit pendant que la voix parle (ce n'est pas à lire).
"""
import json
from pathlib import Path

ICI = Path(__file__).parent
D = json.load(open(ICI / "deck_data.json"))
M = D["metrics"]
R = {r["modele"]: r for r in M["resultats"]}
best = R[M["meilleur"]]
simple = M["resultats"][0]
multiple = M["resultats"][1]
rf = next(r for r in M["resultats"] if r["modele"].startswith("Random"))
villes = D["villes"]
nom_best = M["meilleur"].split(" –")[0]
NOMS_VAR = {"latitude": "la latitude", "longitude": "la longitude", "accommodates": "le nombre de voyageurs",
            "minimum_nights": "le nombre de nuits minimum", "bedrooms": "le nombre de chambres", "ville": "la ville",
            "availability_365": "la disponibilité sur l'année", "room_type": "le type de location", "quartier": "le quartier",
            "reviews_per_month": "le nombre d'avis par mois", "bathrooms": "les salles de bain", "property_type": "le type de bien"}
top_var = [NOMS_VAR.get(k, k) for k in list(M["importance"])[:5]]
inexplique = round((1 - best["r2_test"]) * 100)


def n(x, d=0):
    """Nombre écrit pour la voix : 36666 -> '36 666', 0.73 -> '0,73'."""
    s = f"{x:,.{d}f}".replace(",", " ").replace(".", ",")
    return s


def liste(v):
    return v[0] if len(v) == 1 else ", ".join(v[:-1]) + " et " + v[-1]


sans_prix = D["fichiers_sans_prix"]
mois_sans_prix = "décembre 2025" if sans_prix else ""
ext = D["extremes"]

SEQ = []
VOIX = []


def seq(titre, ecran, texte):
    SEQ.append((titre, ecran, " ".join(texte.split())))
    VOIX.append("collins" if len(SEQ) <= 6 else "prosper")


seq("Introduction", ["Slide 1 (titre), puis slide 2 (le problème)"], f"""
Bonjour, je suis Collins Lemogo Kamnen, et avec Prosper Sie Sib, nous allons vous présenter notre projet d'intelligence artificielle :
prédire le prix d'une nuit sur Airbnb. L'idée de départ est simple. Quand un propriétaire met son logement en location,
il doit choisir un prix. S'il est trop cher, personne ne réserve. S'il est trop bas, il perd de l'argent.
Notre objectif était donc de construire une IA qui, à partir des caractéristiques d'un logement, propose le bon prix par nuit.
On a travaillé sur {liste(villes).replace("et Pays Basque", "et le Pays Basque")}, avec toutes les dates publiées par Inside Airbnb.
Au total, on est partis de {n(D['lignes_brutes'])} annonces brutes, et pour un logement qu'il n'a jamais vu,
notre modèle final se trompe en général d'environ {n(best['mape_test'])} pour cent du prix. Nous n'allons pas vous lire les slides : nous allons surtout vous montrer le code,
et vous expliquer pourquoi on a fait chaque choix. Je commence par les données, puis Prosper présentera la partie modélisation et l'application.
""")

seq("Démarche et organisation du code", ["Slide 3 (les 5 étapes)", "Puis l'arborescence du repo GitHub : src/, app/, notebooks/, models/, reports/"], f"""
Notre démarche suit cinq étapes : la collecte, le nettoyage, l'analyse, la modélisation, et enfin la Web App.
Dans le repo, chaque étape correspond à un fichier. Download point py récupère les données. Prepare point py les nettoie.
Le notebook contient l'analyse descriptive. Train point py entraîne et compare les modèles. Et app point py, c'est l'application Streamlit.
On a volontairement séparé ces étapes en scripts indépendants plutôt que de tout mettre dans un seul gros notebook.
D'abord, c'est plus lisible. Ensuite, c'est reproductible : avec trois commandes, n'importe qui peut tout refaire depuis zéro.
Et surtout, la Web App ne réentraîne rien : elle charge simplement le modèle déjà entraîné et sauvegardé dans le dossier models.
C'est comme ça qu'on ferait dans un vrai projet.
""")

seq("Collecte des données", ["Code : src/download.py — la regex MOTIF, puis la boucle de téléchargement", "Puis slide 4 (tableau des fichiers)"], f"""
Commençons par la collecte. Le sujet demandait de récupérer tous les fichiers listings point csv point gz,
pour toutes les dates et toutes les villes. Plutôt que de cliquer sur chaque lien à la main, on a écrit un script.
La fonction lister fichiers télécharge la page Get the data d'Inside Airbnb, puis une expression régulière repère
tous les liens qui correspondent à nos villes. On récupère au passage la ville et la date directement dans l'adresse.
Ensuite, on télécharge chaque fichier dans un dossier data, raw, ville, date. Si le fichier existe déjà, on ne le retélécharge pas,
et on écrit d'abord dans un fichier temporaire, pour ne jamais garder un fichier à moitié téléchargé.
Résultat : {D['nb_fichiers']} fichiers, quatre dates par ville, de décembre 2025 à septembre 2026.
Et là, on a eu une surprise : dans la collecte de {mois_sans_prix}, la colonne prix est complètement vide, pour toutes les villes.
Ces fichiers ne peuvent donc pas servir à entraîner l'IA. On les garde dans le bilan, mais ils ne comptent pas pour le modèle.
""")

seq("Nettoyage : un fichier", ["Code : src/prepare.py — fonction nettoyer_fichier (prix, salles de bain, équipements)"], """
Passons au nettoyage, qui représente la plus grosse partie du travail. Chaque fichier contient environ quatre-vingts colonnes.
Beaucoup ne servent à rien pour prédire un prix : les liens vers les photos, le nom de l'hôte, les textes de description...
On garde seulement les colonnes utiles : la localisation, le type de logement, la capacité, les chambres, les lits,
les salles de bain, les équipements, les avis et quelques informations sur l'hôte.
Ensuite il faut convertir les types. Le prix arrive sous forme de texte, avec un dollar et une virgule.
On enlève ces caractères et on convertit en nombre. Pour les salles de bain, la colonne dit par exemple
« un virgule cinq shared baths ». On extrait le nombre avec une expression régulière, et on crée une variable à part
qui dit si la salle de bain est partagée, parce que ça change beaucoup le prix.
Enfin, la colonne des équipements est une longue liste de texte. On en tire le nombre total d'équipements,
et dix indicateurs à zéro ou un : wifi, cuisine, climatisation, piscine, parking, ascenseur, vue mer, et ainsi de suite.
""")

b = D["bornes"]
bornes_txt = ", ".join(f"{'le Pays Basque' if v == 'Pays Basque' else v} entre {n(b[v][0])} et {n(b[v][1])} euros" for v in villes)
seq("Nettoyage : fusion, valeurs manquantes et aberrantes", ["Code : src/prepare.py — fonction main (sans prix, bornes par ville, fillna)", "Puis slide 5 (graphique du nettoyage)"], f"""
Une fois chaque fichier nettoyé, on les fusionne. On supprime d'abord les doublons, c'est-à-dire une même annonce
présente deux fois dans le même fichier. Ensuite vient une décision importante : les annonces sans prix.
Il y en a {n(D['sans_prix'])}. Ce sont surtout des annonces inactives, qui ne sont plus réservables.
On aurait pu les remplir avec la moyenne, mais ce serait une erreur : le prix, c'est justement ce qu'on veut prédire.
Inventer la cible, ce serait apprendre au modèle des prix qui n'existent pas. Donc on les supprime.
Pour les valeurs aberrantes, on a des prix à plusieurs milliers d'euros la nuit, ou presque gratuits.
On garde les prix entre le premier et le quatre-vingt-dix-neuvième percentile, et on le fait ville par ville,
parce qu'un prix normal à Paris n'est pas le même qu'à Lyon. Concrètement : {bornes_txt}.
Pour les autres valeurs manquantes, on fait attention à remplir de façon logique.
Une note manquante, c'est un logement qui n'a pas encore d'avis : on crée un indicateur « a des avis », et on met la médiane de la ville.
Un nombre de chambres manquant est remplacé par la médiane des logements de même capacité, ce qui est plus réaliste qu'une médiane globale.
Au final, on passe de {n(D['lignes_brutes'])} lignes à {n(D['lignes_finales'])} lignes propres, sans aucune valeur manquante.
""")

a_ville = lambda v: "Au Pays Basque" if v == "Pays Basque" else f"À {v}"
cap_txt = " ".join(f"{a_ville(v)}, le prix médian est de {n(D['prix_median_ville'][v])} euros, avec un quartier le moins cher autour de {n(ext[v]['bas'][1])} euros et le plus cher autour de {n(ext[v]['haut'][1])} euros." for v in villes)
ent = D["room"].get("Entire home/apt", {}); pr = D["room"].get("Private room", {})
seq("Analyse descriptive", ["Slide 6 (prix selon le nombre de voyageurs)", "Slide 7 (logement entier vs chambre)", "Option : notebook projet_airbnb.ipynb, section 4"], f"""
Avant de modéliser, on a analysé les données pour comprendre ce qui fait le prix. {cap_txt}
Le premier facteur, c'est la taille. Le prix médian monte avec le nombre de voyageurs, mais pas de façon parfaitement linéaire :
chaque voyageur en plus rapporte de moins en moins. Ça nous a déjà fait penser qu'un modèle linéaire aurait des limites.
Le deuxième facteur, c'est le type de location. Un logement entier coûte environ deux fois plus cher qu'une chambre privée.
Par contre, la note des voyageurs explique très peu le prix. Presque toutes les notes sont entre quatre et demi et cinq,
donc elles ne permettent pas vraiment de distinguer les logements. Enfin, les équipements rares, comme la piscine
ou la climatisation, sont associés à des prix plus élevés.
""")

seq("Préparer les variables pour l'IA", ["Slide 8 (les 4 blocs)", "Code : src/train.py — listes CAT et NUM, fonction encodeur, fonction log_cible"], f"""
Merci Collins. Je prends le relais pour la partie intelligence artificielle. Pour qu'un modèle puisse apprendre, toutes les variables doivent être des nombres. Dans train point py, on sépare deux listes.
Les variables catégorielles : la ville, le quartier, le type de location et le type de bien.
On les transforme avec un One Hot Encoder : une colonne zéro ou un par modalité. On a mis un min frequency à vingt,
pour regrouper les quartiers trop rares, sinon le modèle apprendrait par cœur des cas isolés.
Les variables numériques, elles, sont standardisées pour les modèles linéaires, parce qu'ils sont sensibles aux échelles,
mais laissées telles quelles pour les arbres, qui n'en ont pas besoin. Au total, on a {D['n_features']} variables.
Dernier point important : on ne prédit pas directement le prix, mais le logarithme du prix.
Les prix sont très asymétriques : beaucoup de logements autour de cent euros, et quelques-uns très chers.
Avec le log, une erreur de dix pour cent compte pareil sur un studio et sur une villa.
C'est le rôle du Transformed Target Regressor : le modèle apprend en log, et la prédiction est automatiquement remise en euros.
Et tout ça est dans un pipeline scikit-learn, ce qui garantit que l'encodage appris sur l'entraînement est exactement le même en test et dans la Web App.
""")

seq("Séparation entraînement / test", ["Slide 9", "Code : src/train.py — GroupShuffleSplit avec groups=df['id']"], f"""
Ensuite, on sépare les données : quatre-vingts pour cent pour apprendre, vingt pour cent pour tester.
Mais on n'a pas fait un découpage au hasard classique, et c'est un choix important.
Comme on a plusieurs dates, un même logement apparaît plusieurs fois, avec presque le même prix.
Si on découpe au hasard, le même appartement peut se retrouver à la fois dans l'entraînement et dans le test.
Le modèle aurait alors juste à se souvenir du prix : le score serait excellent, mais complètement faux.
On utilise donc un Group Shuffle Split, en groupant par identifiant d'annonce. Un logement est soit entièrement en entraînement,
soit entièrement en test. Ça donne {n(M['n_train'])} lignes d'entraînement et {n(M['n_test'])} lignes de test,
et notre score mesure vraiment la capacité à estimer un logement que le modèle n'a jamais vu.
""")

seq("Régression linéaire simple et multiple", ["Slide 10 (régression simple)", "Slide 11 (comparaison des modèles)"], f"""
Comme demandé dans le sujet, on a commencé par une régression linéaire simple, avec une seule variable : le nombre de voyageurs.
Le modèle trouve que le prix vaut environ {n(M['regression_simple']['intercept'])} euros, plus {n(M['regression_simple']['pente'], 1)} euros par voyageur.
Le R deux est de {n(simple['r2_test'], 2)}, et l'erreur moyenne de {n(simple['mae_test'])} euros.
C'est un bon point de départ, mais une droite ne peut pas savoir si le logement est dans un quartier cher, ou si c'est une chambre ou un appartement entier.
Avec la régression linéaire multiple, en utilisant toutes les variables, le R deux monte à {n(multiple['r2_test'], 2)},
et l'erreur descend à {n(multiple['mae_test'])} euros. C'est nettement mieux. Mais le modèle reste linéaire :
il suppose que chaque variable ajoute toujours le même montant, quel que soit le reste. Or on a vu que ce n'est pas le cas.
""")

seq("Modèles d'arbres et choix du modèle", ["Code : src/train.py — dictionnaire modeles (Random Forest, HistGradientBoosting)", "Slide 12 (importance des variables)"], f"""
On a donc testé deux modèles à base d'arbres de décision. D'abord une Random Forest : plusieurs arbres entraînés en parallèle,
dont on fait la moyenne. Elle atteint un R deux de {n(rf['r2_test'], 2)}. Ensuite un Gradient Boosting :
là, les arbres sont construits les uns après les autres, et chaque nouvel arbre corrige les erreurs des précédents.
C'est lui le meilleur, avec un R deux de {n(best['r2_test'], 2)}, et une erreur médiane de {n(best['mape_test'])} pour cent du prix.
On l'a retenu pour trois raisons. Il a le meilleur score sur des logements jamais vus. Il surapprend moins que la Random Forest :
son score d'entraînement, {n(best['r2_train'], 2)}, reste proche de celui de test. Et il est rapide, ce qui compte pour la Web App.
Pour comprendre ce qu'il a appris, on a mesuré l'importance des variables par permutation :
on mélange une variable au hasard, et on regarde de combien l'erreur augmente. Les variables les plus importantes sont {liste(top_var)}.
La position géographique arrive en tête : à Paris, quelques centaines de mètres changent beaucoup le prix. Ça confirme notre analyse de départ.
""")

pv = " ".join(f"{'Au Pays Basque' if v['ville'] == 'Pays Basque' else 'À ' + v['ville']}, le R deux est de {n(v['r2'], 2)}, avec une erreur moyenne de {n(v['mae'])} euros." for v in M["par_ville"])
seq("Une fourchette de prix", ["Slide 13 (prédit vs réel + fourchette)", "Code : src/train.py — boucle des modèles quantiles (loss='quantile')"], f"""
Un prix seul, c'est bien, mais un propriétaire a aussi besoin de savoir à quel point il peut s'en écarter.
On a donc entraîné deux modèles supplémentaires, avec une perte quantile : l'un estime le prix bas, à cinq pour cent,
l'autre le prix haut, à quatre-vingt-quinze pour cent. On a vérifié sur le jeu de test : {n(M['couverture_fourchette'] * 100)} pour cent
des vrais prix tombent dans la fourchette proposée. {pv}
Sur le graphique prédit contre réel, les points suivent bien la diagonale. Les grosses erreurs concernent surtout des logements de luxe
ou des annonces atypiques, que les données ne décrivent pas assez.
""")

seq("La Web App", ["Code : app/app.py — chargement du modèle (st.cache_resource), construction de la ligne X, predict", "Démo : page Estimer un prix (changer ville, quartier, voyageurs, cocher piscine)", "Démo : pages Explorer le marché et Le modèle d'IA"], """
Passons à la Web App, faite avec Streamlit. Au démarrage, elle charge le modèle et les données une seule fois,
grâce au cache de Streamlit, donc l'application reste rapide. L'utilisateur choisit une ville, puis un quartier :
la liste des quartiers se met à jour selon la ville. Il indique le type de logement, le nombre de voyageurs, de chambres,
de lits, de salles de bain, et coche ses équipements.
Pour les informations qu'un nouveau propriétaire ne connaît pas encore, comme le nombre d'avis, on met la valeur typique de la ville,
c'est-à-dire la médiane. Pour la position, on prend le centre du quartier choisi.
On construit alors une ligne avec exactement les mêmes colonnes qu'à l'entraînement, et le pipeline fait tout le reste.
L'application affiche le prix conseillé, la fourchette, et le compare au prix médian du quartier et aux annonces similaires.
Par exemple, si j'augmente le nombre de voyageurs ou que je coche piscine, le prix proposé monte.
Il y a aussi une page pour explorer le marché de chaque ville, et une page qui explique le modèle, avec ses scores.
""")

seq("Reproduire le projet et le notebook", ["README du repo (les 3 commandes)", "Notebook notebooks/projet_airbnb.ipynb : défiler les sections 3 à 7"], f"""
Avant de conclure, un mot sur la reproductibilité, parce que c'est important dans un projet de data.
Dans le README, on a mis les commandes à lancer dans l'ordre. On installe les dépendances avec pip, on lance download point py pour récupérer les données,
puis prepare point py pour les nettoyer, puis train point py pour entraîner les modèles. Enfin, streamlit run lance l'application.
On a fixé partout le même random state, quarante-deux, donc en relançant on retrouve exactement les mêmes résultats.
À côté des scripts, le notebook reprend toute la démarche du sujet, étape par étape : collecte, prétraitement, analyse descriptive,
recodage, valeurs aberrantes, séparation entraînement test, régression simple, puis multiple.
Le notebook appelle les mêmes fonctions que les scripts. Ça évite d'avoir deux versions du code qui divergent :
si on corrige le nettoyage dans prepare point py, le notebook et la Web App en profitent automatiquement.
Enfin, les données brutes ne sont pas dans le repo, parce qu'elles sont trop lourdes pour GitHub. Elles sont listées dans le gitignore,
et n'importe qui peut les retélécharger avec le script de collecte.
""")

seq("Limites et conclusion", ["Slide 15 (limites)", "Slide 16 (conclusion)"], f"""
Pour finir, notre modèle a des limites. L'erreur moyenne en euros est plus forte à Paris, simplement parce que les prix y sont deux fois plus élevés. Environ {inexplique} pour cent des écarts de prix restent inexpliqués, parce que les données ne disent rien
des photos, du standing ou de la décoration. Le prix utilisé est le prix affiché, pas forcément le prix réellement payé.
Et on n'a que quelques photos du marché par an, dont une sans prix, donc la saisonnalité est mal captée.
Pour aller plus loin, on pourrait analyser le texte des annonces, ajouter la distance aux lieux touristiques,
et réentraîner le modèle automatiquement à chaque nouvelle collecte.
En résumé : on a récupéré et nettoyé {n(D['lignes_finales'])} annonces sur {len(villes)} villes, on est passés d'un R deux de {n(simple['r2_test'], 2)}
avec une régression simple à {n(best['r2_test'], 2)} avec le Gradient Boosting, et on a une Web App qu'un propriétaire peut utiliser directement.
Tout le code est disponible sur notre repo GitHub. Collins et moi vous remercions pour votre attention.
""")

# ---------- écriture ----------
total = sum(len(t.split()) for _, _, t in SEQ)
lignes = ["# Script de narration – Projet IA AirBnB", "",
          f"**{len(SEQ)} séquences · {total} mots · environ {total / 150:.0f} minutes** (à 150 mots/min).", "",
          "Mode d'emploi : colle le texte de chaque séquence dans ElevenLabs (ta voix), télécharge l'audio et nomme-le "
          "`seq01.mp3`, `seq02.mp3`… Les lignes « À l'écran » ne sont pas à lire : elles servent au montage.", ""]
for i, (titre, ecran, texte) in enumerate(SEQ, 1):
    lignes += [f"## Séquence {i:02d} – {titre} (voix : {VOIX[i-1]})", "", "**À l'écran :** " + " · ".join(ecran), "",
               f"_({len(texte.split())} mots, ≈ {len(texte.split()) / 150 * 60:.0f} s)_", "", texte, ""]
(ICI / "script_narration.md").write_text("\n".join(lignes), encoding="utf-8")
json.dump([{"seq": i, "titre": t, "ecran": e, "texte": x, "voix": VOIX[i-1]} for i, (t, e, x) in enumerate(SEQ, 1)],
          open(ICI / "script_narration.json", "w"), ensure_ascii=False, indent=1)
print(f"{len(SEQ)} séquences, {total} mots, ~{total / 150:.1f} min")
