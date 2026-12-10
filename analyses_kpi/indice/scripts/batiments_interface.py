"""Bâtiments d'habitation à moins de 200 m de la forêt (zone des OLD), par commune et par année d'apparition.

    python -m analyses_kpi.indice.scripts.batiments_interface

Le sous-KPI « interface forêt-habitation » de l'arbre (docs/cadrage/arbre_kpi.md) n'a pas encore
de table dans l'entrepôt : la couche `batiment` de la BD TOPO n'est pas ingérée. Ce script la lit
directement dans les GeoPackage bruts (data/raw/bdtopo), sans rien écrire dans l'entrepôt.

Règles :
- bâtiment d'habitation : usage_1 ou usage_2 = « Résidentiel », ou nombre_de_logements > 0 ;
  bâtiments en service seulement, constructions légères exclues ;
- « à moins de 200 m de la forêt » : centroïde du bâtiment dans le zonage des obligations légales
  de débroussaillement (silver_zone_old), qui couvre les massifs et leur bande de 200 m ;
- commune : celle dont le contour 2026 (int_commune) contient le centroïde ;
- année d'apparition (date_d_apparition) gardée, pour compter, saison par saison, les seuls
  bâtiments déjà présents (pas de fuite du futur). Année inconnue : bâtiment supposé présent.

Sortie : analyses_kpi/indice/donnees/batiments_interface.csv
(code_insee, annee_apparition, nb_batiments), plus un total par commune.
"""
from __future__ import annotations

import glob
import pathlib
import time

import duckdb

from scripts.config import RAW, WAREHOUSE, console_utf8

SORTIE = pathlib.Path(__file__).resolve().parents[1] / "donnees"


def main():
    console_utf8()
    SORTIE.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.sql("INSTALL spatial; LOAD spatial;")
    con.sql(f"ATTACH '{WAREHOUSE.as_posix()}' AS w (READ_ONLY)")
    t = time.time()
    # Morceaux de zone OLD par commune : le centroïde qui tombe dedans donne à la fois
    # l'appartenance à l'interface et la commune.
    con.sql("""
        CREATE TABLE morceau AS
        SELECT c.code_insee, ST_Intersection(o.geom, c.contour) AS g
        FROM w.silver_zone_old o JOIN w.int_commune c ON ST_Intersects(o.geom, c.contour)""")
    con.sql("CREATE TABLE morceau_simple AS SELECT code_insee, unnest(ST_Dump(g)).geom AS g FROM morceau")
    print("morceaux OLD × commune :", con.sql("SELECT count(*) FROM morceau_simple").fetchall()[0][0],
          f"({time.time() - t:.0f} s)")
    fichiers = sorted(glob.glob(str(RAW / "bdtopo" / "**" / "*.gpkg"), recursive=True))
    con.sql("CREATE TABLE bat (dep VARCHAR, annee INTEGER, pt GEOMETRY)")
    for f in fichiers:
        t = time.time()
        con.execute(f"""
            INSERT INTO bat
            SELECT ? , year(date_d_apparition), ST_Centroid(geometrie)
            FROM st_read('{pathlib.Path(f).as_posix()}', layer='batiment')
            WHERE etat_de_l_objet = 'En service' AND NOT coalesce(construction_legere, false)
              AND (usage_1 = 'Résidentiel' OR usage_2 = 'Résidentiel'
                   OR coalesce(nombre_de_logements, 0) > 0)""", [pathlib.Path(f).name[19:23]])
        print(pathlib.Path(f).name, con.sql("SELECT count(*) FROM bat").fetchall()[0][0],
              f"({time.time() - t:.0f} s)")
    t = time.time()
    res = con.sql("""
        SELECT m.code_insee, b.annee AS annee_apparition, count(*) AS nb_batiments
        FROM bat b JOIN morceau_simple m ON ST_Intersects(m.g, b.pt)
        GROUP BY ALL ORDER BY ALL""").df()
    print(f"jointure spatiale : {time.time() - t:.0f} s, {res['nb_batiments'].sum()} bâtiments dans l'interface")
    res.to_csv(SORTIE / "batiments_interface.csv", index=False)
    print("écrit :", SORTIE / "batiments_interface.csv")


if __name__ == "__main__":
    main()
