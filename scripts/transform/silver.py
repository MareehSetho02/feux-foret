"""Couche Silver : une table propre par source, clés harmonisées.

Conventions (docs : livrables/modelisation-pipeline-donnee/2026-11-20_modele-donnees.md § 3)
- code INSEE ramené au COG 2026 (table PassageCommune) ;
- num_dep en texte sur 2 caractères ;
- dates en heure de Paris ;
- géométries en Lambert 93 (EPSG:2154) ;
- surfaces des feux en m², des référentiels en ha.

Chaque table est écrite dans l'entrepôt DuckDB et exportée en Parquet (data/silver/).

Usage : python -m scripts.transform.silver [table ...]
"""
from __future__ import annotations

import argparse
import glob

from scripts.config import DEPARTEMENTS, SILVER, connect
from scripts.extract.ingest import RAW, latest

DEPS_SQL = ", ".join(f"'{d}'" for d in DEPARTEMENTS)


def _one(pattern: str) -> str:
    """Dernier fichier Bronze correspondant à un motif (chemin à slash avant)."""
    hits = sorted(glob.glob(str(RAW / pattern), recursive=True))
    if not hits:
        raise FileNotFoundError(f"Bronze absent : {pattern}")
    return hits[-1].replace("\\", "/")


def _export(con, table: str):
    SILVER.mkdir(parents=True, exist_ok=True)
    cols = [r[0] for r in con.sql(f"DESCRIBE {table}").fetchall()]
    types = dict(con.sql(f"SELECT column_name, column_type FROM (DESCRIBE {table})").fetchall())
    # Parquet n'a pas de type géométrie natif portable : on exporte en WKB.
    sel = ", ".join(f"ST_AsWKB({c}) AS {c}" if types[c] == "GEOMETRY" else c for c in cols)
    con.sql(f"COPY (SELECT {sel} FROM {table}) TO '{(SILVER / table).as_posix()}.parquet' (FORMAT parquet)")
    n = con.sql(f"SELECT count(*) FROM {table}").fetchall()[0][0]
    print(f"  {table:<28} {n:>10,} lignes")


# --------------------------------------------------------------- référentiels
def passage_commune(con):
    import openpyxl

    x = _one("cog/*/table_passage_geo2003_geo2026/*.xlsx")
    ws = openpyxl.load_workbook(x, read_only=True)["Table de passage"]
    ws.reset_dimensions()
    rows = [r[:2] for i, r in enumerate(ws.iter_rows(values_only=True)) if i >= 6 and r[0]]
    con.sql("CREATE OR REPLACE TEMP TABLE _tp (ini VARCHAR, cog VARCHAR)")
    con.executemany("INSERT INTO _tp VALUES (?, ?)", rows)
    # Scission : un code ancien → plusieurs codes 2026. On garde la commune qui
    # conserve le code d'origine (sinon le plus petit code) et on le signale.
    con.sql("""
        CREATE OR REPLACE TABLE silver_passage_commune AS
        SELECT ini AS code_insee_historique,
               arg_min(cog, CASE WHEN cog = ini THEN '0' ELSE cog END) AS code_insee,
               count(*) > 1 AS issu_scission
        FROM _tp GROUP BY ini
    """)
    _export(con, "silver_passage_commune")


