"""Captures d'écran du tableau de bord, une par page, dans docs/resultats/streamlit/.

Prérequis : l'application tourne (streamlit run app/Accueil.py) et Playwright est installé
(pip install playwright ; python -m playwright install chromium).

    python -m scripts.app.captures [--url http://localhost:8501] [--jour 12/08/2025]
"""
from __future__ import annotations

import argparse
import pathlib

from scripts.config import console_utf8
from scripts.outils.eveil import garder_eveille

SORTIE = pathlib.Path(__file__).resolve().parents[2] / "docs" / "resultats" / "streamlit"


def _attendre(page) -> None:
    # Streamlit garde un websocket ouvert : "networkidle" n'arrive jamais.
    page.wait_for_selector("[data-testid='stMain']", timeout=60_000)
    page.wait_for_timeout(800)
    page.wait_for_function("() => !document.querySelector('[data-testid=\"stStatusWidget\"]')",
                           timeout=120_000)
    page.wait_for_timeout(6000)  # rendu de la carte (WebGL logiciel en mode headless)


def _choisir_jour(page, jour: str) -> None:
    # champ segmenté (jour, mois, année) : on tape les chiffres dans le segment du jour
    page.get_by_role("spinbutton", name="day, Jour").click()
    page.keyboard.type(jour.replace("/", ""), delay=60)
    page.keyboard.press("Tab")
    page.keyboard.press("Escape")  # ferme le calendrier
    page.locator("[data-testid='stMain'] h1").first.click()
    _attendre(page)


def _cliquer(page, texte: str) -> None:
    page.get_by_text(texte, exact=True).first.click()
    _attendre(page)


def _cliquer_carte(page, x: float = 0.45, y: float = 0.5) -> None:
    """Clic dans la carte (ouvre la fiche de la zone sous le pointeur)."""
    boite = page.locator("[data-testid='stDeckGlJsonChart']").first.bounding_box()
    if boite:
        page.mouse.click(boite["x"] + boite["width"] * x, boite["y"] + boite["height"] * y)
        _attendre(page)


def _defiler(page) -> None:
    """Fait défiler la zone principale jusqu'en bas (la page Streamlit défile dans un conteneur, la
    capture pleine page n'en montre que le haut)."""
    boite = page.locator("[data-testid='stDeckGlJsonChart']").first.bounding_box()
    page.mouse.move(boite["x"] + boite["width"] + 200, 400) if boite else page.mouse.move(1200, 400)
    page.mouse.wheel(0, 5000)
    _attendre(page)


def _capture(page, nom: str) -> None:
    chemin = SORTIE / f"{nom}.png"
    page.screenshot(path=str(chemin), full_page=True)
    print(f"  {chemin.relative_to(SORTIE.parents[2])}")


def capturer(url: str, jour: str) -> None:
    from playwright.sync_api import sync_playwright

    SORTIE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        nav = pw.chromium.launch(args=["--use-gl=angle", "--ignore-gpu-blocklist"])
        page = nav.new_page(viewport={"width": 1600, "height": 1500}, locale="fr-FR")

        page.goto(url)
        _attendre(page)
        _capture(page, "01_accueil")                     # vue d'ouverture : vue_defaut de app/config.yaml
        _choisir_jour(page, jour)
        _cliquer(page, "Carreaux DFCI")
        _capture(page, "02_accueil_carreaux")
        _cliquer_carte(page)
        _capture(page, "03_accueil_fiche_carreau")
        _cliquer(page, "Communes")
        _cliquer_carte(page)
        _capture(page, "04_accueil_fiche_commune")
        _defiler(page)
        _capture(page, "04b_accueil_fiche_historique")   # bas de la fiche : historique des feux

        page.goto(f"{url}/Départements")
        _attendre(page)
        _cliquer(page, "40 · Landes")
        _cliquer(page, "Carreaux DFCI")
        _cliquer(page, "Surfaces brûlées (EFFIS)")
        _cliquer(page, "Forêt")
        _capture(page, "05_departements_landes_couches")
        _cliquer(page, "Forêt")
        _cliquer(page, "Surfaces brûlées (EFFIS)")
        _cliquer(page, "Communes")
        _cliquer(page, "Mode rétrospectif (une période)")
        _cliquer_carte(page)
        _capture(page, "06_departements_retrospectif")   # saison rejouée : feux observés, historique en fiche
        page.get_by_text("Feux de la période", exact=False).first.click()
        _attendre(page)
        _capture(page, "06b_departements_feux_periode")

        page.goto(f"{url}/Méthode")
        _attendre(page)
        _capture(page, "07_methode")                     # ce qui fait monter le risque, indice (détail replié)
        _cliquer(page, "Détail du modèle : variables, odds ratios, chiffres, graphiques")
        _cliquer(page, "Afficher les graphiques (6)")
        _capture(page, "07b_methode_detail")
        _cliquer(page, "Afficher les graphiques (6)")    # replie les graphiques de l'indice
        _cliquer(page, "Détail du modèle : variables, odds ratios, chiffres, graphiques")
        _cliquer(page, "Afficher les graphiques (8)")    # routes et trafic
        _capture(page, "08_methode_propension_locale")
        _cliquer(page, "Sous-KPI d'entrée · danger météo (1)")
        _cliquer(page, "Afficher les graphiques (4)")    # IFM
        _capture(page, "09_methode_danger_meteo")
        _cliquer(page, "Référence de validation (hors calcul) (3)")
        _capture(page, "10_methode_reference_validation")

        for nom, chemin in (("11_evaluation", "Évaluation"), ("12_donnees", "Données")):
            page.goto(f"{url}/{chemin}")
            _attendre(page)
            _capture(page, nom)
        nav.close()


if __name__ == "__main__":
    console_utf8()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--url", default="http://localhost:8501")
    p.add_argument("--jour", default="12/08/2025", help="jour de saison pour les captures (JJ/MM/AAAA)")
    a = p.parse_args()
    with garder_eveille():
        capturer(a.url.rstrip("/"), a.jour)
