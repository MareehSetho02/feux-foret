"""OCS GE 2.0 (IGN) : occupation et usage du sol, premier et dernier millésime par département."""
from __future__ import annotations

import re

DESCRIPTION = ("Polygones OCS GE (couverture code_cs, usage code_us) des départements "
               "33/40/47, deux millésimes chacun, Lambert 93, surfaces en m².")


def construire(ctx):
    parts = []
    for g in ctx.fichiers("**/OCSGE_2-0_GPKG_LAMB93_D*/OCCUPATION_SOL.gpkg"):
        dep, an = re.search(r"_D(\d\d)-(\d{4})/OCCUPATION_SOL", g).groups()
        parts.append(f"SELECT '{dep}' AS num_dep, {an} AS millesime_fichier, id, code_cs, code_us, "
                     f"millesime, source, the_geom FROM ST_Read('{g}')")
    src = " UNION ALL ".join(parts)
    ctx.con.sql(f"CREATE OR REPLACE TEMP TABLE _ocsge AS {src}")
    # Le millésime est porté par le nom du fichier et par l'attribut : ils doivent concorder.
    valide = ("id IS NOT NULL AND code_cs IS NOT NULL AND the_geom IS NOT NULL "
              "AND try_cast(millesime AS INTEGER) = millesime_fichier")
    ctx.ecrire("silver_ocsge", f"""
        SELECT num_dep, millesime_fichier AS millesime, id AS id_ocsge, code_cs, code_us,
               source AS source_saisie, ST_MakeValid(the_geom) AS geom,
               ST_Area(the_geom) AS surface_m2
        FROM _ocsge WHERE {valide}""",
        lues="SELECT * FROM _ocsge",
        rejets=f"""SELECT 'identifiant, code, géométrie ou millésime incohérent' AS motif,
                          id AS cle, num_dep || ' ; ' || coalesce(millesime, '∅') || ' ; '
                          || coalesce(code_cs, '∅') AS contenu
                   FROM _ocsge WHERE NOT ({valide})""")
    ctx.con.sql("DROP TABLE _ocsge")
