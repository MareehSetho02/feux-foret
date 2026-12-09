"""Source fictive du test d'évolutivité (scripts/quality/evolutivite.py).

N'est PAS déclarée dans config/sources.yaml : le test l'ajoute au registre en mémoire,
le temps de prouver qu'une source s'ajoute par une déclaration et un module, sans
toucher au reste du code. Elle republie la population RP 2023 de silver_logement
sous un autre nom de table : aucune donnée inventée.
"""
from __future__ import annotations

DESCRIPTION = "Population par commune (copie de silver_logement), pour le test d'évolutivité."


def construire(ctx):
    src = "SELECT code_insee, population FROM silver_logement WHERE population IS NOT NULL"
    ctx.ecrire("silver_demo_population",
               f"SELECT code_insee, population::DOUBLE AS population, 2023 AS millesime FROM ({src})",
               lues=src)
