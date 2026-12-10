"""Interface forêt-habitation (zonage OLD) et départs de feu, par commune, comparée au boisement.

    python -m analyses_kpi.interface_foret_habitation.scripts.old_feux \\
        --question "Les communes à forte surface soumise au débroussaillement ont-elles plus de feux ?"

    python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --cible nb_involontaires_particulier
    python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --annees 2024 2025

`--annees DEBUT FIN` limite l'analyse à ces saisons et ajoute trois graphiques : courbe mensuelle
des départs de feu selon le niveau d'interface, la même par département, et une carte.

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

import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PathCollection
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.path import Path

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
    p.add_argument("--annees", nargs=2, type=int, default=None, metavar=("DEBUT", "FIN"),
                   help="limiter aux saisons DEBUT à FIN et tracer les courbes mensuelles et la carte")
    args = p.parse_args(argv)
    sujet = args.mesure.replace("_", "-") + ("" if args.cible == "nb_feux" else "-involontaires")
    if args.annees:
        sujet += f"-{args.annees[0]}-{args.annees[1]}"
    if args.annees:  # pas de ligne de traçabilité en bas des images ; la fiche garde ces informations
        graphiques.pied_de_page = lambda fig, texte: fig.tight_layout()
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
    if args.annees:
        saisons = saisons[saisons["saison"].between(*args.annees)]
        if saisons.empty:
            raise SystemExit("Aucune saison publiée sur cette période.")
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

    if args.annees:
        graphiques_periode(a, f, args)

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


NIVEAUX = {1: "interface faible", 2: "interface moyenne", 3: "interface forte"}
TEINTES = {1: "#F2A900", 2: "#E8520E", 3: "#8B0F0F"}  # flamme, braise, brasier : du clair au foncé
NOMS_DEPS = {"33": "Gironde", "40": "Landes", "47": "Lot-et-Garonne"}
MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin",
        "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def graphiques_periode(a, f, args):
    """Courbes mensuelles et carte sur la période --annees. Les communes sont réparties
    en trois groupes d'effectifs égaux selon le KPI (--mesure)."""
    a0, a1 = args.annees
    libelle = MESURES[args.mesure][0]
    f = f[f["kpi"].notna()].copy()
    # trois groupes d'effectifs égaux, 1 = KPI le plus faible
    f["niveau"] = pd.qcut(f["kpi"].rank(method="first"), q=3, labels=False) + 1
    feux = donnees.feux(args.deps, saison_seulement=False, annee_debut=a0, annee_fin=a1)
    if args.cible != "nb_feux":
        a.note("Les courbes et la carte montrent tous les feux, quelle que soit la cible choisie.")
    total = len(feux)
    feux = feux.merge(f[["code_insee", "niveau"]], on="code_insee", how="inner")
    a.note(f"Courbes et carte {a0}-{a1} : tous les mois (les chiffres du verdict portent sur juin à "
           f"septembre) ; {len(feux)} feux sur {total} rattachés à une commune.")
    a.note(f"Sur {a1 - a0 + 1} saisons seulement, les effectifs sont faibles : à lire avec prudence.")
    feux["mois"] = pd.to_datetime(feux["date"]).dt.to_period("M")
    mois = pd.period_range(f"{a0}-01", f"{a1}-12", freq="M")
    x = range(len(mois))
    etiquettes = [f"{MOIS[m.month - 1]}\n{m.year}" if m.month == 1 else MOIS[m.month - 1] for m in mois]

    def courbes(ax, d):
        t = (d.groupby(["mois", "niveau"]).size().unstack(fill_value=0)
              .reindex(index=mois, columns=list(NIVEAUX), fill_value=0))
        for i, m in enumerate(mois):
            if m.month == 6:  # saison des feux : juin à septembre
                ax.axvspan(i - 0.5, i + 3.5, color="#FBEFE3", zorder=0)
        for n, nom in NIVEAUX.items():
            nb = int((f["niveau"] == n).sum())
            ax.plot(x, t[n], color=TEINTES[n], linewidth=2, marker="o", markersize=3,
                    label=f"{nom} ({nb} communes) : {int(t[n].sum())} feux")
        ax.set_xticks([i for i, m in enumerate(mois) if m.month in (1, 4, 7, 10)])
        ax.set_xticklabels([etiquettes[i] for i, m in enumerate(mois) if m.month in (1, 4, 7, 10)])
        return t

    seul = f.num_dep.unique()
    zone = f" en {NOMS_DEPS.get(seul[0], seul[0])}" if len(seul) == 1 else ""
    fig, ax = graphiques.figure(f"Départs de feu par mois selon l'interface forêt-habitat{zone}, {a0}-{a1}",
                                None, "Départs de feu dans le mois")
    t = courbes(ax, feux)
    ax.set_xlabel(f"Saison {a0} - {a1}")
    ax.legend(frameon=False, fontsize=8)
    a.graphique(fig, "courbe_mensuelle", f"Départs de feu par mois selon le niveau d'interface, {a0}-{a1}")
    t.columns = [NIVEAUX[c] for c in t.columns]
    a.tableau(t.rename_axis("mois").reset_index(), "feux_par_mois_et_niveau")

    deps = sorted(f["num_dep"].unique())
    if len(deps) > 1:
        fig, axes = plt.subplots(len(deps), 1, figsize=(9, 3 * len(deps)), sharex=True)
        for ax, dep in zip(axes, deps):
            d = feux[feux["num_dep"] == dep]
            courbes(ax, d)
            parts = ", ".join(f"{int(((d['niveau'] == n).sum()))} {NIVEAUX[n].split()[1]}" for n in NIVEAUX)
            ax.set_title(f"{NOMS_DEPS.get(dep, dep)} : {len(d)} feux (par interface : {parts})", loc="left",
                         fontsize=10, fontweight="bold")
            ax.spines[["top", "right"]].set_visible(False)
            ax.grid(axis="y", alpha=0.3)
            ax.set_ylabel("Départs de feu")
        axes[-1].set_xlabel(f"Saison {a0} - {a1}")
        poignees, noms = axes[0].get_legend_handles_labels()
        axes[0].legend(poignees, [n.split(" (")[0] for n in noms], frameon=False, fontsize=8)
        a.graphique(fig, "courbe_mensuelle_par_departement",
                    f"Les mêmes courbes dans chaque département, {a0}-{a1}")

    carte(a, f, feux, args, libelle)
    top_communes(a, f, feux, args)


