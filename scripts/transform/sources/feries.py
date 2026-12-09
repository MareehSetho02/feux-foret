"""Jours fériés de France métropolitaine (Etalab)."""
from __future__ import annotations

DESCRIPTION = "Jours fériés de métropole, 2006 à 2031."


def construire(ctx):
    f = ctx.fichier("jours_feries_metropole.csv")
    src = f"SELECT * FROM read_csv('{f}', header=true, all_varchar=true)"
    # Grain : un jour. Deux fêtes peuvent tomber le même jour (1er mai et Ascension
    # en 2008) : leurs noms sont réunis, la ligne en trop est comptée « agrégée ».
    n = ctx.compter(src)
    jours = ctx.compter(f"SELECT DISTINCT date FROM ({src})")
    ctx.ecrire("silver_jour_ferie", f"""
        SELECT date::DATE AS date, string_agg(nom_jour_ferie, ' ; ' ORDER BY nom_jour_ferie) AS nom,
               min(zone) AS zone
        FROM ({src}) GROUP BY date""", lues=n, agregees=n - jours)