def commune(con):
    files = [latest("communes", f"communes_{d}.json").as_posix() for d in DEPARTEMENTS]
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_commune AS
        SELECT code AS code_insee, nom, codeDepartement AS num_dep,
               population::INTEGER AS population, surface / 1.0 AS surface_ha,
               ST_Transform(ST_GeomFromGeoJSON(contour::JSON), 'EPSG:4326', 'EPSG:2154') AS geom,
               ST_Transform(ST_GeomFromGeoJSON(centre::JSON), 'EPSG:4326', 'EPSG:2154') AS centre
        FROM read_json({files}, format='array')
    """)
    _export(con, "silver_commune")


# --------------------------------------------------------------- observations
REF_CAUSE = [
    # nature, groupe, famille de causalité (lien avec les facteurs de l'indicateur)
    ("Naturelle", "Naturelle", "combustible et météo (foudre)"),
    ("Accidentelle", "Humaine", "infrastructures (véhicules, lignes électriques)"),
    ("Involontaire (particulier)", "Humaine", "présence humaine (loisirs, particuliers)"),
    ("Involontaire (travaux)", "Humaine", "activités professionnelles"),
    ("Malveillance", "Humaine", "malveillance"),
    ("Inconnue", "Inconnue", "non attribuable"),
]


def ref_cause(con):
    con.sql("CREATE OR REPLACE TABLE silver_ref_cause (nature VARCHAR PRIMARY KEY, "
            "cause_groupe VARCHAR, famille_causalite VARCHAR)")
    con.executemany("INSERT INTO silver_ref_cause VALUES (?, ?, ?)", REF_CAUSE)
    _export(con, "silver_ref_cause")


def feu(con):
    f = _one("bdiff/*/bdiff_export/Incendies.csv")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_feu AS
        WITH src AS (
            -- 3 lignes de métadonnées avant l'en-tête ; le détecteur de dialecte
            -- échoue sur ces lignes, d'où strict_mode=false. Toutes les lignes
            -- de données ont 24 champs (contrôlé en qualité : nombre annoncé).
            SELECT * FROM read_csv('{f}', delim=';', skip=3, header=true, all_varchar=true,
                                   strict_mode=false)
        )
        SELECT
            "Année" || '-' || "Numéro"                                  AS id_feu,
            "Année"::INTEGER                                            AS annee,
            lpad("Département", 2, '0')                                 AS num_dep,
            lpad("Code INSEE", 5, '0')                                  AS code_insee_source,
            coalesce(p.code_insee, lpad("Code INSEE", 5, '0'))          AS code_insee,
            coalesce(p.issu_scission, false)                            AS commune_issue_scission,
            strptime("Date de première alerte", '%Y-%m-%d %H:%M:%S')    AS alerte_paris,
            CAST(alerte_paris AS DATE)                                  AS date,
            month(alerte_paris) IN (6, 7, 8, 9)                         AS en_saison,
            "Surface parcourue (m2)"::DOUBLE                            AS surface_m2,
            "Surface forêt (m2)"::DOUBLE                                AS surface_foret_m2,
            coalesce(nullif("Précision des surfaces", ''), 'Non renseignée') AS precision_surfaces,
            coalesce(nullif("Nature", ''), 'Inconnue')                  AS nature,
            -- Degré de certitude (proxy) : la BDIFF publique n'a pas de champ
            -- de certitude. 3 = cause déclarée et fiche valide ; 2 = cause
            -- déclarée mais fiche « partielle ou non valide » ; 1 = inconnue.
            CASE WHEN nullif("Nature", '') IS NULL THEN 1
                 WHEN "Précision de la donnée" ILIKE '%partielle%' THEN 2
                 ELSE 3 END                                             AS certitude_cause,
            nullif("Précision de la donnée", '')                        AS precision_donnee
        FROM src
        LEFT JOIN silver_passage_commune p
               ON p.code_insee_historique = lpad(src."Code INSEE", 5, '0')
    """)
    _export(con, "silver_feu")


def niveau_mdf(con):
    """Archives Météo des forêts : schéma variable selon l'année (séparateur,
    nom de colonne, code département sur 1 ou 2 caractères). On lit chaque
    millésime séparément avec un schéma explicite, puis on dépivote J1/J2."""
    parts = []
    for an in (2024, 2025, 2026):
        f = latest("mdf", f"mdf_{an}.csv.gz").as_posix()
        parts.append(f"""
            SELECT lpad(CAST(num_dep AS VARCHAR), 2, '0') AS num_dep,
                   CAST(date AS TIMESTAMPTZ) AS emission_utc,
                   niveau_j1::INTEGER AS niveau_j1, niveau_j2::INTEGER AS niveau_j2
            FROM read_csv('{f}', header=true, auto_detect=true, all_varchar=true)""")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_niveau_mdf AS
        WITH brut AS ({' UNION ALL '.join(parts)}),
        loc AS (
            SELECT *, CAST(timezone('Europe/Paris', emission_utc) AS DATE) AS date_emission
            FROM brut WHERE num_dep IN ({DEPS_SQL})
        ),
        -- réémission dans la journée : on garde la dernière
        derniere AS (
            SELECT * FROM loc
            QUALIFY row_number() OVER (PARTITION BY num_dep, date_emission
                                       ORDER BY emission_utc DESC) = 1
        )
        SELECT num_dep, date_emission, 'J1' AS echeance, date_emission + 1 AS date_validite,
               niveau_j1 AS niveau FROM derniere
        UNION ALL
        SELECT num_dep, date_emission, 'J2', date_emission + 2, niveau_j2 FROM derniere
    """)
    _export(con, "silver_niveau_mdf")


def foret(con):
    """BD Forêt V2 : polygones de formations végétales (≥ 0,5 ha)."""
    parts = []
    for dep in DEPARTEMENTS:
        shp = _one(f"bdforet/*/BDFORET_2-0__SHP_LAMB93_D0{dep}_*/**/FORMATION_VEGETALE.shp")
        parts.append(f"SELECT '{dep}' AS num_dep, * FROM ST_Read('{shp}')")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_foret AS
        SELECT num_dep, CODE_TFV AS code_tfv, TFV AS tfv, TFV_G11 AS tfv_g11,
               ESSENCE AS essence, ST_MakeValid(geom) AS geom,
               ST_Area(geom) / 1e4 AS surface_ha
        FROM ({' UNION ALL '.join(parts)})
    """)
    _export(con, "silver_foret")


