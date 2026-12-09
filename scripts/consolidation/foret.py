"""Occupation forestière et réseau routier par commune (candidats de survivance).

Hypothèses (journal de décisions) :
- TAMPON_FORET_M = 50 m : zone d'influence d'une route sur la forêt ;
- forêt BD Forêt = TFV « Forêt… » ; landes = TFV « Lande… » ;
- masque EFFIS : forêt BD Forêt recouverte par un contour EFFIS postérieur à
  l'édition BD Forêt de son département (forêt brûlée depuis l'édition).
Chaque candidat couvre toutes les communes de son emprise (0 = absence vérifiée,
NULL = non couvert) : la survivance ne doit pas prendre un zéro pour un vide.
"""
from __future__ import annotations

from scripts import meta
from scripts.consolidation.cadre import creer, existe, temp, valeur
from scripts.config import connect

TAMPON_FORET_M = 50
CONIFERES = ("%pin%", "%conif%", "%sapin%", "%douglas%", "%mélèze%")


MOTIFS = ("hors contour – limite départementale", "hors contour – littoral / estuaire",
          "autre", "écart numérique", "doublon d'édition voisine")


def _rejets(con):
    con.sql("""CREATE TABLE IF NOT EXISTS rejet_foret (
        candidat VARCHAR, motif VARCHAR, cle VARCHAR, num_dep VARCHAR, surface_m2 DOUBLE,
        run_id VARCHAR)""")


def repartir(con, candidat: str, source_sql: str, pieces: str, tolerance: float = 1e-4):
    """Découpe les polygones d'un candidat forêt par commune et prouve la non-perte.

    `source_sql` fournit au moins (cle, num_dep, geom) ; ses autres colonnes sont
    reportées sur chaque morceau. Pièces : `pieces` = ST_Intersection(geom, contour)
    avec la commune. Une source éditée par département (num_dep renseigné) n'est
    répartie qu'entre les communes de SON département : chaque édition déborde
    d'environ 100 m et les éditions voisines se recouvrent (même logique que les
    tronçons BD TOPO, D-CONSO-58). Ce qui n'est attribué à aucune commune est
    ventilé par motif dans rejet_foret (surface et département de chaque ligne) :
    - doublon d'édition voisine : partie du reste dans un AUTRE département d'étude,
                              déjà couverte par l'édition de ce département ;
    - limite départementale : partie du reste située dans un département voisin ;
    - littoral / estuaire   : partie du reste hors de tout département (mer, estuaire) ;
    - autre                 : partie du reste dans un département d'étude, hors de
                              toute commune (interstice entre contours) ;
    - écart numérique       : reste comptable moins surface du reste géométrique.
    Non-perte : surface source = surface des morceaux + surface rejetée.
    """
    _rejets(con)
    temp(con, "_src", f"{source_sql}")
    creer(con, pieces, """
        SELECT s.* EXCLUDE (geom), c.code_insee, ST_Intersection(s.geom, c.contour) AS geom
        FROM _src s JOIN int_commune c
          ON ST_Intersects(s.geom, c.contour) AND (s.num_dep IS NULL OR c.num_dep = s.num_dep)""",
          "foret")
    temp(con, "_reste", f"""SELECT s.cle, s.num_dep, s.geom,
               ST_Area(s.geom) - coalesce(p.m2, 0) AS reste
        FROM _src s LEFT JOIN (SELECT cle, sum(ST_Area(geom)) AS m2 FROM {pieces} GROUP BY 1) p
             USING (cle)
        WHERE ST_Area(s.geom) - coalesce(p.m2, 0) > 1e-3""")
    temp(con, "_reste_g", """WITH u AS (
            SELECT r.cle, ST_Union_Agg(c.contour) AS g
            FROM _reste r JOIN int_commune c
              ON ST_Intersects(r.geom, c.contour) AND (r.num_dep IS NULL OR c.num_dep = r.num_dep)
            GROUP BY 1)
        SELECT r.cle, r.num_dep, r.reste,
               CASE WHEN u.g IS NULL THEN r.geom ELSE ST_Difference(r.geom, u.g) END AS g
        FROM _reste r LEFT JOIN u USING (cle)""")
    temp(con, "_ventile", """WITH d AS (
            SELECT r.cle, sum(ST_Area(ST_Intersection(r.g, d.geom))) FILTER (NOT d.dans_etude) AS voisin,
                   sum(ST_Area(ST_Intersection(r.g, d.geom)))
                       FILTER (d.dans_etude AND (r.num_dep IS NULL OR d.num_dep = r.num_dep)) AS etude,
                   sum(ST_Area(ST_Intersection(r.g, d.geom)))
                       FILTER (d.dans_etude AND d.num_dep <> r.num_dep) AS doublon
            FROM _reste_g r JOIN silver_admin_departement d ON ST_Intersects(r.g, d.geom)
            GROUP BY 1)
        SELECT r.cle, r.num_dep, r.reste, ST_Area(r.g) AS aire,
               coalesce(d.voisin, 0) AS voisin, coalesce(d.etude, 0) AS etude,
               coalesce(d.doublon, 0) AS doublon
        FROM _reste_g r LEFT JOIN d USING (cle)""")
    con.sql(f"DELETE FROM rejet_foret WHERE candidat = '{candidat}'")
    m = [x.replace("'", "''") for x in MOTIFS]   # motifs littéraux SQL
    con.sql(f"""INSERT INTO rejet_foret
        SELECT '{candidat}', motif, cle, num_dep, m2, '{meta.RUN_ID}' FROM (
            SELECT cle, num_dep, '{m[0]}' AS motif, voisin AS m2 FROM _ventile
            UNION ALL SELECT cle, num_dep, '{m[1]}', aire - voisin - etude - doublon FROM _ventile
            UNION ALL SELECT cle, num_dep, '{m[4]}', doublon FROM _ventile
            UNION ALL SELECT cle, num_dep, '{m[2]}', etude FROM _ventile
            UNION ALL SELECT cle, num_dep, '{m[3]}', reste - aire FROM _ventile)
        WHERE abs(m2) > 1e-3""")
    avant = valeur(con, "SELECT sum(ST_Area(geom)) FROM _src")
    rep = valeur(con, f"SELECT sum(ST_Area(geom)) FROM {pieces}")
    rej = valeur(con, f"SELECT sum(surface_m2) FROM rejet_foret WHERE candidat = '{candidat}'")
    meta.non_perte(con, f"forêt {candidat} × commune", "surface (m²)", avant, rep, rej,
                   tolerance=tolerance)


