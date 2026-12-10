"""Métadonnées de l'entrepôt : journal de chargement, lineage, non-perte.

Tables (préfixe meta_, jamais recréées par le pipeline : ce sont des journaux) :
- meta_chargement : une ligne par chargement, succès compris (C5). En Bronze, une
  ligne par fichier (téléchargé ou réutilisé) ; en Silver, une ligne par table
  avec lues = insérées + rejetées + hors périmètre + agrégées (lignes sources
  fusionnées par une agrégation déclarée, par exemple deux communes fusionnées).
- meta_lineage : arêtes « table produite ← table lue », relevées à l'exécution
  du code (le lineage se génère, il ne se dessine pas, C9). Remplacée à chaque
  exécution pour la table produite.
- meta_non_perte : une ligne par contrôle de non-perte d'une consolidation (C6).
"""
from __future__ import annotations

import datetime as dt
import os
import re

RUN_ID = os.environ.get("FEUX_RUN_ID") or dt.datetime.now().strftime("%Y%m%dT%H%M%S")

DDL = [
    """CREATE TABLE IF NOT EXISTS meta_chargement (
        run_id VARCHAR, horodatage TIMESTAMP, couche VARCHAR, source VARCHAR,
        fichier VARCHAR, sha256 VARCHAR, octets BIGINT, lues BIGINT, inserees BIGINT,
        rejetees BIGINT, hors_perimetre BIGINT, agregees BIGINT, statut VARCHAR,
        message VARCHAR)""",
    """CREATE TABLE IF NOT EXISTS meta_lineage (
        table_produite VARCHAR, couche VARCHAR, table_lue VARCHAR, producteur VARCHAR,
        run_id VARCHAR)""",
    """CREATE TABLE IF NOT EXISTS meta_non_perte (
        run_id VARCHAR, etape VARCHAR, mesure VARCHAR, avant DOUBLE, rapprochees DOUBLE,
        rejetees DOUBLE, ecart DOUBLE, conforme BOOLEAN)""",
]


COLS_CHARGEMENT = ("run_id", "horodatage", "couche", "source", "fichier", "sha256", "octets",
                   "lues", "inserees", "rejetees", "hors_perimetre", "agregees", "statut", "message",
                   "mode", "date_max_donnee")


def preparer(con):
    for d in DDL:
        con.sql(d)
    # Évolution de schéma : une colonne nouvelle s'ajoute, nullable, sans recréer le journal.
    con.sql("ALTER TABLE meta_chargement ADD COLUMN IF NOT EXISTS agregees BIGINT")
    # Périodicité (étape 10) : mode de chargement et dernière date couverte par la donnée
    con.sql("ALTER TABLE meta_chargement ADD COLUMN IF NOT EXISTS mode VARCHAR")
    con.sql("ALTER TABLE meta_chargement ADD COLUMN IF NOT EXISTS date_max_donnee DATE")


def chargement(con, couche, source, fichier=None, *, sha256=None, octets=None, lues=None,
               inserees=None, rejetees=None, hors_perimetre=None, agregees=None,
               statut="succès", message=None, mode=None, date_max_donnee=None):
    preparer(con)
    con.execute(f"INSERT INTO meta_chargement ({', '.join(COLS_CHARGEMENT)}) "
                f"VALUES ({', '.join('?' * len(COLS_CHARGEMENT))})",
                [RUN_ID, dt.datetime.now(), couche, source, fichier, sha256, octets, lues,
                 inserees, rejetees, hors_perimetre, agregees, statut, message, mode,
                 date_max_donnee])


_IDENT = re.compile(r"\b((?:silver|int|dim|fct|pont|gold|rejet|bridge|meta|v)_[a-z0-9_]+|_[a-z][a-z0-9_]+)\b")
# Tables temporaires : nom → (connexion qui l'a créée, tables permanentes lues). Une table
# temporaire ne vit que dans sa connexion : un même nom dans une autre connexion est une
# autre table (garder la connexion évite aussi la réutilisation de son id).
_TEMP: dict[str, tuple] = {}


def _lues(con, sql: str, existantes: set[str], table: str) -> set[str]:
    """Tables permanentes lues par sql ; une table temporaire est remplacée par ses sources."""
    out = set()
    for m in set(_IDENT.findall(sql)):
        if m == table:
            continue
        if m in _TEMP and _TEMP[m][0] is con:
            out |= _TEMP[m][1]
        elif m in existantes and not m.startswith("_"):
            out.add(m)
    return out


def lineage_temp(con, nom: str, sql: str):
    """Mémorise les sources d'une table temporaire pour le lignage des tables qui la lisent."""
    existantes = {r[0] for r in con.sql("SELECT table_name FROM information_schema.tables").fetchall()}
    _TEMP[nom] = (con, _lues(con, sql, existantes, nom))


def lineage(con, table: str, couche: str, sql: str, producteur: str):
    """Relève les tables lues par `sql` parmi celles qui existent dans l'entrepôt."""
    preparer(con)
    existantes = {r[0] for r in con.sql("SELECT table_name FROM information_schema.tables").fetchall()}
    lues = sorted(_lues(con, sql, existantes, table))
    con.execute("DELETE FROM meta_lineage WHERE table_produite = ?", [table])
    for t in lues or [None]:
        con.execute("INSERT INTO meta_lineage VALUES (?, ?, ?, ?, ?)",
                    [table, couche, t, producteur, RUN_ID])


def non_perte(con, etape, mesure, avant, rapprochees, rejetees, tolerance=1e-6):
    preparer(con)
    avant, rapprochees, rejetees = (float(x or 0) for x in (avant, rapprochees, rejetees))
    ecart = avant - rapprochees - rejetees
    ok = abs(ecart) <= tolerance * max(1.0, abs(avant))
    con.execute("DELETE FROM meta_non_perte WHERE etape = ? AND mesure = ?", [etape, mesure])
    con.execute("INSERT INTO meta_non_perte VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                [RUN_ID, etape, mesure, avant, rapprochees, rejetees, ecart, ok])
    statut = "conforme" if ok else "ÉCART"
    print(f"  [non-perte] {etape:<34} {mesure:<26} {avant:>14,.2f} = {rapprochees:,.2f} "
          f"+ {rejetees:,.2f}  {statut}")
    return ok
