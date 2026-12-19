// Génère slides/Projet_IA_AirBnB.pptx à partir de slides/deck_data.json
// Usage : node slides/build_deck.js   (après python src/prepare.py, src/train.py, slides/make_data.py)
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require(process.env.PPTX_SKILL + "/scripts/apply_theme.js");

const D = JSON.parse(fs.readFileSync(path.join(__dirname, "deck_data.json"), "utf8"));
const M = D.metrics;
const FIG = path.join(__dirname, "..", "reports", "figures");
const OUT = path.join(__dirname, "Projet_IA_AirBnB.pptx");
const GROUPE = process.env.GROUPE || "LEMOGO KAMNEN Collins · SIE Prosper SIB";

const THEME = {
  name: "Airbnb IA sobre", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: "1E2228", lt1: "FFFFFF", dk2: "1F3A5F", lt2: "F4F6F8",
    accent1: "1F3A5F", accent2: "9DB0C8", accent3: "B4483C", accent4: "6B7A8F", accent5: "C9D3DF", accent6: "2E5C8A",
    hlink: "2E5C8A", folHlink: "6B7A8F" },
};
const HEX = { navy: "1F3A5F", gris: "9DB0C8", rouge: "B4483C", ardoise: "6B7A8F", fond: "F4F6F8", texte: "1E2228", grille: "E3E8EE" };
const fr = (n, d = 0) => Number(n).toLocaleString("fr-FR", { minimumFractionDigits: d, maximumFractionDigits: d }).replace(/\u202f/g, " ");
const villes = D.villes;

const pres = new pptxgen();
pres.layout = "LAYOUT_16x9";
pres.title = "Projet IA – Prédire le prix d'une nuit Airbnb";
pres.author = GROUPE;
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
const C = pres.SchemeColor;

// ---------- layouts ----------
pres.defineSlideMaster({
  title: "SOMBRE", background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 1.5, w: 8.8, h: 1.3, fontSize: 38, bold: true, color: "FFFFFF", valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.6, y: 2.95, w: 8.8, h: 1.6, fontSize: 16, color: "C9D3DF", valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU", background: { color: "FFFFFF" },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.5, y: 0.3, w: 9.0, h: 0.75, fontSize: 28, bold: true, color: HEX.navy, valign: "middle" }, text: "" } },
  ],
  slideNumber: { x: 9.2, y: 5.2, w: 0.5, h: 0.3, fontSize: 10, color: HEX.ardoise },
});

const sombre = (titre, sous, section) => {
  const s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: section });
  s.addText(titre, { placeholder: "title" });
  if (sous) s.addText(sous, { placeholder: "body" });
  return s;
};
const contenu = (titre, section) => {
  const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section });
  s.addText(titre, { placeholder: "title" });
  return s;
};
const stat = (s, x, y, w, valeur, label, nom) => {
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h: 1.25, fill: { color: HEX.fond }, line: { color: HEX.fond }, rectRadius: 0.08, objectName: nom + "_fond" });
  s.addText(valeur, { x: x + 0.15, y: y + 0.1, w: w - 0.3, h: 0.65, fontSize: 30, bold: true, color: C.accent1, margin: 0, isTextBox: true, objectName: nom + "_val" });
  s.addText(label, { x: x + 0.15, y: y + 0.75, w: w - 0.3, h: 0.42, fontSize: 12, color: C.accent4, margin: 0, valign: "top", isTextBox: true, objectName: nom + "_lab" });
};
const puces = (s, items, opt) => s.addText(items.map((t, i) => ({ text: t, options: { bullet: true, breakLine: i < items.length - 1 } })),
  Object.assign({ fontSize: 15, color: C.text1, paraSpaceAfter: 8, valign: "top", isTextBox: true, margin: 0.05 }, opt));
const axe = { catAxisLabelColor: HEX.ardoise, valAxisLabelColor: HEX.ardoise, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 11, valAxisLabelFontSize: 10, valGridLine: { color: HEX.grille, size: 0.5 }, catGridLine: { style: "none" },
  dataLabelFontFace: "+mn-lt", dataLabelFontSize: 11, dataLabelColor: HEX.texte, titleFontFace: "+mn-lt", titleColor: HEX.texte, titleFontSize: 13 };

