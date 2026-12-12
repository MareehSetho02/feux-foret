"""Indice de risque de départ de feu par commune et par jour : régression logistique sur les 5 sous-KPI.

    python -m analyses_kpi.indice.scripts.regression_logistique \\
        --question "Lance la régression logistique sur la branche calcul"

Apprentissage 2006-2023, test tel quel sur 2024-2025 contre l'IFM seul et la Météo des forêts J1,
mêmes communes-jours et même part d'alertes. Validation glissante saison par saison. Seuil par
défaut : 10 % des communes-jours d'apprentissage en alerte, avec alternatives. Voir ../README.md.
"""
from __future__ import annotations

import math

import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from analyses_kpi._commun import donnees, fiche
from analyses_kpi._commun.graphiques import COULEURS, figure, nombre

KPI = "indice"
DONNEES = fiche.RACINE_KPI / KPI / "donnees"
LIVRABLES = fiche.RACINE_DEPOT / "livrables" / "presentation-finale" / "graphiques" / "indice"
GRAPHIQUES_LIVRABLES = ["courbe-feux-detectes-2024-2025", "meme-part-alertes-2024-2025",
                        "odds-ratios", "stabilite-par-saison", "seuils-2024-2025"]

VARIABLES = {  # nom → (libellé, unité de l'odds ratio)
    "voies": ("Voies à < 50 m de la forêt (routes + chemins)", "× 2 km"),
    "veg": ("Végétation combustible (forêt + landes)", "+ 10 pts de %"),
    "bat": ("Habitations à < 200 m de la forêt", "× 2 bâtiments"),
    "pop": ("Habitants", "× 2 habitants"),
    "ifm": ("IFM du jour", "× 2 (1 + IFM)"),
    "voies_x_veg": ("Interaction voies × végétation", "voir tableau"),
}
SPECS = {  # spécification → variables
    "IFM seul": ["ifm"],
    "5 sous-KPI": ["voies", "veg", "bat", "pop", "ifm"],
    "5 sous-KPI + interaction": ["voies", "veg", "bat", "pop", "ifm", "voies_x_veg"],
}
FINAL = "5 sous-KPI + interaction"
PARTS_SEUIL = {"5 %": 0.05, "10 % (défaut)": 0.10, "15 %": 0.15, "20 %": 0.20}
C_INDICE, C_IFM, C_MDF = COULEURS["principal"], "#1D4ED8", COULEURS["secondaire"]


# ----------------------------------------------------------------------------- données
def table_commune_jour(deps) -> pd.DataFrame:
    j = donnees.feux_commune_jour(deps, annee_debut=2006)
    donnees.exiger("int_foret_commune_bdforet", "gold_commune_combustible", "gold_commune_route",
                   "gold_commune_tourisme")
    f = donnees.requete("""
        SELECT b.code_insee,
               b.surface_foret_m2 / 1e4 AS foret_ha, b.surface_lande_m2 / 1e4 AS lande_ha,
               b.millesime AS edition_bdforet, c.surface_commune_ha,
               coalesce(r.km_routes_foret, 0) + coalesce(r.km_chemins_foret, 0) AS km_voies,
               t.population_2026 AS population
        FROM int_foret_commune_bdforet b
        JOIN gold_commune_combustible c USING (code_insee)
        LEFT JOIN gold_commune_route r USING (code_insee)
        LEFT JOIN gold_commune_tourisme t USING (code_insee)""")
    f["taux_veg"] = ((f["foret_ha"].fillna(0) + f["lande_ha"].fillna(0)) / f["surface_commune_ha"]).clip(0, 1)
    # Bâtiments d'habitation dans la zone OLD présents à chaque saison (année d'apparition ≤ saison).
    b = pd.read_csv(DONNEES / "batiments_interface.csv", dtype={"code_insee": str})
    b["annee_apparition"] = b["annee_apparition"].fillna(0)
    saisons = range(2006, int(j["saison"].max()) + 1)
    bat = pd.concat([b[b["annee_apparition"] <= s].groupby("code_insee", as_index=False)["nb_batiments"]
                     .sum().assign(saison=s) for s in saisons])
    d = (j.merge(f, on="code_insee", how="inner")
          .merge(bat, on=["code_insee", "saison"], how="left"))
    d["nb_batiments"] = d["nb_batiments"].fillna(0)
    d["feu"] = (d["nb_feux"] > 0).astype(int)
    d = d[d["ifm"].notna() & d["population"].notna()].reset_index(drop=True)
    return d


