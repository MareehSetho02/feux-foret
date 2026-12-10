"""Marts gold_* : tables d'analyse dérivées de l'étoile (mêmes noms et colonnes
que la couche Gold de `databreak`).

Chaque mart lit uniquement les dimensions et les faits (jamais silver_* ni int_*).
Deux faits ne sont jamais joints directement : on agrège chacun sur les clés des
dimensions conformes, puis on assemble (drill-across). Les ratios sont calculés
ici, à partir des numérateurs et dénominateurs stockés dans les faits.

Usage : python -m scripts.modele.marts
"""
from __future__ import annotations

from scripts.config import GOLD, connect, console_utf8
from scripts.consolidation.cadre import creer
from scripts.modele import vues

LITS_PAR_CHAMBRE, LITS_PAR_EMPLACEMENT, LITS_PAR_RESIDENCE_SECONDAIRE = 2, 3, 5   # D-CONSO-84

# Facteurs d'une commune 2026, en colonnes (une ligne par commune courante)
FACTEURS = """(
    SELECT c.code_insee, c.num_dep,
           max(f.valeur) FILTER (fa.code = 'surface_commune_m2')        AS surface_commune_m2,
           max(f.valeur) FILTER (fa.code = 'population')                AS population,
           max(f.valeur) FILTER (fa.code = 'surface_foret_m2')          AS surface_foret_m2,
           max(f.valeur) FILTER (fa.code = 'surface_foret_nette_m2')    AS surface_foret_nette_m2,
           max(f.valeur) FILTER (fa.code = 'surface_foret_brulee_m2')   AS surface_foret_brulee_m2,
           max(f.valeur) FILTER (fa.code = 'surface_coniferes_nette_m2') AS surface_coniferes_nette_m2,
           max(f.valeur) FILTER (fa.code = 'surface_pin_maritime_nette_m2') AS surface_pin_maritime_nette_m2,
           max(f.valeur) FILTER (fa.code = 'surface_sans_couvert_nette_m2') AS surface_sans_couvert_nette_m2,
           max(f.valeur) FILTER (fa.code = 'surface_coniferes_m2')      AS surface_coniferes_m2,
           max(f.valeur) FILTER (fa.code = 'surface_pin_maritime_m2')   AS surface_pin_maritime_m2,
           max(f.valeur) FILTER (fa.code = 'surface_lande_m2')          AS surface_lande_m2,
           max(f.valeur) FILTER (fa.code = 'surface_sans_couvert_m2')   AS surface_sans_couvert_m2,
           max(f.valeur) FILTER (fa.code = 'longueur_routes_foret_m')   AS longueur_routes_foret_m,
           max(f.valeur) FILTER (fa.code = 'longueur_chemins_foret_m')  AS longueur_chemins_foret_m,
           max(f.valeur) FILTER (fa.code = 'longueur_sentiers_foret_m') AS longueur_sentiers_foret_m,
           max(f.valeur) FILTER (fa.code = 'vehicules_km_jour_foret')   AS vehicules_km_jour_foret,
           max(f.valeur) FILTER (fa.code = 'chambres_hotel')            AS chambres_hotel,
           max(f.valeur) FILTER (fa.code = 'emplacements_camping')      AS emplacements_camping,
           max(f.valeur) FILTER (fa.code = 'lits_autres_hebergements')  AS lits_autres_hebergements,
           max(f.valeur) FILTER (fa.code = 'residences_secondaires')    AS residences_secondaires
    FROM fct_facteur_commune f
    JOIN dim_commune c USING (commune_sk) JOIN dim_facteur fa USING (facteur_sk)
    WHERE c.courante GROUP BY ALL)"""


def _export(con, table):
    GOLD.mkdir(parents=True, exist_ok=True)
    types = dict(con.sql(f"SELECT column_name, column_type FROM (DESCRIBE {table})").fetchall())
    sel = ", ".join(f"ST_AsWKB({c}) AS {c}" if t.startswith("GEOMETRY") else c for c, t in types.items())
    con.sql(f"COPY (SELECT {sel} FROM {table}) TO '{(GOLD / table).as_posix()}.parquet' (FORMAT parquet)")