const res = M.resultats;
const best = res.find(r => r.modele === M.meilleur);
const simple = res[0];
const multiple = res[1];
const totFichiers = D.fichiers.length;
const sansPrixTxt = D.fichiers_sans_prix.map(f => `${f.ville} ${f.date}`).join(", ");

// ===== 1. Titre =====
pres.addSection({ title: "Introduction" });
sombre("Prédire le prix d'une nuit Airbnb",
  [{ text: `Bordeaux · Lyon · Paris · Pays Basque`.split(" · ").filter(v => villes.includes(v)).join(" · "), options: { breakLine: true } },
   { text: "IA – Machine Learning · IPSSI · M2 Data & IA", options: { breakLine: true } },
   { text: GROUPE, options: {} }], "Introduction");

// ===== 2. Problème =====
let s = contenu("Le problème : quel prix proposer ?", "Introduction");
s.addText("Un propriétaire met son logement sur Airbnb. Trop cher, il ne loue pas ; trop bas, il perd de l'argent.", { x: 0.5, y: 1.2, w: 4.4, h: 1.0, fontSize: 16, color: C.text1, isTextBox: true, margin: 0.05, valign: "top" });
puces(s, ["Objectif : une IA qui propose un prix par nuit à partir des caractéristiques du logement",
  "Données réelles d'Inside Airbnb, toutes les dates publiées",
  "Livrables : code de l'IA, Web App, repo GitHub"], { x: 0.5, y: 2.3, w: 4.4, h: 2.6 });
stat(s, 5.4, 1.2, 4.1, fr(D.lignes_brutes), `annonces brutes récupérées (${totFichiers} fichiers)`, "s2a");
stat(s, 5.4, 2.6, 4.1, `${fr(best.mape_test)} %`, "d'erreur médiane sur le prix, pour un logement jamais vu", "s2b");
stat(s, 5.4, 4.0, 4.1, `R² = ${fr(best.r2_test, 2)}`, `meilleur modèle : ${M.meilleur.split(" –")[0]}`, "s2c");

// ===== 3. Démarche =====
s = contenu("Notre démarche en 5 étapes", "Introduction");
const etapes = [["1", "Collecte", "download.py"], ["2", "Nettoyage", "prepare.py"], ["3", "Analyse", "notebook"], ["4", "Modèles", "train.py"], ["5", "Web App", "app.py"]];
etapes.forEach(([n, t, f], i) => {
  const x = 0.5 + i * 1.84;
  s.addShape(pres.shapes.OVAL, { x: x + 0.45, y: 1.6, w: 0.75, h: 0.75, fill: { color: i === 3 ? HEX.rouge : HEX.navy }, line: { color: "FFFFFF" }, objectName: `etape${n}_rond` });
  s.addText(n, { x: x + 0.45, y: 1.6, w: 0.75, h: 0.75, fontSize: 20, bold: true, color: "FFFFFF", align: "center", valign: "middle", isTextBox: true, margin: 0, objectName: `etape${n}_num` });
  s.addText(t, { x, y: 2.5, w: 1.65, h: 0.45, fontSize: 16, bold: true, color: C.accent1, align: "center", isTextBox: true, margin: 0, objectName: `etape${n}_titre` });
  s.addText(f, { x, y: 2.95, w: 1.65, h: 0.35, fontSize: 12, color: C.accent4, align: "center", fontFace: "Courier New", isTextBox: true, margin: 0, objectName: `etape${n}_fichier` });
  if (i < 4) s.addShape(pres.shapes.LINE, { x: x + 1.3, y: 1.975, w: 1.0, h: 0, line: { color: HEX.gris, width: 1.5, endArrowType: "triangle" }, objectName: `fleche${n}` });
});
s.addText("Chaque étape est un script Python indépendant : on peut tout relancer de zéro avec 3 commandes, et la Web App ne fait que charger le modèle déjà entraîné.",
  { x: 0.5, y: 3.8, w: 9.0, h: 0.8, fontSize: 15, color: C.text1, isTextBox: true, margin: 0.05 });

