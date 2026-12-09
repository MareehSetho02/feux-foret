"""CORINE Land Cover 2018 (WFS Géoplateforme, pages GeoJSON) : polygones de l'emprise."""
from __future__ import annotations

DESCRIPTION = ("Occupation du sol CORINE Land Cover 2018 (nomenclature à 3 niveaux, "
               "unité minimale 25 ha), polygones qui touchent l'emprise, Lambert 93.")


def construire(ctx):
    pages = ctx.fichiers("clc18_emprise_p*.geojson")
    src = " UNION ALL ".join(f"SELECT id, code_18, area_ha, geom FROM ST_Read('{p}')" for p in pages)
    # La pagination WFS sans tri peut renvoyer deux fois le même objet : on garde
    # la première occurrence, les suivantes vont en rejet (motif tracé).
    ctx.con.sql(f"""CREATE OR REPLACE TEMP TABLE _clc AS
        SELECT *, row_number() OVER (PARTITION BY id ORDER BY code_18) AS occ,
               ST_Intersects(geom, (SELECT geom FROM silver_emprise)) AS dans
        FROM ({src})""")
    valide = "id IS NOT NULL AND code_18 IS NOT NULL AND occ = 1"
    ctx.ecrire("silver_clc", f"""
        SELECT id AS id_clc, code_18 AS code_clc,
               left(code_18, 1) AS code_clc_n1, left(code_18, 2) AS code_clc_n2,
               ST_MakeValid(geom) AS geom, ST_Area(ST_MakeValid(geom)) AS surface_m2,
               2018 AS millesime
        FROM _clc WHERE dans AND {valide}""",
        lues="SELECT * FROM _clc",
        hors_perimetre=ctx.compter("SELECT * FROM _clc WHERE NOT dans"),
        rejets=f"""SELECT CASE WHEN occ > 1 THEN 'doublon de pagination WFS'
                               ELSE 'identifiant ou code CLC absent' END AS motif,
                          id AS cle, code_18 AS contenu
                   FROM _clc WHERE dans AND NOT ({valide})""")
