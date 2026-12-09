"""Population, tourisme et départs de feu, par commune.

    python -m analyses_kpi.population.scripts.population_feux --mesure densite_population \
        --question "Les communes les plus densément peuplées ont-elles plus de départs de feu ?"

    python -m analyses_kpi.population.scripts.population_feux --mesure taux_fonction_touristique

Cible : feux de juin à septembre par commune, cumulés sur les saisons publiées
(période tirée de la donnée), exposition = nombre de saisons.
KPI (photos récentes appliquées à toute la période, README § 4) :
    population                  population légale (facteur `population`)
    densite_population          population / surface de la commune (hab/km²), critère propre du README § 3
    taux_fonction_touristique   capacité touristique en lits / population (gold_commune_tourisme), idem
Contrôle : le lien est aussi lu dans 3 strates de taux de boisement (forêt de l'édition BD Forêt /
surface de la commune), car les villes peuplées ont peu de forêt (README § 4).
"""
from __future__ import annotations

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "population"
MESURES = {
    "population": "population légale (habitants)",
    "densite_population": "densité de population (hab/km²)",
    "taux_fonction_touristique": "lits touristiques par habitant",
}


def kpi(mesure: str, deps):
    f = donnees.facteurs("population", "surface_commune_m2", "surface_foret_m2", deps=deps)
    f["boisement"] = f["surface_foret_m2"].fillna(0) / f["surface_commune_m2"]
    if mesure == "population":
        f["kpi"] = f["population"]
    elif mesure == "densite_population":
        f["kpi"] = f["population"] / (f["surface_commune_m2"] / 1e6)
    else:
        donnees.exiger("gold_commune_tourisme")
        t = donnees.requete("SELECT code_insee, taux_fonction_touristique AS kpi FROM gold_commune_tourisme")
        f = f.merge(t, on="code_insee", how="left")
    return f[["code_insee", "kpi", "boisement"]]


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--mesure", default="densite_population", choices=list(MESURES))
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut=args.mesure.replace("_", "-"))
    libelle = MESURES[args.mesure]

    saisons = donnees.feux_commune_saison(args.deps)
    a0, a1 = int(saisons["saison"].min()), int(saisons["saison"].max())
    k = kpi(args.mesure, args.deps)
    df = (saisons.groupby(["code_insee", "num_dep"], as_index=False)
                 .agg(nb_feux=("nb_feux", "sum"), saisons=("saison", "nunique"))
                 .merge(k, on="code_insee", how="inner"))
    sans = int(df["kpi"].isna().sum())
    df = df[df["kpi"].notna()].copy()
    df["feux_par_saison"] = df["nb_feux"] / df["saisons"]
    a.note(f"Photos récentes (population légale, hébergements, communes 2026) appliquées à toutes les "
           f"saisons {a0}-{a1} ; aucune fréquentation journalière.")
    if args.mesure == "taux_fonction_touristique":
        a.note("Lits touristiques convertis par convention (hôtel × 2, camping × 3, résidence secondaire × 5), "
               "hypothèse du README § 4.")
    if sans:
        a.note(f"{sans} communes sans valeur, écartées.")
    a.note("Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable "
           "à celui des analyses commune × saison ou commune × jour.")

    # Contrôle du boisement (README § 4) : forêt de l'édition, mesure statique comme le KPI.
    df["strate_boisement"] = stats.classes(df["boisement"], n=3).map(lambda c: f"boisement T{int(c)}")
    r = stats.resume(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    st = stats.par_groupe(df, "strate_boisement", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    verdict, raisons = criteres.verdict_propose(r, g)
    meme_sens = float(((st["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
    raisons.append(f"même sens à boisement comparable dans {meme_sens:.0%} des strates (information, "
                   "pas un critère du README)")
    t = stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")

    fig, _ = graphiques.taux_par_classe(t, f"Feux par commune-saison selon la {libelle}", libelle,
                                        "Feux par commune-saison")
    a.graphique(fig, "taux_par_classe", f"Feux par commune-saison selon les classes de {libelle}")

    df["classe_kpi"] = stats.classes(df["kpi"], n=args.classes)
    fig, ax = graphiques.figure("Taux de feux par classe, à boisement comparable",
                                f"Classe de {libelle} (sur l'ensemble)", "Feux par commune-saison")
    strates = sorted(df["strate_boisement"].unique())
    larg = 0.8 / len(strates)
    for i, s in enumerate(strates):
        d = df[df["strate_boisement"] == s].groupby("classe_kpi")[["nb_feux", "saisons"]].sum()
        ax.bar([c + (i - (len(strates) - 1) / 2) * larg for c in d.index], d["nb_feux"] / d["saisons"],
               width=larg, label=s)
    ax.set_xticks(sorted(df["classe_kpi"].unique()))
    ax.legend(title="strate de boisement", frameon=False)
    a.graphique(fig, "taux_par_classe_strate_boisement",
                f"Taux de feux par classe de {libelle}, dans chaque strate de taux de boisement")

    fig, _ = graphiques.nuage(df, "kpi", "feux_par_saison", f"{libelle} et feux, une commune par point",
                              libelle, f"Feux par saison (moyenne {a0}-{a1})", couleur_par="num_dep",
                              log_x=args.mesure != "taux_fonction_touristique")
    a.graphique(fig, "nuage_communes", f"{libelle} et feux moyens par saison, par commune")

    a.tableau(t, "taux_par_classe")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(st.reset_index(), "resume_par_strate_boisement")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rapport_dep_{d}": v for d, v in g["rapport_classe_extreme"].items()})
    a.chiffres({f"rho_{s}": v for s, v in st["rho_spearman"].items()})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