// ===== 4. Collecte =====
pres.addSection({ title: "Données" });
s = contenu("Collecte : 4 dates par ville, automatisée", "Données");
const rows = [[{ text: "Ville", options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy } } },
  ...["déc. 2025", "mars 2026", "juin 2026", "sept. 2026"].map(t => ({ text: t, options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy }, align: "center" } }))]];
villes.forEach(v => {
  const f = D.fichiers.filter(x => x.ville === v).sort((a, b) => a.date.localeCompare(b.date));
  rows.push([{ text: v, options: { bold: true } }, ...f.map(x => ({ text: x.avec_prix ? `${fr(x.lignes)}` : `${fr(x.lignes)} (sans prix)`, options: { align: "center", color: x.avec_prix ? HEX.texte : HEX.rouge } }))]);
});
s.addTable(rows, { x: 0.5, y: 1.25, w: 5.6, colW: [1.2, 1.1, 1.1, 1.1, 1.1], fontSize: 12, fontFace: "Calibri", color: HEX.texte, border: { type: "solid", color: HEX.grille, pt: 0.75 }, rowH: 0.42 });
puces(s, ["download.py lit la page Inside Airbnb et télécharge chaque listings.csv.gz (≈ 80 colonnes)",
  `Surprise : la collecte de décembre 2025 ne contient aucun prix → inutilisable pour entraîner l'IA`,
  "Une même annonce apparaît à plusieurs dates : il faudra en tenir compte"], { x: 6.4, y: 1.25, w: 3.2, h: 3.8, fontSize: 14 });

// ===== 5. Nettoyage =====
s = contenu("Nettoyage : " + fr(D.lignes_brutes) + " → " + fr(D.lignes_finales) + " annonces", "Données");
s.addChart(pres.charts.BAR, [{ name: "Annonces", labels: ["Brutes", "Sans prix", "Aberrantes", "Finales"], values: [D.lignes_brutes, -D.sans_prix, -D.aberrantes, D.lignes_finales] }],
  Object.assign({ x: 0.4, y: 1.15, w: 4.8, h: 3.9, barDir: "col", chartColors: [HEX.navy, HEX.rouge, HEX.rouge, HEX.navy], invertedColors: [HEX.rouge], showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "# ##0;-# ##0", showLegend: false, valAxisHidden: true, valGridLine: { style: "none" }, showTitle: false }, axe, { valGridLine: { style: "none" } }));
puces(s, [`Sans prix (${fr(D.sans_prix)}) : annonces inactives → supprimées, on n'invente pas la cible`,
  "Aberrantes : prix hors des percentiles 1 %–99 % de chaque ville, minimum > 365 nuits",
  "Manquants : notes → médiane de la ville, chambres/lits → médiane à capacité égale",
  "Conversions : \"$1,234.00\" → 1234 ; \"1.5 shared baths\" → 1,5 + partagée ; équipements → 0/1"], { x: 5.4, y: 1.2, w: 4.2, h: 3.9, fontSize: 14 });

// ===== 6. Analyse : villes & capacité =====
pres.addSection({ title: "Analyse" });
s = contenu("Ce qui fait le prix : d'abord la taille du logement", "Analyse");
s.addChart(pres.charts.LINE, villes.map(v => ({ name: v, labels: D.cap_labels, values: D.cap[v] })),
  Object.assign({ x: 0.4, y: 1.15, w: 5.6, h: 3.95, chartColors: [HEX.navy, HEX.rouge, HEX.gris, HEX.ardoise], lineSize: 2.5, lineDataSymbol: "circle", lineDataSymbolSize: 6,
    showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.texte,
    showTitle: true, title: "Prix médian (€) selon le nombre de voyageurs", showCatAxisTitle: false }, axe));
puces(s, villes.map(v => `${v} : médiane ${fr(D.prix_median_ville[v])} €/nuit, de ${fr(D.extremes[v].bas[1])} € (${D.extremes[v].bas[0]}) à ${fr(D.extremes[v].haut[1])} € (${D.extremes[v].haut[0]})`)
  .concat(["Le prix monte avec la capacité, mais de moins en moins vite : relation non linéaire"]), { x: 6.2, y: 1.2, w: 3.4, h: 3.9, fontSize: 13 });

