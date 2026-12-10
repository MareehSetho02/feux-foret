"""IFM (Fire Weather Index approché) et départs de feu du jour, par commune.

    python -m analyses_kpi.fwi.scripts.ifm_feux \\
        --question "L'IFM du jour est-il lié aux départs de feu dans la commune ?"

    # autre composante de l'IFM (maille dominante de la commune) au lieu de l'IFM
    python -m analyses_kpi.fwi.scripts.ifm_feux --indice ffmc

Cible : feux du jour par commune × jour de saison (fct_commune_jour), saisons publiées
(période tirée de la donnée). Taux = probabilité de feu par commune-jour (exposition None).
KPI : IFM approché (fct_commune_jour.ifm) en quintiles calculés sur toute la période, ou une
composante (int_ifm_maille_jour, maille dominante de la commune : int_commune_maille).
Critères durcis (README § 3) : « retenu » seulement si le rapport classe extrême ≥ 3 et la
monotonie = 1 dans chaque département. Stabilité (README § 4) : même test saison par saison.
"""
from __future__ import annotations

import pandas as pd

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "fwi"
COMPOSANTES = ("ifm", "ffmc", "dmc", "dc", "isi", "bui")
RAPPORT_DEP_MIN, MONOTONIE_DEP_MIN = 3.0, 1.0   # README § 3, fixés avant l'analyse


def charger(indice: str, deps) -> pd.DataFrame:
    j = donnees.feux_commune_jour(deps)
    if indice == "ifm":
        return j.rename(columns={"ifm": "kpi"})
    donnees.exiger("int_ifm_maille_jour", "int_commune_maille")
    a0, a1 = int(j["saison"].min()), int(j["saison"].max())
    c = donnees.requete(f"""
        SELECT m.code_insee, i.date, i.{indice} AS kpi
        FROM int_commune_maille m JOIN int_ifm_maille_jour i USING (id_maille)
        WHERE year(i.date) BETWEEN $a0 AND $a1""", a0=a0, a1=a1)
    c["date"] = pd.to_datetime(c["date"])
    j["date"] = pd.to_datetime(j["date"])
    return j.drop(columns="ifm").merge(c, on=["code_insee", "date"], how="left")


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--indice", default="ifm", choices=COMPOSANTES,
                   help="IFM (défaut) ou une de ses composantes")
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut=f"{args.indice}-feux")
    libelle = args.indice.upper() + " (SIM2)"

    df = charger(args.indice, args.deps)
    manquant = int(df["kpi"].isna().sum())
    df = df[df["kpi"].notna()].copy()
    a0, a1 = int(df["saison"].min()), int(df["saison"].max())
    a.note(f"IFM approché (formules canadiennes sur SIM2, maille 8 km), pas l'IFM officiel EWDS/EFFIS ; "
           f"saisons {a0}-{a1}, juin à septembre.")
    if manquant:
        a.note(f"{manquant:,} commune-jours sans valeur d'indice, écartés.".replace(",", " "))
    a.note("Jours successifs corrélés : la p-value par permutation est optimiste ; le verdict s'appuie "
           "sur la stabilité par département et par saison.")

    # quintiles sur toute la période, puis tests
    df["classe_kpi"] = stats.classes(df["kpi"], n=args.classes)
    r = stats.resume(df, "kpi", "nb_feux", n=args.classes)
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", n=args.classes)
    s = stats.par_groupe(df, "saison", "kpi", "nb_feux", n=args.classes)
    verdict, raisons = criteres.verdict_propose(r, g)

    # critère durci, département par département
    ok_dep = (g["rapport_classe_extreme"] >= RAPPORT_DEP_MIN) & (g["monotonie"] >= MONOTONIE_DEP_MIN)
    raisons.append("critère durci (rapport ≥ 3 et monotonie = 1) tenu dans "
                   + ", ".join(f"{d} {'oui' if v else 'non'}" for d, v in ok_dep.items()))
    if verdict == "retenu" and not ok_dep.all():
        verdict = "à creuser"
        raisons.append("critère durci non tenu dans chaque département : plafonné à « à creuser »")
    stable = float(((s["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
    mono_saisons = float((s["monotonie"] >= MONOTONIE_DEP_MIN).mean())
    raisons.append(f"stabilité : même sens dans {stable:.0%} des saisons, gradient parfait (monotonie 1) "
                   f"dans {mono_saisons:.0%} des saisons")

    t = stats.taux_par_classe(df, "kpi", "nb_feux", n=args.classes)
    fig, _ = graphiques.taux_par_classe(t, f"Feux par commune-jour selon l'{libelle}", libelle,
                                        "Feux par commune-jour")
    a.graphique(fig, "taux_par_classe", f"Feux par commune-jour selon les quintiles de l'{libelle}")

    # par département (quintiles globaux, pour comparer les mêmes seuils)
    fig, ax = graphiques.figure(f"Feux par commune-jour selon l'{libelle}, par département",
                                f"Classe de l'{libelle} (quintiles sur la période)", "Feux par commune-jour")
    deps = sorted(df["num_dep"].unique())
    larg = 0.8 / len(deps)
    for i, d in enumerate(deps):
        td = (df[df["num_dep"] == d].groupby("classe_kpi")["nb_feux"].agg(["mean", "size"]))
        x = [c + (i - (len(deps) - 1) / 2) * larg for c in td.index]
        ax.bar(x, td["mean"], width=larg, label=d, color=graphiques.COULEURS["departements"].get(str(d)))
    ax.set_xticks(sorted(df["classe_kpi"].unique()))
    ax.legend(title="département", frameon=False)
    a.graphique(fig, "taux_par_classe_departement", f"Taux de feux par quintile d'{libelle}, département par département")

    # stabilité par saison : rapport extrême et rho
    ss = s.reset_index()
    fig, ax = graphiques.figure(f"Stabilité par saison : rapport classe haute / basse de l'{libelle}",
                                "Saison", "Rapport classe extrême (échelle log)")
    couleurs = [graphiques.COULEURS["principal"] if m >= 1 else graphiques.COULEURS["neutre"]
                for m in ss["monotonie"]]
    rap = ss["rapport_classe_extreme"].replace(float("inf"), float("nan"))
    ax.bar(ss["saison"].astype(str), rap, color=couleurs)
    ax.axhline(RAPPORT_DEP_MIN, color=graphiques.COULEURS["secondaire"], ls="--", lw=1)
    ax.set_yscale("log")
    ax.tick_params(axis="x", labelsize=7, rotation=90)
    for x, (n, rr) in enumerate(zip(ss["feux"], rap)):
        ax.annotate(f"{n} feux", (x, rr if rr == rr else 1), ha="center", va="bottom", fontsize=6, rotation=90)
    a.graphique(fig, "stabilite_par_saison",
                "Rapport classe extrême par saison (orange : monotonie 1 ; gris : gradient irrégulier ; "
                "tirets : seuil 3)")

    a.tableau(t, "taux_par_classe")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(ss, "resume_par_saison")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rapport_dep_{d}": v for d, v in g["rapport_classe_extreme"].items()})
    a.chiffres({f"monotonie_dep_{d}": v for d, v in g["monotonie"].items()})
    a.chiffres({"part_saisons_meme_sens": round(stable, 2), "part_saisons_monotonie_1": round(mono_saisons, 2)})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
