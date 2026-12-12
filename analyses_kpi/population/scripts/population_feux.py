"""Population et départs de feu, par zone et par mois.

    python -m analyses_kpi.population.scripts.population_feux --annees 2024 2025 \\
        --question "Les feux suivent-ils la population présente dans la zone ?"

Graphiques : par département, courbe mensuelle des feux et courbe de la population présente ;
part des habitants et des feux selon la taille de la commune ; carte densité et feux ; taux de feux
par classe de densité.
La population ne varie pas d'un mois à l'autre dans l'entrepôt. La population « en été » est une
estimation haute : habitants + capacité touristique (lits), appliquée de juin à septembre.
Verdict (README § 3) : critères communs sur la population brute ; comme elle suit la taille de la
commune, un « retenu » est plafonné à « à creuser » si la densité ne montre pas le même lien.
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.collections import PolyCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "population"
NOMS_DEPS = {"33": "Gironde", "40": "Landes", "47": "Lot-et-Garonne"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]
# mêmes teintes que les graphes interface forêt-habitat
FEU, POINT_CARTE, HABITANTS = "#8B0F0F", "#D7191C", "#8A5A00"
HIVER_CLAIR, ETE_CLAIR = "#FBE3A6", "#F6BD45"


def sans_pied_de_page(fig, texte):
    if fig.get_layout_engine() is None:
        fig.tight_layout()


def milliers(x, _=None):
    return f"{x / 1e6:.1f} M".replace(".", ",") if x >= 1e6 else f"{x / 1e3:.0f} k"


def entier(x):
    return f"{x:,.0f}".replace(",", " ")


def zone(communes):
    """« en Gironde » quand l'analyse porte sur un seul département."""
    deps = communes["num_dep"].unique()
    return f" en {NOMS_DEPS.get(deps[0], deps[0])}" if len(deps) == 1 else ""


def axe_mois(ax, mois):
    reperes = [i for i, m in enumerate(mois) if m.month in (1, 7)]
    ax.set_xticks(reperes)
    ax.set_xticklabels([f"{MOIS[mois[i].month - 1]}\n{mois[i].year}" for i in reperes], fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.3)


def feux_et_population(a, communes, feux, mois, saison):
    """Un graphe par département : la population en barres et les feux en courbe, mois par mois."""
    deps = sorted(communes["num_dep"].unique())
    seul = len(deps) == 1
    fig, axes = plt.subplots(len(deps), 1, figsize=graphiques.TAILLE if seul else (9, 3 * len(deps)),
                             sharex=True, squeeze=False)
    comptes = {d: feux[feux["num_dep"] == d].groupby("mois").size().reindex(mois, fill_value=0)
               for d in deps}
    plafond = max(n.max() for n in comptes.values()) * 1.15
    lignes = []
    x = range(len(mois))
    for dep, ax in zip(deps, axes[:, 0]):
        c = communes[communes["num_dep"] == dep]
        habitants, en_ete = c["population"].sum(), c["population_ete"].sum()
        n = comptes[dep]
        presente = [en_ete if m.month in (6, 7, 8, 9) else habitants for m in mois]
        ax.bar(x, presente, width=0.8,
               color=[ETE_CLAIR if m.month in (6, 7, 8, 9) else HIVER_CLAIR for m in mois])
        ax.set_ylim(0, en_ete * 1.15)
        ax.set_ylabel("Population", color=HABITANTS, fontweight="bold")
        ax.yaxis.set_major_formatter(FuncFormatter(milliers))
        ax.tick_params(axis="y", colors=HABITANTS)
        droite = ax.twinx()
        droite.plot(x, n.values, color=FEU, linewidth=2, marker="o", markersize=3)
        droite.set_ylim(0, plafond)
        droite.set_ylabel("Départs de feu", color=FEU, fontweight="bold")
        droite.tick_params(axis="y", colors=FEU)
        for i, v in enumerate(n.values):
            if v >= max(5, n.max() * 0.9):
                droite.annotate(f"{v} feux", (i, v), xytext=(0, 6), textcoords="offset points",
                                ha="center", fontsize=9, color=FEU, fontweight="bold")
        if not seul:
            ax.set_title(f"{NOMS_DEPS.get(dep, dep)} : {int(n.sum())} feux", loc="left", fontsize=10,
                         fontweight="bold")
        ax.spines["top"].set_visible(False)
        droite.spines["top"].set_visible(False)
        lignes += [{"num_dep": dep, "mois": str(m), "feux": int(v), "population_presente": round(q)}
                   for m, v, q in zip(mois, n.values, presente)]
    bas = axes[-1, 0]
    reperes = [i for i, m in enumerate(mois) if m.month in (1, 4, 7, 10)]
    bas.set_xticks(reperes)
    bas.set_xticklabels([f"{MOIS[mois[i].month - 1]}\n{mois[i].year}" if mois[i].month == 1
                         else MOIS[mois[i].month - 1] for i in reperes])
    bas.set_xlabel(f"Saison {saison}")
    total = int(sum(n.sum() for n in comptes.values()))
    axes[0, 0].set_title(f"Départs de feu et population{zone(communes)}, {saison.replace(' ', '')}",
                         loc="left", fontsize=12, fontweight="bold", pad=28)
    axes[0, 0].legend(handles=[Line2D([], [], color=FEU, linewidth=2, marker="o", markersize=3,
                                      label=f"Départs de feu : {total}"),
                               Patch(color=HIVER_CLAIR, label="Habitants"),
                               Patch(color=ETE_CLAIR, label="Habitants + touristes l'été (maximum)")],
                      loc="lower left", bbox_to_anchor=(-0.01, 1.0), ncols=3, frameon=False, fontsize=8)
    a.graphique(fig, "feux_et_population_par_departement",
                f"Feux et population présente par mois dans chaque département, {saison}")
    a.tableau(pd.DataFrame(lignes), "feux_et_population_par_mois")


