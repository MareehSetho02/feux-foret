"""GEOAPI (geo.api.gouv.fr) : communes 2026, contour, centre, population légale."""
from __future__ import annotations

DESCRIPTION = "Référentiel communal 2026 de geo.api (Lambert 93, surfaces en m²)."


def construire(ctx):
    files = ctx.fichiers("communes_*.json")
    src = f"SELECT * FROM read_json({files}, format='array')"
    ctx.ecrire("silver_commune", f"""
        SELECT code AS code_insee, nom, codeDepartement AS num_dep,
               population::INTEGER AS population,
               -- l'API publie la surface en hectares : convertie en m²
               surface::DOUBLE * 10000 AS surface_m2,
               ST_Transform(ST_GeomFromGeoJSON(contour::JSON), 'EPSG:4326', 'EPSG:2154') AS geom,
               ST_Transform(ST_GeomFromGeoJSON(centre::JSON), 'EPSG:4326', 'EPSG:2154') AS centre,
               2026 AS millesime
        FROM ({src})""", lues=src)
