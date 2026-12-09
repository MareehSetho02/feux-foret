"""INSEE, comparateur de territoires : population et résidences secondaires (RP 2023)."""
from __future__ import annotations

DESCRIPTION = "Population et résidences secondaires 2023 par commune (RP, comparateur)."


def construire(ctx):
    f = ctx.fichier("comparateur.parquet")
    src = f"SELECT * FROM '{f}'"
    garde = f"GEO_OBJECT = 'COM' AND TIME_PERIOD = '2023' AND left(GEO, 2) IN ({ctx.deps_sql})"
    # Le comparateur est en format long (une ligne par commune × mesure) : on garde
    # deux mesures. Les autres mesures de la commune sont agrégées (non utilisées).
    agg = f"""
        SELECT GEO AS code_insee, TIME_PERIOD::INTEGER AS annee,
               max(OBS_VALUE) FILTER (TAB_MEASURE = 'POP' AND DS = 'DS_RP_SERIE_HISTORIQUE') AS population,
               max(OBS_VALUE) FILTER (TAB_MEASURE = 'DWELLINGS_OCS_DW_SEC_DW_OCC')            AS residences_secondaires
        FROM ({src}) WHERE {garde} GROUP BY ALL"""
    ctx.con.sql(f"CREATE OR REPLACE TEMP TABLE _rp AS {agg}")
    n_in, n_out = ctx.compter(f"SELECT * FROM ({src}) WHERE {garde}"), ctx.compter("SELECT * FROM _rp")
    ctx.ecrire("silver_logement", "SELECT * FROM _rp", lues=src,
               hors_perimetre=ctx.compter(f"SELECT * FROM ({src}) WHERE NOT ({garde})"),
               agregees=n_in - n_out)
