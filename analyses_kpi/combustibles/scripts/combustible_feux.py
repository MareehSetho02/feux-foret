"""Combustible (BD Forêt) et départs de feu, par commune.

    # taux de boisement (forêt de l'édition / surface de la commune), défaut
    python -m analyses_kpi.combustibles.scripts.combustible_feux --question "La forêt explique-t-elle les feux ?"

    # une autre mesure, ou la même en forêt « sur pied » (contrôle seulement)
    python -m analyses_kpi.combustibles.scripts.combustible_feux --mesure part_pin_maritime
    python -m analyses_kpi.combustibles.scripts.combustible_feux --mesure taux_boisement --sur-pied

Cible : feux de juin à septembre par commune × saison publiée.
Mesures (README § 3 : des parts, pas des surfaces brutes) :
    taux_boisement     forêt / surface de la commune
    part_coniferes     conifères / forêt
    part_pin_maritime  pin maritime / forêt
    taux_lande         landes / surface de la commune
    part_sans_couvert  forêt sans couvert (coupes, brûlis) / forêt
Par défaut, surfaces de l'ÉDITION BD Forêt (2017-2018) : la forêt « sur pied »
retire les feux de la période étudiée et dépend donc de la cible (D-CONSO-123).
"""
from __future__ import annotations

from analyses_kpi.combustibles.scripts import outils
from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "combustibles"

# mesure → (numérateur, dénominateur, libellé, numérateur « sur pied » s'il existe)
MESURES = {
    "taux_boisement": ("surface_foret_m2", "surface_commune_m2", "Taux de boisement",
                       "surface_foret_nette_m2"),
    "part_coniferes": ("surface_coniferes_m2", "surface_foret_m2", "Part de conifères dans la forêt",
                       "surface_coniferes_nette_m2"),
    "part_pin_maritime": ("surface_pin_maritime_m2", "surface_foret_m2", "Part de pin maritime dans la forêt",
                          "surface_pin_maritime_nette_m2"),
    "taux_lande": ("surface_lande_m2", "surface_commune_m2", "Part de landes dans la commune", None),
    "part_sans_couvert": ("surface_sans_couvert_m2", "surface_foret_m2",
                          "Part de forêt sans couvert (coupes, brûlis)", None),
}
NETTE = {"surface_foret_m2": "surface_foret_nette_m2",
         "surface_coniferes_m2": "surface_coniferes_nette_m2",
         "surface_pin_maritime_m2": "surface_pin_maritime_nette_m2"}


def main(argv=None):
    p = outils.parser(__doc__.splitlines()[0])
    p.add_argument("--mesure", choices=sorted(MESURES), default="taux_boisement")
    p.add_argument("--sur-pied", action="store_true",
                   help="Forêt sur pied (édition − forêt brûlée) : contrôle, pas pour l'historique")
    args = p.parse_args(argv)
    num, den, libelle, _ = MESURES[args.mesure]
    if args.sur_pied:
        num, den = NETTE.get(num, num), NETTE.get(den, den)
        libelle += " (sur pied)"
    a = fiche.Analyse(KPI, args, sujet_defaut=args.mesure + ("-sur-pied" if args.sur_pied else ""))

    codes = sorted({num, den, "surface_foret_m2", "surface_commune_m2"})
    f = donnees.facteurs(*codes, deps=args.deps)
    f["kpi"] = f[num] / f[den].where(f[den] > 0)
    if args.sur_pied:
        a.note("Forêt sur pied : elle retire la forêt brûlée pendant la période étudiée et dépend "
               "donc des feux eux-mêmes (D-CONSO-123). Résultat à lire comme un contrôle.")
    else:
        a.note("Surfaces de l'édition BD Forêt (33 : 2017 ; 40 et 47 : 2018) appliquées à toutes "
               "les saisons ; les feux de 2022 n'y sont pas retirés.")
    a.note("Sous-bois et biomasse : aucune source publique ; la forêt sans couvert n'est qu'un proxy.")

    saisons = outils.feux_commune_saison(args.deps)
    a0, a1 = int(saisons["saison"].min()), int(saisons["saison"].max())
    df = (saisons.groupby(["code_insee", "num_dep"], as_index=False)
                 .agg(nb_feux=("nb_feux", "sum"), saisons=("saison", "nunique"))
                 .merge(f[["code_insee", "kpi", "surface_foret_m2", "surface_commune_m2"]],
                        on="code_insee", how="inner")
                 .dropna(subset=["kpi"]))
    df["feux_par_saison"] = df["nb_feux"] / df["saisons"]
    exclues = len(saisons["code_insee"].unique()) - len(df)
    if exclues:
        a.note(f"{exclues} communes sans dénominateur ({den} nul) exclues de l'analyse.")

    r = stats.resume(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    verdict, raisons = criteres.verdict_propose(r, g)
    # Les parts rapportées à la forêt se testent à taille de forêt comparable : une
    # commune très boisée a plus de feux quelle que soit la composition de sa forêt.
    if den == "surface_foret_m2" or den.startswith("surface_foret"):
        df["strate_foret"] = stats.classes(df["surface_foret_m2"], n=3).map(lambda c: f"forêt T{int(c)}")
    else:
        df["strate_foret"] = stats.classes(df["surface_commune_m2"], n=3).map(lambda c: f"commune T{int(c)}")
    st = stats.par_groupe(df, "strate_foret", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    meme_sens = float(((st["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
    raisons.append(f"même sens à taille comparable dans {meme_sens:.0%} des strates")
    if verdict == "retenu" and meme_sens < criteres.SEUILS["part_groupes_min"]:
        verdict = "à creuser"
        raisons.append("lien non confirmé à taille comparable : plafonné à « à creuser »")
    t = stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")

    fig, _ = outils.taux_par_classe(t, f"Feux par commune et par saison selon : {libelle}",
                                        libelle, "Feux par commune-saison")
    a.graphique(fig, "taux_par_classe", f"Feux par commune-saison selon les classes de « {libelle} »")
    fig, _ = graphiques.nuage(df, "kpi", "feux_par_saison", f"{libelle} et feux, une commune par point",
                              libelle, f"Feux par saison (moyenne {a0}-{a1})", couleur_par="num_dep")
    a.graphique(fig, "nuage_communes", f"« {libelle} » et feux moyens par saison, par commune")

    a.tableau(t, "taux_par_classe")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(st.reset_index(), "resume_par_strate")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rho_{d}": v for d, v in st["rho_spearman"].items()})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