def feux_par_habitant(a, communes, feux, saison):
    """Part des habitants et part des départs de feu, selon la taille de la commune."""
    tranches = ["Villages\nmoins de 1 000 hab.", "Bourgs\n1 000 à 3 500 hab.",
                "Petites villes\n3 500 à 10 000 hab.", "Villes\n10 000 hab. et plus"]
    c = communes.copy()
    c["tranche"] = pd.cut(c["population"], [0, 1000, 3500, 10000, float("inf")], right=False,
                          labels=tranches)
    c["feux"] = c["code_insee"].map(feux.groupby("code_insee").size()).fillna(0)
    t = c.groupby("tranche", observed=False)[["feux", "population"]].sum()
    t["pour_10000"] = t["feux"] / t["population"] * 10000
    t["part_habitants"] = t["population"] / t["population"].sum() * 100
    t["part_feux"] = t["feux"] / t["feux"].sum() * 100
    fig, ax = plt.subplots(figsize=(10, 6))
    y = range(len(tranches))
    for decalage, colonne, couleur, nom in ((-0.19, "part_habitants", ETE_CLAIR, "Part des habitants"),
                                            (0.19, "part_feux", FEU, "Part des départs de feu")):
        barres = ax.barh([k + decalage for k in y], t[colonne], height=0.36, color=couleur, label=nom)
        ax.bar_label(barres, labels=[f"{v:.0f} %" for v in t[colonne]], padding=4, fontsize=10,
                     fontweight="bold")
    ax.set_yticks(list(y), tranches)
    ax.invert_yaxis()
    ax.set_xlim(0, max(t["part_habitants"].max(), t["part_feux"].max()) * 1.15)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f} %"))
    ax.set_xlabel(f"Saison {saison}")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.3)
    ax.legend(frameon=False, loc="lower right", fontsize=9)
    fig.suptitle(f"Où vivent les habitants, où partent les feux{zone(communes)}, {saison.replace(' ', '')}",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    a.graphique(fig, "part_habitants_et_feux",
                f"Part des habitants et part des départs de feu selon la taille de la commune, {saison}")
    t.index = [s.replace("\n", " ") for s in t.index.astype(str)]
    a.tableau(t.rename_axis("taille_de_commune").reset_index(), "feux_par_taille_de_commune")


def carte(a, communes, feux, saison):
    """Fond : densité de population. Cercles : départs de feu par commune."""
    donnees.exiger("dim_commune")
    geo = donnees.requete("""
        SELECT code_insee, ST_AsGeoJSON(ST_Simplify(contour, 150)) AS contour,
               ST_X(point_interieur) AS x, ST_Y(point_interieur) AS y
        FROM dim_commune WHERE courante AND commune_sk <> -1""")
    geo = geo.merge(communes[["code_insee", "densite"]], on="code_insee")
    seuils = [(25, "#EFECE4", "moins de 25"), (60, "#FBE3A6", "25 à 60"),
              (150, "#F6BD45", "60 à 150"), (float("inf"), "#A66F0A", "150 et plus")]
    departements = donnees.requete("""
        SELECT num_dep, ST_AsGeoJSON(ST_Simplify(ST_Union_Agg(contour), 200)) AS contour
        FROM dim_commune
        WHERE courante AND commune_sk <> -1 AND list_contains($deps, num_dep)
        GROUP BY num_dep""", deps=sorted(communes["num_dep"].unique()))
    polygones, couleurs = [], []
    for contour, densite in zip(geo["contour"], geo["densite"]):
        g = json.loads(contour)
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            polygones.append(poly[0])
            couleurs.append(next(c for s, c, _ in seuils if densite < s))
    fig, ax = plt.subplots(figsize=(10, 11.5))
    ax.add_collection(PolyCollection(polygones, facecolors=couleurs, edgecolors="white", linewidths=0.3))
    for contour in departements["contour"]:
        g = json.loads(contour)
        for poly in (g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]):
            ax.plot(*zip(*poly[0]), color="#374151", linewidth=0.9)
    pts = geo.merge(feux.groupby("code_insee").size().rename("feux"), on="code_insee")
    ax.scatter(pts["x"], pts["y"], s=pts["feux"] * 16, color=POINT_CARTE, alpha=0.95,
               edgecolor="white", linewidth=0.9, zorder=3)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(f"Population et départs de feu{zone(communes)}, {saison.replace(' ', '')}", loc="left",
                 fontsize=12, fontweight="bold")
    cles = [Patch(facecolor=c, edgecolor="#6B7280", linewidth=0.5, label=f"{lib} hab./km²")
            for _, c, lib in seuils]
    cles += [Line2D([], [], marker="o", linestyle="", color=POINT_CARTE, markeredgecolor="white",
                    markersize=(k * 16) ** 0.5, label=f"{k} feu" + ("x" if k > 1 else "") + " dans la commune")
             for k in (1, 5, 10)]
    ax.legend(handles=cles, loc="upper left", bbox_to_anchor=(0.68, 0.96), frameon=False,
              fontsize=8.5, labelspacing=1.1)
    a.graphique(fig, "carte_densite_feux", f"Carte : densité de population et départs de feu, {saison}")


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--annees", nargs=2, type=int, default=[2024, 2025], metavar=("DEBUT", "FIN"))
    args = p.parse_args(argv)
    a0, a1 = args.annees
    saison = f"{a0} - {a1}"
    # pas de ligne de traçabilité en bas des images ; la fiche garde ces informations
    graphiques.pied_de_page = sans_pied_de_page
    a = fiche.Analyse(KPI, args, sujet_defaut=f"population-{a0}-{a1}")

    f = donnees.facteurs("population", "surface_commune_m2", deps=args.deps)
    donnees.exiger("gold_commune_tourisme")
    lits = donnees.requete("SELECT code_insee, capacite_touristique_lits FROM gold_commune_tourisme")
    communes = f.merge(lits, on="code_insee", how="left").dropna(subset=["population"])
    communes["population_ete"] = communes["population"] + communes["capacite_touristique_lits"].fillna(0)
    communes["densite"] = communes["population"] / (communes["surface_commune_m2"] / 1e6)

    mois = pd.period_range(f"{a0}-01", f"{a1}-12", freq="M")
    feux = donnees.feux(args.deps, saison_seulement=False, annee_debut=a0, annee_fin=a1)
    feux["mois"] = pd.to_datetime(feux["date"]).dt.to_period("M")

    saisons = donnees.feux_commune_saison(args.deps)
    saisons = saisons[saisons["saison"].between(a0, a1)]
    df = (saisons.groupby(["code_insee", "num_dep"], as_index=False)
                 .agg(nb_feux=("nb_feux", "sum"), saisons=("saison", "nunique"))
                 .merge(communes[["code_insee", "population", "densite"]], on="code_insee"))

    r = stats.resume(df, "population", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "population", "nb_feux", n=args.classes, exposition="saisons")
    rd = stats.resume(df, "densite", "nb_feux", n=args.classes, exposition="saisons")
    verdict, raisons = criteres.verdict_propose(r, g)
    raisons.append(f"avec la densité : rapport {rd['rapport_classe_extreme']}, monotonie {rd['monotonie']}")
    if verdict == "retenu" and (rd["rapport_classe_extreme"] < criteres.SEUILS["rapport_retenu_min"]
                                or rd["monotonie"] < 0.75):
        verdict = "à creuser"
        raisons.append("la densité ne confirme pas le lien : plafonné à « à creuser » (README § 3)")

    feux_et_population(a, communes, feux, mois, saison)
    feux_par_habitant(a, communes, feux, saison)
    carte(a, communes, feux, saison)
    t = stats.taux_par_classe(df, "densite", "nb_feux", n=args.classes, exposition="saisons")
    fig, _ = graphiques.taux_par_classe(t, f"Feux selon la densité de population, {saison}",
                                        "densité (hab./km²)", "Feux par commune et par été")
    a.graphique(fig, "taux_par_classe_densite", f"Feux par commune-saison selon la densité, {saison}")

    a.note("Population légale et capacité touristique : photos appliquées à toute la période.")
    a.note("La population « en été » est un maximum estimé (habitants + lits touristiques), pas une "
           "fréquentation mesurée ; elle est appliquée à l'identique de juin à septembre.")
    a.note("La population brute suit la taille de la commune : une grande commune a plus de place pour des feux.")
    a.note("Courbes et carte : tous les mois ; chiffres du verdict et classes : juin à septembre.")
    a.tableau(t, "taux_par_classe_densite")
    a.chiffres(r)
    a.chiffres({f"densite_{k}": v for k, v in rd.items() if k in ("rho_spearman", "p_value",
                                                                  "rapport_classe_extreme", "monotonie")})
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
