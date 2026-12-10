"""Territoire : versions de communes (SCD 2), attributs survivants, emprise.

int_commune_version : une ligne par version de commune (code INSEE × période
de validité), construite depuis les événements du COG (fusions, scissions,
changements de code depuis 2003) datés au jour près quand le fichier des
mouvements donne la date exacte. Validité [valide_du, valide_au[ ; 9999-12-31
pour la version courante. Règles :
- un code apparaît (début de validité) quand il est code final d'un événement
  sans ligne « lui-même → lui-même » (scission, changement de code, commune
  nouvelle à code nouveau) ; sinon il existe depuis le 01/01/2003 ;
- un code disparaît quand il est code initial d'un événement sans ligne
  « lui-même → lui-même » (commune absorbée, changement de code) ;
- un événement où le code garde son code (absorbante, commune scindée) change
  son territoire : nouvelle version (type 2).

int_commune : communes 2026 de l'emprise et leurs attributs survivants
(population, contour), chacun avec sa source (regles_survivance.csv).
"""
from __future__ import annotations

from scripts import registre
from scripts.consolidation import survivance
from scripts.consolidation.cadre import creer, temp, valeur
from scripts.config import connect, console_utf8

DEBUT_COG = "2003-01-01"   # première géographie de la table de passage
FIN_OUVERTE = "9999-12-31"


def versions(con):
    deps = "(" + ", ".join(f"'{d}'" for d in registre.emprise()["departements"]) + ")"
    temp(con, "_ev", """SELECT e.*, EXISTS (SELECT 1 FROM silver_evenement_commune s
                            WHERE s.type_evenement = e.type_evenement AND s.annee_cog = e.annee_cog
                              AND s.code_insee_initial = e.code_insee_final
                              AND s.code_insee_final = e.code_insee_final) AS fin_garde_code,
               EXISTS (SELECT 1 FROM silver_evenement_commune s
                       WHERE s.type_evenement = e.type_evenement AND s.annee_cog = e.annee_cog
                         AND s.code_insee_initial = e.code_insee_initial
                         AND s.code_insee_final = e.code_insee_initial) AS ini_garde_code
        FROM silver_evenement_commune e""")
    creer(con, "int_commune_version", f"""
        WITH codes AS (
            SELECT code_insee_historique AS code_insee, code_insee AS code_insee_2026
            FROM silver_passage_commune WHERE left(code_insee_historique, 2) IN {deps}),
        debut AS (
            SELECT code_insee_final AS code_insee, min(date_effet) AS d FROM _ev
            WHERE code_insee_final <> code_insee_initial AND NOT fin_garde_code GROUP BY 1),
        fin AS (
            SELECT code_insee_initial AS code_insee, min(date_effet) AS d FROM _ev
            WHERE code_insee_final <> code_insee_initial AND NOT ini_garde_code GROUP BY 1),
        bornes AS (
            SELECT c.code_insee, coalesce(debut.d, DATE '{DEBUT_COG}') AS d FROM codes c
            LEFT JOIN debut USING (code_insee)
            UNION
            SELECT c.code_insee, coalesce(fin.d, DATE '{FIN_OUVERTE}') FROM codes c
            LEFT JOIN fin USING (code_insee)
            UNION   -- changements de territoire : le code est gardé
            SELECT code_insee_initial, date_effet FROM _ev
            WHERE code_insee_initial = code_insee_final),
        bornes_ok AS (   -- bornes comprises dans la vie du code
            SELECT b.* FROM bornes b
            JOIN codes c USING (code_insee)
            LEFT JOIN debut USING (code_insee) LEFT JOIN fin USING (code_insee)
            WHERE b.d >= coalesce(debut.d, DATE '{DEBUT_COG}')
              AND b.d <= coalesce(fin.d, DATE '{FIN_OUVERTE}')),
        periodes AS (
            SELECT code_insee, d AS valide_du,
                   lead(d) OVER (PARTITION BY code_insee ORDER BY d) AS valide_au
            FROM bornes_ok)
        SELECT p.code_insee, p.valide_du, p.valide_au, c.code_insee_2026,
               left(p.code_insee, 2) AS num_dep,
               row_number() OVER (PARTITION BY p.code_insee ORDER BY p.valide_du) AS num_version,
               p.valide_au = DATE '{FIN_OUVERTE}' AS courante,
               -- clé de substitution stable (indépendante de l'ordre de chargement)
               ('0x' || left(md5('commune|' || p.code_insee || '|' || p.valide_du), 15))::BIGINT
                   AS commune_sk
        FROM periodes p JOIN codes c USING (code_insee)
        WHERE p.valide_au IS NOT NULL""", "territoire")


def communes(con):
    """Communes 2026 de l'emprise (ADMIN EXPRESS) et attributs survivants."""
    base = "SELECT code_insee FROM silver_admin_commune"
    creer(con, "int_commune", f"""
        WITH s AS ({survivance.appliquer(con, 'commune', base, ['population', 'contour'])})
        SELECT s.*, a.nom, a.num_dep, ST_Area(s.contour) AS surface_m2,
               ST_PointOnSurface(s.contour) AS point_interieur
        FROM s JOIN silver_admin_commune a USING (code_insee)""", "territoire")
    n_admin = valeur(con, "SELECT count(*) FROM silver_admin_commune")
    n_geo = valeur(con, "SELECT count(*) FROM silver_commune")
    if n_admin != n_geo:
        print(f"  ! communes ADMIN EXPRESS ({n_admin}) ≠ geo.api ({n_geo})")


def main():
    con = connect()
    versions(con)
    communes(con)
    con.close()


if __name__ == "__main__":
    console_utf8()
    main()
