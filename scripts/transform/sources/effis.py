"""EFFIS : surfaces brûlées cartographiées (couche modis.ba.poly), emprise + 2 km."""
from __future__ import annotations

DESCRIPTION = "Contours des surfaces brûlées EFFIS dans l'emprise, Lambert 93, surfaces en m²."


def construire(ctx):
    shp = ctx.fichier("effis_modis_ba_poly/modis.ba.poly.shp")
    con = ctx.con
    con.sql(f"""CREATE OR REPLACE TEMP TABLE _effis AS
        SELECT *, ST_Transform(geom, 'OGC:CRS84', 'EPSG:2154') AS geom_l93
        FROM ST_Read('{shp}')""")
    emprise = "(SELECT geom FROM silver_emprise)"
    dans = f"ST_Intersects(geom_l93, {emprise})"
    con.sql(f"CREATE OR REPLACE TEMP TABLE _effis_in AS SELECT * FROM _effis WHERE {dans}")
    # FIREDATE est publiée avec ou sans millisecondes (« 2022-09-13 12:45:11.794 »).
    valide = ("try_cast(FIREDATE AS TIMESTAMP) IS NOT NULL "
              "AND try_cast(AREA_HA AS DOUBLE) IS NOT NULL AND geom_l93 IS NOT NULL")
    ctx.ecrire("silver_surface_brulee_effis", f"""
        SELECT id AS id_effis,
               CAST(FIREDATE AS TIMESTAMP) AS debut_utc,
               try_cast(FINALDATE AS TIMESTAMP) AS fin_utc,
               try_cast(LASTUPDATE AS TIMESTAMP) AS maj_utc,
               COUNTRY AS pays, PROVINCE AS province, COMMUNE AS commune_libelle,
               -- EFFIS publie la surface en hectares : convertie en m²
               AREA_HA::DOUBLE * 10000 AS surface_m2,
               try_cast(BROADLEA AS DOUBLE) AS part_feuillus_pct,
               try_cast(CONIFER AS DOUBLE) AS part_coniferes_pct,
               try_cast(MIXED AS DOUBLE) AS part_mixte_pct,
               try_cast(SCLEROPH AS DOUBLE) AS part_sclerophylle_pct,
               try_cast(TRANSIT AS DOUBLE) AS part_transition_pct,
               try_cast(AGRIAREAS AS DOUBLE) AS part_agricole_pct,
               try_cast(ARTIFSURF AS DOUBLE) AS part_artificielle_pct,
               CLASS AS classe, ST_MakeValid(geom_l93) AS geom,
               ST_Area(ST_MakeValid(geom_l93)) AS surface_contour_m2
        FROM _effis_in WHERE {valide}""",
        lues="SELECT * FROM _effis",
        hors_perimetre=ctx.compter("SELECT * FROM _effis") - ctx.compter("SELECT * FROM _effis_in"),
        rejets=f"""SELECT 'date, surface ou géométrie illisible' AS motif, id AS cle,
                          FIREDATE || ' ; ' || AREA_HA AS contenu
                   FROM _effis_in WHERE NOT ({valide})""")
