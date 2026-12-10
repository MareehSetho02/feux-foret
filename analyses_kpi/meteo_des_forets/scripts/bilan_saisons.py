"""Bilan simple de la Météo des forêts saison par saison : jours par niveau et feux.

    python -m analyses_kpi.meteo_des_forets.scripts.bilan_saisons --annees 2024 2025 \\
        --question "Le niveau MDF J1 est-il lié aux départs de feu en 2024 et 2025 ?"

    # niveau publié l'avant-veille, Gironde seule
    python -m analyses_kpi.meteo_des_forets.scripts.bilan_saisons --echeance J2 --deps 33

Même cible et mêmes tests que niveau_feux.py (commune × jour, une classe par niveau,
critères communs), avec des graphiques factuels pensés pour la présentation :
    1. feux pour 1 000 communes-jours par niveau (graphique obligatoire) ;
    2. part des jours et part des feux à chaque niveau ;
    3. nombre de jours à chaque niveau, saison par saison ;
    4. calendrier : niveau de chaque département chaque jour, et les feux du jour.
Critère propre (README § 3) : l'IFM des mêmes commune-jours sert de comparaison, sans
effet sur le verdict.
"""
from __future__ import annotations

import matplotlib.dates as mdates
import numpy as np
import pandas as pd
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch

from analyses_kpi._commun import criteres, donnees, fiche, graphiques, stats

KPI = "meteo_des_forets"
NIVEAUX = {1: "#FDD9B5", 2: "#F08A3E", 3: "#A63A0A", 4: "#4A1503"}   # clair → foncé
SAISONS = ["#9CA3AF", graphiques.COULEURS["principal"], graphiques.COULEURS["secondaire"]]
POUR = 1000   # taux affichés pour 1 000 communes-jours
MOIS = {6: "juin", 7: "juil.", 8: "août", 9: "sept."}
NOMS_DEPS = {"33": "Gironde", "40": "Landes", "47": "Lot-et-Garonne"}


def etiqueter(ax, barres, fmt):
    for b in barres:
        h = b.get_height()
        if h == h and h > 0:
            ax.annotate(fmt(h), (b.get_x() + b.get_width() / 2, h), ha="center", va="bottom",
                        fontsize=8, color=graphiques.COULEURS["secondaire"])


