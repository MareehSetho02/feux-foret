"""Graphiques communs : même style, même pied de page, même format pour tous.

Chaque graphique porte en pied de page la source des données, le commit et la
date : une image sortie de son dossier reste traçable.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # aucune fenêtre : les images sont écrites sur disque
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

# Palette « feu et forêt », la même pour tous les KPI
COULEURS = {
    "principal": "#8B0F0F",   # rouge braise
    "secondaire": "#1F2937",  # gris anthracite (textes, repères)
    "neutre": "#B3A78F",      # beige foncé
    "departements": {"33": "#8B0F0F", "40": "#3F6B3A", "47": "#F2A900"},
}
# couleurs prises par défaut quand un graphique n'en précise pas
plt.rcParams["axes.prop_cycle"] = plt.cycler(color=["#8B0F0F", "#E8520E", "#F2A900", "#3F6B3A", "#B3A78F"])
# dégradé commun des cartes et tableaux de chaleur : nom "feu"
matplotlib.colormaps.register(LinearSegmentedColormap.from_list(
    "feu", ["#EFECE4", "#FBE3A6", "#F6BD45", "#E8520E", "#8B0F0F"]), force=True)
TAILLE = (9, 5.5)
DPI = 150


def _style(ax, titre: str, x: str | None = None, y: str | None = None):
    ax.set_title(titre, loc="left", fontsize=12, fontweight="bold")
    if x:
        ax.set_xlabel(x)
    if y:
        ax.set_ylabel(y)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def nombre(x: float) -> str:
    """Nombre lisible en français : 12 500, 2,4, 0,031."""
    if x != x:  # NaN
        return "–"
    if abs(x) >= 100:
        t = f"{x:,.0f}".replace(",", " ")
    elif abs(x) >= 10:
        t = f"{x:.1f}"
    else:
        t = f"{x:.2g}"
    return t.replace(".", ",")


def figure(titre: str, x: str | None = None, y: str | None = None):
    fig, ax = plt.subplots(figsize=TAILLE)
    _style(ax, titre, x, y)
    return fig, ax


def taux_par_classe(t: pd.DataFrame, titre: str, kpi_libelle: str,
                    taux_libelle: str = "Feux par ligne"):
    """Barres : taux de feux par classe du KPI (sortie de stats.taux_par_classe).
    C'est le graphique obligatoire de toute fiche."""
    fig, ax = figure(titre, f"Classes de {kpi_libelle} (effectifs égaux)", taux_libelle)
    etiquettes = [f"C{int(c)}\n" + ("aucun (0)" if a == b == 0 else
                                    nombre(a) if a == b else f"{nombre(a)} – {nombre(b)}")
                  for c, a, b in zip(t["classe"], t["kpi_min"], t["kpi_max"])]
    barres = ax.bar(etiquettes, t["taux"], color=COULEURS["principal"])
    ax.tick_params(axis="x", labelsize=8)
    for b, p in zip(barres, t["part_feux"]):
        ax.annotate(f"{p:.0%} des feux", (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=8, color=COULEURS["secondaire"])
    return fig, ax


def nuage(df: pd.DataFrame, x: str, y: str, titre: str, x_libelle: str, y_libelle: str,
          couleur_par: str | None = None, log_x: bool = False):
    """Nuage de points (une commune, un jour…), coloré par département si demandé."""
    fig, ax = figure(titre, x_libelle, y_libelle)
    if couleur_par:
        for g, d in df.groupby(couleur_par):
            ax.scatter(d[x], d[y], s=10, alpha=0.5, label=str(g),
                       color=COULEURS["departements"].get(str(g)))
        ax.legend(title=couleur_par, frameon=False)
    else:
        ax.scatter(df[x], df[y], s=10, alpha=0.5, color=COULEURS["principal"])
    if log_x:
        ax.set_xscale("symlog")
    return fig, ax


def serie(df: pd.DataFrame, x: str, colonnes: dict[str, str], titre: str,
          x_libelle: str, y_libelle: str, y2: dict[str, str] | None = None):
    """Courbes dans le temps. colonnes : {colonne: libellé}. y2 : courbes sur un
    second axe (ex. feux en barres, KPI en courbe)."""
    fig, ax = figure(titre, x_libelle, y_libelle)
    for i, (c, lib) in enumerate(colonnes.items()):
        ax.plot(df[x], df[c], label=lib, color=COULEURS["principal"] if i == 0 else None)
    if y2:
        ax2 = ax.twinx()
        for c, lib in y2.items():
            ax2.bar(df[x], df[c], alpha=0.3, color=COULEURS["neutre"], label=lib)
        ax2.set_ylabel(", ".join(y2.values()))
        ax2.spines[["top"]].set_visible(False)
    fig.legend(loc="upper left", bbox_to_anchor=(0.1, 0.88), frameon=False)
    return fig, ax


def pied_de_page(fig, texte: str):
    fig.text(0.01, 0.01, texte, fontsize=7, color=COULEURS["neutre"], ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03, 1, 1))


def fermer(fig):
    plt.close(fig)
