"""Bilan simple de l'IFM saison par saison : niveau de l'indice et départs de feu.

    python -m analyses_kpi.fwi.scripts.bilan_saisons --annees 2024 2025 \\
        --question "L'IFM du jour est-il lié aux départs de feu en 2024 et 2025 ?"

Même cible et mêmes tests que ifm_feux.py (commune × jour, quintiles de l'IFM sur la
période étudiée, critère durci du README § 3), avec des graphiques factuels pensés
pour la présentation :
    1. feux pour 1 000 communes-jours par quintile d'IFM (graphique obligatoire) ;
    2. IFM des commune-jours avec feu et sans feu, saison par saison ;
    3. mois par mois : IFM moyen, puis nombre de feux (deux panneaux, un seul axe chacun) ;
    4. chronologie : IFM moyen du jour et jours de feu, saison par saison.
"""
from __future__ import annotations

import matplotlib.dates as mdates
import numpy as np
import pandas as pd

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "fwi"
RAPPORT_DEP_MIN, MONOTONIE_DEP_MIN = 3.0, 1.0   # README § 3, fixés avant l'analyse
SAISONS = ["#9CA3AF", graphiques.COULEURS["principal"], graphiques.COULEURS["secondaire"]]
POUR = 1000
MOIS = {6: "juin", 7: "juil.", 8: "août", 9: "sept."}