// ===== 7. Analyse : type =====
s = contenu("Logement entier ou chambre privée", "Analyse");
const rt = ["Entire home/apt", "Private room"].filter(r => D.room[r]);
const nomsRt = { "Entire home/apt": "Logement entier", "Private room": "Chambre privée" };
s.addChart(pres.charts.BAR, rt.map(r => ({ name: nomsRt[r], labels: villes, values: villes.map(v => D.room[r][v] || 0) })),
  Object.assign({ x: 0.4, y: 1.15, w: 5.6, h: 3.95, barDir: "col", barGrouping: "clustered", chartColors: [HEX.navy, HEX.gris], showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0 €",
    showLegend: true, legendPos: "b", legendFontFace: "+mn-lt", legendFontSize: 11, legendColor: HEX.texte, showTitle: true, title: "Prix médian par type de location (€)" }, axe));
puces(s, ["Le type de location est l'une des variables les plus importantes pour l'IA",
  "La note des voyageurs, elle, explique très peu : presque toutes les notes sont entre 4,5 et 5",
  "Les équipements rares (piscine, climatisation) font monter le prix"], { x: 6.2, y: 1.2, w: 3.4, h: 3.9, fontSize: 14 });

// ===== 8. Préparation pour l'IA =====
pres.addSection({ title: "Modélisation" });
s = contenu(`Préparer les données pour l'IA : ${D.n_features} variables`, "Modélisation");
const blocs = [["Catégories → one-hot", "ville, quartier, type de location, type de bien : une colonne 0/1 par modalité (les modalités rares sont regroupées)"],
  ["Numériques", "voyageurs, chambres, lits, salles de bain, position GPS, nuits minimum, avis, notes, hôte…"],
  ["Équipements", "10 indicateurs extraits du texte : wifi, cuisine, clim, piscine, parking, ascenseur, vue mer…"],
  ["Cible en log", "on apprend log(1 + prix) : les prix sont très asymétriques, l'erreur devient relative (en %) et non en euros"]];
blocs.forEach(([t, d], i) => {
  const x = 0.5 + (i % 2) * 4.6, y = 1.2 + Math.floor(i / 2) * 1.95;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.4, h: 1.75, fill: { color: HEX.fond }, line: { color: HEX.fond }, rectRadius: 0.08, objectName: `bloc${i}_fond` });
  s.addText(t, { x: x + 0.2, y: y + 0.15, w: 4.0, h: 0.4, fontSize: 16, bold: true, color: C.accent1, isTextBox: true, margin: 0, objectName: `bloc${i}_t` });
  s.addText(d, { x: x + 0.2, y: y + 0.6, w: 4.0, h: 1.05, fontSize: 13, color: C.text1, isTextBox: true, margin: 0, valign: "top", objectName: `bloc${i}_d` });
});

// ===== 9. Séparation =====
s = contenu("Séparer entraînement et test… par logement", "Modélisation");
stat(s, 0.5, 1.2, 2.8, fr(M.n_train), "lignes pour apprendre (80 %)", "s9a");
stat(s, 0.5, 2.65, 2.8, fr(M.n_test), "lignes pour tester (20 %)", "s9b");
s.addText([{ text: "Piège évité : ", options: { bold: true, color: HEX.rouge } },
  { text: "un même logement est présent à plusieurs dates avec presque le même prix. Avec un découpage au hasard, le modèle « reverrait » en test des logements déjà vus : le score serait faussement bon.", options: {} }],
  { x: 3.6, y: 1.2, w: 5.9, h: 1.3, fontSize: 15, color: C.text1, isTextBox: true, margin: 0.05, valign: "top" });
s.addText("GroupShuffleSplit(test_size=0.2, random_state=42)\n.split(X, y, groups=df[\"id\"])",
  { x: 3.6, y: 2.65, w: 5.9, h: 0.9, fontSize: 13, fontFace: "Courier New", color: HEX.navy, fill: { color: HEX.fond }, isTextBox: true, margin: 0.15 });
