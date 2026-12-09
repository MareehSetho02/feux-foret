"""BD TOPO v3.5 : tronçons de route en service (hors bacs et liaisons)."""
from __future__ import annotations

import re

DESCRIPTION = "Tronçons de route BD TOPO en service, classés (revêtue, chemin, sentier)."
CLASSES = {  # nature BD TOPO → classe d'exposition (table de correspondance des codes)
    "route revêtue": ("Type autoroutier", "Route à 2 chaussées", "Route à 1 chaussée", "Bretelle",
                      "Rond-point"),
    "chemin carrossable": ("Route empierrée", "Chemin"),
    "sentier": ("Sentier", "Piste cyclable", "Escalier"),
}
EXCLUS = ("Bac ou liaison maritime", "Bac ou liaison fluviale")


def construire(ctx):
    parts = []
    for g in ctx.fichiers("BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D0*/**/*.gpkg"):
        dep, edition = re.search(r"_D0(\d\d)_(\d{4}-\d\d-\d\d)", g).groups()
        parts.append(f"""
            SELECT '{dep}' AS num_dep, '{edition}'::DATE AS date_edition, cleabs, nature,
                   importance, insee_commune_gauche, insee_commune_droite, etat_de_l_objet,
                   ST_Force2D(geometrie) AS geom
            FROM ST_Read('{g}', layer='troncon_de_route')""")
    ctx.con.sql(f"CREATE OR REPLACE TEMP TABLE _troncon AS {' UNION ALL '.join(parts)}")
    case = " ".join(f"WHEN nature IN ({', '.join(repr(n) for n in v)}) THEN '{k}'"
                    for k, v in CLASSES.items())
    garde = (f"coalesce(etat_de_l_objet, 'En service') = 'En service' "
             f"AND nature NOT IN ({', '.join(repr(n) for n in EXCLUS)})")
    # Chaque paquet départemental déborde sur ses voisins : un tronçon frontalier
    # est livré à l'identique dans 2 ou 3 paquets. On garde la copie du département
    # de sa commune de gauche (à défaut de droite, puis le plus petit) ; les autres
    # copies vont en rejet. Sans cela, un tronçon frontalier compte deux fois.
    ctx.con.sql(f"""CREATE OR REPLACE TEMP TABLE _troncon AS
        SELECT *, row_number() OVER (
                   PARTITION BY cleabs
                   ORDER BY num_dep = left(insee_commune_gauche, 2) DESC NULLS LAST,
                            num_dep = left(insee_commune_droite, 2) DESC NULLS LAST,
                            num_dep) AS copie
        FROM _troncon""")
    ctx.ecrire("silver_route", f"""
        SELECT num_dep, cleabs AS id_troncon, nature, importance, insee_commune_gauche,
               insee_commune_droite, CASE {case} ELSE 'autre' END AS classe, geom,
               ST_Length(geom) AS longueur_m, date_edition AS millesime
        FROM _troncon WHERE {garde} AND copie = 1""",
        lues="SELECT * FROM _troncon",
        # Tronçons hors service et bacs : hors du périmètre « routes empruntables »
        hors_perimetre=ctx.compter(f"SELECT * FROM _troncon WHERE NOT ({garde})"),
        rejets=f"""SELECT 'copie d''un tronçon livré par un autre département' AS motif,
                          cleabs AS cle, num_dep AS contenu
                   FROM _troncon WHERE {garde} AND copie > 1""")