def etiqueter(ax, barres, fmt):
    for b in barres:
        h = b.get_height()
        if h == h and h > 0:
            ax.annotate(fmt(h), (b.get_x() + b.get_width() / 2, h), ha="center", va="bottom",
                        fontsize=8, color=graphiques.COULEURS["secondaire"])


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--annees", nargs=2, type=int, default=None, metavar=("DEBUT", "FIN"),
                   help="Saisons étudiées (défaut : toute la période)")
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut="bilan-ifm"
                      + (f"-{args.annees[0]}-{args.annees[1]}" if args.annees else ""))
    a0, a1 = args.annees or (None, None)
    df = donnees.feux_commune_jour(args.deps, annee_debut=a0, annee_fin=a1)
    manquant = int(df["ifm"].isna().sum())
    df = df[df["ifm"].notna()].copy()
    df["date"] = pd.to_datetime(df["date"])
    saisons = sorted(df["saison"].unique())
    deps = sorted(df["num_dep"].unique())
    a.note(f"IFM approché (formules canadiennes sur SIM2, maille 8 km), pas l'IFM officiel EWDS/EFFIS ; "
           f"saisons {', '.join(map(str, saisons))}, juin à septembre. Quintiles calculés sur ces seules saisons : "
           "leurs bornes ne valent pas seuils officiels.")
    if manquant:
        a.note(f"{manquant:,} commune-jours sans IFM, écartés.".replace(",", " "))
    a.note("IFM calculé sur la météo observée du jour, alors que la MDF est une prévision de la veille : "
           "comparaison favorable à l'IFM.")
    a.note("Jours successifs corrélés : la p-value par permutation est optimiste ; le verdict s'appuie "
           "sur la stabilité par département et par saison.")

    # ------------------------------------------------------------ tests communs + critère durci
    df["classe_kpi"] = stats.classes(df["ifm"], n=args.classes)
    r = stats.resume(df, "ifm", "nb_feux", n=args.classes)
    g = stats.par_groupe(df, "num_dep", "ifm", "nb_feux", n=args.classes)
    s = stats.par_groupe(df, "saison", "ifm", "nb_feux", n=args.classes)
    verdict, raisons = criteres.verdict_propose(r, g)
    ok_dep = (g["rapport_classe_extreme"] >= RAPPORT_DEP_MIN) & (g["monotonie"] >= MONOTONIE_DEP_MIN)
    raisons.append("critère durci (rapport ≥ 3 et monotonie = 1) tenu dans "
                   + ", ".join(f"{d} {'oui' if v else 'non'}" for d, v in ok_dep.items()))
    if verdict == "retenu" and not ok_dep.all():
        verdict = "à creuser"
        raisons.append("critère durci non tenu dans chaque département : plafonné à « à creuser »")
    t = stats.taux_par_classe(df, "ifm", "nb_feux", n=args.classes)

    # ------------------------------------------------------------ graphiques
    # 1. obligatoire
    tt = t.assign(taux=t["taux"] * POUR)
    fig, ax = graphiques.taux_par_classe(tt, "Feux pour 1 000 communes-jours selon l'IFM du jour",
                                         "IFM", "Feux pour 1 000 communes-jours")
    ax.set_xticks(range(len(t)), [f"IFM {graphiques.nombre(lo) if lo >= 0.01 else 0} à {graphiques.nombre(hi)}\n{int(f)} feux"
                                  for lo, hi, f in zip(t["kpi_min"], t["kpi_max"], t["feux"])])
    ax.set_xlabel("IFM du jour, en 5 classes contenant chacune 20 % des commune-jours")
    for b in ax.patches:
        ax.annotate(graphiques.nombre(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height() / 2),
                    ha="center", va="center", fontsize=11, fontweight="bold", color="white")
    a.graphique(fig, "taux_par_classe",
                "Feux pour 1 000 communes-jours par quintile d'IFM (étiquette du haut : part des feux)")

    # 2. IFM des jours avec feu / sans feu
    fig, ax = graphiques.figure("IFM du jour dans la commune : jours avec feu et jours sans feu",
                                None, "IFM du jour")
    boites, pos, etiq, med = [], [], [], []
    for i, sa in enumerate(saisons):
        d = df[df["saison"] == sa]
        for k, (nom, m) in enumerate((("sans feu", d["nb_feux"] == 0), ("avec feu", d["nb_feux"] > 0))):
            boites.append(d.loc[m, "ifm"].to_numpy())
            pos.append(i * 3 + k)
            etiq.append(f"{sa}\n{nom}\n({int(m.sum()):,} c.-j.)".replace(",", " "))
    bp = ax.boxplot(boites, positions=pos, widths=0.7, whis=(10, 90), showfliers=False, patch_artist=True,
                    medianprops={"color": "white", "lw": 2})
    for k, b in enumerate(bp["boxes"]):
        b.set(facecolor=graphiques.COULEURS["principal"] if k % 2 else graphiques.COULEURS["neutre"], edgecolor="none")
    for x, v in zip(pos, boites):
        m = float(np.median(v))
        ax.annotate(f"médiane {graphiques.nombre(m)}", (x + 0.4, m), va="center", fontsize=8,
                    color=graphiques.COULEURS["secondaire"])
    ax.set_xticks(pos, etiq, fontsize=8)
    a.graphique(fig, "ifm_jours_avec_sans_feu",
                "IFM des commune-jours avec et sans feu (boîte : moitié centrale ; moustaches : 10e-90e centile)")

    # 3. mois par mois, deux panneaux
    df["m"] = df["date"].dt.month
    par_mois = df.groupby(["saison", "m"]).agg(ifm=("ifm", "mean"), feux=("nb_feux", "sum")).reset_index()
    fig, axes = graphiques.plt.subplots(1, 2, figsize=graphiques.TAILLE)
    mois = sorted(par_mois["m"].unique())
    larg = 0.8 / len(saisons)
    for ax, col, titre, fmt in ((axes[0], "ifm", "IFM moyen", lambda v: graphiques.nombre(v)),
                                (axes[1], "feux", "Départs de feu", lambda v: f"{v:.0f}")):
        for i, sa in enumerate(saisons):
            v = par_mois[par_mois["saison"] == sa].set_index("m").reindex(mois)[col]
            b = ax.bar(np.arange(len(mois)) + (i - (len(saisons) - 1) / 2) * larg, v, larg,
                       color=SAISONS[i % len(SAISONS)], label=str(sa))
            etiqueter(ax, b, fmt)
        ax.set_xticks(np.arange(len(mois)), [MOIS.get(x, x) for x in mois])
        ax.set_title(titre, loc="left", fontsize=11, fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
    axes[0].legend(title="saison", frameon=False)
    fig.suptitle("Mois par mois : IFM moyen et départs de feu", x=0.01, ha="left", fontsize=12, fontweight="bold")
    a.graphique(fig, "mois_par_mois", "IFM moyen des communes et nombre de départs de feu, mois par mois")

    # 4. chronologie
    jour = df.groupby(["saison", "date"]).agg(ifm=("ifm", "mean"), feux=("nb_feux", "sum")).reset_index()
    fig, axes = graphiques.plt.subplots(len(saisons), 1, figsize=(graphiques.TAILLE[0], 2.4 * len(saisons) + 0.8),
                                        sharey=True, squeeze=False)
    for ax, sa in zip(axes[:, 0], saisons):
        d = jour[jour["saison"] == sa]
        ax.plot(d["date"], d["ifm"], color=graphiques.COULEURS["secondaire"], lw=1.6, label="IFM moyen du jour")
        f = d[d["feux"] > 0]
        ax.scatter(f["date"], f["ifm"], s=14 + 12 * f["feux"], color=graphiques.COULEURS["principal"],
                   edgecolor="white", linewidth=.6, zorder=3, label="jour avec feu (taille = nombre)")
        debuts = [x for x in d["date"] if x.day == 1]
        ax.set_xticks(mdates.date2num(debuts), [f"1er {MOIS.get(x.month, x.month)}" for x in debuts])
        ax.set_title(f"Saison {sa} : {int(d['feux'].sum())} feux sur {int((d['feux'] > 0).sum())} jours",
                     loc="left", fontsize=10, fontweight="bold")
        ax.set_ylabel("IFM moyen")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
    axes[0, 0].legend(loc="lower right", bbox_to_anchor=(1, 1.02), ncol=2, frameon=False, fontsize=8)
    fig.suptitle("Chronologie : IFM moyen du jour et jours de feu", x=0.01, ha="left", fontsize=12, fontweight="bold")
    a.graphique(fig, "chronologie_ifm_feux", "IFM moyen des communes chaque jour ; points = jours avec au moins un feu")

    # ------------------------------------------------------------ tableaux et chiffres
    a.tableau(t, "taux_par_classe")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(s.reset_index(), "resume_par_saison")
    a.tableau(par_mois.rename(columns={"m": "mois"}), "ifm_feux_par_mois")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rapport_dep_{d}": v for d, v in g["rapport_classe_extreme"].items()})
    a.chiffres({f"monotonie_dep_{d}": v for d, v in g["monotonie"].items()})
    a.chiffres({f"rapport_saison_{x}": v for x, v in s["rapport_classe_extreme"].items()})
    a.chiffres({f"monotonie_saison_{x}": v for x, v in s["monotonie"].items()})
    a.chiffres({f"feux_pour_1000_classe_{int(c)}": round(v * POUR, 2) for c, v in zip(t["classe"], t["taux"])})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
