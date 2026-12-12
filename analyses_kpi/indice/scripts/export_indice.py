"""Exporte l'indice de risque de toutes les communes-jours de saison, 2006-2025, en Parquet.

    python -m analyses_kpi.indice.scripts.export_indice

Modèle final de regression_logistique.py (5 sous-KPI + interaction), appris sur 2006-2023 et
appliqué à toutes les saisons : 2006-2023 sont donc des valeurs ajustées sur l'apprentissage,
2024-2025 des prévisions hors échantillon.

Sortie : data/gold/gold_indice_risque.parquet, trois colonnes :
    code_insee (VARCHAR), date (DATE), indice (DOUBLE, probabilité de départ × 100, entre 0 et 100)
Contrôles avant écriture : pas de doublon (code_insee, date), pas de valeur manquante,
indice dans [0, 100], toutes les saisons de 2006 à 2025 présentes avec 1er juin – 30 septembre.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from analyses_kpi.indice.scripts.regression_logistique import (FINAL, SPECS, ajuster, predire,
                                                               table_commune_jour, variables)
from scripts.config import GOLD, console_utf8

SORTIE = GOLD / "gold_indice_risque.parquet"
ANNEES = range(2006, 2026)


def main():
    console_utf8()
    d = table_commune_jour(None)
    d = d[d["saison"].between(ANNEES[0], ANNEES[-1])].reset_index(drop=True)
    app = d["saison"] <= 2023
    Xa, centre = variables(d[app])
    Xd, _ = variables(d, centre)
    cols = SPECS[FINAL]
    beta, _ = ajuster(Xa[cols].to_numpy(), d.loc[app, "feu"].to_numpy())
    out = pd.DataFrame({
        "code_insee": d["code_insee"].astype(str),
        "date": pd.to_datetime(d["date"]).dt.date,
        "indice": 100 * predire(beta, Xd[cols].to_numpy()),
    }).sort_values(["code_insee", "date"]).reset_index(drop=True)

    # Contrôles.
    assert not out.duplicated(["code_insee", "date"]).any(), "doublons (code_insee, date)"
    assert not out.isna().any().any(), "valeurs manquantes"
    assert out["indice"].between(0, 100).all(), "indice hors de [0, 100]"
    dates = pd.to_datetime(out["date"])
    assert sorted(dates.dt.year.unique()) == list(ANNEES), "saisons manquantes"
    assert dates.dt.month.between(6, 9).all(), "dates hors saison"
    n_communes, n_jours = out["code_insee"].nunique(), out["date"].nunique()
    assert len(out) == n_communes * n_jours, "grille commune × jour incomplète"

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    # Écriture par DuckDB (pyarrow n'est pas dans l'environnement), types explicites.
    import duckdb
    duckdb.register("out_df", out)
    duckdb.sql(f"""COPY (SELECT CAST(code_insee AS VARCHAR) AS code_insee, CAST(date AS DATE) AS date,
                               CAST(indice AS DOUBLE) AS indice FROM out_df ORDER BY code_insee, date)
                  TO '{SORTIE.as_posix()}' (FORMAT parquet)""")
    print(f"{SORTIE} : {len(out):,} lignes, {n_communes} communes × {n_jours} jours, "
          f"indice de {out['indice'].min():.4f} à {out['indice'].max():.2f} "
          f"(médiane {out['indice'].median():.3f})")
    print("coefficients :", np.round(beta, 4))


if __name__ == "__main__":
    main()
