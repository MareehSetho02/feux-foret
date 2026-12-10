"""Zonage des obligations légales de débroussaillement (IGN, version LIGHT)."""
from __future__ import annotations

DESCRIPTION = ("Zones soumises aux OLD qui touchent l'emprise : département sur 2 caractères, "
               "date d'intégration typée, Lambert 93.")


def construire(ctx):
    gpkg = ctx.fichier("**/DEBROUSSAILLEMENT_*.gpkg")
    # La couche déclare IGNF:LAMB93, mêmes paramètres qu'EPSG:2154 : on réétiquette
    # la projection, sans reprojeter (aucune coordonnée ne change).
    ctx.con.sql(f"""CREATE OR REPLACE TEMP TABLE _old AS
        SELECT ID, DEPT, SOURCE, DATE_INTEG, ST_SetCRS(geom, 'EPSG:2154') AS geom
        FROM ST_Read('{gpkg}')""")
    ctx.con.sql("""CREATE OR REPLACE TEMP TABLE _old AS
        SELECT *, ST_Intersects(geom, (SELECT geom FROM silver_emprise)) AS dans FROM _old""")
    valide = "try_strptime(DATE_INTEG, '%d/%m/%y') IS NOT NULL AND ID IS NOT NULL"
    ctx.ecrire("silver_zone_old", f"""
        SELECT ID AS id_zone_old,
               right(DEPT, 2) AS num_dep,           -- '033' → '33'
               SOURCE AS source_zonage,
               CAST(strptime(DATE_INTEG, '%d/%m/%y') AS DATE) AS date_integration,
               ST_MakeValid(geom) AS geom, ST_Area(ST_MakeValid(geom)) AS surface_m2,
               2026 AS millesime
        FROM _old WHERE dans AND {valide}""",
        lues="SELECT * FROM _old",
        hors_perimetre=ctx.compter("SELECT * FROM _old WHERE NOT dans"),
        rejets=f"""SELECT 'identifiant ou date illisible' AS motif, ID AS cle,
                          DEPT || ' ; ' || coalesce(DATE_INTEG, '∅') AS contenu
                   FROM _old WHERE dans AND NOT ({valide})""")
