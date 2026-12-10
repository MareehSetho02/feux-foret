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


def minuscule(libelle: str) -> str:
    """Première lettre en minuscule, sauf sigle (TMJA, IFM…)."""
    return libelle[:1].lower() + libelle[1:] if libelle[1:2].islower() else libelle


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


# ------------------------------------------------- graphiques continus (hors barres)
def _ic_poisson(feux, expo):
    """Intervalle à 95 % d'un taux de Poisson (approximation de Wilson-Hilferty)."""
    import numpy as np
    f = np.asarray(feux, float)
    bas = np.where(f > 0, f * (1 - 1 / (9 * np.maximum(f, 1)) - 1.96 / (3 * np.sqrt(np.maximum(f, 1)))) ** 3, 0)
    haut = (f + 1) * (1 - 1 / (9 * (f + 1)) + 1.96 / (3 * np.sqrt(f + 1))) ** 3
    return bas / expo, haut / expo


def courbe_risque(df: pd.DataFrame, kpi: str, cible: str, exposition: str, titre: str,
                  kpi_libelle: str, taux_libelle: str, groupes: int = 10, log_x: bool = True):
    """Taux de feux selon le KPI, en courbe : une valeur par groupe d'effectif égal
    des lignes à KPI positif (abscisse = médiane du KPI du groupe), avec l'intervalle
    à 95 % en bande. Les lignes à KPI nul forment un point à part, à gauche."""
    d = df[[kpi, cible, exposition]].dropna()
    pos, nul = d[d[kpi] > 0], d[d[kpi] == 0]
    fig, ax = figure(titre, kpi_libelle + (" (échelle log)" if log_x else ""), taux_libelle)
    if len(pos) < 30:
        # Trop peu de communes concernées pour des groupes : une commune par point.
        g = pos.assign(x=pos[kpi], taux=pos[cible] / pos[exposition])
        ax.scatter(g["x"], g["taux"], s=45, color=COULEURS["principal"], zorder=3,
                   label=f"une commune concernée par point ({len(pos)} au total)")
        t_pos = pos[cible].sum() / pos[exposition].sum()
        ax.hlines(t_pos, g["x"].min(), g["x"].max(), color=COULEURS["principal"], lw=1.5,
                  label=f"moyenne des communes concernées : {nombre(t_pos)}")
        if len(pos) < 10:
            ax.text(0.99, 0.97, f"Seulement {len(pos)} communes concernées :\nlien non testable",
                    transform=ax.transAxes, ha="right", va="top", fontsize=10, fontweight="bold",
                    color=COULEURS["secondaire"])
    else:
        q = max(3, min(groupes, len(pos) // 20))  # au moins ~20 communes par groupe
        pos = pos.assign(g=pd.qcut(pos[kpi].rank(method="first"), q=q, labels=False))
        g = pos.groupby("g").agg(x=(kpi, "median"), feux=(cible, "sum"), expo=(exposition, "sum"),
                                 n=(kpi, "size"))
        g["taux"] = g["feux"] / g["expo"]
        bas, haut = _ic_poisson(g["feux"], g["expo"])
        ax.fill_between(g["x"], bas, haut, color=COULEURS["principal"], alpha=0.18, lw=0,
                        label="intervalle à 95 %")
        ax.plot(g["x"], g["taux"], "-o", color=COULEURS["principal"], lw=2.2, ms=6,
                label=f"communes concernées, {q} groupes de ~{int(g['n'].median())}")
    moyenne = d[cible].sum() / d[exposition].sum()
    ax.axhline(moyenne, color=COULEURS["secondaire"], lw=1, ls="--", label=f"moyenne : {nombre(moyenne)}")
    if log_x:
        ax.set_xscale("log")
    if len(nul):
        t0 = nul[cible].sum() / nul[exposition].sum()
        b0, h0 = _ic_poisson([nul[cible].sum()], [nul[exposition].sum()])
        x0 = g["x"].min() / 3 if log_x else 0
        ax.errorbar([x0], [t0], yerr=[[t0 - b0[0]], [h0[0] - t0]], fmt="s", ms=8,
                    color=COULEURS["neutre"], capsize=4,
                    label=f"KPI nul : {len(nul)} communes, {nul[cible].sum() / d[cible].sum():.0%} des feux")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    return fig, ax


def concentration(df: pd.DataFrame, kpi: str, cible: str, titre: str, kpi_libelle: str,
                  repere: float = 0.2):
    """Courbe de concentration (gain) : communes triées du KPI le plus fort au plus
    faible, part cumulée des communes en abscisse, part cumulée des feux en ordonnée.
    La diagonale est ce que donnerait un KPI sans lien avec les feux."""
    import numpy as np
    d = df[[kpi, cible]].dropna().sort_values(kpi, ascending=False)
    x = np.arange(1, len(d) + 1) / len(d)
    y = d[cible].cumsum().to_numpy() / d[cible].sum()
    fig, ax = figure(titre, f"Part des communes, de la plus forte à la plus faible ({kpi_libelle})",
                     "Part cumulée des feux")
    ax.plot([0, 1], [0, 1], ls="--", color=COULEURS["neutre"], lw=1, label="KPI sans lien avec les feux")
    ax.plot(x, y, color=COULEURS["principal"], lw=2.4, label=kpi_libelle)
    ax.fill_between(x, x, y, where=y >= x, color=COULEURS["principal"], alpha=0.12)
    nb_pos = int((d[kpi] > 0).sum())
    k = max(1, int(round(repere * len(d))))
    qui = "des communes"
    if nb_pos < k:  # KPI nul pour la plupart des communes : repère sur les communes concernées
        k, qui = max(nb_pos, 1), "des communes (toutes celles\nà KPI non nul)"
    ax.plot([x[k - 1]], [y[k - 1]], "o", color=COULEURS["secondaire"])
    ax.annotate(f"{x[k - 1]:.0%} {qui}\n→ {y[k - 1]:.0%} des feux", (x[k - 1], y[k - 1]),
                xytext=(12, -28), textcoords="offset points", fontsize=10, fontweight="bold")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    return fig, ax


def chaleur_strates(df: pd.DataFrame, kpi: str, cible: str, exposition: str, strate: str,
                    titre: str, kpi_libelle: str, taux_libelle: str, n: int = 4):
    """Carte de chaleur : taux de feux par classe du KPI (colonnes) dans chaque strate
    (lignes, ex. surface boisée). Si le KPI compte vraiment, la couleur monte de
    gauche à droite dans chaque ligne, pas seulement de haut en bas."""
    from analyses_kpi._commun import stats
    import numpy as np
    d = df[[kpi, cible, exposition, strate]].dropna().copy()
    d["c"] = stats.classes(d[kpi], n=n)
    t = d.groupby([strate, "c"]).agg(feux=(cible, "sum"), expo=(exposition, "sum"), lignes=(kpi, "size"))
    t["taux"] = t["feux"] / t["expo"]
    m = t["taux"].unstack("c")
    eff = t["lignes"].unstack("c")
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.set_title(titre, loc="left", fontsize=12, fontweight="bold")
    im = ax.imshow(m.to_numpy(float), cmap="YlOrRd", aspect="auto")
    for i in range(m.shape[0]):
        for j in range(m.shape[1]):
            v, e = m.iat[i, j], eff.iat[i, j]
            if v == v:
                fonce = v > np.nanmax(m.to_numpy(float)) * 0.6
                ax.text(j, i, f"{nombre(v)}\n{int(e)} comm.", ha="center", va="center", fontsize=9,
                        color="white" if fonce else COULEURS["secondaire"])
    ax.set_xticks(range(m.shape[1]), [("C0 nul" if c == 0 else f"C{int(c)}") for c in m.columns])
    ax.set_yticks(range(m.shape[0]), list(m.index))
    ax.set_xlabel(f"Classes de {kpi_libelle} (du plus faible au plus fort)")
    fig.colorbar(im, ax=ax, label=taux_libelle, shrink=0.85)
    return fig, ax