s.addText("→ aucune annonce en commun entre les deux jeux : le score de test mesure vraiment la capacité à estimer un nouveau logement.",
  { x: 3.6, y: 3.7, w: 5.9, h: 0.8, fontSize: 14, color: C.text1, isTextBox: true, margin: 0.05 });

// ===== 10. Régression simple =====
s = contenu("Régression linéaire simple : un premier repère", "Modélisation");
s.addImage({ path: path.join(FIG, "regression_simple.png"), x: 0.4, y: 1.1, w: 5.6, h: 3.5, objectName: "fig_simple" });
stat(s, 6.3, 1.2, 3.2, `R² = ${fr(simple.r2_test, 2)}`, "avec une seule variable : le nombre de voyageurs", "s10a");
puces(s, [`prix ≈ ${fr(M.regression_simple.intercept)} € + ${fr(M.regression_simple.pente, 1)} € × voyageurs`,
  `Erreur moyenne : ${fr(simple.mae_test)} € par nuit`,
  "Une droite ne peut pas capter le quartier, le type ni le confort"], { x: 6.3, y: 2.65, w: 3.2, h: 2.4, fontSize: 14 });

// ===== 11. Comparaison =====
s = contenu("Régression multiple, puis modèles d'arbres", "Modélisation");
const noms = res.map(r => r.modele.replace("Régression linéaire", "Rég. lin.").replace(" (voyageurs)", ""));
s.addChart(pres.charts.BAR, [{ name: "R² test", labels: noms, values: res.map(r => r.r2_test) }],
  Object.assign({ x: 0.4, y: 1.1, w: 5.9, h: 4.0, barDir: "bar", chartColors: res.map(r => r.modele === M.meilleur ? HEX.navy : HEX.gris), showValue: true, dataLabelPosition: "outEnd",
    dataLabelFormatCode: "0.00", showLegend: false, valAxisMinVal: 0, valAxisMaxVal: 1, showTitle: true, title: "R² sur le jeu de test (1 = parfait)", catAxisOrientation: "maxMin" }, axe));
const tab = [[{ text: "Modèle", options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy } } }, { text: "Erreur moy.", options: { bold: true, color: "FFFFFF", fill: { color: HEX.navy }, align: "center" } }]];
res.forEach((r, i) => tab.push([{ text: noms[i], options: { bold: r.modele === M.meilleur } }, { text: `${fr(r.mae_test)} €`, options: { align: "center", bold: r.modele === M.meilleur } }]));
s.addTable(tab, { x: 6.5, y: 1.2, w: 3.0, colW: [2.0, 1.0], fontSize: 11, fontFace: "Calibri", color: HEX.texte, border: { type: "solid", color: HEX.grille, pt: 0.75 }, rowH: 0.36 });
s.addText(`La régression multiple fait déjà mieux (R² ${fr(multiple.r2_test, 2)}). Les arbres captent les effets non linéaires et les interactions (quartier × taille).`,
  { x: 6.5, y: 3.55, w: 3.0, h: 1.5, fontSize: 13, color: C.text1, isTextBox: true, margin: 0.05, valign: "top" });

// ===== 12. Pourquoi GB + importance =====
s = contenu(`Modèle retenu : ${M.meilleur.split(" –")[0]}`, "Modélisation");
s.addImage({ path: path.join(FIG, "importance_variables.png"), x: 0.4, y: 1.1, w: 5.6, h: 3.5, objectName: "fig_importance" });
puces(s, ["Meilleur R² et plus petite erreur sur des logements jamais vus",
  "Construit des centaines de petits arbres, chacun corrige les erreurs du précédent",
  `Peu de surapprentissage : R² entraînement ${fr(best.r2_train, 2)} vs test ${fr(best.r2_test, 2)}`,
  "Importance par permutation : " + Object.keys(M.importance).slice(0, 5).map(k => ({latitude: "latitude", longitude: "longitude", accommodates: "voyageurs", minimum_nights: "nuits min.", bedrooms: "chambres", ville: "ville", availability_365: "disponibilité", room_type: "type"}[k] || k)).join(", ")], { x: 6.2, y: 1.2, w: 3.4, h: 3.9, fontSize: 13 });