def foret_bdforet(con):
    # Morceaux de formations végétales découpés par commune (contour survivant) :
    # int_foret_commune.geom = ST_Intersection(silver_foret.geom, int_commune.contour).
    repartir(con, "BDFORET", """
        SELECT id_foret AS cle, num_dep, num_dep AS num_dep_edition, millesime, date_edition,
               code_tfv, tfv, essence, geom FROM silver_foret""", "int_foret_commune")
    conif = " OR ".join(f"essence ILIKE '{p}'" for p in CONIFERES)
    creer(con, "int_foret_commune_bdforet", f"""
        WITH s AS (SELECT code_insee, ST_Area(geom) AS m2, tfv, essence, millesime FROM int_foret_commune),
        agg AS (
            SELECT code_insee,
                   sum(m2) FILTER (tfv ILIKE 'Forêt%')                                AS surface_foret_m2,
                   sum(m2) FILTER (tfv ILIKE 'Forêt%' AND ({conif}))                  AS surface_coniferes_m2,
                   sum(m2) FILTER (essence ILIKE '%pin maritime%')                    AS surface_pin_maritime_m2,
                   sum(m2) FILTER (tfv ILIKE 'Lande%')                                AS surface_lande_m2,
                   sum(m2) FILTER (tfv ILIKE '%sans couvert%')                        AS surface_sans_couvert_m2,
                   min(millesime) AS millesime
            FROM s GROUP BY code_insee)
        SELECT c.code_insee,
               coalesce(a.surface_foret_m2, 0)        AS surface_foret_m2,
               coalesce(a.surface_coniferes_m2, 0)    AS surface_coniferes_m2,
               coalesce(a.surface_pin_maritime_m2, 0) AS surface_pin_maritime_m2,
               coalesce(a.surface_lande_m2, 0)        AS surface_lande_m2,
               coalesce(a.surface_sans_couvert_m2, 0) AS surface_sans_couvert_m2,
               coalesce(a.millesime, m.millesime)     AS millesime
        FROM int_commune c LEFT JOIN agg a USING (code_insee)
        LEFT JOIN (SELECT num_dep, min(millesime) AS millesime FROM silver_foret GROUP BY 1) m
               ON m.num_dep = c.num_dep""", "foret")


