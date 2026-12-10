"""Carroyage DFCI 2 km (Prométhée / ONF) : carreaux qui touchent l'emprise d'étude."""
from __future__ import annotations

DESCRIPTION = "Carreaux DFCI 2 × 2 km de l'emprise + 2 km, Lambert 93, surface en m²."


def construire(ctx):
    shp = ctx.fichier("**/CARRO_DFCI_2X2_L93.shp")
    # Le .prj décrit Lambert 93 lié à WGS84 par une transformation nulle (BoundCRS) ;
    # DuckDB en retient le code de la transformation (EPSG:1671). Les coordonnées
    # sont en Lambert 93 : on réétiquette la projection, sans reprojeter.
    src = f"(SELECT NOM, ST_SetCRS(geom, 'EPSG:2154') AS geom FROM ST_Read('{shp}'))"
    dans = "ST_Intersects(geom, (SELECT geom FROM silver_emprise))"
    ctx.con.sql(f"CREATE OR REPLACE TEMP TABLE _dfci AS SELECT NOM, geom, {dans} AS dans FROM {src}")
    ctx.ecrire("silver_carreau_dfci", """
        SELECT NOM AS code_dfci, ST_MakeValid(geom) AS geom, ST_Area(geom) AS surface_m2,
               ST_Centroid(geom) AS centre
        FROM _dfci WHERE dans AND NOM IS NOT NULL""",
        lues="SELECT * FROM _dfci",
        hors_perimetre=ctx.compter("SELECT * FROM _dfci WHERE NOT dans"),
        rejets="""SELECT 'carreau sans code DFCI' AS motif, NULL AS cle,
                         ST_AsText(ST_Centroid(geom)) AS contenu
                  FROM _dfci WHERE dans AND NOM IS NULL""")
