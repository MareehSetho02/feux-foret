"""ISDIS : interventions des SDIS par département, année et nature (format long)."""
from __future__ import annotations

import re

DESCRIPTION = "Interventions annuelles des SDIS 33, 40, 47, une ligne par nature d'intervention."
IDENTIFIANTS = 6  # Année, Zone, Région, Numéro, Département, Catégorie


def construire(ctx):
    con = ctx.con
    con.sql("""CREATE OR REPLACE TEMP TABLE _isdis (annee INTEGER, numero VARCHAR,
               departement VARCHAR, categorie VARCHAR, nature VARCHAR, valeur VARCHAR,
               fichier VARCHAR)""")
    for f in ctx.fichiers("interventions*.csv"):
        annee = int(re.search(r"interventions(\d{4})\.csv$", f).group(1))
        con.sql(f"""CREATE OR REPLACE TEMP TABLE _f AS SELECT * FROM read_csv('{f}', delim=';',
                    header=true, all_varchar=true, encoding='latin-1')""")
        cols = con.sql("SELECT * FROM _f LIMIT 0").columns
        ids, mesures = cols[:IDENTIFIANTS], cols[IDENTIFIANTS:]
        # Les schémas diffèrent selon l'année (catégories agrégées en 2010-2013,
        # détaillées ailleurs ; « Catégorie » ou « Catégorie A ») : on dépivote
        # toutes les colonnes de mesure, avec leur libellé d'origine. INCLUDE NULLS :
        # chaque cellule lue reste une ligne (réconciliation lues = insérées + …).
        q = lambda c: '"' + c.replace('"', '""') + '"'
        con.sql(f"""INSERT INTO _isdis
            SELECT {annee}, {q(ids[3])}, {q(ids[4])}, {q(ids[5])}, nature, valeur,
                   '{f.rsplit('/', 1)[1]}'
            FROM _f UNPIVOT INCLUDE NULLS
                 (valeur FOR nature IN ({', '.join(q(m) for m in mesures)}))""")
    con.sql("DROP TABLE _f")
    # Numéro du département : « 33 », « 2A », « BSPP »… sur 2 caractères pour les numériques.
    con.sql("""CREATE OR REPLACE TEMP TABLE _isdis2 AS
        SELECT *, CASE WHEN regexp_matches(trim(numero), '^[0-9]+$') THEN lpad(trim(numero), 2, '0')
                       ELSE trim(numero) END AS num_dep,
               -- nombres écrits « 5 296 » (espace des milliers) en 2013 : espaces retirés
               -- 2024 : séparateur des milliers perdu à l'encodage chez le producteur,
               -- publié « 2?694 » ; relu seulement s'il suit exactement le motif des milliers.
               try_cast(CASE WHEN regexp_matches(trim(valeur), '^[0-9]{1,3}([?][0-9]{3})+$')
                             THEN replace(trim(valeur), '?', '')
                             ELSE replace(replace(trim(valeur), ' ', ''), chr(160), '') END
                        AS BIGINT) AS nombre
        FROM _isdis""")
    dans = f"num_dep IN ({ctx.deps_sql})"
    ctx.ecrire("silver_intervention_sdis", f"""
        SELECT annee, num_dep, nature AS nature_intervention, nombre,
               nullif(trim(categorie), '') AS categorie_sdis, fichier AS fichier_source
        FROM _isdis2 WHERE {dans} AND (nombre IS NOT NULL OR nullif(trim(valeur), '') IS NULL)""",
        lues="SELECT * FROM _isdis2",
        hors_perimetre=ctx.compter(f"SELECT * FROM _isdis2 WHERE NOT {dans}"),
        rejets=f"""SELECT 'valeur non numérique' AS motif,
                          annee || '|' || num_dep || '|' || nature AS cle, valeur AS contenu
                   FROM _isdis2 WHERE {dans} AND nombre IS NULL AND nullif(trim(valeur), '') IS NOT NULL""")
