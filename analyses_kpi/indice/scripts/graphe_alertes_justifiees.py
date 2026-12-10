"""Graphique : part des alertes suivies d'un départ de feu, à part d'alertes égale (commune × jour, 2024-2025).

    python -m analyses_kpi.indice.scripts.graphe_alertes_justifiees <dossier d'analyse>

Lit comparaison-meme-part-alertes.csv produit par regression_logistique.py et ajoute la
référence « au hasard » (part des communes-jours avec départ, MDF J1 publiée). Écrit
alertes-justifiees-2024-2025.png dans le dossier d'analyse et dans les livrables.
"""
from __future__ import annotations

import pathlib
import sys

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

from analyses_kpi._commun import donnees, graphiques
from analyses_kpi._commun.graphiques import COULEURS
from analyses_kpi.indice.scripts.regression_logistique import C_IFM, C_INDICE, C_MDF, LIVRABLES
from scripts.config import console_utf8

NOM = "alertes-justifiees-2024-2025"


def main(argv=None):
    console_utf8()
    dossier = pathlib.Path((argv or sys.argv[1:])[0])
    comp = pd.read_csv(dossier / "comparaison-meme-part-alertes.csv")
    j = donnees.feux_commune_jour(annee_debut=2024, annee_fin=2025)
    j = j[j["niveau_mdf_j1"].notna()]
    hasard = float((j["nb_feux"] > 0).mean())

    regles = [("Au hasard", COULEURS["neutre"]), ("Météo des forêts J1", C_MDF),
              ("IFM seul", C_IFM), ("Indice", C_INDICE)]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.6), sharey=True)
    fig.suptitle("Sur 1 000 communes-jours mises en alerte, combien ont un départ de feu ? (2024-2025)",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    for ax, ref in zip(axes, ["MDF J1 ≥ 2", "MDF J1 ≥ 3"]):
        g = comp[comp["reference"] == ref].set_index("regle")
        vals = [hasard] + [1 - g.loc[r, "fausses_alertes"] for r, _ in regles[1:]]
        barres = ax.bar([r for r, _ in regles], np.array(vals) * 1000, color=[c for _, c in regles])
        for b_, v in zip(barres, vals):
            ax.annotate(f"{v * 1000:.1f}".replace(".", ",") + f"\n(× {v / hasard:.1f} le hasard)".replace(".", ","),
                        (b_.get_x() + b_.get_width() / 2, v * 1000), ha="center", va="bottom", fontsize=9,
                        fontweight="bold")
        n = int(g["communes_jours_alerte"].iloc[0])
        ax.set_title(f"Même nombre d'alertes que {ref} : {n:,} communes-jours "
                     .replace(",", " ") + f"({g['part_alerte'].iloc[0]:.1%})".replace(".", ","), loc="left", fontsize=10)
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
        ax.tick_params(axis="x", labelsize=9)
    axes[0].set_ylabel("Communes-jours avec départ\npour 1 000 en alerte")
    axes[0].margins(y=0.2)
    fig.text(0.01, 0.045, "Lecture : « au hasard » = part des communes-jours avec départ sur toute la période "
             f"({hasard * 1000:.2f} pour 1 000). ".replace(".", ",", 1) + "\nLe reste des alertes n'est suivi d'aucun départ (« fausses "
             "alertes », plus de 98 % pour toute règle, car l'événement est rare).",
             fontsize=8, color=COULEURS["secondaire"])
    fig.tight_layout(rect=(0, 0.11, 1, 0.94))
    graphiques.pied_de_page(fig, "Données : comparaison-meme-part-alertes.csv, fct_commune_jour · "
                            "analyses_kpi/indice · Théo Saminadin")
    fig.subplots_adjust(bottom=0.2, top=0.86)  # le pied de page refait la mise en page : place pour la lecture
    fig.savefig(dossier / f"{NOM}.png", dpi=graphiques.DPI)
    LIVRABLES.mkdir(parents=True, exist_ok=True)
    fig.savefig(LIVRABLES / f"{NOM}.png", dpi=graphiques.DPI)
    print("hasard pour 1000 :", round(hasard * 1000, 3), "→", dossier / f"{NOM}.png")


if __name__ == "__main__":
    main()
