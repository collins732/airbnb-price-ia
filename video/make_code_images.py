"""Rend des extraits de code en images 1920x1080 (style sobre) pour le montage vidéo."""
import asyncio
from pathlib import Path
from pygments import highlight
from pygments.lexers import PythonLexer, MarkdownLexer
from pygments.formatters import HtmlFormatter
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = Path(__file__).parent / "img"


def extrait(fichier, debut, n):
    lignes = (ROOT / fichier).read_text().splitlines()
    i = next(k for k, l in enumerate(lignes) if debut in l)
    return "\n".join(lignes[i:i + n]), i + 1


SNIPPETS = {
    "code_download": ("src/download.py", "MOTIF = re.compile", 36, "Collecte : repérer et télécharger les fichiers"),
    "code_nettoyer": ("src/prepare.py", "def nettoyer_fichier", 33, "Nettoyage d'un fichier : sélection et conversion des types"),
    "code_main_prep": ("src/prepare.py", "# annonces sans prix", 30, "Sans prix, valeurs aberrantes, valeurs manquantes"),
    "code_features": ("src/train.py", "CAT = [", 26, "Variables, encodage one-hot et cible en log"),
    "code_split": ("src/train.py", "# séparation 80/20 PAR ANNONCE", 6, "Séparation entraînement / test par logement"),
    "code_modeles": ("src/train.py", "modeles = {", 13, "Les 5 modèles comparés"),
    "code_quantile": ("src/train.py", "# fourchette de prix", 10, "Fourchette de prix : modèles quantiles 5 % / 95 %"),
    "code_app": ("app/app.py", "# valeurs « typiques »", 18, "Web App : construire la ligne et prédire"),
    "code_app_cache": ("app/app.py", "@st.cache_resource", 14, "Web App : chargement unique du modèle (cache)"),
}

CSS = HtmlFormatter(style="friendly").get_style_defs(".hl")
PAGE = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
body{{margin:0;width:1920px;height:1080px;background:#F4F6F8;font-family:Calibri,Arial,sans-serif;}}
.top{{padding:48px 80px 0 80px;}}
h1{{margin:0;color:#1F3A5F;font-family:Cambria,Georgia,serif;font-size:46px;}}
.file{{color:#6B7A8F;font-size:24px;margin-top:8px;font-family:Menlo,Consolas,monospace;}}
.box{{margin:28px 80px;background:#fff;border-radius:14px;padding:28px 36px;box-shadow:0 2px 10px rgba(0,0,0,.06);}}
{css}
.hl pre{{margin:0;font-family:Menlo,Consolas,'DejaVu Sans Mono',monospace;font-size:{fs}px;line-height:1.38;}}
.hl{{background:#fff !important;}}
.lineno{{color:#B0BAC6;margin-right:18px;}}
</style></head><body><div class="top"><h1>{titre}</h1><div class="file">{fichier} · ligne {ligne}</div></div>
<div class="box">{code}</div></body></html>"""


async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1920, "height": 1080})
        for nom, (fichier, debut, n, titre) in SNIPPETS.items():
            code, ligne = extrait(fichier, debut, n)
            fs = 25 if n <= 22 else (22 if n <= 30 else 19)
            html = highlight(code, PythonLexer(), HtmlFormatter(cssclass="hl", linenos="inline", linenostart=ligne))
            await pg.set_content(PAGE.format(css=CSS, fs=fs, titre=titre, fichier=fichier, ligne=ligne, code=html))
            await pg.screenshot(path=str(OUT / f"{nom}.png"))
            print("ok", nom)
        # arborescence du repo
        arbo = """airbnb-price-ia/
├── src/
│   ├── download.py     1. collecte (Inside Airbnb, 4 villes, toutes les dates)
│   ├── prepare.py      2. nettoyage et fusion
│   └── train.py        3. comparaison des modèles + sauvegarde
├── app/app.py          4. Web App Streamlit
├── notebooks/projet_airbnb.ipynb   démarche pas à pas
├── models/             modèles entraînés (.joblib)
├── reports/            métriques + graphiques
├── slides/             présentation
├── data/processed/     jeu propre (parquet)
└── README.md           comment tout relancer"""
        await pg.set_content(PAGE.format(css=CSS, fs=28, titre="Organisation du repo GitHub", fichier="github.com/collins732/airbnb-price-ia", ligne="—",
                                         code=f"<div class='hl'><pre>{arbo}</pre></div>").replace(" · ligne —", ""))
        await pg.screenshot(path=str(OUT / "repo_arbo.png"))
        readme = """pip install -r requirements.txt
python src/download.py      # données -> data/raw/  (non versionnées)
python src/prepare.py       # nettoyage -> data/processed/
python src/train.py         # entraînement -> models/ et reports/
streamlit run app/app.py    # Web App sur http://localhost:8501"""
        await pg.set_content(PAGE.format(css=CSS, fs=30, titre="Reproduire le projet en 4 commandes", fichier="README.md", ligne="—",
                                         code=highlight(readme, MarkdownLexer(), HtmlFormatter(cssclass="hl"))).replace(" · ligne —", ""))
        await pg.screenshot(path=str(OUT / "readme.png"))
        await b.close()

asyncio.run(main())