def variables(d: pd.DataFrame, centre: dict | None = None) -> tuple[pd.DataFrame, dict]:
    """Variables transformées et centrées (centre = moyennes d'apprentissage)."""
    x = pd.DataFrame({
        "voies": np.log2(1 + d["km_voies"]),
        "veg": d["taux_veg"] * 10,
        "bat": np.log2(1 + d["nb_batiments"]),
        "pop": np.log2(1 + d["population"]),
        "ifm": np.log2(1 + d["ifm"].clip(lower=0)),
    })
    centre = centre or x.mean().to_dict()
    x = x - pd.Series(centre)
    x["voies_x_veg"] = x["voies"] * x["veg"]
    return x, centre


# ----------------------------------------------------------------------------- modèle
def ajuster(X: np.ndarray, y: np.ndarray, iterations: int = 50):
    """Régression logistique non pénalisée par Newton-Raphson (IRLS).
    Renvoie (coefficients avec constante en tête, erreurs-types)."""
    A = np.column_stack([np.ones(len(X)), X])
    beta = np.zeros(A.shape[1])
    beta[0] = math.log(y.mean() / (1 - y.mean()))
    for _ in range(iterations):
        p = 1 / (1 + np.exp(-(A @ beta)))
        H = A.T @ (A * (p * (1 - p))[:, None])
        pas = np.linalg.solve(H, A.T @ (y - p))
        beta += pas
        if np.max(np.abs(pas)) < 1e-8:
            break
    p = 1 / (1 + np.exp(-(A @ beta)))
    H = A.T @ (A * (p * (1 - p))[:, None])
    return beta, np.sqrt(np.diag(np.linalg.inv(H)))


def predire(beta, X) -> np.ndarray:
    return 1 / (1 + np.exp(-(beta[0] + X @ beta[1:])))


# ----------------------------------------------------------------------------- métriques
def rappel_fa(alerte: np.ndarray, feu: np.ndarray, nb_feux: np.ndarray) -> dict:
    n_alerte = int(alerte.sum())
    return {
        "part_alerte": alerte.mean(),
        "rappel": nb_feux[alerte].sum() / nb_feux.sum(),
        "fausses_alertes": 1 - feu[alerte].sum() / n_alerte if n_alerte else float("nan"),
        "communes_jours_alerte": n_alerte,
        "feux_detectes": int(nb_feux[alerte].sum()),
    }


def top_part(score: np.ndarray, part: float) -> np.ndarray:
    """Alerte sur la part `part` des lignes de score le plus élevé (ex-aequo départagés par l'ordre)."""
    k = int(round(part * len(score)))
    alerte = np.zeros(len(score), bool)
    alerte[np.argsort(-score, kind="stable")[:k]] = True
    return alerte


def courbe(score: np.ndarray, nb_feux: np.ndarray, points: int = 400):
    ordre = np.argsort(-score, kind="stable")
    cum = np.cumsum(nb_feux[ordre]) / nb_feux.sum()
    idx = np.unique(np.linspace(0, len(score) - 1, points).astype(int))
    return np.r_[0, (idx + 1) / len(score)], np.r_[0, cum[idx]]