def mdf_jour(con):
    creer(con, "gold_mdf_jour", """
        SELECT dp.num_dep, d.date,
               max(m.niveau) FILTER (m.echeance = 'J1') AS niveau_j1,
               max(m.niveau) FILTER (m.echeance = 'J2') AS niveau_j2,
               niveau_j1 - niveau_j2 AS revision,
               CAST(d.annee AS BIGINT) AS saison
        FROM fct_niveau_mdf m
        JOIN dim_departement dp USING (departement_sk)
        JOIN dim_date d ON d.date_sk = m.date_validite_sk
        GROUP BY dp.num_dep, d.date, d.annee""", "marts", couche="gold")


def feu_cause(con):
    creer(con, "gold_feu_cause", """
        SELECT x.id_feu, CAST(d.annee AS INTEGER) AS annee, d.date, d.en_saison, dp.num_dep, c.code_insee_2026 AS code_insee,
               x.surface_m2, k.nature, k.cause_groupe, k.famille_causalite, x.certitude_cause,
               CASE x.certitude_cause WHEN 3 THEN 'déclarée, fiche valide'
                                      WHEN 2 THEN 'déclarée, fiche partielle'
                                      ELSE 'inconnue' END AS certitude_libelle
        FROM fct_feu x
        JOIN dim_date d USING (date_sk) JOIN dim_commune c USING (commune_sk)
        JOIN dim_departement dp ON dp.departement_sk = x.departement_sk
        JOIN dim_cause k USING (cause_sk)""",
          "marts", couche="gold")


def commune_combustible(con):
    # Forêt, conifères, pin maritime et forêt sans couvert SUR PIED : nets de la forêt brûlée depuis l'édition
    # BD Forêt (masque EFFIS, D-CONSO-123). La surface de l'édition reste en
    # surface_foret_edition_ha, la part brûlée en surface_foret_brulee_ha.
    creer(con, "gold_commune_combustible", f"""
        SELECT code_insee, surface_commune_m2 / 1e4 AS surface_commune_ha,
               surface_foret_nette_m2 / 1e4 AS surface_foret_ha,
               surface_coniferes_nette_m2 / 1e4 AS surface_coniferes_ha,
               surface_pin_maritime_nette_m2 / 1e4 AS surface_pin_maritime_ha,
               surface_lande_m2 / 1e4 AS surface_lande_ha,
               surface_sans_couvert_nette_m2 / 1e4 AS surface_sans_couvert_ha,
               surface_foret_nette_m2 / nullif(surface_commune_m2, 0) AS taux_boisement,
               surface_coniferes_nette_m2 / nullif(surface_foret_nette_m2, 0) AS part_coniferes,
               surface_sans_couvert_nette_m2 / nullif(surface_foret_nette_m2, 0) AS part_sans_couvert,
               surface_foret_m2 / 1e4 AS surface_foret_edition_ha,
               surface_foret_brulee_m2 / 1e4 AS surface_foret_brulee_ha
        FROM {FACTEURS}""", "marts", couche="gold")


def commune_combustible_saison(con):
    """Combustible daté par saison (D-CONSO-123) : forêt, conifères et pin maritime sur
    pied au 1er juin de la saison (contours EFFIS antérieurs à cette date seulement).
    La forêt sans couvert arboré, sous-ensemble de la forêt, est elle aussi nette du
    masque ; les landes (hors masque, limité aux formations « Forêt… ») restent celles
    de l'édition."""
    creer(con, "gold_commune_combustible_saison", f"""
        WITH s AS (SELECT c.code_insee, f.saison,
                          max(f.valeur) FILTER (fa.code = 'surface_foret_nette_m2') AS foret,
                          max(f.valeur) FILTER (fa.code = 'surface_coniferes_nette_m2') AS coniferes,
                          max(f.valeur) FILTER (fa.code = 'surface_pin_maritime_nette_m2') AS pin,
                          max(f.valeur) FILTER (fa.code = 'surface_foret_brulee_m2') AS brulee,
                          max(f.valeur) FILTER (fa.code = 'surface_sans_couvert_nette_m2') AS sans_couvert
                   FROM fct_facteur_commune_saison f JOIN dim_commune c USING (commune_sk)
                   JOIN dim_facteur fa USING (facteur_sk) WHERE c.courante GROUP BY ALL)
        SELECT s.code_insee, s.saison, s.foret / 1e4 AS surface_foret_ha,
               s.coniferes / 1e4 AS surface_coniferes_ha, s.pin / 1e4 AS surface_pin_maritime_ha,
               k.surface_lande_m2 / 1e4 AS surface_lande_ha,
               s.sans_couvert / 1e4 AS surface_sans_couvert_ha,
               s.foret / nullif(k.surface_commune_m2, 0) AS taux_boisement,
               s.coniferes / nullif(s.foret, 0) AS part_coniferes,
               s.sans_couvert / nullif(s.foret, 0) AS part_sans_couvert,
               s.brulee / 1e4 AS surface_foret_brulee_ha
        FROM s JOIN {FACTEURS} k USING (code_insee)""", "marts", couche="gold")


