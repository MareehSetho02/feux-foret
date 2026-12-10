"""Configuration commune du pipeline : chemins, périmètre, session HTTP."""
from __future__ import annotations

import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"            # Bronze : fichiers bruts, non versionnés
SILVER = ROOT / "data" / "silver"      # Parquet, une table propre par source
GOLD = ROOT / "data" / "gold"          # Parquet, tables d'analyse
WAREHOUSE = ROOT / "data" / "warehouse" / "feux.duckdb"
RESULTATS = ROOT / "docs" / "resultats"  # rapports générés, versionnés

DEPARTEMENTS = ("33", "40", "47")      # Gironde + comparaison massif landais
MOIS_SAISON = (6, 7, 8, 9)             # saison feux : juin à septembre
MILLESIME_COG = 2026                   # millésime de référence des communes


def console_utf8() -> None:
    """Sorties standard en UTF-8 (caractères impossibles remplacés).

    Sous Windows, une sortie redirigée vers un fichier ou un tube est encodée en cp1252 :
    un « → » ou un « ≥ » y lève UnicodeEncodeError et arrête le programme. Chaque point
    d'entrée (python -m …) l'appelle au démarrage ; sans effet si la sortie est déjà en UTF-8.
    """
    import sys

    for flux in (sys.stdout, sys.stderr):
        if hasattr(flux, "reconfigure"):
            flux.reconfigure(encoding="utf-8", errors="replace")


def http_session():
    """Session requests qui utilise le magasin de certificats du système.

    Sur certains postes, un proxy ou un antivirus réécrit les certificats TLS :
    `truststore` évite de désactiver la vérification.
    """
    import requests

    try:
        import truststore

        truststore.inject_into_ssl()
    except ImportError:
        pass
    s = requests.Session()
    s.headers["User-Agent"] = "feux-foret-pipeline/0.1 (projet pedagogique)"
    return s


def connect(read_only: bool = False):
    """Connexion à l'entrepôt DuckDB, extension spatiale chargée."""
    import duckdb

    WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(WAREHOUSE), read_only=read_only)
    con.sql("INSTALL spatial; LOAD spatial;")
    con.sql("SET geometry_always_xy = true;")
    return con
