"""Justifier le KPI combustible retenu : taux de végétation combustible, par commune.

    python -m analyses_kpi.combustibles.scripts.justification_vegetation --annee-debut 2024 --annee-fin 2025 \\
        --question "Donne moi plusieurs graphiques qui peuvent justifier ce KPI"

KPI : (surface de forêt + surface de landes de l'édition BD Forêt) / surface de la commune.
Cible : feux de juin à septembre par commune × saison publiée, sur la période demandée.

Six graphiques, chacun répond à une objection :
  1. courbe de risque              : le risque monte-t-il avec le KPI ?
  2. concentration                 : le KPI désigne-t-il les communes qui brûlent ?
  3. risque par niveau d'accès     : apporte-t-il quelque chose en plus du KPI routes ?
  4. comparaison des candidats     : pourquoi lui plutôt que la part de pin, la forêt seule… ?
  5. stabilité par saison          : le lien tient-il chaque année ?
  6. carte bivariée                : où le KPI et les feux coïncident-ils ?
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon

from analyses_kpi.combustibles.scripts import outils
from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "combustibles"
LIBELLE = "Taux de végétation combustible (forêt + landes / commune)"
FACTEURS = ("surface_foret_m2", "surface_foret_nette_m2", "surface_lande_m2", "surface_coniferes_m2",
            "surface_pin_maritime_m2", "surface_sans_couvert_m2", "surface_commune_m2",
            "longueur_routes_foret_m", "longueur_chemins_foret_m")


def table_communes(deps, a0=None, a1=None):
    f = donnees.facteurs(*FACTEURS, deps=deps)
    f = f.fillna({c: 0 for c in FACTEURS if c != "surface_commune_m2"})
    f["kpi"] = ((f["surface_foret_m2"] + f["surface_lande_m2"]) / f["surface_commune_m2"]).clip(upper=1)
    f["taux_boisement"] = f["surface_foret_m2"] / f["surface_commune_m2"]
    f["acces_km"] = (f["longueur_routes_foret_m"] + f["longueur_chemins_foret_m"]) / 1e3
    s = outils.feux_commune_saison(deps, a0, a1)
    if s.empty:
        raise SystemExit("Aucune saison publiée dans la période demandée.")
    agg = s.groupby("code_insee", as_index=False).agg(nb_feux=("nb_feux", "sum"), saisons=("saison", "nunique"))
    df = agg.merge(f, on="code_insee", how="inner")
    df["feux_par_saison"] = df["nb_feux"] / df["saisons"]
    return df, s


def candidats(df: pd.DataFrame) -> dict[str, pd.Series]:
    com, foret = df["surface_commune_m2"], df["surface_foret_m2"]
    dans_foret = lambda c: (df[c] / foret).where(foret > 5e4)  # noqa: E731
    return {
        "Forêt + landes / commune — retenu": df["kpi"],
        "Forêt / commune (taux de boisement)": df["taux_boisement"],
        "Forêt sur pied / commune": df["surface_foret_nette_m2"] / com,
        "Landes / commune": df["surface_lande_m2"] / com,
        "Surface de forêt (km²)": foret / 1e6,
        "Part de pin maritime dans la forêt": dans_foret("surface_pin_maritime_m2"),
        "Part de conifères dans la forêt": dans_foret("surface_coniferes_m2"),
        "Part sans couvert dans la forêt": dans_foret("surface_sans_couvert_m2"),
    }


def part_top(kpi: pd.Series, feux: pd.Series, part: float = 0.2) -> float:
    d = pd.DataFrame({"k": kpi, "f": feux}).dropna().sort_values("k", ascending=False)
    n = max(1, int(round(part * len(d))))
    return float(d["f"].iloc[:n].sum() / d["f"].sum())


def graphique_comparaison(df: pd.DataFrame):
    lignes = []
    for nom, serie in candidats(df).items():
        rho, p = stats.spearman(serie, df["feux_par_saison"], permutations=199)
        lignes.append({"candidat": nom, "rho": rho, "p": p, "part_feux_top20": part_top(serie, df["nb_feux"])})
    t = pd.DataFrame(lignes).sort_values("rho")
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), sharey=True)
    fig.suptitle("Pourquoi ce KPI plutôt qu'un autre ?", x=0.01, ha="left", fontsize=13, fontweight="bold")
    couleurs = [graphiques.COULEURS["principal"] if "retenu" in c else graphiques.COULEURS["neutre"]
                for c in t["candidat"]]
    for a, col, titre, fmt in ((ax, "rho", "Corrélation de rang avec les feux (rho)", graphiques.nombre),
                               (ax2, "part_feux_top20", "Part des feux dans les 20 % de communes\nau KPI le plus fort",
                                lambda v: f"{v:.0%}")):
        b = a.barh(t["candidat"], t[col], color=couleurs)
        a.set_title(titre, loc="left", fontsize=11)
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="x", alpha=0.3)
        for r in b:
            w = r.get_width()
            a.annotate(fmt(w), (w, r.get_y() + r.get_height() / 2), xytext=(4 if w >= 0 else -4, 0),
                       textcoords="offset points", va="center", ha="left" if w >= 0 else "right", fontsize=9)
        if (t[col] < 0).any():
            a.set_xlim(left=t[col].min() * 1.35)
    ax2.axvline(0.2, color=graphiques.COULEURS["secondaire"], ls="--", lw=1)
    ax2.annotate("20 % = aucun lien", (0.2, -0.6), xytext=(4, 0), textcoords="offset points", fontsize=8)
    ax2.xaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1, decimals=0))
    return fig, t


def graphique_par_acces(df: pd.DataFrame):
    """Courbe de risque du KPI dans chaque tiers du KPI routes (accès à la forêt)."""
    d = df.copy()
    d["tiers"] = stats.classes(d["acces_km"], n=3)
    noms = {1: "peu d'accès", 2: "accès moyen", 3: "beaucoup d'accès"}
    teintes = {1: "#F2A900", 2: "#E8520E", 3: "#8B0F0F"}
    fig, ax = graphiques.figure("Le combustible compte-t-il à accès égal ?", LIBELLE,
                                "Feux par commune et par saison")
    lignes = []
    for t, g in d.groupby("tiers"):
        q = max(3, min(5, len(g) // 40))
        g = g.assign(c=pd.qcut(g["kpi"].rank(method="first"), q=q, labels=False))
        r = g.groupby("c").agg(x=("kpi", "median"), feux=("nb_feux", "sum"), expo=("saisons", "sum"))
        r["taux"] = r["feux"] / r["expo"]
        bornes = (g["acces_km"].min(), g["acces_km"].max())
        ax.plot(r["x"], r["taux"], "-o", color=teintes[int(t)], lw=2.2,
                label=f"{noms[int(t)]} ({graphiques.nombre(bornes[0])} – {graphiques.nombre(bornes[1])} km "
                      "de routes et chemins en forêt)")
        rho, _ = stats.spearman(g["kpi"], g["feux_par_saison"], permutations=0)
        lignes.append({"tiers_acces": noms[int(t)], "communes": len(g), "rho": round(rho, 3)})
    ax.xaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    return fig, pd.DataFrame(lignes)


def graphique_stabilite(deps, kpi_par_commune: pd.DataFrame):
    s = outils.feux_commune_saison(deps)
    d = s.merge(kpi_par_commune[["code_insee", "kpi"]], on="code_insee", how="inner")
    lignes = []
    for a, g in d.groupby("saison"):
        rho, _ = stats.spearman(g["kpi"], g["nb_feux"], permutations=0)
        lignes.append({"saison": int(a), "rho": rho, "feux": int(g["nb_feux"].sum()),
                       "part_feux_top20": part_top(g["kpi"], g["nb_feux"])})
    t = pd.DataFrame(lignes)
    fig, ax = graphiques.figure("Le lien tient-il chaque saison ?", "Saison",
                                "Part des feux dans les 20 % de communes au KPI le plus fort")
    ax2 = ax.twinx()
    ax2.bar(t["saison"], t["feux"], color=graphiques.COULEURS["neutre"], alpha=0.25, label="feux de la saison")
    ax2.set_ylabel("Feux de juin à septembre")
    ax2.spines[["top"]].set_visible(False)
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.plot(t["saison"], t["part_feux_top20"], "-o", color=graphiques.COULEURS["principal"], lw=2.2,
            label="part des feux dans le top 20 %")
    ax.axhline(0.2, color=graphiques.COULEURS["secondaire"], ls="--", lw=1, label="20 % = aucun lien")
    ax.yaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1, decimals=0))
    ax.set_ylim(0, 1)
    ax.set_xticks(t["saison"][::2], [str(x) for x in t["saison"][::2]])
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=False, fontsize=9, loc="lower left")
    return fig, t


def graphique_carte(df: pd.DataFrame, a0: int, a1: int):
    geo = donnees.requete("""
        SELECT code_insee, ST_AsGeoJSON(ST_SimplifyPreserveTopology(contour, 150)) AS g
        FROM dim_commune WHERE courante AND num_dep <> '-1'""")
    d = geo.merge(df[["code_insee", "kpi", "feux_par_saison"]], on="code_insee", how="left")
    d["k"] = pd.qcut(d["kpi"].rank(method="first"), 3, labels=False)
    pos = d.loc[d["feux_par_saison"] > 0, "feux_par_saison"]
    seuil = pos.median() if len(pos) else 0
    d["f"] = np.where(d["feux_par_saison"].fillna(0) == 0, 0, np.where(d["feux_par_saison"] <= seuil, 1, 2))
    pal = [["#EFECE4", "#EFA98A", "#C0300F"],
           ["#FBE3A6", "#EE9A4E", "#A8320A"],
           ["#F6BD45", "#D98A12", "#5C1010"]]
    patches, couleurs = [], []
    for r in d.itertuples():
        g = json.loads(r.g)
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for p in polys:
            patches.append(Polygon(p[0], closed=True))
            couleurs.append(pal[int(r.f)][int(r.k)] if r.k == r.k else "#ffffff")
    fig, ax = plt.subplots(figsize=(10, 9))
    ax.add_collection(PatchCollection(patches, facecolors=couleurs, edgecolors="white", linewidths=0.15))
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.set_title(f"Où le combustible et les feux coïncident ({a0}-{a1})", loc="left", fontsize=12,
                 fontweight="bold")
    leg = fig.add_axes([0.70, 0.12, 0.18, 0.18])
    for i in range(3):
        for j in range(3):
            leg.add_patch(plt.Rectangle((j, i), 1, 1, color=pal[i][j]))
    leg.set_xlim(0, 3)
    leg.set_ylim(0, 3)
    leg.set_xticks([0.5, 1.5, 2.5], ["faible", "moyen", "fort"], fontsize=8)
    leg.set_yticks([0.5, 1.5, 2.5], ["0 feu", "peu", "beaucoup"], fontsize=8)
    leg.set_xlabel("végétation combustible", fontsize=8)
    leg.set_ylabel("feux par saison", fontsize=8)
    for s_ in leg.spines.values():
        s_.set_visible(False)
    t = pd.crosstab(d["k"].map({0: "KPI faible", 1: "KPI moyen", 2: "KPI fort"}),
                    d["f"].map({0: "0 feu", 1: "peu de feux", 2: "beaucoup de feux"}))
    return fig, t


def main(argv=None):
    p = outils.parser(__doc__.splitlines()[0])
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut="justification-vegetation")
    df, saisons = table_communes(args.deps, args.annee_debut, args.annee_fin)
    a0, a1 = int(saisons["saison"].min()), int(saisons["saison"].max())
    a.note(f"Surfaces de l'édition BD Forêt (D-CONSO-123) appliquées aux saisons {a0}-{a1}. "
           "La forêt datée au 1er juin de chaque saison (fct_facteur_commune_saison) n'est pas encore "
           "dans l'entrepôt utilisé : la forêt sur pied sert de contrôle dans la comparaison.")

    df["strate_commune"] = stats.classes(df["surface_commune_m2"], n=3).map(
        lambda c: {1: "T1 petite commune", 2: "T2 commune moyenne", 3: "T3 grande commune"}[int(c)])
    r = stats.resume(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    st = stats.par_groupe(df, "strate_commune", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    verdict, raisons = criteres.verdict_propose(r, g)
    meme_sens = float(((st["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
    raisons.append(f"même sens à taille de commune comparable dans {meme_sens:.0%} des strates")
    if verdict == "retenu" and meme_sens < criteres.SEUILS["part_groupes_min"]:
        verdict = "à creuser"
        raisons.append("lien non confirmé à taille de commune comparable : plafonné à « à creuser »")

    fig, ax = outils.courbe_risque(df, "kpi", "nb_feux", "saisons",
                                       f"Le risque de feu monte avec la végétation combustible ({a0}-{a1})",
                                       LIBELLE, "Feux par commune et par saison", log_x=False)
    ax.xaxis.set_major_formatter(plt.matplotlib.ticker.PercentFormatter(1, decimals=0))
    a.graphique(fig, "1_courbe_risque", "Feux par commune-saison selon le KPI, avec intervalle à 95 %")
    fig, _ = outils.concentration(df, "kpi", "nb_feux",
                                      f"Le KPI désigne les communes qui brûlent ({a0}-{a1})", "végétation combustible")
    a.graphique(fig, "2_concentration", "Part cumulée des feux, communes triées par le KPI")
    fig, tb = graphique_par_acces(df)
    a.graphique(fig, "3_risque_par_acces", "Courbe de risque du KPI dans chaque tiers du KPI routes")
    fig, tc = graphique_comparaison(df)
    a.graphique(fig, "4_comparaison_candidats", "Corrélation et concentration des feux pour chaque KPI candidat")
    fig, ts = graphique_stabilite(args.deps, df)
    a.graphique(fig, "5_stabilite_par_saison",
                "Part des feux dans le top 20 % du KPI, saison par saison (toutes saisons publiées)")
    fig, tm = graphique_carte(df, a0, a1)
    a.graphique(fig, "6_carte_bivariee", "Carte bivariée : tiers du KPI × niveau de feux par commune")

    a.tableau(stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes, exposition="saisons"), "taux_par_classe")
    a.tableau(tc.round(3), "comparaison_candidats")
    a.tableau(tb, "rho_par_tiers_acces")
    a.tableau(ts.round(3), "stabilite_par_saison")
    a.tableau(tm.reset_index(), "croisement_carte")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(st.reset_index(), "resume_par_strate_commune")
    a.chiffres(r)
    a.chiffres({f"rho_{k}": v for k, v in tb.set_index("tiers_acces")["rho"].items()})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
