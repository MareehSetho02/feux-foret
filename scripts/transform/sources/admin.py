"""ADMIN EXPRESS COG 2026 : contours des communes et départements, emprise d'étude."""
from __future__ import annotations

from scripts import registre

DESCRIPTION = ("Communes et départements 33/40/47 au COG 2026 (Lambert 93), et emprise "
               "d'étude = union des trois départements élargie de la marge déclarée.")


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
    ctx.ecrire("silver_admin_departement", f"""
        SELECT code_insee AS num_dep, nom_officiel AS nom, code_insee_de_la_region AS code_region,
               ST_MakeValid(geometrie) AS geom, ST_Area(geometrie) AS surface_m2, 2026 AS millesime
        FROM {dep} WHERE code_insee IN ({deps})""",
        lues=f"SELECT * FROM {dep}",
        hors_perimetre=ctx.compter(f"SELECT * FROM {dep} WHERE code_insee NOT IN ({deps})"))
    n = ctx.compter("SELECT * FROM silver_admin_departement")
    ctx.ecrire("silver_emprise", f"""
        SELECT 'emprise' AS code_emprise, {int(e['marge_m'])} AS marge_m,
               ST_Buffer(ST_Union_Agg(geom), {int(e['marge_m'])}) AS geom
        FROM silver_admin_departement""",
        lues=n, agregees=n - 1)