def commune_route(con):
    creer(con, "gold_commune_route", f"""
        SELECT code_insee, longueur_routes_foret_m / 1000 AS km_routes_foret,
               longueur_chemins_foret_m / 1000 AS km_chemins_foret,
               longueur_sentiers_foret_m / 1000 AS km_sentiers_foret,
               (longueur_routes_foret_m / 1000) / nullif(surface_foret_m2 / 1e6, 0) AS densite_routes_km_km2_foret,
               vehicules_km_jour_foret
        FROM {FACTEURS}""", "marts", couche="gold")


def commune_tourisme(con):
    creer(con, "gold_commune_tourisme", f"""
        SELECT code_insee, CAST(population AS INTEGER) AS population_2026,
               chambres_hotel, emplacements_camping, lits_autres_hebergements, residences_secondaires,
               {LITS_PAR_CHAMBRE} * chambres_hotel + {LITS_PAR_EMPLACEMENT} * emplacements_camping
                 + lits_autres_hebergements + {LITS_PAR_RESIDENCE_SECONDAIRE} * residences_secondaires
                   AS capacite_touristique_lits,
               capacite_touristique_lits / nullif(population, 0) AS taux_fonction_touristique,
               population + capacite_touristique_lits AS population_estivale_max
        FROM {FACTEURS}""", "marts", couche="gold")


def commune_saison(con):
    creer(con, "gold_commune_saison", """
        SELECT c.code_insee, c.num_dep, s.saison, s.nb_feux, s.nb_feux_humains, s.nb_malveillance,
               s.nb_accidentels, s.nb_involontaires_particulier, s.nb_feux_naturels, s.nb_cause_inconnue,
               s.saison_non_publiee,
               sum(s.nb_malveillance) OVER w5  AS malveillance_5_saisons_prec,
               sum(s.nb_malveillance) OVER w10 AS malveillance_10_saisons_prec,
               sum(s.nb_feux) OVER w5          AS feux_5_saisons_prec,
               sum(s.nb_feux) OVER w10         AS feux_10_saisons_prec,
               count(*) OVER w5                AS nb_saisons_dispo_5
        FROM fct_commune_saison s JOIN dim_commune c USING (commune_sk)
        WINDOW w5  AS (PARTITION BY c.code_insee ORDER BY s.saison ROWS BETWEEN 5 PRECEDING AND 1 PRECEDING),
               w10 AS (PARTITION BY c.code_insee ORDER BY s.saison ROWS BETWEEN 10 PRECEDING AND 1 PRECEDING)""",
          "marts", couche="gold")


def commune_jour(con):
    """Jours où la MDF est publiée, saisons où la BDIFF existe aussi (évaluation)."""
    creer(con, "gold_commune_jour", """
        SELECT c.code_insee, c.num_dep, d.date, CAST(d.annee AS BIGINT) AS saison,
               j.niveau_mdf_j1 AS niveau_j1, j.niveau_mdf_j2 AS niveau_j2, j.nb_feux
        FROM fct_commune_jour j JOIN dim_commune c USING (commune_sk) JOIN dim_date d USING (date_sk)
        WHERE j.mdf_publie AND d.annee <= (SELECT max(annee) FROM dim_date d2 JOIN fct_feu USING (date_sk))""",
          "marts", couche="gold")


MARTS = [mdf_jour, feu_cause, commune_combustible, commune_combustible_saison, commune_route, commune_tourisme, commune_saison,
         commune_jour]


def main(argv=None) -> int:
    con = connect()
    for f in MARTS:
        f(con)
        _export(con, f"gold_{f.__name__}")
    vues.creer_vues(con)   # vues de filtrage dénormalisées + Parquet Power BI
    con.close()
    return 0


if __name__ == "__main__":
    console_utf8()
    raise SystemExit(main())