def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--echeance", default="J1", choices=("J1", "J2"),
                   help="Niveau publié la veille (J1, défaut) ou l'avant-veille (J2)")
    p.add_argument("--annees", nargs=2, type=int, default=None, metavar=("DEBUT", "FIN"),
                   help="Saisons étudiées (défaut : toutes celles où MDF et BDIFF coexistent)")
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut=f"bilan-{args.echeance.lower()}"
                      + (f"-{args.annees[0]}-{args.annees[1]}" if args.annees else ""))
    col = f"niveau_mdf_{args.echeance.lower()}"
    libelle = f"niveau MDF {args.echeance}"

    a0, a1 = args.annees or (None, None)
    j = donnees.feux_commune_jour(args.deps, annee_debut=a0, annee_fin=a1)
    df = j[j["mdf_publie"].fillna(False) & j[col].notna()].copy()
    if df.empty:
        raise SystemExit("Aucun jour où la MDF est publiée et la BDIFF disponible sur ces saisons.")
    df["kpi"] = df[col].astype(int)
    df["date"] = pd.to_datetime(df["date"])
    saisons = sorted(df["saison"].unique())
    deps = sorted(df["num_dep"].unique())
    hors = int(j.loc[~j.index.isin(df.index), "nb_feux"].sum())
    jj = df["date"].dt.strftime("%m-%d")
    a.note(f"Saisons étudiées : {', '.join(map(str, saisons))} (du {jj.min()[3:]}/{jj.min()[:2]} au "
           f"{jj.max()[3:]}/{jj.max()[:2]}, jours où la MDF est publiée). {hors} feu(x) "
           "tombé(s) un jour sans niveau publié (début de saison) sont hors analyse.")
    a.note("Deux saisons seulement, dont une calme (README § 4) : verdict « retenu » impossible sans réserve.")
    a.note("Niveau départemental : toutes les communes d'un département ont le même niveau le même jour ; "
           "la p-value au grain commune × jour surestime l'indépendance (voir niveau_feux.py, grain "
           "département × jour).")

    # ------------------------------------------------------------ tests communs
    r = stats.resume(df, "kpi", "nb_feux", discret=True)
    g = stats.par_groupe(df, "num_dep", "kpi", "nb_feux", discret=True)
    s = stats.par_groupe(df, "saison", "kpi", "nb_feux", discret=True)
    verdict, raisons = criteres.verdict_propose(r, g)
    t = stats.taux_par_classe(df, "kpi", "nb_feux", discret=True)
    t["part_jours"] = t["lignes"] / t["lignes"].sum()

    ci = df[df["ifm"].notna()]
    r_ifm = stats.resume(ci, "ifm", "nb_feux", n=args.classes)
    a.note(f"Comparaison sur les mêmes commune-jours : rho MDF {r['rho_spearman']} contre rho IFM "
           f"{r_ifm['rho_spearman']} ; rapport classe extrême MDF {r['rapport_classe_extreme']} "
           f"({r['classes']} niveaux) contre IFM {r_ifm['rapport_classe_extreme']} ({r_ifm['classes']} "
           "quintiles). Nombres de classes différents : information, sans effet sur le verdict.")

    # ------------------------------------------------------------ graphiques
    # 1. obligatoire : taux par niveau
    tt = t.assign(taux=t["taux"] * POUR)
    fig, ax = graphiques.taux_par_classe(tt, f"Feux pour 1 000 communes-jours selon le {libelle}",
                                         libelle, "Feux pour 1 000 communes-jours")
    ax.set_xlabel(f"{libelle} (une barre par niveau publié)")
    ax.set_xticks(range(len(t)), [f"Niveau {int(n)}\n{int(f)} feux" for n, f in zip(t["classe"], t["feux"])])
    for b, n in zip(ax.patches, t["classe"]):
        b.set_color(NIVEAUX[int(n)])
        ax.annotate(graphiques.nombre(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height() / 2),
                    ha="center", va="center", fontsize=11, fontweight="bold",
                    color="white" if n >= 2 else graphiques.COULEURS["secondaire"])
    a.graphique(fig, "taux_par_classe",
                f"Feux pour 1 000 communes-jours selon le {libelle} (étiquette du haut : part des feux)")

    # 2. part des jours / part des feux
    fig, ax = graphiques.figure(f"À chaque {libelle} : part des jours et part des feux",
                                None, "Part du total (%)")
    x = np.arange(len(t))
    b1 = ax.bar(x - 0.2, 100 * t["part_jours"], 0.38, color=graphiques.COULEURS["neutre"], label="part des jours")
    b2 = ax.bar(x + 0.2, 100 * t["part_feux"], 0.38, color=graphiques.COULEURS["principal"], label="part des feux")
    etiqueter(ax, list(b1) + list(b2), lambda v: f"{v:.0f} %")
    ax.set_xticks(x, [f"Niveau {int(n)}" for n in t["classe"]])
    ax.legend(frameon=False)
    a.graphique(fig, "part_jours_part_feux",
                "Part des commune-jours et part des feux à chaque niveau : un niveau utile porte plus de feux que de jours")

    # 3. jours par niveau, saison par saison (département-jours)
    dj = df.groupby(["saison", "num_dep", "date"])["kpi"].first().reset_index()
    nj = dj.pivot_table(index="kpi", columns="saison", values="date", aggfunc="count").fillna(0)
    feux_s = df.groupby("saison")["nb_feux"].sum()
    fig, ax = graphiques.figure(f"Nombre de jours à chaque {libelle}, saison par saison",
                                None, f"Département-jours ({len(deps)} départements)")
    larg = 0.8 / len(saisons)
    for i, sa in enumerate(saisons):
        b = ax.bar(np.arange(len(nj)) + (i - (len(saisons) - 1) / 2) * larg, nj[sa], larg,
                   color=SAISONS[i % len(SAISONS)], label=f"{sa} ({int(feux_s[sa])} feux)")
        etiqueter(ax, b, lambda v: f"{v:.0f}")
    ax.set_xticks(np.arange(len(nj)), [f"Niveau {int(n)}" for n in nj.index])
    ax.legend(title="saison", frameon=False)
    a.graphique(fig, "jours_par_niveau_saison", f"Département-jours à chaque {libelle}, saison par saison")

    # 4. calendrier : une ligne par département, couleur = niveau, point = feux du jour
    fd = df.groupby(["saison", "num_dep", "date"]).agg(kpi=("kpi", "first"), feux=("nb_feux", "sum")).reset_index()
    fig, axes = graphiques.plt.subplots(len(saisons), 1, figsize=(graphiques.TAILLE[0], 1.2 + 1.1 * len(saisons) * len(deps) / 2),
                                        squeeze=False)
    cmap = ListedColormap([NIVEAUX[n] for n in range(1, 5)])
    for ax, sa in zip(axes[:, 0], saisons):
        d = fd[fd["saison"] == sa]
        jours = pd.date_range(d["date"].min(), d["date"].max())
        grille = (d.pivot(index="num_dep", columns="date", values="kpi").reindex(index=deps, columns=jours))
        ax.imshow(grille.to_numpy(float), aspect="auto", cmap=cmap, vmin=0.5, vmax=4.5, interpolation="nearest",
                  extent=(mdates.date2num(jours[0]) - .5, mdates.date2num(jours[-1]) + .5, len(deps) - .5, -.5))
        f = d[d["feux"] > 0]
        ax.scatter(mdates.date2num(f["date"]), [deps.index(x) for x in f["num_dep"]], s=12 + 10 * f["feux"],
                   color=graphiques.COULEURS["secondaire"], edgecolor="white", linewidth=.6, zorder=3)
        ax.set_yticks(range(len(deps)), [NOMS_DEPS.get(x, x) for x in deps])
        for k in range(1, len(deps)):
            ax.axhline(k - .5, color="white", lw=3)
        debuts = [x for x in jours if x.day == 1] or [jours[0]]
        ax.set_xticks(mdates.date2num(debuts), [f"1er {MOIS.get(x.month, x.month)}" for x in debuts])
        ax.set_title(f"Saison {sa} : {int(d['feux'].sum())} feux", loc="left", fontsize=10, fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
    leg = [Patch(color=NIVEAUX[n], label=f"niveau {n}") for n in sorted(df["kpi"].unique())]
    leg.append(graphiques.plt.Line2D([], [], marker="o", ls="", color=graphiques.COULEURS["secondaire"],
                                     label="feux du jour (taille = nombre)"))
    fig.suptitle(f"Calendrier : {libelle} par département et départs de feu", x=0.01, ha="left",
                 fontsize=12, fontweight="bold")
    axes[0, 0].legend(handles=leg, loc="lower right", bbox_to_anchor=(1, 1.02), ncol=len(leg),
                      frameon=False, fontsize=8)
    a.graphique(fig, "calendrier_niveau_feux",
                "Calendrier : une ligne par département, couleur = niveau du jour, point = départs de feu")

    # ------------------------------------------------------------ tableaux et chiffres
    a.tableau(t, "taux_par_niveau")
    a.tableau(g.reset_index(), "resume_par_departement")
    a.tableau(s.reset_index(), "resume_par_saison")
    a.tableau(nj.reset_index().rename(columns={"kpi": "niveau"}), "jours_par_niveau_saison")
    a.chiffres(r)
    a.chiffres({f"rho_dep_{d}": v for d, v in g["rho_spearman"].items()})
    a.chiffres({f"rapport_dep_{d}": v for d, v in g["rapport_classe_extreme"].items()})
    a.chiffres({f"rho_saison_{x}": v for x, v in s["rho_spearman"].items()})
    a.chiffres({f"feux_pour_1000_niveau_{int(n)}": round(v * POUR, 2) for n, v in zip(t["classe"], t["taux"])})
    a.chiffres({"rho_ifm_memes_jours": r_ifm["rho_spearman"],
                "rapport_ifm_memes_jours": r_ifm["rapport_classe_extreme"]})
    a.conclure(verdict, raisons)


if __name__ == "__main__":
    main()
