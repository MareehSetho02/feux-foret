"""Justifier le KPI routes retenu : accès à la forêt par routes et chemins, par commune.

    python -m analyses_kpi.routes.scripts.justification_acces --annee-debut 2024 --annee-fin 2025 \\
        --question "Donne moi plusieurs graphiques qui peuvent justifier ce KPI"

KPI : km de routes revêtues + chemins carrossables à moins de 50 m de la forêt
(longueur_routes_foret_m + longueur_chemins_foret_m), par commune.
Cible : feux de juin à septembre par commune × saison publiée, sur la période demandée.

Six graphiques, chacun répond à une objection :
  1. courbe de risque           : le risque monte-t-il avec le KPI ?
  2. concentration              : le KPI désigne-t-il les communes qui brûlent ?
  3. risque par taux de boisement : apporte-t-il quelque chose en plus du combustible ?
  4. comparaison des candidats  : pourquoi lui plutôt que le trafic, la densité… ?
  5. stabilité par saison       : le lien tient-il chaque année, pas seulement en moyenne ?
  6. carte bivariée             : où le KPI et les feux coïncident-ils ?
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.patches import Patch, Polygon

from analyses_kpi.routes.scripts import outils
from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "routes"
LIBELLE = "Routes et chemins à moins de 50 m de la forêt (km)"
FACTEURS = ("longueur_routes_foret_m", "longueur_chemins_foret_m", "longueur_sentiers_foret_m",
            "vehicules_km_jour_foret", "surface_foret_m2", "surface_commune_m2")


def table_communes(deps, a0=None, a1=None) -> pd.DataFrame:
    f = donnees.facteurs(*FACTEURS, deps=deps)
    f = f.assign(
        kpi=(f["longueur_routes_foret_m"] + f["longueur_chemins_foret_m"]) / 1e3,
        foret_km2=f["surface_foret_m2"] / 1e6,
        commune_km2=f["surface_commune_m2"] / 1e6,
    )
    f["taux_boisement"] = f["foret_km2"] / f["commune_km2"]
    s = outils.feux_commune_saison(deps, a0, a1)
    if s.empty:
        raise SystemExit("Aucune saison publiée dans la période demandée.")
    agg = s.groupby("code_insee", as_index=False).agg(nb_feux=("nb_feux", "sum"),
                                                      saisons=("saison", "nunique"))
    df = agg.merge(f, on="code_insee", how="inner")
    df["feux_par_saison"] = df["nb_feux"] / df["saisons"]
    return df, s


def candidats(df: pd.DataFrame) -> dict[str, pd.Series]:
    km = lambda c: df[c] / 1e3  # noqa: E731
    return {
        "Routes + chemins en forêt (km) — retenu": df["kpi"],
        "Routes en forêt (km)": km("longueur_routes_foret_m"),
        "Chemins en forêt (km)": km("longueur_chemins_foret_m"),
        "Sentiers en forêt (km)": km("longueur_sentiers_foret_m"),
        "Trafic national en forêt (véh·km/j)": df["vehicules_km_jour_foret"],
        "Routes + chemins par km² de forêt": (df["kpi"] / df["foret_km2"]).where(df["foret_km2"] > 0.05),
        "Routes + chemins par km² de commune": df["kpi"] / df["commune_km2"],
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
    fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    fig.suptitle("Pourquoi ce KPI plutôt qu'un autre ?", x=0.01, ha="left", fontsize=13, fontweight="bold")
    couleurs = [graphiques.COULEURS["principal"] if "retenu" in c else graphiques.COULEURS["neutre"]
                for c in t["candidat"]]
    for a, col, titre, fmt in ((ax, "rho", "Corrélation de rang avec les feux (rho)", lambda v: graphiques.nombre(v)),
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


def graphique_boisement(df: pd.DataFrame):
    """Courbe de risque du KPI dans chaque tiers de taux de boisement."""
    d = df.dropna(subset=["taux_boisement"]).copy()
    d["tiers"] = stats.classes(d["taux_boisement"], n=3)
    noms = {1: "commune peu boisée", 2: "moyennement boisée", 3: "très boisée"}
    teintes = {1: "#FDBA74", 2: "#EA580C", 3: "#7C2D12"}
    fig, ax = graphiques.figure("Le lien tient-il à taux de boisement égal ?", LIBELLE + " (échelle log)",
                                "Feux par commune et par saison")
    lignes = []
    for t, g in d.groupby("tiers"):
        g = g[g["kpi"] > 0]
        q = max(3, min(5, len(g) // 40))
        g = g.assign(c=pd.qcut(g["kpi"].rank(method="first"), q=q, labels=False))
        r = g.groupby("c").agg(x=("kpi", "median"), feux=("nb_feux", "sum"), expo=("saisons", "sum"))
        r["taux"] = r["feux"] / r["expo"]
        bornes = (g["taux_boisement"].min(), g["taux_boisement"].max())
        ax.plot(r["x"], r["taux"], "-o", color=teintes[int(t)], lw=2.2,
                label=f"{noms[int(t)]} ({bornes[0]:.0%} – {bornes[1]:.0%} de forêt)")
        rho, _ = stats.spearman(g["kpi"], g["feux_par_saison"], permutations=0) if len(g) > 3 else (np.nan, 0)
        lignes.append({"tiers_boisement": noms[int(t)], "communes": len(g), "rho": round(rho, 3)})
    ax.set_xscale("log")
    ax.set_ylim(bottom=0)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    return fig, pd.DataFrame(lignes)


def graphique_stabilite(deps, kpi_par_commune: pd.DataFrame):
    """rho KPI / feux saison par saison, sur toutes les saisons publiées."""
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
    """Carte bivariée : tiers du KPI × feux par saison (aucun, peu, beaucoup)."""
    geo = donnees.requete("""
        SELECT code_insee, ST_AsGeoJSON(ST_SimplifyPreserveTopology(contour, 150)) AS g
        FROM dim_commune WHERE courante AND num_dep <> '-1'""")
    d = geo.merge(df[["code_insee", "kpi", "feux_par_saison"]], on="code_insee", how="left")
    d["k"] = pd.qcut(d["kpi"].rank(method="first"), 3, labels=False)
    pos = d.loc[d["feux_par_saison"] > 0, "feux_par_saison"]
    seuil = pos.median() if len(pos) else 0
    d["f"] = np.where(d["feux_par_saison"].fillna(0) == 0, 0, np.where(d["feux_par_saison"] <= seuil, 1, 2))
    # palette bivariée : KPI en orange, feux en bleu ; la case (fort, fort) est la plus sombre
    pal = [["#e8e8e8", "#e4acac", "#c85a5a"],
           ["#b0d5df", "#ad9ea5", "#985356"],
           ["#64acbe", "#627f8c", "#574249"]]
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
    ax.set_title(f"Où le KPI et les feux coïncident ({a0}-{a1})", loc="left", fontsize=12, fontweight="bold")
    # légende 3 × 3
    leg = fig.add_axes([0.70, 0.12, 0.18, 0.18])
    for i in range(3):
        for j in range(3):
            leg.add_patch(plt.Rectangle((j, i), 1, 1, color=pal[i][j]))
    leg.set_xlim(0, 3)
    leg.set_ylim(0, 3)
    leg.set_xticks([0.5, 1.5, 2.5], ["faible", "moyen", "fort"], fontsize=8)
    leg.set_yticks([0.5, 1.5, 2.5], ["0 feu", "peu", "beaucoup"], fontsize=8)
    leg.set_xlabel("routes + chemins en forêt", fontsize=8)
    leg.set_ylabel("feux par saison", fontsize=8)
    for s_ in leg.spines.values():
        s_.set_visible(False)
    t = pd.crosstab(d["k"].map({0: "KPI faible", 1: "KPI moyen", 2: "KPI fort"}),
                    d["f"].map({0: "0 feu", 1: "peu de feux", 2: "beaucoup de feux"}))
    return fig, t


def main(argv=None):
    p = outils.parser(__doc__.splitlines()[0])
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut="justification-acces-foret")
    df, saisons = table_communes(args.deps, args.annee_debut, args.annee_fin)
    a0, a1 = int(saisons["saison"].min()), int(saisons["saison"].max())
    a.note(f"Couches statiques (BD TOPO 2026, communes 2026) appliquées aux saisons {a0}-{a1}.")
    a.note("Routes et chemins comptés à moins de 50 m de la forêt (tampon : hypothèse D-CONSO-82).")

    df["strate_foret"] = stats.classes(df["surface_foret_m2"].fillna(0), n=3).map(
        lambda c: {1: "T1 petite forêt", 2: "T2 forêt moyenne", 3: "T3 grande forêt"}[int(c)])
    r = stats.resume(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    st = stats.par_groupe(df, "strate_foret", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    verdict, raisons = criteres.verdict_propose(r, g)
    meme_sens = float(((st["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
    raisons.append(f"même sens à surface boisée comparable dans {meme_sens:.0%} des strates")
    if verdict == "retenu" and meme_sens < criteres.SEUILS["part_groupes_min"]:
        verdict = "à creuser"
        raisons.append("lien non confirmé à surface boisée comparable : plafonné à « à creuser »")

    fig, _ = outils.courbe_risque(df, "kpi", "nb_feux", "saisons",
                                      f"Le risque de feu monte avec l'accès à la forêt ({a0}-{a1})",
                                      LIBELLE, "Feux par commune et par saison")
    a.graphique(fig, "1_courbe_risque", "Feux par commune-saison selon le KPI, avec intervalle à 95 %")
    fig, _ = outils.concentration(df, "kpi", "nb_feux",
                                      f"Le KPI désigne les communes qui brûlent ({a0}-{a1})", LIBELLE)
    a.graphique(fig, "2_concentration", "Part cumulée des feux, communes triées par le KPI")
    fig, tb = graphique_boisement(df)
    a.graphique(fig, "3_risque_par_boisement", "Courbe de risque du KPI dans chaque tiers de taux de boisement")
    fig, tc = graphique_comparaison(df)
    a.graphique(fig, "4_comparaison_candidats", "Corrélation et concentration des feux pour chaque KPI candidat")
    fig, ts = graphique_stabilite(args.deps, df)
    a.graphique(fig, "5_stabilite_par_saison", "Part des feux dans le top 20 % du KPI, saison par saison (toutes saisons publiées)")
    fig, tm = graphique_carte(df, a0, a1)
    a.graphique(fig, "6_carte_bivariee", "Carte bivariée : tiers du KPI × niveau de feux par commune")

    a.tableau(stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes, exposition="saisons"), "taux_par_classe")
    a.tableau(tc.round(3), "comparaison_candidats")
    a.tableau(tb, "rho_par_tiers_boisement")
    a.tableau(ts.round(3), "stabilite_par_saison")
    a.tableau(tm.reset_index(), "croisement_carte")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(st.reset_index(), "resume_par_strate_foret")
    a.chiffres(r)
    a.chiffres({f"rho_{k}": v for k, v in tb.set_index("tiers_boisement")["rho"].items()})
    a.chiffres({"saisons_top20_sup_40pct": int((ts["part_feux_top20"] > 0.4).sum()),
                "saisons_total": int(len(ts))})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
