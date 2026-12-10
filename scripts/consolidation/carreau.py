"""Carreau DFCI × commune et obligations de débroussaillement par commune.

int_carreau_commune : table de pont pour les cartes au carreau DFCI 2 km. Les
faits restent au grain commune (C6 : on agrège, on ne découpe jamais un feu) ;
un carreau reçoit la part de chaque commune qu'il recoupe, avec la surface de
l'intersection et sa surface boisée (BD Forêt). Une valeur communale se
répartit sur les carreaux au prorata de ces surfaces, jamais l'inverse.

int_old_commune : surface soumise aux OLD par commune. Le zonage officiel IGN
traduit déjà la règle légale « terrains à moins de 200 m des bois et landes » :
on l'utilise plutôt que de recalculer un tampon de 200 m (hypothèse journalisée).
"""
from __future__ import annotations

from scripts import meta
from scripts.consolidation.cadre import creer, valeur
from scripts.config import connect, console_utf8


def carreau_commune(con):
    creer(con, "int_carreau_commune", """
        WITH i AS (
            SELECT d.code_dfci, c.code_insee, ST_Intersection(d.geom, c.contour) AS g
            FROM silver_carreau_dfci d JOIN int_commune c ON ST_Intersects(d.geom, c.contour)),
        f AS (
            SELECT i.code_dfci, i.code_insee,
                   sum(ST_Area(ST_Intersection(i.g, fc.geom))) AS m2_foret
            FROM i JOIN int_foret_commune fc
              ON fc.code_insee = i.code_insee AND ST_Intersects(i.g, fc.geom)
            WHERE fc.tfv ILIKE 'Forêt%' GROUP BY ALL)
        SELECT i.code_dfci, i.code_insee, ST_Area(i.g) AS surface_m2,
               coalesce(f.m2_foret, 0) AS surface_foret_m2
        FROM i LEFT JOIN f USING (code_dfci, code_insee)
        WHERE ST_Area(i.g) > 0""", "carreau")
    # Non-perte : le territoire des communes est entièrement réparti sur les carreaux.
    avant = valeur(con, "SELECT sum(surface_m2) FROM int_commune")
    rep = valeur(con, "SELECT sum(surface_m2) FROM int_carreau_commune")
    meta.non_perte(con, "carreau × commune", "surface communale (m²)", avant, rep, 0, tolerance=1e-6)
    avant = valeur(con, "SELECT sum(ST_Area(geom)) FROM int_foret_commune WHERE tfv ILIKE 'Forêt%'")
    rep = valeur(con, "SELECT sum(surface_foret_m2) FROM int_carreau_commune")
    meta.non_perte(con, "carreau × commune", "surface boisée (m²)", avant, rep, 0, tolerance=1e-6)


def old_commune(con):
    creer(con, "int_old_commune", """
        WITH i AS (
            SELECT c.code_insee, ST_Union_Agg(ST_Intersection(o.geom, c.contour)) AS g
            FROM silver_zone_old o JOIN int_commune c ON ST_Intersects(o.geom, c.contour)
            GROUP BY 1)
        SELECT c.code_insee, coalesce(ST_Area(i.g), 0) AS surface_old_m2,
               (SELECT max(millesime) FROM silver_zone_old) AS millesime
        FROM int_commune c LEFT JOIN i USING (code_insee)""", "carreau")


def main():
    con = connect()
    carreau_commune(con)
    old_commune(con)
    con.close()


if __name__ == "__main__":
    console_utf8()
    main()
