"""TMJA du réseau routier national : millésimes 2019 et 2024, schémas harmonisés."""
from __future__ import annotations

DESCRIPTION = "Sections TMJA 2019 et 2024 en 33/40/47 ; noms, types et unités harmonisés."


def construire(ctx):
    f19 = ctx.fichier("tmja2019-shp/**/TMJA2019.shp")
    f24 = ctx.fichier("tmja-rrnc-2024-shp/**/TMJA_RRNc_2024.shp")
    # 2019 : TMJA entier, ratio_PL, géométrie sans SCR déclaré (Lambert 93 par la
    # notice) ; 2024 : tmja en texte, pctPL, SCR Lambert 93 déclaré.
    src = f"""
        SELECT 2019 AS millesime, route, depPrD, prD, prF, TMJA::DOUBLE AS tmja,
               ratio_PL::DOUBLE AS part_pl, anneeMesur::INTEGER AS annee_mesure,
               concession, ST_Force2D(geom)::GEOMETRY AS geom
        FROM ST_Read('{f19}')
        UNION ALL
        SELECT 2024, route, depPrD, prD, prF, try_cast(tmja AS DOUBLE), pctPL::DOUBLE,
               try_cast(anneeMesur AS INTEGER), concession, ST_Force2D(geom)::GEOMETRY
        FROM ST_Read('{f24}')"""
    ctx.con.sql(f"CREATE OR REPLACE TEMP TABLE _tmja AS {src}")
    dans = f"lpad(CAST(depPrD AS VARCHAR), 2, '0') IN ({ctx.deps_sql})"
    ctx.ecrire("silver_tmja", f"""
        SELECT millesime, route, lpad(CAST(depPrD AS VARCHAR), 2, '0') AS num_dep, prD AS pr_debut,
               prF AS pr_fin, tmja, part_pl AS part_pl_pct, annee_mesure, concession,
               ST_SetCRS(geom, 'EPSG:2154') AS geom, ST_Length(geom) AS longueur_m
        FROM _tmja WHERE {dans}""",
        lues="SELECT * FROM _tmja", hors_perimetre=ctx.compter(f"SELECT * FROM _tmja WHERE NOT {dans}"))
