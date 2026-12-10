"""Graphiques communs : même style, même pied de page, même format pour tous.

Chaque graphique porte en pied de page la source des données, le commit et la
date : une image sortie de son dossier reste traçable.
"""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")  # aucune fenêtre : les images sont écrites sur disque
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402
import pandas as pd  # noqa: E402

COULEURS = {
    "principal": "#C2410C",   # orange feu
    "secondaire": "#1F2937",  # gris anthracite
    "neutre": "#9CA3AF",
    "departements": {"33": "#C2410C", "40": "#15803D", "47": "#1D4ED8"},
}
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
    """Graphique obligatoire de toute fiche, en deux panneaux qui partagent les classes.

    À gauche, le risque : taux de feux par classe (sortie de stats.taux_par_classe),
    avec la moyenne générale en pointillé. À droite, la répartition : part des
    lignes et part des feux de chaque classe. Les deux lectures sont séparées pour
    qu'une classe très peuplée (souvent la classe 0) ne fasse pas croire, par son
    pourcentage de feux, à un risque élevé."""
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 5.8), gridspec_kw={"width_ratios": [1.15, 1]})
    fig.suptitle(titre, x=0.01, ha="left", fontsize=13, fontweight="bold")
    etiquettes = [f"C{int(c)}\n" + ("aucun (0)" if a == b == 0 else
                                    nombre(a) if a == b else f"{nombre(a)} – {nombre(b)}")
                  for c, a, b in zip(t["classe"], t["kpi_min"], t["kpi_max"])]
    zero = [(a == b == 0) for a, b in zip(t["kpi_min"], t["kpi_max"])]
    couleurs = [COULEURS["neutre"] if z else COULEURS["principal"] for z in zero]
    x = range(len(t))

    _style(ax, "Risque : " + taux_libelle.lower(), f"Classes de {kpi_libelle}", taux_libelle)
    barres = ax.bar(x, t["taux"], color=couleurs)
    moyenne = t["feux"].sum() / t["exposition"].sum()
    ax.axhline(moyenne, color=COULEURS["secondaire"], lw=1, ls="--",
               label=f"moyenne de toutes les classes : {nombre(moyenne)}")
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    for b_ in barres:
        ax.annotate(nombre(b_.get_height()), (b_.get_x() + b_.get_width() / 2, b_.get_height()),
                    ha="center", va="bottom", fontsize=9, fontweight="bold")
    ax.set_xticks(list(x), etiquettes, fontsize=8)
    ax.margins(y=0.12)

    _style(ax2, "Répartition : où sont les lignes et les feux", f"Classes de {kpi_libelle}", "Part du total")
    part_lignes = t["lignes"] / t["lignes"].sum()
    l = 0.38
    b1 = ax2.bar([i - l / 2 for i in x], part_lignes, width=l, color="#D1D5DB", label="part des communes")
    b2 = ax2.bar([i + l / 2 for i in x], t["part_feux"], width=l, color=couleurs, label="part des feux")
    for bb in (*b1, *b2):
        ax2.annotate(f"{bb.get_height():.0%}", (bb.get_x() + bb.get_width() / 2, bb.get_height()),
                     ha="center", va="bottom", fontsize=8, color=COULEURS["secondaire"])
    ax2.set_xticks(list(x), [e.split("\n")[0] for e in etiquettes], fontsize=9)
    ax2.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax2.margins(y=0.12)
    from matplotlib.patches import Patch
    ax2.legend(handles=[Patch(color="#D1D5DB", label="part des communes"),
                        Patch(color=COULEURS["principal"], label="part des feux")],
               frameon=False, fontsize=9, loc="upper center")
    if any(zero):
        fig.text(0.01, 0.035, "Classe grise : KPI nul (aucune exposition). Une classe très peuplée "
                 "peut regrouper beaucoup de feux tout en ayant un risque faible.",
                 fontsize=8, color=COULEURS["secondaire"])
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
    fig.tight_layout(rect=(0, 0.06, 1, 1))


def fermer(fig):
    plt.close(fig)