# ----------------------------------------------------------------------------- graphiques
def g_courbe(test, seuils_test):
    fig, ax = figure("Feux détectés selon la part des communes-jours en alerte (test 2024-2025)",
                     "Part des communes-jours en alerte", "Part des départs de feu détectés")
    for nom, col, c in [("Indice (5 sous-KPI + interaction)", "indice", C_INDICE),
                        ("IFM seul", "ifm", C_IFM)]:
        x, y = courbe(test[col].to_numpy(), test["nb_feux"].to_numpy())
        ax.plot(x, y, color=c, lw=2.4, label=nom)
    for niv, mk in [(2, "o"), (3, "s"), (4, "^")]:
        r = rappel_fa(test["niveau_mdf_j1"].to_numpy() >= niv, test["feu"].to_numpy(), test["nb_feux"].to_numpy())
        if r["communes_jours_alerte"] == 0:
            continue
        ax.plot(r["part_alerte"], r["rappel"], mk, color=C_MDF, ms=9,
                label=f"Météo des forêts J1 ≥ {niv} : {r['part_alerte']:.1%} en alerte, {r['rappel']:.0%} des feux")
    ax.plot([0, 1], [0, 1], ls="--", color=COULEURS["neutre"], lw=1, label="tirage au hasard")
    for nom, r in seuils_test.items():
        ax.plot(r["part_alerte"], r["rappel"], "D", color=C_INDICE, mfc="white", ms=7, zorder=5)
        ax.annotate(f"seuil {nom.split()[0]}", (r["part_alerte"], r["rappel"]), xytext=(8, -12),
                    textcoords="offset points", fontsize=8, color=C_INDICE)
    ax.xaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_xlim(0, 0.6)
    ax.set_ylim(0, 1.02)
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    return fig


