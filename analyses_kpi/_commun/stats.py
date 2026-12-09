"""Tests communs pour juger un sous-KPI. Mêmes calculs pour tous les membres.

Le principe : on découpe le KPI en classes (quintiles par défaut) et on regarde
si le taux de feux monte avec le KPI. Trois chiffres servent au verdict :

    rho, p_value   corrélation de rang de Spearman entre KPI et feux, avec une
                   p-value par permutation (aucune hypothèse de loi)
    rapport_ext    taux de feux de la classe la plus haute / classe la plus basse
    monotone       part des marches entre classes voisines qui vont dans le
                   sens attendu (1.0 = gradient parfaitement régulier)

Les seuils de verdict sont fixés dans le README de chaque KPI, AVANT l'analyse.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

GRAINE = 2027  # graine fixe : la même analyse redonne les mêmes chiffres


def classes(serie: pd.Series, n: int = 5) -> pd.Series:
    """Découpe en n classes d'effectifs égaux (1 = KPI le plus faible).

    Si plus d'1/n des valeurs sont nulles (ex. communes sans route en forêt), les
    zéros forment la classe 0 et les valeurs positives sont découpées en n − 1
    classes : on ne coupe jamais au hasard au milieu d'une masse de zéros."""
    s = serie.astype(float)
    nuls = s == 0
    if nuls.mean() > 1 / n and (~nuls).sum() >= n - 1:
        c = pd.Series(0, index=s.index)
        pos = s[~nuls]
        c[~nuls] = pd.qcut(pos.rank(method="first"), q=n - 1, labels=False) + 1
        return c
    return pd.qcut(s.rank(method="first"), q=n, labels=False) + 1


def taux_par_classe(df: pd.DataFrame, kpi: str, cible: str = "nb_feux", n: int = 5,
                    exposition: str | None = None, discret: bool = False) -> pd.DataFrame:
    """Taux de feux par classe du KPI.

    exposition : colonne de dénominateur (ex. saisons, km² de forêt). Sans elle,
                 le taux est la moyenne de la cible par ligne.
    discret    : le KPI a déjà des niveaux (ex. MDF 1 à 4) : une classe par
                 niveau, sans découpage en quantiles.
    """
    d = df[[kpi, cible] + ([exposition] if exposition else [])].dropna(subset=[kpi]).copy()
    d["classe"] = d[kpi] if discret else classes(d[kpi], n=n)
    g = d.groupby("classe")
    out = pd.DataFrame({
        "kpi_min": g[kpi].min(), "kpi_max": g[kpi].max(), "lignes": g.size(),
        "feux": g[cible].sum(),
    })
    out["exposition"] = g[exposition].sum() if exposition else out["lignes"]
    out["taux"] = out["feux"] / out["exposition"]
    out["part_feux"] = out["feux"] / out["feux"].sum()
    return out.reset_index()


def spearman(x, y, permutations: int = 999) -> tuple[float, float]:
    """Corrélation de rang et p-value bilatérale par permutation."""
    x = pd.Series(x).rank().to_numpy(float)
    y = pd.Series(y).rank().to_numpy(float)
    ok = ~(np.isnan(x) | np.isnan(y))
    x, y = x[ok], y[ok]
    if len(x) < 3 or x.std() == 0 or y.std() == 0:
        return float("nan"), float("nan")
    rho = float(np.corrcoef(x, y)[0, 1])
    rng = np.random.default_rng(GRAINE)
    nul = np.array([np.corrcoef(x, rng.permutation(y))[0, 1] for _ in range(permutations)])
    p = (1 + np.sum(np.abs(nul) >= abs(rho))) / (permutations + 1)
    return rho, float(p)


def resume(df: pd.DataFrame, kpi: str, cible: str = "nb_feux", n: int = 5,
           exposition: str | None = None, sens: int = 1, discret: bool = False) -> dict:
    """Les chiffres du verdict, sous une forme prête à mettre dans la fiche.

    sens : +1 si l'hypothèse est « plus de KPI → plus de feux », −1 sinon.
    """
    t = taux_par_classe(df, kpi, cible, n, exposition, discret)
    base = df[[kpi, cible] + ([exposition] if exposition else [])].dropna()
    y = base[cible] / base[exposition] if exposition else base[cible]
    rho, p = spearman(base[kpi], y)
    marches = np.sign(np.diff(t["taux"].to_numpy()))
    bas, haut = t["taux"].iloc[0], t["taux"].iloc[-1]
    rapport = (haut / bas if sens > 0 else bas / haut) if min(bas, haut) > 0 else float("inf")
    return {
        "lignes": int(len(base)),
        "feux": int(base[cible].sum()),
        "rho_spearman": round(rho, 3),
        "p_value": round(p, 4),
        "rapport_classe_extreme": round(float(rapport), 2),
        "monotonie": round(float(np.mean(marches == sens)) if len(marches) else float("nan"), 2),
        "classes": int(len(t)),
        "effectif_min_classe": int(t["lignes"].min()),
    }


def par_groupe(df: pd.DataFrame, groupe: str, kpi: str, cible: str = "nb_feux", **kw) -> pd.DataFrame:
    """resume() répété par groupe (département, période…) : le lien doit tenir
    dans chaque groupe, pas seulement en moyenne."""
    lignes = []
    for g, d in df.groupby(groupe):
        r = resume(d, kpi, cible, **kw)
        r[groupe] = g
        lignes.append(r)
    return pd.DataFrame(lignes).set_index(groupe)
