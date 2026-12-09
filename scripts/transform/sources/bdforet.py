"""BD Forêt V2 : polygones de formations végétales (≥ 0,5 ha), par département."""
from __future__ import annotations

import re

DESCRIPTION = "Formations végétales BD Forêt V2, millésime de chaque édition départementale."


def construire(ctx):
    parts = []
    for shp in ctx.fichiers("BDFORET_2-0__SHP_LAMB93_D0*/**/FORMATION_VEGETALE.shp"):
        dep, edition = re.search(r"_D0(\d\d)_(\d{4}-\d\d-\d\d)", shp).groups()
        parts.append(f"SELECT '{dep}' AS num_dep, '{edition}'::DATE AS date_edition, * "
                     f"FROM ST_Read('{shp}')")
    src = " UNION ALL ".join(parts)
    ctx.ecrire("silver_foret", f"""
        SELECT ID AS id_foret, num_dep, CODE_TFV AS code_tfv, TFV AS tfv, TFV_G11 AS tfv_g11, ESSENCE AS essence,
               ST_MakeValid(geom) AS geom, ST_Area(ST_MakeValid(geom)) AS surface_m2,
               year(date_edition) AS millesime, date_edition
        FROM ({src})""", lues=src)