def g_meme_part(comp: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.2))
    fig.suptitle("À part d'alertes égale, 2024-2025 : qui détecte le plus de feux ?",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    regles = ["Météo des forêts J1", "IFM seul", "Indice"]
    couleurs = [C_MDF, C_IFM, C_INDICE]
    for ax, (ref, g) in zip(axes, comp.groupby("reference", sort=False)):
        g = g.set_index("regle").loc[regles]
        barres = ax.bar(regles, g["rappel"], color=couleurs)
        for b_, r, fa in zip(barres, g["rappel"], g["fausses_alertes"]):
            ax.annotate(f"{r:.0%} des feux\nfausses alertes {fa:.2%}", (b_.get_x() + b_.get_width() / 2, r),
                        ha="center", va="bottom", fontsize=8)
        ax.set_title(f"Même part d'alertes que {ref} ({g['part_alerte'].iloc[0]:.1%})", loc="left", fontsize=10)
        ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
        ax.set_ylim(0, 1.1)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylabel("Part des départs de feu détectés")
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    return fig


def g_odds(orr: pd.DataFrame):
    o = orr[orr["variable"] != "constante"].iloc[::-1]
    fig, ax = figure("Odds ratios du modèle (apprentissage 2006-2023, IC à 95 %)",
                     "Odds ratio (échelle log) : > 1 = le risque monte", None)
    y = np.arange(len(o))
    ax.errorbar(o["odds_ratio"], y, xerr=[o["odds_ratio"] - o["ic95_bas"], o["ic95_haut"] - o["odds_ratio"]],
                fmt="o", color=C_INDICE, ms=7, capsize=4)
    ax.axvline(1, color=COULEURS["neutre"], ls="--")
    ax.set_xscale("log")
    ax.set_yticks(y, [f"{l}\n({u})" for l, u in zip(o["libelle"], o["unite"])], fontsize=8)
    for yy, v in zip(y, o["odds_ratio"]):
        ax.annotate(f"{v:.2f}".replace(".", ","), (v, yy), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9,
                    fontweight="bold")
    ax.set_xticks([0.9, 1, 1.25, 1.5, 2, 2.5], ["0,9", "1", "1,25", "1,5", "2", "2,5"])
    ax.xaxis.set_minor_formatter(mtick.NullFormatter())
    ax.grid(axis="x", alpha=0.3)
    return fig


def g_stabilite(glis: pd.DataFrame):
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(11, 7.5), sharex=True)
    fig.suptitle("Validation glissante : appris sur les saisons passées, testé sur la saison suivante",
                 x=0.01, ha="left", fontsize=13, fontweight="bold")
    s = glis["saison"].to_numpy()
    for spec, c, dx in [("IFM seul", C_IFM, -0.2), (FINAL, C_INDICE, 0.2)]:
        g = glis[glis["spec"] == spec]
        ax.bar(g["saison"] + dx, g["auc"], width=0.4, color=c, label=spec)
        ax2.bar(g["saison"] + dx, g["rappel_10"], width=0.4, color=c, label=spec)
    ax.set_ylim(0.5, 1)
    ax.set_ylabel("AUC")
    ax2.set_ylabel("Part des feux détectés\n(seuil 10 % fixé sur l'apprentissage)")
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    for a in (ax, ax2):
        a.spines[["top", "right"]].set_visible(False)
        a.grid(axis="y", alpha=0.3)
    ax.legend(frameon=False, fontsize=9, ncol=2, loc="upper left")
    g = glis[glis["spec"] == FINAL]
    for x_, n in zip(g["saison"], g["feux"]):
        ax2.annotate(f"{n} feux", (x_, 0), xytext=(0, -26), textcoords="offset points", ha="center",
                     fontsize=7, color=COULEURS["secondaire"])
    ax2.set_xticks(sorted(set(s)))
    ax2.tick_params(axis="x", labelsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    return fig


def g_seuils(seuils: pd.DataFrame):
    fig, ax = figure("Choix du seuil : feux détectés et charge, test 2024-2025",
                     "Seuil de l'indice (probabilité × 100), fixé sur 2006-2023", "Part")
    ax.plot(seuils["seuil_indice"], seuils["rappel"], "-o", color=C_INDICE, lw=2, label="part des feux détectés")
    ax.plot(seuils["seuil_indice"], seuils["part_alerte"], "-s", color=C_MDF, lw=2,
            label="part des communes-jours en alerte (charge)")
    for _, r in seuils.iterrows():
        ax.annotate(r["option"], (r["seuil_indice"], r["rappel"]), xytext=(4, 8), textcoords="offset points",
                    fontsize=8, color=C_INDICE)
    ax.yaxis.set_major_formatter(mtick.PercentFormatter(1, 0))
    ax.set_ylim(0, 1)
    ax.legend(frameon=False, fontsize=9)
    return fig


def g_deciles(test):
    t = test.assign(decile=pd.qcut(test["indice"].rank(method="first"), 10, labels=range(1, 11)))
    g = t.groupby("decile", observed=True).agg(observe=("feu", "mean"), predit=("indice", "mean"),
                                               feux=("nb_feux", "sum"), lignes=("feu", "size")).reset_index()
    g["observe"] *= 100
    g["part_feux"] = g["feux"] / g["feux"].sum()
    fig, ax = figure("Taux de communes-jours avec départ, par décile de l'indice (test 2024-2025)",
                     "Décile de l'indice (1 = risque le plus faible)", "Communes-jours avec départ (%)")
    x = np.arange(len(g))
    ax.bar(x, g["observe"], color=C_INDICE, label="observé")
    ax.plot(x, g["predit"], "o--", color=C_MDF, label="prédit (indice moyen)")
    for xx, v, p in zip(x, g["observe"], g["part_feux"]):
        ax.annotate(f"{p:.0%} des feux", (xx, v), ha="center", va="bottom", fontsize=8)
    ax.set_xticks(x, [f"D{d}" for d in g["decile"]])
    ax.legend(frameon=False, fontsize=9)
    return fig, g


# ----------------------------------------------------------------------------- analyse
def main(argv=None):
    p = fiche.parser(__doc__.splitlines()[0])
    p.add_argument("--fin-apprentissage", type=int, default=2023)
    p.add_argument("--debut-glissante", type=int, default=2010)
    args = p.parse_args(argv)
    a = fiche.Analyse(KPI, args, sujet_defaut="regression-logistique")
    fin = args.fin_apprentissage

    d = table_commune_jour(args.deps)
    app, test = d[d["saison"] <= fin].copy(), d[d["saison"] > fin].copy()
    Xa, centre = variables(app)
    Xt, _ = variables(test, centre)
    print(f"apprentissage {len(app):,} communes-jours ({app['nb_feux'].sum()} feux), "
          f"test {len(test):,} ({test['nb_feux'].sum()} feux)")

    # Saison : part des feux et des surfaces de juin à septembre.
    tous = donnees.feux(args.deps, saison_seulement=False, annee_debut=2006)
    js = tous["date"].dt.month.between(6, 9) if hasattr(tous["date"], "dt") else \
        pd.to_datetime(tous["date"]).dt.month.between(6, 9)
    part_feux_saison = js.mean()
    part_surface_saison = tous.loc[js, "surface_m2"].sum() / tous["surface_m2"].sum()

    # Modèles.
    modeles = {}
    for spec, cols in SPECS.items():
        modeles[spec] = ajuster(Xa[cols].to_numpy(), app["feu"].to_numpy())
    beta, se = modeles[FINAL]
    cols = SPECS[FINAL]
    app["indice"] = 100 * predire(beta, Xa[cols].to_numpy())
    test["indice"] = 100 * predire(beta, Xt[cols].to_numpy())
    b_ifm = modeles["IFM seul"][0]

    # Odds ratios.
    z = beta / se
    pval = [math.erfc(abs(v) / math.sqrt(2)) for v in z]
    orr = pd.DataFrame({
        "variable": ["constante", *cols],
        "libelle": ["Constante (commune moyenne, IFM moyen)", *[VARIABLES[c][0] for c in cols]],
        "unite": ["cote de base", *[VARIABLES[c][1] for c in cols]],
        "coefficient": beta, "erreur_type": se,
        "odds_ratio": np.exp(beta), "ic95_bas": np.exp(beta - 1.96 * se), "ic95_haut": np.exp(beta + 1.96 * se),
        "p_value": pval,
    })
    # Effet du doublement des voies selon la végétation (interaction).
    i_v, i_x = cols.index("voies") + 1, cols.index("voies_x_veg") + 1
    effet_voies = pd.DataFrame([{
        "taux_vegetation": tv, "odds_ratio_doublement_voies":
            math.exp(beta[i_v] + beta[i_x] * (tv * 10 - centre["veg"]))} for tv in (0.1, 0.3, 0.5, 0.7)])

    # Test 2024-2025 : mêmes communes-jours (MDF J1 publiée).
    tm = test[test["niveau_mdf_j1"].notna()].copy()
    feu, nbf = tm["feu"].to_numpy(), tm["nb_feux"].to_numpy()
    auc = {"Indice": roc_auc_score(feu, tm["indice"]), "IFM seul": roc_auc_score(feu, tm["ifm"]),
           "Météo des forêts J1": roc_auc_score(feu, tm["niveau_mdf_j1"])}
    lignes = []
    for niv in (2, 3):
        ref = tm["niveau_mdf_j1"].to_numpy() >= niv
        part = ref.mean()
        for regle, alerte in [("Météo des forêts J1", ref),
                              ("IFM seul", top_part(tm["ifm"].to_numpy(), part)),
                              ("Indice", top_part(tm["indice"].to_numpy(), part))]:
            lignes.append({"reference": f"MDF J1 ≥ {niv}", "regle": regle, **rappel_fa(alerte, feu, nbf)})
        for dep in sorted(tm["num_dep"].unique()):
            m = (tm["num_dep"] == dep).to_numpy()
            refd = ref[m]
            for regle, alerte in [("Météo des forêts J1", refd),
                                  ("IFM seul", top_part(tm.loc[m, "ifm"].to_numpy(), refd.mean())),
                                  ("Indice", top_part(tm.loc[m, "indice"].to_numpy(), refd.mean()))]:
                lignes.append({"reference": f"MDF J1 ≥ {niv} · dép. {dep}", "regle": regle,
                               **rappel_fa(alerte, feu[m], nbf[m])})
    comp = pd.DataFrame(lignes)

    # Seuils fixés sur l'apprentissage, appliqués tels quels au test.
    seuils_lignes, seuils_test = [], {}
    for nom, part in PARTS_SEUIL.items():
        s = float(np.quantile(app["indice"], 1 - part))
        r = rappel_fa(tm["indice"].to_numpy() >= s, feu, nbf)
        r33 = rappel_fa((tm["indice"].to_numpy() >= s)[(tm["num_dep"] == "33").to_numpy()],
                        feu[(tm["num_dep"] == "33").to_numpy()], nbf[(tm["num_dep"] == "33").to_numpy()])
        seuils_test[nom] = r
        ifm_s = float(np.quantile(app["ifm"], 1 - part))
        r_ifm = rappel_fa(tm["ifm"].to_numpy() >= ifm_s, feu, nbf)
        seuils_lignes.append({"option": nom, "part_apprentissage": part, "seuil_indice": s,
                              "seuil_ifm_seul_equivalent": ifm_s, **r,
                              "rappel_ifm_seul_meme_regle": r_ifm["rappel"],
                              "part_alerte_ifm_seul_meme_regle": r_ifm["part_alerte"],
                              "part_alerte_33": r33["part_alerte"], "rappel_33": r33["rappel"],
                              "communes_jours_alerte_33_par_jour": r33["communes_jours_alerte"] /
                              tm.loc[tm["num_dep"] == "33", "date"].nunique()})
    seuils = pd.DataFrame(seuils_lignes)

    # Validation glissante.
    gl = []
    Xd, _ = variables(d, centre)  # centrage d'apprentissage : sans effet sur les prédictions
    for s in range(args.debut_glissante, int(d["saison"].max()) + 1):
        ma, mt = (d["saison"] < s).to_numpy(), (d["saison"] == s).to_numpy()
        yt, nt = d.loc[mt, "feu"].to_numpy(), d.loc[mt, "nb_feux"].to_numpy()
        for spec, c in SPECS.items():
            bb, _ = ajuster(Xd.loc[ma, c].to_numpy(), d.loc[ma, "feu"].to_numpy())
            pa, pt = predire(bb, Xd.loc[ma, c].to_numpy()), predire(bb, Xd.loc[mt, c].to_numpy())
            seuil10 = np.quantile(pa, 0.9)
            r = rappel_fa(pt >= seuil10, yt, nt)
            gl.append({"saison": s, "spec": spec, "feux": int(nt.sum()), "auc": roc_auc_score(yt, pt),
                       "rappel_10": r["rappel"], "part_alerte_10": r["part_alerte"],
                       "fausses_alertes_10": r["fausses_alertes"]})
        print(f"glissante {s} ok")
    glis = pd.DataFrame(gl)
    piv = glis.pivot(index="saison", columns="spec", values="auc")
    part_gagnee = float((piv[FINAL] > piv["IFM seul"]).mean())

    # Graphiques et tableaux.
    a.graphique(g_courbe(tm, seuils_test), "courbe-feux-detectes-2024-2025",
                "Feux détectés selon la part de communes-jours en alerte, 2024-2025 : indice, IFM seul, MDF J1")
    a.graphique(g_meme_part(comp[comp["reference"].isin(["MDF J1 ≥ 2", "MDF J1 ≥ 3"])]),
                "meme-part-alertes-2024-2025", "À part d'alertes égale à la MDF J1 ≥ 2 et ≥ 3 : rappel et fausses alertes")
    a.graphique(g_odds(orr), "odds-ratios", "Odds ratios des variables (2006-2023)")
    a.graphique(g_stabilite(glis), "stabilite-par-saison", "Validation glissante saison par saison : AUC et rappel au seuil 10 %")
    a.graphique(g_seuils(seuils), "seuils-2024-2025", "Seuils candidats : feux détectés et charge en 2024-2025")
    fig, dec = g_deciles(tm)
    a.graphique(fig, "taux-par-decile-indice", "Taux de départ par décile de l'indice, 2024-2025 (graphique des taux par classe)")
    a.tableau(orr, "odds-ratios")
    a.tableau(effet_voies, "effet-voies-selon-vegetation")
    a.tableau(comp, "comparaison-meme-part-alertes")
    a.tableau(seuils, "seuils")
    a.tableau(glis, "validation-glissante")
    a.tableau(dec, "taux-par-decile")
    a.tableau(pd.DataFrame([{"variable": k, "moyenne_apprentissage": v} for k, v in centre.items()]), "centrage")
    LIVRABLES.mkdir(parents=True, exist_ok=True)
    for nom in GRAPHIQUES_LIVRABLES:
        (LIVRABLES / f"{nom}.png").write_bytes((a.dossier / f"{nom}.png").read_bytes())

    c2 = comp[comp["reference"] == "MDF J1 ≥ 2"].set_index("regle")
    c3 = comp[comp["reference"] == "MDF J1 ≥ 3"].set_index("regle")
    s10 = seuils.set_index("option").loc["10 % (défaut)"]
    a.chiffres({
        "saison retenue": "1er juin – 30 septembre",
        "part des feux 2006-2025 en juin-septembre": f"{part_feux_saison:.0%}",
        "part des surfaces brûlées en juin-septembre": f"{part_surface_saison:.0%}",
        "communes-jours apprentissage (2006-2023)": f"{len(app):,}".replace(",", " "),
        "feux apprentissage": int(app["nb_feux"].sum()),
        "communes-jours test (2024-2025, MDF publiée)": f"{len(tm):,}".replace(",", " "),
        "feux test": int(nbf.sum()),
        "AUC indice 2024-2025": round(auc["Indice"], 3),
        "AUC IFM seul 2024-2025": round(auc["IFM seul"], 3),
        "AUC MDF J1 2024-2025": round(auc["Météo des forêts J1"], 3),
        "part alertes MDF J1 ≥ 2": f"{c2.loc['Indice', 'part_alerte']:.1%}",
        "rappel MDF J1 ≥ 2 / IFM seul / indice": " / ".join(f"{c2.loc[r, 'rappel']:.0%}" for r in
                                                       ["Météo des forêts J1", "IFM seul", "Indice"]),
        "fausses alertes MDF J1 ≥ 2 / IFM seul / indice": " / ".join(f"{c2.loc[r, 'fausses_alertes']:.2%}" for r in
                                                                ["Météo des forêts J1", "IFM seul", "Indice"]),
        "part alertes MDF J1 ≥ 3": f"{c3.loc['Indice', 'part_alerte']:.1%}",
        "rappel MDF J1 ≥ 3 / IFM seul / indice": " / ".join(f"{c3.loc[r, 'rappel']:.0%}" for r in
                                                       ["Météo des forêts J1", "IFM seul", "Indice"]),
        "seuil par défaut (indice)": nombre(s10["seuil_indice"]),
        "seuil par défaut : part en alerte 2024-2025": f"{s10['part_alerte']:.1%}",
        "seuil par défaut : feux détectés 2024-2025": f"{s10['rappel']:.0%}",
        "seuil par défaut : fausses alertes": f"{s10['fausses_alertes']:.2%}",
        "seuil par défaut : communes en alerte par jour en Gironde": round(s10["communes_jours_alerte_33_par_jour"], 1),
        "AUC glissante moyenne indice / IFM seul": f"{piv[FINAL].mean():.3f} / {piv['IFM seul'].mean():.3f}",
        "saisons glissantes où l'indice bat l'IFM seul (AUC)": f"{part_gagnee:.0%} ({int(round(part_gagnee * len(piv)))}/{len(piv)})",
    })
    gagne = (c2.loc["Indice", "rappel"] > c2.loc["IFM seul", "rappel"]
             and c2.loc["Indice", "rappel"] > c2.loc["Météo des forêts J1", "rappel"] and part_gagnee >= 2 / 3)
    raisons = [f"rappel à part égale MDF J1 ≥ 2 : indice {c2.loc['Indice', 'rappel']:.0%}, "
               f"IFM {c2.loc['IFM seul', 'rappel']:.0%}, MDF {c2.loc['Météo des forêts J1', 'rappel']:.0%}",
               f"AUC glissante supérieure à l'IFM seul dans {part_gagnee:.0%} des saisons"]
    a.note("Forêt et landes de l'édition BD Forêt (2017 en Gironde, 2018 ailleurs), pas la forêt sur pied, "
           "qui retire les surfaces brûlées après l'édition et utiliserait donc les feux à prédire.")
    a.note("Routes (BD TOPO 2026), population 2026 et zonage OLD 2026 sont figés à leur date : "
           "légère fuite du futur pour les saisons anciennes. Les bâtiments sont comptés à leur année "
           "d'apparition (BD TOPO), ceux sans date sont supposés présents.")
    a.note("Les bâtiments d'habitation sont lus dans les GeoPackage BD TOPO bruts "
           "(scripts/batiments_interface.py), pas dans l'entrepôt : couche non ingérée.")
    a.note("Événement rare : la part de fausses alertes reste au-dessus de 99 % pour toute règle "
           "au grain commune-jour ; les règles se comparent à part d'alertes égale.")
    a.note("Les trois départements servent à l'apprentissage ; la MDF est départementale, sa part d'alertes "
           "ne prend que quelques valeurs. Tableau par département dans comparaison-meme-part-alertes.csv.")
    a.conclure("retenu" if gagne else "à creuser", raisons)


if __name__ == "__main__":
    main()
