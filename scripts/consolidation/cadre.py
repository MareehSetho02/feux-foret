"""Cadre commun des tables intermédiaires (int_*) : écriture, lineage, non-perte."""
from __future__ import annotations

from scripts import meta


def temp(con, nom: str, sql: str):
    """Table temporaire de travail ; ses sources sont reportées dans le lignage."""
    con.sql(f"CREATE OR REPLACE TEMP TABLE {nom} AS {sql}")
    meta.lineage_temp(con, nom, sql)


def creer(con, table: str, sql: str, producteur: str, couche: str = "int"):
    """Crée (ou remplace) une table à partir d'un SELECT et relève son lineage."""
    con.sql(f"CREATE OR REPLACE TABLE {table} AS {sql}")
    meta.lineage(con, table, couche, sql, producteur)
    n = con.sql(f"SELECT count(*) FROM {table}").fetchall()[0][0]
    print(f"  {table:<36} {n:>12,} lignes")
    return n


def valeur(con, sql: str):
    return con.sql(sql).fetchall()[0][0]


def existe(con, table: str) -> bool:
    return bool(valeur(con, f"SELECT count(*) FROM information_schema.tables WHERE table_name = '{table}'"))