// ===== 13. Fourchette & qualité =====
s = contenu("Un prix… et une fourchette honnête", "Modélisation");
s.addImage({ path: path.join(FIG, "predit_vs_reel.png"), x: 0.5, y: 1.1, w: 3.9, h: 3.9, objectName: "fig_pred" });
stat(s, 4.8, 1.2, 4.7, `${fr(M.couverture_fourchette * 100)} %`, "des vrais prix tombent dans la fourchette proposée (modèles quantiles 5 % / 95 %)", "s13a");
puces(s, M.par_ville.map(v => `${v.ville} : R² ${fr(v.r2, 2)}, erreur moyenne ${fr(v.mae)} €`)
  .concat([`Erreur médiane : ${fr(best.mape_test)} % du prix`, "Les gros écarts : logements de luxe et annonces atypiques"]), { x: 4.8, y: 2.65, w: 4.7, h: 2.4, fontSize: 14 });

// ===== 14. Web App =====
pres.addSection({ title: "Web App" });
s = contenu("La Web App : estimer un prix en quelques clics", "Web App");
s.addImage({ path: path.join(__dirname, "app_estimation.png"), x: 0.5, y: 1.1, w: 4.6, h: 4.0, sizing: { type: "cover", w: 4.6, h: 4.0 }, objectName: "capture_app" });
puces(s, ["Streamlit (100 % Python) : app/app.py",
  "On choisit ville, quartier, type, capacité, équipements",
  "Le modèle sauvegardé (joblib) renvoie le prix conseillé + la fourchette",
  "Comparaison avec le prix médian du quartier et les annonces similaires",
  "2 autres pages : explorer le marché, comprendre le modèle"], { x: 5.4, y: 1.2, w: 4.2, h: 3.9, fontSize: 14 });

// ===== 15. Limites =====
pres.addSection({ title: "Conclusion" });
s = contenu("Limites et pistes d'amélioration", "Conclusion");
[["Ce que les données ne disent pas", `photos, standing, vue, décoration : environ ${Math.round((1 - best.r2_test) * 100)} % des écarts de prix restent inexpliqués`],
 ["Prix affiché ≠ prix payé", "Inside Airbnb donne le prix affiché à la date de collecte, pas les réservations"],
 ["Saisonnalité", "4 photos du marché par an seulement, dont une sans prix"],
 ["Pistes", "analyser le texte des annonces, ajouter la distance aux lieux touristiques, réentraîner chaque trimestre"]]
  .forEach(([t, d], i) => {
    const x = 0.5 + (i % 2) * 4.6, y = 1.2 + Math.floor(i / 2) * 1.95;
    s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w: 4.4, h: 1.75, fill: { color: HEX.fond }, line: { color: HEX.fond }, rectRadius: 0.08, objectName: `lim${i}_fond` });
    s.addText(t, { x: x + 0.2, y: y + 0.15, w: 4.0, h: 0.4, fontSize: 16, bold: true, color: i === 3 ? C.accent3 : C.accent1, isTextBox: true, margin: 0, objectName: `lim${i}_t` });
    s.addText(d, { x: x + 0.2, y: y + 0.6, w: 4.0, h: 1.05, fontSize: 13, color: C.text1, isTextBox: true, margin: 0, valign: "top", objectName: `lim${i}_d` });
  });

// ===== 16. Conclusion =====
sombre("Conclusion", [
  { text: `${fr(D.lignes_finales)} annonces nettoyées, ${villes.length} villes, ${totFichiers} fichiers`, options: { bullet: true, breakLine: true } },
  { text: `R² de ${fr(simple.r2_test, 2)} (régression simple) → ${fr(best.r2_test, 2)} (${M.meilleur.split(" –")[0]})`, options: { bullet: true, breakLine: true } },
  { text: `Erreur médiane de ${fr(best.mape_test)} % du prix, avec une fourchette de prix`, options: { bullet: true, breakLine: true } },
  { text: "Une Web App utilisable par un propriétaire · code et données sur GitHub", options: { bullet: true } }], "Conclusion");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("écrit :", OUT);
})();
