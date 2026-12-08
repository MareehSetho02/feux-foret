"""Couche Gold : tables d'analyse au grain de la décision.

Indicateurs produits (codes de docs/sources/indicateurs-x-donnees.md) :
    gold_mdf_jour            P3.1  indice Météo des forêts, département × jour (J1, J2, révision)
    gold_feu_cause           P1.2  cause de chaque feu, famille de causalité, degré de certitude
    gold_commune_combustible P3.2  combustible par commune (BD Forêt)
    gold_commune_route       P4.5  routes en zone forestière et trafic par commune
    gold_commune_tourisme    P4.2  capacité et pression touristiques par commune
    gold_commune_saison      P4.9  antécédents (saisons strictement antérieures) + feux de la saison
    gold_commune_jour        évaluation : commune × jour de saison, feux et niveau MDF

Usage : python -m scripts.transform.gold [table ...]
"""
from __future__ import annotations

import argparse

from scripts.config import ANNEE_DEBUT, ANNEE_FIN, GOLD, connect

# Zone d'influence d'une route sur la forêt : un départ en bord de voie touche
# la végétation située à quelques dizaines de mètres. 50 m est une hypothèse
# documentée (paramètre à discuter avec le SDIS 33).
TAMPON_FORET_M = 50


def _export(con, table: str):
    GOLD.mkdir(parents=True, exist_ok=True)
    types = dict(con.sql(f"SELECT column_name, column_type FROM (DESCRIBE {table})").fetchall())
    sel = ", ".join(f"ST_AsWKB({c}) AS {c}" if t.startswith("GEOMETRY") else c
                    for c, t in types.items())
    con.sql(f"COPY (SELECT {sel} FROM {table}) TO '{(GOLD / table).as_posix()}.parquet' (FORMAT parquet)")
    n = con.sql(f"SELECT count(*) FROM {table}").fetchall()[0][0]
    print(f"  {table:<28} {n:>10,} lignes")


# ------------------------------------------------------------------ P3.1 MDF
def mdf_jour(con):
    """Un niveau J1 et un niveau J2 par département et date de validité.
    `revision` = niveau J1 − niveau J2 émis la veille pour la même date."""
    con.sql("""
        CREATE OR REPLACE TABLE gold_mdf_jour AS
        SELECT num_dep, date_validite AS date,
               max(niveau) FILTER (echeance = 'J1') AS niveau_j1,
               max(niveau) FILTER (echeance = 'J2') AS niveau_j2,
               niveau_j1 - niveau_j2 AS revision,
               year(date_validite) AS saison
        FROM silver_niveau_mdf
        GROUP BY ALL
    """)
    _export(con, "gold_mdf_jour")


# ----------------------------------------------------------- P1.2 cause/certitude
def feu_cause(con):
    con.sql("""
        CREATE OR REPLACE TABLE gold_feu_cause AS
        SELECT f.id_feu, f.annee, f.date, f.en_saison, f.num_dep, f.code_insee,
               f.surface_m2, f.nature, r.cause_groupe, r.famille_causalite,
               f.certitude_cause,
               CASE f.certitude_cause WHEN 3 THEN 'déclarée, fiche valide'
                                      WHEN 2 THEN 'déclarée, fiche partielle'
                                      ELSE 'inconnue' END AS certitude_libelle
        FROM silver_feu f JOIN silver_ref_cause r USING (nature)
    """)
    _export(con, "gold_feu_cause")


# ----------------------------------------------------------- P3.2 combustible
def commune_combustible(con):
    """Croisement BD Forêt × communes.

    - formations « forêt » : TFV commençant par « Forêt » (fermée ou ouverte) ;
    - landes : TFV « Lande ligneuse » (combustible fin, très inflammable) ;
    - conifères : essence de conifères (pin maritime surtout dans le massif landais) ;
    - sans couvert : « Forêt fermée sans couvert arboré » = coupe rase ou
      zone brûlée récente à la date de l'édition (proxy des coupes récentes).
    Sous-bois et biomasse : aucune source publique exploitable (indicateur partiel).
    """
    con.sql("""
        CREATE OR REPLACE TABLE _foret_commune AS
        SELECT c.code_insee, f.tfv, f.essence, f.code_tfv,
               ST_Intersection(f.geom, c.geom) AS geom
        FROM silver_foret f
        JOIN silver_commune c ON ST_Intersects(f.geom, c.geom)
    """)
    con.sql("""
        CREATE OR REPLACE TABLE gold_commune_combustible AS
        WITH s AS (
            SELECT code_insee, ST_Area(geom) / 1e4 AS ha, tfv, essence, code_tfv
            FROM _foret_commune
        ), agg AS (
            SELECT code_insee,
                   sum(ha) FILTER (tfv ILIKE 'Forêt%')                         AS surface_foret_ha,
                   sum(ha) FILTER (tfv ILIKE 'Forêt%' AND (essence ILIKE '%pin%'
                                   OR essence ILIKE '%conif%' OR essence ILIKE '%sapin%'
                                   OR essence ILIKE '%douglas%' OR essence ILIKE '%mélèze%')) AS surface_coniferes_ha,
                   sum(ha) FILTER (essence ILIKE '%pin maritime%')              AS surface_pin_maritime_ha,
                   sum(ha) FILTER (tfv ILIKE 'Lande%')                          AS surface_lande_ha,
                   sum(ha) FILTER (tfv ILIKE '%sans couvert%')                  AS surface_sans_couvert_ha
            FROM s GROUP BY code_insee
        )
        SELECT c.code_insee, c.surface_ha AS surface_commune_ha,
               coalesce(a.surface_foret_ha, 0)        AS surface_foret_ha,
               coalesce(a.surface_coniferes_ha, 0)    AS surface_coniferes_ha,
               coalesce(a.surface_pin_maritime_ha, 0) AS surface_pin_maritime_ha,
               coalesce(a.surface_lande_ha, 0)        AS surface_lande_ha,
               coalesce(a.surface_sans_couvert_ha, 0) AS surface_sans_couvert_ha,
               coalesce(a.surface_foret_ha, 0) / nullif(c.surface_ha, 0)                AS taux_boisement,
               coalesce(a.surface_coniferes_ha, 0) / nullif(a.surface_foret_ha, 0)      AS part_coniferes,
               coalesce(a.surface_sans_couvert_ha, 0) / nullif(a.surface_foret_ha, 0)   AS part_sans_couvert
        FROM silver_commune c LEFT JOIN agg a USING (code_insee)
    """)
    _export(con, "gold_commune_combustible")


