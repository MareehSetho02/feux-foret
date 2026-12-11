"""Calcul du seuil de déclenchement de l'indice de risque, et son évaluation.

    python -m analyses_seuil.calculer --question "Quel seuil de l'indice déclenche le dispositif ?"
    python -m analyses_seuil.calculer --indice table:gold_indice_risque_jour
    python -m analyses_seuil.calculer --indice fichier:data/gold/indice.parquet --deps 33

Étapes (hypothèses dans parametres.yaml, fixées avant de lire les résultats) :
    1. charger l'indice (contrat dans indice.py) et les feux du jour par commune ;
    2. CALIBRATION : mesurer chaque seuil de la grille et choisir le seuil selon chaque critère
       (détection, budget, coût, Youden), le critère principal donnant le seuil proposé ;
    3. ÉVALUATION sur des saisons jamais vues : rappel et charge au seuil proposé, contre
       la règle MDF J1 ≥ 2 sur les mêmes jours, aux grains commune × jour et département × jour,
       avec des intervalles par rééchantillonnage des jours ;
    4. seuil par département (adaptation locale) et stabilité saison par saison.
Sorties : analyses_seuil/analyses/<date>_<membre>_<sujet>/ (fiche.md, PNG, CSV) et INDEX.md.
"""
from __future__ import annotations

import argparse
import datetime as dt
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from analyses_kpi._commun import donnees, graphiques
from analyses_kpi._commun.fiche import _git, slug
from analyses_seuil import evaluation as ev
from analyses_seuil import indice

RACINE = Path(__file__).resolve().parent
DEPOT = RACINE.parent
C = graphiques.COULEURS
GRIS, ORANGE, NOIR = C["neutre"], C["principal"], C["secondaire"]
REF = "MDF J1 ≥ 2"


def pct(x):
    return "–" if x != x else f"{100 * x:.1f} %".replace(".", ",")


def nb(x):
    return f"{int(x):,}".replace(",", " ")


def fs(x):
    """Seuil lisible : 3 chiffres significatifs, virgule décimale."""
    return f"{x:.3g}".replace(".", ",")


def construire_grille(g: dict, *series) -> np.ndarray:
    """Seuils testés : grille fixe, ou quantiles de la calibration (indépendants de l'échelle)."""
    if g.get("mode", "fixe") == "fixe":
        return np.arange(g["min"], g["max"] + g["pas"] / 2, g["pas"])
    q = np.linspace(0, 1, int(g["points"]))
    v = np.concatenate([np.quantile(np.asarray(x, float), q) for x in series])
    v = np.array([float(f"{x:.3g}") for x in v])
    return np.unique(v)


def axe_seuil(ax, log_x):
    """Axe des seuils : logarithmique pour un indice très concentré près de 0."""
    if log_x:
        from matplotlib.ticker import FuncFormatter
        ax.set_xscale("log")
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fs(v)))


def table_md(df: pd.DataFrame) -> list[str]:
    l = ["| " + " | ".join(df.columns) + " |", "|" + " --- |" * len(df.columns)]
    return l + ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)]


