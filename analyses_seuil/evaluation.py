"""Mesures d'une règle de déclenchement et choix du seuil.

Une règle déclenche une ligne (commune-jour ou département-jour) quand indice ≥ seuil.
    charge              part des lignes déclenchées (proportionnelle au coût)
    rappel              part des feux tombés sur une ligne déclenchée
    feux_pour_1000      feux couverts pour 1 000 lignes déclenchées (efficacité)
    fausses_alertes     lignes déclenchées sans aucun feu, et leur part
    feux_manques        feux tombés sur une ligne non déclenchée
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def _mesures(n_lignes, declenches, couverts, avec_feu, total):
    declenches = np.asarray(declenches, float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return {
            "declenches": declenches, "charge": declenches / n_lignes,
            "feux_couverts": couverts, "rappel": couverts / total if total else np.nan,
            "feux_pour_1000": 1000 * couverts / declenches,
            "fausses_alertes": declenches - avec_feu,
            "part_fausses_alertes": (declenches - avec_feu) / declenches,
            "feux_manques": total - couverts,
        }


def courbe(indice, feux, grille) -> pd.DataFrame:
    """Mesures de « indice ≥ s » pour chaque seuil s de la grille (calcul par tri)."""
    x = np.asarray(indice, float)
    o = np.argsort(x, kind="stable")
    x, f = x[o], np.asarray(feux, float)[o]
    suffixe = lambda v: np.concatenate([np.cumsum(v[::-1])[::-1], [0.0]])   # somme de v[i:]
    sf, sa = suffixe(f), suffixe((f > 0).astype(float))
    i = np.searchsorted(x, np.asarray(grille, float), side="left")
    m = _mesures(len(x), len(x) - i, sf[i], sa[i], f.sum())
    return pd.DataFrame({"seuil": grille, **m})


def regle(masque, feux) -> dict:
    """Mesures d'une règle donnée par un masque booléen (ex. MDF J1 ≥ 2)."""
    m, f = np.asarray(masque, bool), np.asarray(feux, float)
    r = _mesures(len(f), m.sum(), f[m].sum(), (f[m] > 0).sum(), f.sum())
    return {k: float(v) for k, v in r.items()}


def par_departement_jour(df: pd.DataFrame, agregation: str = "moyenne") -> pd.DataFrame:
    """Passe au grain département × jour : indice agrégé, feux sommés, niveau MDF."""
    fn = {"moyenne": "mean", "max": "max", "p90": lambda s: s.quantile(0.9)}[agregation]
    return (df.groupby(["num_dep", "date", "saison", "periode"], as_index=False)
              .agg(indice=("indice", fn), nb_feux=("nb_feux", "sum"),
                   niveau_mdf_j1=("niveau_mdf_j1", "max"), mdf_publie=("mdf_publie", "max")))


# ------------------------------------------------------------------ choix du seuil
def choisir(c: pd.DataFrame, criteres: dict) -> pd.DataFrame:
    """Seuil retenu par chaque critère, sur une courbe de CALIBRATION."""
    lignes = []

    def ajout(nom, param, ligne):
        lignes.append({"critere": nom, "parametre": param, **(ligne.to_dict() if ligne is not None
                                                             else {"seuil": np.nan})})

    for r in criteres.get("rappel_cible", []):
        ok = c[c["rappel"] >= r]
        ajout("rappel_cible", r, ok.loc[ok["seuil"].idxmax()] if len(ok) else None)
    for b in criteres.get("charge_max", []):
        ok = c[c["charge"] <= b]
        ajout("charge_max", b, ok.loc[ok["seuil"].idxmin()] if len(ok) else None)
    for nom, k in criteres.get("cout_k", {}).items():
        cout = c["declenches"] + k * c["feux_manques"]
        ajout("cout_k", f"{nom} (k={k})", c.loc[cout[cout == cout.min()].index.max()])
    ajout("youden", "rappel − charge maximal", c.loc[(c["rappel"] - c["charge"]).idxmax()])
    return pd.DataFrame(lignes)


def seuil_principal(choix: pd.DataFrame, principal: dict) -> float:
    lig = choix[(choix["critere"] == principal["nom"]) &
                (choix["parametre"].astype(str) == str(principal["valeur"]))]
    if lig.empty or lig["seuil"].isna().all():
        raise SystemExit(f"Critère principal introuvable ou sans solution : {principal}")
    return float(lig["seuil"].iloc[0])


# ------------------------------------------------------------------ incertitude
def bootstrap_jours(df: pd.DataFrame, regles: dict[str, np.ndarray], tirages: int, graine: int,
                    niveau: float) -> pd.DataFrame:
    """Intervalles de rappel et de charge par rééchantillonnage des jours (les feux
    et les déclenchements d'un même jour ne sont pas indépendants)."""
    jours, j = np.unique(df["date"].to_numpy(), return_inverse=True)
    f = df["nb_feux"].to_numpy(float)
    n = np.bincount(j, minlength=len(jours)).astype(float)
    tot = np.bincount(j, weights=f, minlength=len(jours))
    rng = np.random.default_rng(graine)
    tir = rng.integers(0, len(jours), (tirages, len(jours)))
    lo, hi = (1 - niveau) / 2, 1 - (1 - niveau) / 2
    out = []
    for nom, m in regles.items():
        d = np.bincount(j, weights=m.astype(float), minlength=len(jours))
        c = np.bincount(j, weights=f * m, minlength=len(jours))
        rap = c[tir].sum(1) / tot[tir].sum(1)
        cha = d[tir].sum(1) / n[tir].sum(1)
        out.append({"regle": nom, "rappel_bas": np.quantile(rap, lo), "rappel_haut": np.quantile(rap, hi),
                    "charge_bas": np.quantile(cha, lo), "charge_haut": np.quantile(cha, hi)})
    return pd.DataFrame(out)