# ------------------------------------------------------- P4.5 routes et trafic
def commune_route(con):
    """Linéaire de routes situé à moins de TAMPON_FORET_M de la forêt, par commune,
    et trafic qui le parcourt (véhicules × km par jour, TMJA 2019)."""
    con.sql(f"""
        CREATE OR REPLACE TABLE _zone_foret AS
        SELECT code_insee, ST_Buffer(ST_Union_Agg(geom), {TAMPON_FORET_M}) AS geom
        FROM _foret_commune
        WHERE tfv ILIKE 'Forêt%' OR tfv ILIKE 'Lande%'
        GROUP BY code_insee
    """)
    con.sql("""
        CREATE OR REPLACE TABLE _route_foret AS
        SELECT z.code_insee, r.classe,
               ST_Length(ST_Intersection(r.geom, z.geom)) AS m
        FROM silver_route r
        JOIN _zone_foret z ON ST_Intersects(r.geom, z.geom)
        WHERE r.classe <> 'autre'
    """)
    con.sql("""
        CREATE OR REPLACE TABLE _tmja_foret AS
        SELECT z.code_insee,
               sum(ST_Length(ST_Intersection(t.geom, z.geom)) / 1000 * t.tmja) AS vehicules_km_jour
        FROM silver_tmja t JOIN _zone_foret z ON ST_Intersects(t.geom, z.geom)
        WHERE t.tmja IS NOT NULL
        GROUP BY z.code_insee
    """)
    con.sql("""
        CREATE OR REPLACE TABLE gold_commune_route AS
        WITH r AS (
            SELECT code_insee,
                   sum(m) FILTER (classe = 'route revêtue') / 1000      AS km_routes_foret,
                   sum(m) FILTER (classe = 'chemin carrossable') / 1000 AS km_chemins_foret,
                   sum(m) FILTER (classe = 'sentier') / 1000            AS km_sentiers_foret
            FROM _route_foret GROUP BY code_insee
        )
        SELECT c.code_insee,
               coalesce(r.km_routes_foret, 0)   AS km_routes_foret,
               coalesce(r.km_chemins_foret, 0)  AS km_chemins_foret,
               coalesce(r.km_sentiers_foret, 0) AS km_sentiers_foret,
               coalesce(r.km_routes_foret, 0) / nullif(k.surface_foret_ha / 100, 0) AS densite_routes_km_km2_foret,
               coalesce(t.vehicules_km_jour, 0) AS vehicules_km_jour_foret
        FROM silver_commune c
        LEFT JOIN r USING (code_insee)
        LEFT JOIN _tmja_foret t USING (code_insee)
        LEFT JOIN gold_commune_combustible k USING (code_insee)
    """)
    _export(con, "gold_commune_route")


# --------------------------------------------------------- P4.2 tourisme
# Conventions usuelles de conversion en lits touristiques (INSEE, CRT).
LITS_PAR_CHAMBRE, LITS_PAR_EMPLACEMENT, LITS_PAR_RESIDENCE_SECONDAIRE = 2, 3, 5


def commune_tourisme(con):
    con.sql(f"""
        CREATE OR REPLACE TABLE gold_commune_tourisme AS
        SELECT c.code_insee, c.population AS population_2026,
               coalesce(t.chambres_hotel, 0)          AS chambres_hotel,
               coalesce(t.emplacements_camping, 0)    AS emplacements_camping,
               coalesce(t.lits_autres_hebergements, 0) AS lits_autres_hebergements,
               coalesce(l.residences_secondaires, 0)  AS residences_secondaires,
               {LITS_PAR_CHAMBRE} * coalesce(t.chambres_hotel, 0)
                 + {LITS_PAR_EMPLACEMENT} * coalesce(t.emplacements_camping, 0)
                 + coalesce(t.lits_autres_hebergements, 0)
                 + {LITS_PAR_RESIDENCE_SECONDAIRE} * coalesce(l.residences_secondaires, 0)
                                                       AS capacite_touristique_lits,
               capacite_touristique_lits / nullif(c.population, 0) AS taux_fonction_touristique,
               c.population + capacite_touristique_lits            AS population_estivale_max
        FROM silver_commune c
        LEFT JOIN silver_tourisme t USING (code_insee)
        LEFT JOIN silver_logement l USING (code_insee)
    """)
    _export(con, "gold_commune_tourisme")


