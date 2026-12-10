"""Niveau de la Météo des forêts et départs de feu du jour, par commune.

    python -m analyses_kpi.meteo_des_forets.scripts.niveau_feux \\
        --question "Le niveau MDF publié est-il lié aux départs de feu du jour ?"

    # échéance J2 (niveau publié l'avant-veille) au lieu de J1
    python -m analyses_kpi.meteo_des_forets.scripts.niveau_feux --echeance J2

Cible : feux du jour par commune × jour de saison (fct_commune_jour), sur les seuls
jours où la MDF est publiée et où la BDIFF existe (saisons tirées de la donnée).
KPI : niveau MDF du département de la commune (discret : une classe par niveau).
Robustesse : le niveau est départemental, les unités indépendantes sont des
département-jours ; le même test est refait à ce grain (taux = feux / commune-jour).
Critère propre (README § 3) : l'IFM continu des mêmes jours, en quintiles, sert de
comparaison ; il ne change pas le verdict, il informe le choix du KPI de pilotage.
"""
from __future__ import annotations

import pandas as pd

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "meteo_des_forets"


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--echeance", default="J1", choices=("J1", "J2"),
                   help="Niveau publié la veille (J1, défaut) ou l'avant-veille (J2)")
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut=f"niveau-{args.echeance.lower()}-feux")
    col = f"niveau_mdf_{args.echeance.lower()}"

    j = donnees.feux_commune_jour(args.deps)
    df = j[j["mdf_publie"].fillna(False) & j[col].notna()].copy()
    if df.empty:
        raise SystemExit("Aucun jour où la MDF est publiée et la BDIFF disponible.")
    df["kpi"] = df[col].astype(int)
    saisons = sorted(df["saison"].unique())
    libelle = f"niveau MDF {args.echeance}"
    a.note(f"Saisons où MDF et BDIFF coexistent : {', '.join(map(str, saisons))} seulement "
           "(README § 4) : verdict « retenu » impossible sans réserve.")
    a.note("Niveau départemental : toutes les communes d'un département ont le même niveau le même "
           "jour ; la p-value au grain commune × jour surestime l'indépendance. Le test est refait au "
           "grain département × jour (chiffres préfixés depjour_).")

    # 1. commune × jour (grain de test du protocole)
    r = stats.resume(df, "kpi", "nb_feux", discret=True)
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", discret=True)
    verdict, raisons = criteres.verdict_propose(r, g)
    t = stats.taux_par_classe(df, "kpi", "nb_feux", discret=True)

    # 2. robustesse : département × jour
    dj = (df.groupby(["num_dep", "date", "kpi"], as_index=False)
            .agg(nb_feux=("nb_feux", "sum"), communes=("code_insee", "nunique")))
    r_dj = stats.resume(dj, "kpi", "nb_feux", exposition="communes", discret=True)
    raisons.append(f"grain département × jour : rho {r_dj['rho_spearman']}, p-value {r_dj['p_value']}, "
                   f"rapport {r_dj['rapport_classe_extreme']}, monotonie {r_dj['monotonie']}, "
                   f"plus petite classe {r_dj['effectif_min_classe']} département-jours")

    # 3. comparaison IFM sur les mêmes lignes
    ci = df[df["ifm"].notna()]
    r_ifm = stats.resume(ci, "ifm", "nb_feux", n=args.classes)
    t_ifm = stats.taux_par_classe(ci, "ifm", "nb_feux", n=args.classes)
    r_mdf_ci = stats.resume(ci, "kpi", "nb_feux", discret=True)
    lignes_ci = f"{len(ci):,}".replace(",", " ")
    a.note(f"Comparaison sur les mêmes commune-jours ({lignes_ci} lignes) : rho MDF "
           f"{r_mdf_ci['rho_spearman']} contre rho IFM {r_ifm['rho_spearman']} ; rapport classe extrême "
           f"MDF {r_mdf_ci['rapport_classe_extreme']} ({r_mdf_ci['classes']} niveaux) contre IFM "
           f"{r_ifm['rapport_classe_extreme']} ({r_ifm['classes']} quintiles). Les rapports ne portent pas "
           "sur le même nombre de classes ; information pour le choix du KPI de pilotage, sans effet "
           "sur le verdict.")
    a.note("IFM approché depuis SIM2 sur la maille dominante de la commune, pas l'IFM officiel.")

    # graphiques
    fig, _ = graphiques.taux_par_classe(t, f"Feux par commune-jour selon le {libelle}", libelle,
                                        "Feux par commune-jour")
    a.graphique(fig, "taux_par_classe", f"Feux par commune-jour selon le {libelle}")

    fig, ax = graphiques.figure(f"Feux par commune-jour selon le {libelle}, par département",
                                f"{libelle}", "Feux par commune-jour")
    niveaux = sorted(df["kpi"].unique())
    deps = sorted(df["num_dep"].unique())
    larg = 0.8 / len(deps)
    for i, d in enumerate(deps):
        td = stats.taux_par_classe(df[df["num_dep"] == d], "kpi", "nb_feux", discret=True).set_index("classe")
        x = [n + (i - (len(deps) - 1) / 2) * larg for n in niveaux]
        ax.bar(x, [td["taux"].get(n, float("nan")) for n in niveaux], width=larg, label=d,
               color=graphiques.COULEURS["departements"].get(str(d)))
        for xi, n in zip(x, niveaux):
            if n in td.index:
                ax.annotate(f"n={int(td.loc[n, 'lignes']):,}".replace(",", " "), (xi, td.loc[n, "taux"]),
                            ha="center", va="bottom", fontsize=6, rotation=90)
    ax.set_xticks(niveaux)
    ax.legend(title="département", frameon=False)
    a.graphique(fig, "taux_par_niveau_departement", f"Taux de feux par {libelle}, département par département")

    fig, _ = graphiques.taux_par_classe(t_ifm, "Mêmes jours : feux par commune-jour selon l'IFM (quintiles)",
                                        "IFM (SIM2)", "Feux par commune-jour")
    a.graphique(fig, "comparaison_ifm_memes_jours", "Comparaison : taux de feux par quintile d'IFM, mêmes commune-jours")

    a.tableau(t, "taux_par_niveau")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(stats.taux_par_classe(dj, "kpi", "nb_feux", exposition="communes", discret=True),
              "taux_par_niveau_departement_jour")
    a.tableau(t_ifm, "comparaison_ifm_taux_par_quintile")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"monotonie_dep_{d}": v for d, v in g["monotonie"].items()})
    a.chiffres(r_dj, prefixe="depjour_")
    a.chiffres({"rho_mdf_memes_jours": r_mdf_ci["rho_spearman"]})
    a.chiffres(r_ifm, prefixe="ifm_")
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