def top_communes(a, f, feux, args, n=10):
    """Les communes avec le plus de départs de feu, colorées selon leur niveau d'interface."""
    a0, a1 = args.annees
    deps = f["num_dep"].unique()
    zone = f" en {NOMS_DEPS.get(deps[0], deps[0])}" if len(deps) == 1 else ""
    nb = feux.groupby("code_insee").size().rename("feux")
    t = (f[["code_insee", "nom", "niveau", "kpi"]].merge(nb, on="code_insee")
           .sort_values(["feux", "nom"], ascending=[False, True]))
    seuil = t["feux"].iloc[min(n, len(t)) - 1]
    top = t[t["feux"] >= seuil].iloc[::-1]  # les ex aequo de la dernière place sont gardés
    fig, ax = plt.subplots(figsize=(10, max(5.5, 0.45 * len(top) + 1.5)))
    barres = ax.barh(top["nom"], top["feux"], color=[TEINTES[v] for v in top["niveau"]])
    ax.bar_label(barres, labels=[f"{v} feux" for v in top["feux"]], padding=4, fontsize=10,
                 fontweight="bold")
    ax.set_xlim(0, top["feux"].max() * 1.15)
    ax.set_xlabel(f"Départs de feu, saison {a0} - {a1}")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x", alpha=0.3)
    ax.legend(handles=[Patch(color=TEINTES[k], label=NIVEAUX[k].capitalize()) for k in sorted(NIVEAUX, reverse=True)],
              frameon=False, loc="lower right", fontsize=9)
    fig.suptitle(f"Les communes les plus touchées{zone}, {a0}-{a1}", x=0.01, ha="left", fontsize=13,
                 fontweight="bold")
    a.graphique(fig, "top_communes", f"Communes avec le plus de départs de feu, {a0}-{a1}")
    a.tableau(top.iloc[::-1][["nom", "feux", "niveau", "kpi"]]
                 .rename(columns={"kpi": "part_a_debroussailler"}), "top_communes")


def _traces(geojsons):
    """Contours GeoJSON → tracés matplotlib, trous compris (anneaux intérieurs en sens inverse)."""
    traces = []
    for texte in geojsons:
        g = json.loads(texte)
        polys = {"Polygon": lambda: [g["coordinates"]],
                 "MultiPolygon": lambda: g["coordinates"]}.get(g["type"], lambda: [])()
        sommets, codes = [], []
        for poly in polys:
            for i, anneau in enumerate(poly):
                if len(anneau) < 4:
                    continue
                xy = np.asarray(anneau, dtype=float)[:, :2]
                x, y = xy[:, 0] - xy[0, 0], xy[:, 1] - xy[0, 1]
                direct = np.dot(x[:-1], y[1:]) - np.dot(x[1:], y[:-1]) > 0
                if direct != (i == 0):
                    xy = xy[::-1]
                sommets.extend(xy)
                codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
        if sommets:
            traces.append(Path(sommets, codes))
    return traces


