"""ADMIN EXPRESS COG 2026 : contours des communes et départements, emprise d'étude."""
from __future__ import annotations

from scripts import registre

DESCRIPTION = ("Communes 33/40/47 au COG 2026 (Lambert 93), départements d'étude et voisins "
               "touchant l'emprise, emprise = union des trois élargie de la marge déclarée.")


def construire(ctx):
    gpkg = ctx.fichier("**/ADE-COG_*.gpkg")
    e = registre.emprise()
    deps = ", ".join(f"'{d}'" for d in e["departements"])
    com = f"ST_Read('{gpkg}', layer='commune')"
    ctx.ecrire("silver_admin_commune", f"""
        SELECT code_insee, nom_officiel AS nom, code_insee_du_departement AS num_dep,
               statut, population, date_du_recensement AS date_recensement,
               -- ADMIN EXPRESS publie la superficie cadastrale en hectares
               superficie_cadastrale::DOUBLE * 10000 AS superficie_cadastrale_m2,
               ST_MakeValid(geometrie) AS geom, ST_Area(geometrie) AS surface_m2,
               2026 AS millesime
        FROM {com} WHERE code_insee_du_departement IN ({deps})""",
        lues=f"SELECT * FROM {com}",
        hors_perimetre=ctx.compter(f"SELECT * FROM {com} WHERE code_insee_du_departement NOT IN ({deps})"))
    dep = f"ST_Read('{gpkg}', layer='departement')"
    # Départements d'étude, plus leurs voisins qui touchent l'emprise (marge comprise) :
    # les voisins servent à qualifier ce qui déborde des contours (limite départementale).
    marge = int(e["marge_m"])
    ctx.con.sql(f"""CREATE OR REPLACE TEMP TABLE _dep AS
        WITH d AS (SELECT * FROM {dep}),
        z AS (SELECT ST_Buffer(ST_Union_Agg(geometrie), {marge}) AS g FROM d WHERE code_insee IN ({deps}))
        SELECT d.*, d.code_insee IN ({deps}) AS dans_etude,
               ST_Intersects(d.geometrie, (SELECT g FROM z)) AS touche
        FROM d""")
    ctx.ecrire("silver_admin_departement", """
        SELECT code_insee AS num_dep, nom_officiel AS nom, code_insee_de_la_region AS code_region,
               dans_etude, ST_MakeValid(geometrie) AS geom, ST_Area(geometrie) AS surface_m2,
               2026 AS millesime
        FROM _dep WHERE touche""",
        lues="SELECT * FROM _dep",
        hors_perimetre=ctx.compter("SELECT * FROM _dep WHERE NOT touche"))
    n = ctx.compter("SELECT * FROM silver_admin_departement WHERE dans_etude")
    ctx.ecrire("silver_emprise", f"""
        SELECT 'emprise' AS code_emprise, {marge} AS marge_m,
               ST_Buffer(ST_Union_Agg(geom), {marge}) AS geom
        FROM silver_admin_departement WHERE dans_etude""",
        lues=n, agregees=n - 1)