def foret_ocsge(con):
    if not existe(con, "silver_ocsge"):
        return
    # Couverture CS2.1.1.x : formations arborées (feuillus, conifères, mixtes).
    # Millésime le plus récent de chaque département.
    repartir(con, "OCSGE", """
        WITH recent AS (SELECT num_dep, max(millesime) AS millesime FROM silver_ocsge GROUP BY 1)
        SELECT o.num_dep || '|' || o.millesime || '|' || o.id_ocsge AS cle, o.num_dep,
               o.millesime, o.code_cs, o.geom
        FROM silver_ocsge o JOIN recent USING (num_dep, millesime)
        WHERE o.code_cs LIKE 'CS2.1.1%'""", "int_foret_morceau_ocsge")
    creer(con, "int_foret_commune_ocsge", """
        WITH recent AS (SELECT num_dep, max(millesime) AS millesime FROM silver_ocsge GROUP BY 1),
        inter AS (SELECT code_insee, sum(ST_Area(geom)) AS m2 FROM int_foret_morceau_ocsge GROUP BY 1)
        SELECT c.code_insee, coalesce(i.m2, 0) AS surface_foret_m2, r.millesime
        FROM int_commune c JOIN recent r USING (num_dep) LEFT JOIN inter i USING (code_insee)""",
          "foret")


def foret_clc(con):
    if not existe(con, "silver_clc"):
        return
    # silver_clc couvre l'emprise + 2 km : les polygones des départements voisins
    # tombent dans le motif « limite départementale » (attendu, pas une perte).
    repartir(con, "CLC", """
        SELECT id_clc AS cle, NULL::VARCHAR AS num_dep, code_clc, millesime, geom
        FROM silver_clc WHERE code_clc IN ('311', '312', '313')""", "int_foret_morceau_clc")
    creer(con, "int_foret_commune_clc", """
        WITH inter AS (SELECT code_insee, sum(ST_Area(geom)) AS m2 FROM int_foret_morceau_clc GROUP BY 1)
        SELECT c.code_insee, coalesce(i.m2, 0) AS surface_foret_m2,
               (SELECT max(millesime) FROM silver_clc) AS millesime
        FROM int_commune c LEFT JOIN inter i USING (code_insee)""", "foret")


def masque_effis(con):
    if not existe(con, "silver_surface_brulee_effis"):
        return
    # Par polygone de forêt BD Forêt : union des contours EFFIS postérieurs à
    # l'édition de son département (deux feux sur le même bois ne comptent qu'une
    # fois), puis répartition par commune comme les autres candidats.
    repartir(con, "EFFIS", """
        SELECT f.id_foret AS cle, f.num_dep,
               ST_Intersection(f.geom, ST_Union_Agg(e.geom)) AS geom
        FROM silver_foret f
        JOIN silver_surface_brulee_effis e
          ON ST_Intersects(f.geom, e.geom) AND CAST(e.debut_utc AS DATE) > f.date_edition
        WHERE f.tfv ILIKE 'Forêt%'
        GROUP BY f.id_foret, f.num_dep, f.geom""", "int_foret_brulee_morceau_effis")
    # par essence aussi : la forêt brûlée est soustraite de la forêt, des conifères et
    # du pin maritime sur pied (D-CONSO-123)
    conif = " OR ".join(f"f.essence ILIKE '{p}'" for p in CONIFERES)
    creer(con, "int_foret_brulee_commune_effis", f"""
        WITH agg AS (SELECT b.code_insee, sum(ST_Area(b.geom)) AS m2,
                            sum(ST_Area(b.geom)) FILTER ({conif}) AS m2_coniferes,
                            sum(ST_Area(b.geom)) FILTER (f.essence ILIKE '%pin maritime%') AS m2_pin
                     FROM int_foret_brulee_morceau_effis b JOIN silver_foret f ON f.id_foret = b.cle
                     GROUP BY 1)
        SELECT c.code_insee, coalesce(a.m2, 0) AS surface_foret_brulee_m2,
               coalesce(a.m2_coniferes, 0) AS surface_coniferes_brulee_m2,
               coalesce(a.m2_pin, 0) AS surface_pin_maritime_brulee_m2
        FROM int_commune c LEFT JOIN agg a USING (code_insee)""", "foret")


