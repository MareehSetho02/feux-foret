"""Interface forêt-habitation (zonage OLD) et départs de feu, par commune, comparée au boisement.

    python -m analyses_kpi.interface_foret_habitation.scripts.old_feux \\
        --question "Les communes à forte surface soumise au débroussaillement ont-elles plus de feux ?"

    python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --cible nb_involontaires_particulier

Cible : feux de juin à septembre par commune, cumulés sur les saisons publiées (période tirée
de la donnée), exposition = nombre de saisons. `--cible nb_involontaires_particulier` pour les
seuls feux involontaires de particuliers (hypothèse du README § 1).
KPI et référence (critère propre du README § 3 : comparer avec le seul boisement) :
    part_old     surface OLD / surface de la commune    ↔  taux de boisement (forêt de l'édition / commune)
    surface_old  surface OLD (m²)                        ↔  surface boisée de l'édition (m²)
Le critère propre est rendu opérationnel ainsi, avant de voir les résultats : l'OLD « apporte
quelque chose » si, dans les 3 strates de la référence, son gradient garde le sens attendu avec un
rapport ≥ seuil « retenu » des critères communs dans au moins la part de groupes requise ;
sinon un verdict « retenu » est plafonné à « à creuser ».
"""
from __future__ import annotations

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "interface_foret_habitation"
MESURES = {
    "part_old": ("part de la commune soumise au débroussaillement", "taux de boisement (édition)"),
    "surface_old": ("surface soumise au débroussaillement (m²)", "surface boisée de l'édition (m²)"),
}
CIBLES = {"nb_feux": "feux", "nb_involontaires_particulier": "feux involontaires de particuliers"}


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--mesure", default="part_old", choices=list(MESURES))
    p.add_argument("--cible", default="nb_feux", choices=list(CIBLES))
    args = p.parse_args(argv)
    sujet = args.mesure.replace("_", "-") + ("" if args.cible == "nb_feux" else "-involontaires")
    a = fiche.Analyse(KPI, args, sujet_defaut=sujet)
    libelle, libelle_ref = MESURES[args.mesure]
    cible = args.cible

    f = donnees.facteurs("surface_old_m2", "surface_foret_m2", "surface_commune_m2", deps=args.deps)
    f[["surface_old_m2", "surface_foret_m2"]] = f[["surface_old_m2", "surface_foret_m2"]].fillna(0)
    if args.mesure == "part_old":
        f["kpi"] = f["surface_old_m2"] / f["surface_commune_m2"]
        f["ref"] = f["surface_foret_m2"] / f["surface_commune_m2"]
    else:
        f["kpi"], f["ref"] = f["surface_old_m2"], f["surface_foret_m2"]

    saisons = donnees.feux_commune_saison(args.deps)
    a0, a1 = int(saisons["saison"].min()), int(saisons["saison"].max())
    df = (saisons.groupby(["code_insee", "num_dep"], as_index=False)
                 .agg(nb_feux=(cible, "sum"), saisons=("saison", "nunique"))
                 .merge(f[["code_insee", "kpi", "ref"]], on="code_insee", how="inner"))
    df = df[df["kpi"].notna() & df["ref"].notna()].copy()
    df["feux_par_saison"] = df["nb_feux"] / df["saisons"]

    a.note(f"Zonage OLD 2026 et forêt de l'édition BD Forêt appliqués à toutes les saisons {a0}-{a1}.")
    a.note("Le zonage OLD mesure une obligation (terrains à moins de 200 m des bois et landes), "
           "pas la présence réelle de maisons ni la conformité du débroussaillement.")
    a.note("Critère propre du README rendu opérationnel par ce script (règle écrite avant les résultats, "
           "voir l'en-tête du script) : gradient de l'OLD dans chaque strate de la référence.")
    a.note("Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable "
           "à celui des analyses commune × saison ou commune × jour.")
    if cible != "nb_feux":
        a.note("56 % des causes sont inconnues : la cible « involontaires de particuliers » sous-estime la réalité.")

    r = stats.resume(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes, exposition="saisons")
    ref = stats.resume(df, "ref", "nb_feux", n=args.classes, exposition="saisons")
    df["strate_ref"] = stats.classes(df["ref"], n=3).map(lambda c: f"référence T{int(c)}")
    st = stats.par_groupe(df, "strate_ref", "kpi", "nb_feux", n=args.classes, exposition="saisons")

    verdict, raisons = criteres.verdict_propose(r, g)
    apporte = float(((st["rho_spearman"] > 0) &
                     (st["rapport_classe_extreme"] >= criteres.SEUILS["rapport_retenu_min"])).mean())
    raisons.append(f"à {libelle_ref} comparable, gradient positif avec rapport ≥ "
                   f"{criteres.SEUILS['rapport_retenu_min']} dans {apporte:.0%} des strates")
    if verdict == "retenu" and apporte < criteres.SEUILS["part_groupes_min"]:
        verdict = "à creuser"
        raisons.append("l'OLD n'apporte pas assez au boisement : plafonné à « à creuser » (README § 3)")

    t = stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes, exposition="saisons")
    tr = stats.taux_par_classe(df, "ref", "nb_feux", n=args.classes, exposition="saisons")
    fig, _ = graphiques.taux_par_classe(t, f"Taux de {CIBLES[cible]} selon l'OLD", libelle,
                                        "Feux par commune-saison")
    a.graphique(fig, "taux_par_classe", f"{CIBLES[cible].capitalize()} par commune-saison selon les classes de {libelle}")

    fig, ax = graphiques.figure("OLD et boisement : même découpage en classes", "Classe (effectifs égaux)",
                                "Feux par commune-saison")
    ax.plot(t["classe"], t["taux"], marker="o", label=libelle)
    ax.plot(tr["classe"], tr["taux"], marker="s", linestyle="--", label=libelle_ref)
    ax.set_xticks(sorted(set(t["classe"]) | set(tr["classe"])))
    ax.legend(frameon=False)
    a.graphique(fig, "comparaison_boisement", f"Taux par classe : {libelle} et {libelle_ref}")

    df["classe_kpi"] = stats.classes(df["kpi"], n=args.classes)
    fig, ax = graphiques.figure("Taux par classe d'OLD, à boisement comparable",
                                f"Classe de {libelle} (sur l'ensemble)", "Feux par commune-saison")
    strates = sorted(df["strate_ref"].unique())
    larg = 0.8 / len(strates)
    for i, s in enumerate(strates):
        d = df[df["strate_ref"] == s].groupby("classe_kpi")[["nb_feux", "saisons"]].sum()
        ax.bar([c + (i - (len(strates) - 1) / 2) * larg for c in d.index], d["nb_feux"] / d["saisons"],
               width=larg, label=s)
    ax.set_xticks(sorted(df["classe_kpi"].unique()))
    ax.legend(title=f"strate de {libelle_ref}", frameon=False)
    a.graphique(fig, "taux_par_classe_strate_boisement",
                f"Taux par classe de {libelle}, dans chaque strate de {libelle_ref}")

    a.tableau(t, "taux_par_classe")
    a.tableau(tr, "taux_par_classe_reference")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(st.reset_index(), "resume_par_strate_boisement")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rapport_dep_{d}": v for d, v in g["rapport_classe_extreme"].items()})
    a.chiffres({f"ref_{k}": v for k, v in ref.items() if k in ("rho_spearman", "rapport_classe_extreme", "monotonie")})
    a.chiffres({f"rho_{s}": v for s, v in st["rho_spearman"].items()})
    a.chiffres({f"rapport_{s}": v for s, v in st["rapport_classe_extreme"].items()})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