def carte(a, f, feux, args, libelle):
    """Trois couches : forêts et landes (BD Forêt), interface (zonage de débroussaillement
    hors forêt, visible autour d'elle) et départs de feu de la période (un cercle par commune)."""
    a0, a1 = args.annees
    deps = sorted(f["num_dep"].unique())
    donnees.exiger("dim_commune", "silver_foret", "silver_zone_old")
    communes = donnees.requete("""
        SELECT code_insee, num_dep, ST_AsGeoJSON(ST_Simplify(contour, 150)) AS contour,
               ST_X(point_interieur) AS x, ST_Y(point_interieur) AS y
        FROM dim_commune
        WHERE courante AND commune_sk <> -1 AND list_contains($deps, num_dep)""", deps=deps)
    departements = donnees.requete("""
        SELECT num_dep, ST_AsGeoJSON(ST_Simplify(ST_Union_Agg(contour), 200)) AS contour
        FROM dim_commune
        WHERE courante AND commune_sk <> -1 AND list_contains($deps, num_dep)
        GROUP BY num_dep""", deps=deps)
    interface = donnees.requete("""
        SELECT ST_AsGeoJSON(ST_Simplify(geom, 60)) AS contour
        FROM silver_zone_old WHERE list_contains($deps, num_dep)""", deps=deps)
    # petites parcelles (< 2 ha) invisibles à cette échelle : écartées pour alléger le dessin
    foret = donnees.requete("""
        SELECT ST_AsGeoJSON(ST_Simplify(geom, 60)) AS contour
        FROM silver_foret
        WHERE list_contains($deps, num_dep) AND surface_m2 >= 20000
          AND tfv_g11 <> 'Formation herbacée'""", deps=deps)

    couleurs = {"autre": "#EFECE4", "interface": "#F6BD45", "foret": "#3F6B3A", "feu": "#D7191C"}
    fig, ax = plt.subplots(figsize=(10, 11.5))
    for couche, couleur in ((communes, couleurs["autre"]), (interface, couleurs["interface"]),
                            (foret, couleurs["foret"])):
        ax.add_collection(PathCollection(_traces(couche["contour"]), facecolors=couleur,
                                         edgecolors="none", transform=ax.transData))
    ax.add_collection(PathCollection(_traces(departements["contour"]), facecolors="none",
                                     edgecolors="#374151", linewidths=0.9, transform=ax.transData))
    nb = feux.groupby("code_insee").size().rename("feux")
    pts = communes.merge(nb, on="code_insee")
    ax.scatter(pts["x"], pts["y"], s=pts["feux"] * 16, color=couleurs["feu"], alpha=0.95,
               edgecolor="white", linewidth=0.9, zorder=3)
    ax.update_datalim([(communes["x"].min() - 15000, communes["y"].min() - 15000),
                       (communes["x"].max() + 15000, communes["y"].max() + 15000)])
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.axis("off")
    zone = f" en {NOMS_DEPS.get(deps[0], deps[0])}" if len(deps) == 1 else ""
    ax.set_title(f"Forêts, interface et départs de feu{zone}, {a0}-{a1}",
                 loc="left", fontsize=12, fontweight="bold")
    for dep, d in communes.groupby("num_dep"):
        nom = f"{NOMS_DEPS.get(dep, dep)}\n{int((feux['num_dep'] == dep).sum())} feux"
        position = {"33": (0.07, 0.86), "40": (0.03, 0.30), "47": (0.78, 0.60)}.get(dep)
        if position and len(deps) > 1:
            ax.text(*position, nom, transform=ax.transAxes, fontsize=10, fontweight="bold",
                    color="#374151")
    cles = [Patch(facecolor=couleurs["foret"], label="Forêts et landes"),
            Patch(facecolor=couleurs["interface"], label="Interface : à moins de 200 m\nde la forêt (débroussaillement)"),
            Patch(facecolor=couleurs["autre"], edgecolor="#6B7280", linewidth=0.6, label="Reste du territoire")]
    cles += [Line2D([], [], marker="o", linestyle="", color=couleurs["feu"], markeredgecolor="white",
                    markersize=(k * 16) ** 0.5, label=f"{k} feu" + ("x" if k > 1 else "") + " dans la commune")
             for k in (1, 5, 10)]
    ax.legend(handles=cles, loc="upper left", bbox_to_anchor=(0.66, 0.24) if len(deps) > 1 else (0.68, 0.96), frameon=False,
              fontsize=8.5, labelspacing=1.1)
    a.graphique(fig, "carte_interface_feux",
                f"Carte : forêts, interface et départs de feu, {a0}-{a1}")


if __name__ == "__main__":
    main()