def reseau(con):
    creer(con, "int_zone_foret_commune", f"""
        SELECT code_insee, ST_Buffer(ST_Union_Agg(geom), {TAMPON_FORET_M}) AS geom
        FROM int_foret_commune WHERE tfv ILIKE 'Forêt%' OR tfv ILIKE 'Lande%'
        GROUP BY code_insee""", "foret")
    # Zone découpée par le carroyage DFCI (les carreaux partitionnent le plan) : les
    # intersections portent sur de petits morceaux au lieu d'un multipolygone communal
    # géant. Même longueur, à la mesure près des tronçons posés sur un bord de carreau.
    temp(con, "_zone_morceau", """SELECT z.code_insee, ST_Intersection(z.geom, k.geom) AS geom
        FROM int_zone_foret_commune z JOIN silver_carreau_dfci k ON ST_Intersects(z.geom, k.geom)""")
    meta.non_perte(con, "zone forêt × carreau", "surface (m²)",
                   valeur(con, "SELECT sum(ST_Area(geom)) FROM int_zone_foret_commune"),
                   valeur(con, "SELECT sum(ST_Area(geom)) FROM _zone_morceau"), 0, tolerance=1e-6)
    temp(con, "_route_foret", """SELECT z.code_insee, r.classe, ST_Length(ST_Intersection(r.geom, z.geom)) AS m
        FROM silver_route r JOIN _zone_morceau z ON ST_Intersects(r.geom, z.geom)
        WHERE r.classe <> 'autre'""")
    creer(con, "int_route_foret_commune", """
        WITH r AS (
            SELECT code_insee,
                   sum(m) FILTER (classe = 'route revêtue')      AS routes,
                   sum(m) FILTER (classe = 'chemin carrossable') AS chemins,
                   sum(m) FILTER (classe = 'sentier')            AS sentiers
            FROM _route_foret GROUP BY 1)
        SELECT c.code_insee, coalesce(r.routes, 0) AS longueur_routes_foret_m,
               coalesce(r.chemins, 0) AS longueur_chemins_foret_m,
               coalesce(r.sentiers, 0) AS longueur_sentiers_foret_m,
               (SELECT max(millesime) FROM silver_route) AS millesime
        FROM int_commune c LEFT JOIN r USING (code_insee)""", "foret")
    for an in (2019, 2024):
        creer(con, f"int_trafic_foret_commune_{an}", f"""
            WITH t AS (
                SELECT z.code_insee,
                       sum(ST_Length(ST_Intersection(t.geom, z.geom)) / 1000 * t.tmja) AS vkm
                FROM silver_tmja t JOIN _zone_morceau z ON ST_Intersects(t.geom, z.geom)
                WHERE t.millesime = {an} AND t.tmja IS NOT NULL GROUP BY 1)
            SELECT c.code_insee, coalesce(t.vkm, 0) AS vehicules_km_jour_foret, {an} AS millesime
            FROM int_commune c LEFT JOIN t USING (code_insee)""", "foret")


def main():
    con = connect()
    foret_bdforet(con)
    foret_ocsge(con)
    foret_clc(con)
    masque_effis(con)
    reseau(con)
    con.close()


if __name__ == "__main__":
    main()
