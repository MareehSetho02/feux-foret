"""Météo des forêts : niveau publié par département, date de validité et échéance."""
from __future__ import annotations

DESCRIPTION = "Niveaux MDF J1 et J2 (archives 2024-2026), réémissions tracées en rejet."


def construire(ctx):
    # Schéma variable selon l'année (séparateur, nom de colonne, code département
    # sur 1 ou 2 caractères) : chaque millésime est lu séparément, en texte.
    parts = [f"""SELECT lpad(CAST(num_dep AS VARCHAR), 2, '0') AS num_dep,
                        CAST(date AS TIMESTAMPTZ) AS emission_utc,
                        niveau_j1::INTEGER AS niveau_j1, niveau_j2::INTEGER AS niveau_j2,
                        '{f.rsplit('/', 1)[1]}' AS fichier
                 FROM read_csv('{f}', header=true, auto_detect=true, all_varchar=true)"""
             for f in ctx.fichiers("mdf_*.csv.gz")]
    ctx.con.sql(f"""CREATE OR REPLACE TEMP TABLE _mdf AS
        WITH brut AS ({' UNION ALL '.join(parts)})
        SELECT *, CAST(timezone('Europe/Paris', emission_utc) AS DATE) AS date_emission,
               row_number() OVER (PARTITION BY num_dep, CAST(timezone('Europe/Paris', emission_utc) AS DATE)
                                  ORDER BY emission_utc DESC) AS rang
        FROM brut""")
    # Unité de comptage : une ligne par bulletin et par échéance (J1, J2).
    ctx.con.sql("""CREATE OR REPLACE TEMP TABLE _mdf_long AS
        SELECT num_dep, date_emission, emission_utc, rang, fichier, 'J1' AS echeance,
               date_emission + 1 AS date_validite, niveau_j1 AS niveau FROM _mdf
        UNION ALL
        SELECT num_dep, date_emission, emission_utc, rang, fichier, 'J2', date_emission + 2,
               niveau_j2 FROM _mdf""")
    dans = f"num_dep IN ({ctx.deps_sql})"
    ctx.ecrire("silver_niveau_mdf", f"""
        SELECT num_dep, date_emission, echeance, date_validite, niveau
        FROM _mdf_long WHERE {dans} AND rang = 1""",
        lues="SELECT * FROM _mdf_long",
        hors_perimetre=ctx.compter(f"SELECT * FROM _mdf_long WHERE NOT {dans}"),
        # Réémission dans la journée : la dernière fait foi, les précédentes sont
        # gardées en rejet avec leur motif (rien n'est jeté).
        rejets=f"""SELECT 'réémission dans la journée : remplacée par le dernier bulletin' AS motif,
                          num_dep || '|' || date_emission || '|' || echeance AS cle,
                          'émis ' || emission_utc || ' ; niveau ' || coalesce(niveau::VARCHAR, '∅')
                          || ' ; ' || fichier AS contenu
                   FROM _mdf_long WHERE {dans} AND rang > 1""")