def route(con):
    """BD TOPO : tronçons de route en service (hors bacs et liaisons)."""
    parts = []
    for dep in DEPARTEMENTS:
        g = _one(f"bdtopo/*/BDTOPO_3-5_TOUSTHEMES_GPKG_LAMB93_D0{dep}_*/**/*.gpkg")
        parts.append(f"""
            SELECT '{dep}' AS num_dep, cleabs AS id_troncon, nature, importance,
                   insee_commune_gauche, insee_commune_droite, etat_de_l_objet,
                   ST_Force2D(geometrie) AS geom
            FROM ST_Read('{g}', layer='troncon_de_route')""")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_route AS
        SELECT num_dep, id_troncon, nature, importance,
               insee_commune_gauche, insee_commune_droite,
               CASE WHEN nature IN ('Type autoroutier', 'Route à 2 chaussées',
                                    'Route à 1 chaussée', 'Bretelle', 'Rond-point')
                         THEN 'route revêtue'
                    WHEN nature IN ('Route empierrée', 'Chemin') THEN 'chemin carrossable'
                    WHEN nature IN ('Sentier', 'Piste cyclable', 'Escalier') THEN 'sentier'
                    ELSE 'autre' END AS classe,
               geom, ST_Length(geom) AS longueur_m
        FROM ({' UNION ALL '.join(parts)})
        WHERE coalesce(etat_de_l_objet, 'En service') = 'En service'
          AND nature NOT IN ('Bac ou liaison maritime', 'Bac ou liaison fluviale')
    """)
    _export(con, "silver_route")


def tmja(con):
    # Millésime 2019 : seul millésime récent qui couvre aussi les autoroutes
    # concédées (le 2024 « RRNc » se limite au réseau non concédé).
    shp = _one("tmja/*/tmja2019-shp/**/TMJA2019.shp")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_tmja AS
        SELECT route, lpad(CAST(depPrD AS VARCHAR), 2, '0') AS num_dep,
               try_cast(TMJA AS DOUBLE) AS tmja, try_cast(ratio_PL AS DOUBLE) AS ratio_pl,
               anneeMesur AS annee_mesure, ST_Force2D(geom) AS geom, ST_Length(geom) AS longueur_m
        FROM ST_Read('{shp}')
        WHERE lpad(CAST(depPrD AS VARCHAR), 2, '0') IN ({DEPS_SQL})
    """)
    _export(con, "silver_tmja")


def tourisme(con):
    """Capacité d'hébergement touristique 2025 (géographie 2025 → COG 2026)."""
    f = _one("tourisme/*/DS_TOUR_CAP_CSV_2025_geo25/DS_TOUR_CAP_2025_data.csv")
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_tourisme AS
        WITH src AS (
            SELECT GEO, ACTIVITY, TOUR_MEASURE, OBS_VALUE::DOUBLE AS v
            FROM read_csv('{f}', delim=';', header=true, all_varchar=true)
            WHERE GEO_OBJECT = 'COM' AND UNIT_LOC_RANKING = '_T' AND L_STAY = '_T'
              AND left(GEO, 2) IN ({DEPS_SQL})
        )
        SELECT coalesce(p.code_insee, GEO) AS code_insee,
               sum(v) FILTER (ACTIVITY = 'I551' AND TOUR_MEASURE = 'PLACE')    AS chambres_hotel,
               sum(v) FILTER (ACTIVITY = 'I553' AND TOUR_MEASURE = 'PLACE')    AS emplacements_camping,
               sum(v) FILTER (ACTIVITY = 'I552' AND TOUR_MEASURE = 'BEDPLACE') AS lits_autres_hebergements
        FROM src LEFT JOIN silver_passage_commune p ON p.code_insee_historique = src.GEO
        GROUP BY ALL
    """)
    _export(con, "silver_tourisme")


def logement(con):
    f = latest("logement", "comparateur.parquet").as_posix()
    con.sql(f"""
        CREATE OR REPLACE TABLE silver_logement AS
        SELECT GEO AS code_insee, TIME_PERIOD::INTEGER AS annee,
               max(OBS_VALUE) FILTER (TAB_MEASURE = 'POP' AND DS = 'DS_RP_SERIE_HISTORIQUE') AS population,
               max(OBS_VALUE) FILTER (TAB_MEASURE = 'DWELLINGS_OCS_DW_SEC_DW_OCC')            AS residences_secondaires
        FROM '{f}'
        WHERE GEO_OBJECT = 'COM' AND TIME_PERIOD = '2023' AND left(GEO, 2) IN ({DEPS_SQL})
        GROUP BY ALL
    """)
    _export(con, "silver_logement")


# L'ordre compte : le passage communal sert aux tables suivantes.
TABLES = {f.__name__: f for f in (passage_commune, commune, ref_cause, feu, niveau_mdf,
                                  tourisme, logement, tmja, foret, route)}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("tables", nargs="*", help=f"parmi : {', '.join(TABLES)}")
    a = p.parse_args(argv)
    con = connect()
    for name in a.tables or TABLES:
        print(f"[silver] {name}")
        TABLES[name](con)
    con.close()


if __name__ == "__main__":
    main()