class Sortie:
    def __init__(self, args):
        self.args = args
        self.membre = args.membre or _git("config", "user.name") or "anonyme"
        self.date = dt.date.today().isoformat()
        sujet = args.sujet or f"seuil-{slug(args.indice.split(':')[-1].split('/')[-1])}"
        base = RACINE / "analyses" / f"{self.date}_{slug(self.membre)}_{slug(sujet)}"
        d, n = base, 2
        while d.exists():                    # jamais d'écrasement
            d, n = base.with_name(f"{base.name}-{n}"), n + 1
        d.mkdir(parents=True)
        self.dossier, self.sujet = d, sujet
        modifie = bool(_git("status", "--porcelain", "--", "analyses_seuil", "analyses_kpi/_commun"))
        self.commit = (_git("rev-parse", "--short", "HEAD") or "inconnu") + \
            (" (+ modifications non commitées)" if modifie else "")
        self.graphes, self.tableaux = [], []
        print(f"[seuil] {d.relative_to(DEPOT)}")

    def graphique(self, fig, nom, legende):
        tables = ", ".join(donnees.tables_lues())
        graphiques.pied_de_page(fig, f"Données : {tables} · indice {self.args.indice} · commit "
                                     f"{self.commit.split()[0]} · {self.date} · {self.membre}")
        fig.savefig(self.dossier / f"{nom}.png", dpi=graphiques.DPI)
        graphiques.fermer(fig)
        self.graphes.append((f"{nom}.png", legende))

    def tableau(self, df, nom):
        df.to_csv(self.dossier / f"{nom}.csv", index=False)
        self.tableaux.append(f"{nom}.csv")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--indice", default="ifm", help="ifm (provisoire), table:<nom> ou fichier:<chemin>")
    p.add_argument("--parametres", default=str(RACINE / "parametres.yaml"))
    p.add_argument("--deps", nargs="+", default=None, help="Départements (défaut : 33 40 47)")
    p.add_argument("--membre", default=None)
    p.add_argument("--sujet", default=None)
    p.add_argument("--question", default=None)
    p.add_argument("--note", action="append", default=None, help="Limite propre à l'indice, ajoutée à la fiche (répétable)")
    args = p.parse_args(argv)
    P = yaml.safe_load(Path(args.parametres).read_text(encoding="utf-8"))
    s = Sortie(args)

    df, notes = indice.charger(args.indice, args.deps, P["periodes"])
    cal, eva = df[df["periode"] == "calibration"], df[df["periode"] == "evaluation"]
    # évaluation sur les seuls jours où la MDF est publiée : comparaison à jours égaux
    eva_m = eva[eva["mdf_publie"].fillna(False) & eva["niveau_mdf_j1"].notna()]
    notes.append(f"Évaluation restreinte aux jours où la MDF est publiée ({nb(len(eva_m))} commune-jours sur "
                 f"{nb(len(eva))} ; {nb(eva['nb_feux'].sum() - eva_m['nb_feux'].sum())} feu(x) écarté(s)) "
                 "pour comparer la règle MDF et l'indice sur les mêmes jours.")
    dj = ev.par_departement_jour(df, P["agregation_departement"])
    dj_cal = dj[dj["periode"] == "calibration"]
    g = P["grille"]
    grille = construire_grille(g, cal["indice"], dj_cal["indice"])
    log_x = g.get("mode", "fixe") == "quantiles" and grille.min() > 0
    if log_x:
        notes.append(f"Seuils testés : {len(grille)} valeurs aux quantiles de la calibration "
                     f"(de {fs(grille.min())} à {fs(grille.max())}), axes des seuils en échelle logarithmique.")
    if args.note:
        notes.extend(args.note)

    # ------------------------------------------------ 2. calibration et choix
    c_cal = ev.courbe(cal["indice"], cal["nb_feux"], grille)
    choix = ev.choisir(c_cal, P["criteres"])
    s0 = ev.seuil_principal(choix, P["critere_principal"])
    pr = P["critere_principal"]

    # ------------------------------------------------ 3. évaluation commune × jour
    c_eva = ev.courbe(eva_m["indice"], eva_m["nb_feux"], grille)
    mdf = (eva_m["niveau_mdf_j1"] >= 2).to_numpy()
    r_mdf = ev.regle(mdf, eva_m["nb_feux"])
    r_ind = ev.regle(eva_m["indice"].to_numpy() >= s0, eva_m["nb_feux"])
    # à titre d'illustration : seuil qui mobilise autant que la MDF (lu sur l'évaluation)
    s_eq = float(c_eva.loc[(c_eva["charge"] - r_mdf["charge"]).abs().idxmin(), "seuil"])
    r_eq = ev.regle(eva_m["indice"].to_numpy() >= s_eq, eva_m["nb_feux"])
    b = P["bootstrap"]
    ic = ev.bootstrap_jours(eva_m, {"indice": eva_m["indice"].to_numpy() >= s0, "mdf": mdf},
                            b["tirages"], b["graine"], b["niveau"])

    # ------------------------------------------------ évaluation département × jour
    dj_eva = dj[(dj["periode"] == "evaluation") & dj["mdf_publie"].fillna(False) & dj["niveau_mdf_j1"].notna()]
    dc_cal = ev.courbe(dj_cal["indice"], dj_cal["nb_feux"], grille)
    s0_dj = ev.seuil_principal(ev.choisir(dc_cal, P["criteres"]), pr)
    rd_ind = ev.regle(dj_eva["indice"].to_numpy() >= s0_dj, dj_eva["nb_feux"])
    rd_mdf = ev.regle(dj_eva["niveau_mdf_j1"].to_numpy() >= 2, dj_eva["nb_feux"])

    # ------------------------------------------------ 4. par département, par saison
    par_dep = []
    for d in sorted(df["num_dep"].unique()):
        cd, ed = cal[cal["num_dep"] == d], eva_m[eva_m["num_dep"] == d]
        sd = ev.seuil_principal(ev.choisir(ev.courbe(cd["indice"], cd["nb_feux"], grille), P["criteres"]), pr)
        ri = ev.regle(ed["indice"].to_numpy() >= sd, ed["nb_feux"])
        rg = ev.regle(ed["indice"].to_numpy() >= s0, ed["nb_feux"])
        rm = ev.regle((ed["niveau_mdf_j1"] >= 2).to_numpy(), ed["nb_feux"])
        par_dep.append({"dep": d, "seuil_local": sd, "feux_eval": int(ed["nb_feux"].sum()),
                        "rappel_seuil_local": ri["rappel"], "charge_seuil_local": ri["charge"],
                        "rappel_seuil_commun": rg["rappel"], "charge_seuil_commun": rg["charge"],
                        "rappel_mdf": rm["rappel"], "charge_mdf": rm["charge"]})
    par_dep = pd.DataFrame(par_dep)
    m0 = df["indice"].to_numpy() >= s0
    sai = (df.assign(dec=m0, couv=df["nb_feux"] * m0).groupby(["saison", "periode"])
             .agg(feux=("nb_feux", "sum"), couverts=("couv", "sum"), declenches=("dec", "sum"),
                  lignes=("dec", "size")).reset_index())
    sai["rappel"], sai["charge"] = sai["couverts"] / sai["feux"], sai["declenches"] / sai["lignes"]

    # ------------------------------------------------ graphiques
    a_cal = f"{P['periodes']['calibration'][0]}-{P['periodes']['calibration'][1]}"
    a_eva = f"{P['periodes']['evaluation'][0]}-{P['periodes']['evaluation'][1]}"
    lc = c_cal.set_index("seuil").loc[s0]

    fig, ax = graphiques.figure(f"Calibration {a_cal} : feux couverts et communes-jours mobilisés selon le seuil",
                                "Seuil de l'indice (déclenchement si indice ≥ seuil)", "Part du total (%)")
    ax.plot(c_cal["seuil"], 100 * c_cal["rappel"], color=ORANGE, lw=2, label="feux couverts (rappel)")
    ax.plot(c_cal["seuil"], 100 * c_cal["charge"], color=GRIS, lw=2, label="communes-jours mobilisés (charge)")
    ax.axvline(s0, color=NOIR, ls="--", lw=1)
    ax.annotate(f"seuil proposé {fs(s0)}\n{pct(lc['rappel'])} des feux\n{pct(lc['charge'])} des communes-jours",
                (s0, 100 * lc["rappel"]), xytext=(8, 6), textcoords="offset points", fontsize=9)
    ax.set_ylim(0, 102)
    axe_seuil(ax, log_x)
    ax.legend(frameon=False, loc="upper right")
    s.graphique(fig, "seuil-rappel-charge", "Calibration : part des feux couverts et part des communes-jours "
                                             "mobilisés pour chaque seuil ; tirets = seuil proposé")

    fig, ax = graphiques.figure("Arbitrage : feux couverts contre communes-jours mobilisés",
                                "Communes-jours mobilisés (coût, %)", "Feux couverts (%)")
    ax.plot(100 * c_cal["charge"], 100 * c_cal["rappel"], color=GRIS, lw=2, label=f"indice, calibration {a_cal}")
    ax.plot(100 * c_eva["charge"], 100 * c_eva["rappel"], color=ORANGE, lw=2, label=f"indice, évaluation {a_eva}")
    ax.plot([0, 100], [0, 100], color=GRIS, ls=":", lw=1)
    ax.text(70, 62, "hasard", color=GRIS, fontsize=8)
    ax.scatter([100 * r_ind["charge"]], [100 * r_ind["rappel"]], s=70, color=ORANGE, edgecolor="white", zorder=3)
    ax.annotate(f"indice ≥ {fs(s0)} ({a_eva})", (100 * r_ind["charge"], 100 * r_ind["rappel"]),
                xytext=(8, -14), textcoords="offset points", fontsize=9)
    ax.scatter([100 * r_mdf["charge"]], [100 * r_mdf["rappel"]], s=70, marker="s", color=NOIR, zorder=3)
    ax.annotate(f"{REF} ({a_eva})", (100 * r_mdf["charge"], 100 * r_mdf["rappel"]), xytext=(-8, 8),
                textcoords="offset points", fontsize=9, ha="right")
    ax.set_xlim(0, 100), ax.set_ylim(0, 102)
    ax.legend(frameon=False, loc="lower right")
    s.graphique(fig, "arbitrage", "Plus un point est haut et à gauche, mieux c'est : même coût, plus de feux couverts")

    fig, ax = graphiques.figure(f"Calibration {a_cal} : coût total selon le seuil, par scénario",
                                "Seuil de l'indice", "Coût relatif (minimum du scénario = 1)")
    for (nom, k), coul in zip(P["criteres"]["cout_k"].items(), [GRIS, ORANGE, NOIR]):
        cout = c_cal["declenches"] + k * c_cal["feux_manques"]
        ax.plot(c_cal["seuil"], cout / cout.min(), color=coul, lw=2, label=f"{nom} : 1 feu manqué = {k} communes-jours")
        i = cout[cout == cout.min()].index.max()
        ax.scatter([c_cal.loc[i, "seuil"]], [1], color=coul, zorder=3)
        ax.annotate(f"{fs(c_cal.loc[i, 'seuil'])}", (c_cal.loc[i, "seuil"], 1), xytext=(0, -14),
                    textcoords="offset points", ha="center", fontsize=8)
    ax.set_ylim(0.9, 3)
    axe_seuil(ax, log_x)
    ax.legend(frameon=False)
    s.graphique(fig, "cout-par-scenario", "Coût = communes-jours mobilisés + k × feux non couverts ; point = seuil "
                                           "le moins coûteux de chaque scénario")

    fig, axes = graphiques.plt.subplots(1, 2, figsize=graphiques.TAILLE, sharey=True)
    lot = [("commune × jour", [(f"indice ≥ {fs(s0)}", r_ind, ORANGE), (f"indice ≥ {fs(s_eq)}\n(même charge)", r_eq, GRIS),
                               (REF, r_mdf, NOIR)]),
           ("département × jour", [(f"indice ≥ {fs(s0_dj)}", rd_ind, ORANGE), (REF, rd_mdf, NOIR)])]
    for ax, (titre, regles) in zip(axes, lot):
        x = np.arange(2)
        larg = 0.8 / len(regles)
        for k, (nom, r, coul) in enumerate(regles):
            v = [100 * r["rappel"], 100 * r["charge"]]
            bb = ax.bar(x + (k - (len(regles) - 1) / 2) * larg, v, larg, color=coul, label=nom)
            for bar, val in zip(bb, v):
                ax.annotate(f"{val:.0f} %", (bar.get_x() + bar.get_width() / 2, val), ha="center", va="bottom", fontsize=8)
        if titre.startswith("commune"):
            for k, (nom_ic, xk) in enumerate((("indice", 0), ("mdf", len(regles) - 1))):
                r = ic[ic["regle"] == nom_ic].iloc[0]
                off = (xk - (len(regles) - 1) / 2) * larg
                for xi, (bas, haut) in enumerate(((r["rappel_bas"], r["rappel_haut"]), (r["charge_bas"], r["charge_haut"]))):
                    ax.plot([xi + off] * 2, [100 * bas, 100 * haut], color=NOIR, lw=1.2)
        ax.set_xticks(x, ["feux couverts", "mobilisation"])
        ax.set_title(titre, loc="left", fontsize=10, fontweight="bold")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", alpha=0.3)
        ax.legend(frameon=False, fontsize=8)
    axes[0].set_ylabel("%")
    fig.suptitle(f"Évaluation {a_eva} (saisons jamais vues) : indice au seuil proposé contre {REF}",
                 x=0.01, ha="left", fontsize=12, fontweight="bold")
    s.graphique(fig, "evaluation-contre-mdf", f"Évaluation {a_eva} ; traits fins = intervalle à {b['niveau']:.0%} "
                                              "(rééchantillonnage des jours)")

    fig, ax = graphiques.figure(f"Au seuil proposé ({fs(s0)}) : saison par saison",
                                "Saison", "Part du total (%)")
    ax.plot(sai["saison"], 100 * sai["rappel"], color=ORANGE, lw=2, marker="o", ms=4, label="feux couverts")
    ax.plot(sai["saison"], 100 * sai["charge"], color=GRIS, lw=2, marker="o", ms=4, label="communes-jours mobilisés")
    ev0 = P["periodes"]["evaluation"]
    ax.axvspan(ev0[0] - 0.5, ev0[1] + 0.5, color=GRIS, alpha=0.15)
    ax.text(ev0[0] - 0.4, 98, "évaluation", fontsize=8, color=NOIR, va="top")
    ax.set_ylim(0, 100)
    ax.set_xticks(sai["saison"], sai["saison"], rotation=90, fontsize=8)
    ax.legend(frameon=False, loc="lower left")
    s.graphique(fig, "stabilite-par-saison", "Rappel et charge au seuil proposé, chaque saison (zone grisée : "
                                             "saisons d'évaluation)")

    # ------------------------------------------------ tableaux
    s.tableau(c_cal, "courbe-calibration")
    s.tableau(c_eva, "courbe-evaluation")
    s.tableau(choix, "seuils-par-critere")
    s.tableau(par_dep, "seuils-par-departement")
    s.tableau(sai, "par-saison")
    s.tableau(ic, "intervalles-evaluation")

    # ------------------------------------------------ fiche
    choix_aff = pd.DataFrame({
        "Critère": choix["critere"], "Paramètre": choix["parametre"], "Seuil": choix["seuil"].map(fs),
        "Feux couverts (calib.)": choix["rappel"].map(pct), "Mobilisation (calib.)": choix["charge"].map(pct)})
    icx = ic.set_index("regle")
    eval_aff = pd.DataFrame([
        {"Grain": "commune × jour", "Règle": f"indice ≥ {fs(s0)} (proposé)", "Feux couverts": pct(r_ind["rappel"]),
         "IC": f"{pct(icx.loc['indice', 'rappel_bas'])} – {pct(icx.loc['indice', 'rappel_haut'])}",
         "Mobilisation": pct(r_ind["charge"]), "Feux pour 1 000 déclenchés": f"{r_ind['feux_pour_1000']:.2f}"},
        {"Grain": "commune × jour", "Règle": f"indice ≥ {fs(s_eq)} (même charge que la MDF, lu sur l'évaluation)",
         "Feux couverts": pct(r_eq["rappel"]), "IC": "–", "Mobilisation": pct(r_eq["charge"]),
         "Feux pour 1 000 déclenchés": f"{r_eq['feux_pour_1000']:.2f}"},
        {"Grain": "commune × jour", "Règle": REF, "Feux couverts": pct(r_mdf["rappel"]),
         "IC": f"{pct(icx.loc['mdf', 'rappel_bas'])} – {pct(icx.loc['mdf', 'rappel_haut'])}",
         "Mobilisation": pct(r_mdf["charge"]), "Feux pour 1 000 déclenchés": f"{r_mdf['feux_pour_1000']:.2f}"},
        {"Grain": "département × jour", "Règle": f"indice ({P['agregation_departement']}) ≥ {fs(s0_dj)}",
         "Feux couverts": pct(rd_ind["rappel"]), "IC": "–", "Mobilisation": pct(rd_ind["charge"]),
         "Feux pour 1 000 déclenchés": f"{rd_ind['feux_pour_1000']:.1f}"},
        {"Grain": "département × jour", "Règle": REF, "Feux couverts": pct(rd_mdf["rappel"]), "IC": "–",
         "Mobilisation": pct(rd_mdf["charge"]), "Feux pour 1 000 déclenchés": f"{rd_mdf['feux_pour_1000']:.1f}"},
    ])
    dep_aff = pd.DataFrame({
        "Dép.": par_dep["dep"], "Seuil local": par_dep["seuil_local"].map(fs), "Feux (éval.)": par_dep["feux_eval"],
        "Seuil local : feux / mobilisation": [f"{pct(a)} / {pct(b_)}" for a, b_ in zip(par_dep["rappel_seuil_local"], par_dep["charge_seuil_local"])],
        f"Seuil commun {fs(s0)} : feux / mobilisation": [f"{pct(a)} / {pct(b_)}" for a, b_ in zip(par_dep["rappel_seuil_commun"], par_dep["charge_seuil_commun"])],
        f"{REF} : feux / mobilisation": [f"{pct(a)} / {pct(b_)}" for a, b_ in zip(par_dep["rappel_mdf"], par_dep["charge_mdf"])]})
    try:
        import duckdb
        v_duck = duckdb.__version__
    except ImportError:
        v_duck = "?"
    meilleur = r_ind["rappel"] >= r_mdf["rappel"] and r_ind["charge"] <= r_mdf["charge"]
    L = [
        f"# Seuil de déclenchement · {s.sujet}", "",
        "| Rubrique | Valeur |", "| --- | --- |",
        f"| Date | {s.date} |", f"| Membre | {s.membre} |", f"| Indice | `{args.indice}` |",
        f"| Seuil proposé | **{fs(s0)}** (critère `{pr['nom']}` = {pr['valeur']}, calibration {a_cal}) |",
        f"| Commit | `{s.commit}` |", f"| Environnement | Python {platform.python_version()}, DuckDB {v_duck} |", "",
        "## Question posée", "", args.question or "_(non précisée : passer --question)_", "",
        "## Reproduire", "", "```bash",
        "python -m analyses_seuil.calculer " + " ".join(f'"{a}"' if " " in a else a for a in sys.argv[1:]),
        "```", "", "## Paramètres (fixés avant le calcul)", "", "```yaml",
        yaml.safe_dump(P, allow_unicode=True, sort_keys=False).strip(), "```", "",
        "## Données lues", "", "| Table | Lignes |", "| --- | --: |",
        *[f"| `{t}` | {n:,} |".replace(",", " ") for t, n in donnees.tables_lues().items()], "",
        f"Calibration : {nb(len(cal))} commune-jours, {nb(cal['nb_feux'].sum())} feux. "
        f"Évaluation : {nb(len(eva_m))} commune-jours, {nb(eva_m['nb_feux'].sum())} feux.", "",
        f"## Seuil selon chaque critère (calibration {a_cal})", "", *table_md(choix_aff), "",
        f"## Évaluation {a_eva}, contre {REF}", "", *table_md(eval_aff), "",
        f"Au seuil proposé, l'indice {'fait au moins aussi bien que' if meilleur else 'ne domine pas'} la MDF "
        "(plus de feux couverts pour une mobilisation égale ou moindre)." , "",
        "## Seuil par département (adaptation locale)", "", *table_md(dep_aff), "",
        "## Graphiques", "", *[f"### {leg}\n\n![{leg}]({f})\n" for f, leg in s.graphes],
        "## Tableaux", "", *[f"- [`{t}`]({t})" for t in s.tableaux], "",
        "## Limites", "", *[f"- {n}" for n in notes],
        "- Le coût d'un feu non couvert (k) est une hypothèse de scénario, pas une donnée mesurée.",
        "- Les feux sont localisés à la commune : un feu compte comme couvert si sa commune est déclenchée ce jour-là.",
        "- La part de fausses alertes reste proche de 100 % à tout seuil au grain commune × jour : l'événement est rare. "
        "Elle se compare entre règles, pas dans l'absolu.",
        "- Le seuil « même charge que la MDF » est lu sur l'évaluation : il illustre, il ne se retient pas.", "",
        "## Décision", "", "_Seuil proposé par le critère principal, à valider en groupe._", "",
    ]
    (s.dossier / "fiche.md").write_text("\n".join(L), encoding="utf-8")
    index = RACINE / "analyses" / "INDEX.md"
    if not index.exists():
        index.write_text("# Calculs du seuil\n\nUne ligne par calcul, ajoutée automatiquement. Ne pas éditer à la main.\n\n"
                         "| Date | Membre | Indice | Seuil proposé | Feux couverts (éval.) | Mobilisation (éval.) | "
                         "Commit | Fiche |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n", encoding="utf-8")
    with index.open("a", encoding="utf-8") as f:
        f.write(f"| {s.date} | {s.membre} | `{args.indice}` | {fs(s0)} | {pct(r_ind['rappel'])} | {pct(r_ind['charge'])} | "
                f"`{s.commit.split()[0]}` | [fiche]({s.dossier.name}/fiche.md) |\n")
    print(f"[seuil] fiche : {(s.dossier / 'fiche.md').relative_to(DEPOT)} · seuil proposé {fs(s0)}")


if __name__ == "__main__":
    main()
