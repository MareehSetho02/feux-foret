"""INSEE : capacité d'hébergement touristique 2025 (géographie 2025 → COG 2026)."""
from __future__ import annotations

DESCRIPTION = "Chambres d'hôtel, emplacements de camping, lits d'autres hébergements par commune 2026."


def construire(ctx):
    f = ctx.fichier("DS_TOUR_CAP_CSV_2025_geo25/DS_TOUR_CAP_2025_data.csv")
    src = f"SELECT * FROM read_csv('{f}', delim=';', header=true, all_varchar=true)"
    garde = (f"GEO_OBJECT = 'COM' AND UNIT_LOC_RANKING = '_T' AND L_STAY = '_T' "
             f"AND left(GEO, 2) IN ({ctx.deps_sql})")
    # Granularité : les communes 2025 fusionnées en 2026 sont sommées (agréger,
    # ne jamais répartir). Une ligne source = une observation (commune × mesure).
    agg = f"""
        SELECT coalesce(p.code_insee, GEO) AS code_insee,
               sum(OBS_VALUE::DOUBLE) FILTER (ACTIVITY = 'I551' AND TOUR_MEASURE = 'PLACE')    AS chambres_hotel,
               sum(OBS_VALUE::DOUBLE) FILTER (ACTIVITY = 'I553' AND TOUR_MEASURE = 'PLACE')    AS emplacements_camping,
               sum(OBS_VALUE::DOUBLE) FILTER (ACTIVITY = 'I552' AND TOUR_MEASURE = 'BEDPLACE') AS lits_autres_hebergements,
               2025 AS millesime, count(*) AS _n
        FROM ({src}) s LEFT JOIN silver_passage_commune p ON p.code_insee_historique = s.GEO
        WHERE {garde}
        GROUP BY ALL"""
    ctx.con.sql(f"CREATE OR REPLACE TEMP TABLE _tour AS {agg}")
    n_in = ctx.compter(f"SELECT * FROM ({src}) WHERE {garde}")
    n_out = ctx.compter("SELECT * FROM _tour")
    ctx.ecrire("silver_tourisme", "SELECT * EXCLUDE (_n) FROM _tour", lues=src,
               hors_perimetre=ctx.compter(f"SELECT * FROM ({src}) WHERE NOT ({garde})"),
               agregees=n_in - n_out)