# --------------------------------------------- P4.9 antécédents + table saison
def commune_saison(con):
    """Commune × saison (juin-septembre). Les antécédents ne regardent que les
    saisons STRICTEMENT antérieures : aucune fuite d'information vers la
    saison décrite."""
    con.sql(f"""
        CREATE OR REPLACE TABLE gold_commune_saison AS
        WITH saisons AS (SELECT range AS saison FROM range({ANNEE_DEBUT}, {ANNEE_FIN} + 2)),
        grille AS (SELECT c.code_insee, c.num_dep, s.saison FROM silver_commune c, saisons s),
        f AS (
            SELECT code_insee, annee AS saison, count(*) AS nb_feux,
                   count(*) FILTER (cause_groupe = 'Humaine')     AS nb_feux_humains,
                   count(*) FILTER (nature = 'Malveillance')      AS nb_malveillance,
                   count(*) FILTER (nature = 'Accidentelle')      AS nb_accidentels,
                   count(*) FILTER (nature = 'Involontaire (particulier)') AS nb_involontaires_particulier,
                   count(*) FILTER (cause_groupe = 'Naturelle')   AS nb_feux_naturels,
                   count(*) FILTER (cause_groupe = 'Inconnue')    AS nb_cause_inconnue
            FROM gold_feu_cause WHERE en_saison GROUP BY ALL
        ),
        base AS (
            SELECT g.*, coalesce(f.nb_feux, 0) AS nb_feux,
                   coalesce(nb_feux_humains, 0) AS nb_feux_humains,
                   coalesce(nb_malveillance, 0) AS nb_malveillance,
                   coalesce(nb_accidentels, 0) AS nb_accidentels,
                   coalesce(nb_involontaires_particulier, 0) AS nb_involontaires_particulier,
                   coalesce(nb_feux_naturels, 0) AS nb_feux_naturels,
                   coalesce(nb_cause_inconnue, 0) AS nb_cause_inconnue
            FROM grille g LEFT JOIN f USING (code_insee, saison)
        )
        SELECT *,
            -- saisons {ANNEE_FIN}+1 = 2026 : pas encore publiée (cible 2027 : on y
            -- range les antécédents qui serviront à la prévision)
            saison > {ANNEE_FIN} AS saison_non_publiee,
            sum(nb_malveillance) OVER w5  AS malveillance_5_saisons_prec,
            sum(nb_malveillance) OVER w10 AS malveillance_10_saisons_prec,
            sum(nb_feux) OVER w5          AS feux_5_saisons_prec,
            sum(nb_feux) OVER w10         AS feux_10_saisons_prec,
            count(*) OVER w5              AS nb_saisons_dispo_5
        FROM base
        WINDOW w5  AS (PARTITION BY code_insee ORDER BY saison ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING),
               w10 AS (PARTITION BY code_insee ORDER BY saison ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING)
    """)
    _export(con, "gold_commune_saison")


# --------------------------------------------- évaluation commune × jour
def commune_jour(con):
    """Commune × jour pour les saisons où la MDF ET la BDIFF existent (2024,
    2025) : base de l'évaluation des seuils (feux couverts, fausses alertes)."""
    con.sql(f"""
        CREATE OR REPLACE TABLE gold_commune_jour AS
        WITH jours AS (
            SELECT DISTINCT num_dep, date, niveau_j1, niveau_j2 FROM gold_mdf_jour
            WHERE year(date) <= {ANNEE_FIN} AND month(date) IN (6, 7, 8, 9)
        ),
        f AS (SELECT code_insee, date, count(*) AS nb_feux FROM gold_feu_cause GROUP BY ALL)
        SELECT c.code_insee, c.num_dep, j.date, year(j.date) AS saison,
               j.niveau_j1, j.niveau_j2, coalesce(f.nb_feux, 0) AS nb_feux
        FROM silver_commune c
        JOIN jours j USING (num_dep)
        LEFT JOIN f ON f.code_insee = c.code_insee AND f.date = j.date
    """)
    _export(con, "gold_commune_jour")


TABLES = {f.__name__: f for f in (mdf_jour, feu_cause, commune_combustible, commune_route,
                                  commune_tourisme, commune_saison, commune_jour)}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("tables", nargs="*", help=f"parmi : {', '.join(TABLES)}")
    a = p.parse_args(argv)
    con = connect()
    for name in a.tables or TABLES:
        print(f"[gold] {name}")
        TABLES[name](con)
    con.close()


if __name__ == "__main__":
    main()
