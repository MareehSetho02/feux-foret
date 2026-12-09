"""Calendrier scolaire : périodes de vacances de la zone A (académie de Bordeaux)."""
from __future__ import annotations

DESCRIPTION = "Vacances scolaires de l'académie de Bordeaux (zone A), dates locales."
ZONE, ACADEMIE = "Zone A", "Bordeaux"


def construire(ctx):
    f = ctx.fichier("fr-en-calendrier-scolaire.csv")
    src = f"SELECT * FROM read_csv('{f}', delim=';', header=true, all_varchar=true)"
    garde = f"zones = '{ZONE}' AND location = '{ACADEMIE}'"
    # Dates publiées en UTC (« 2017-10-20T22:00:00+00:00 » = 21/10 à 0 h à Paris) :
    # ramenées en date locale. end_date est le jour de reprise (exclu).
    ctx.ecrire("silver_vacances_scolaires", f"""
        SELECT description, population, annee_scolaire,
               CAST(timezone('Europe/Paris', start_date::TIMESTAMPTZ) AS DATE) AS date_debut,
               CAST(timezone('Europe/Paris', end_date::TIMESTAMPTZ) AS DATE) AS date_reprise,
               zones AS zone, location AS academie
        FROM ({src}) WHERE {garde}""",
        lues=src, hors_perimetre=ctx.compter(f"SELECT * FROM ({src}) WHERE NOT ({garde})"))
