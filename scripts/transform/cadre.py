"""Cadre commun des modules silver : contrat, rejets, journal, lineage.

Contrat d'un module silver (scripts/transform/sources/<code>.py) :

    DESCRIPTION = "..."                # une phrase
    def construire(ctx: Contexte): ... # lit le Bronze, appelle ctx.ecrire(...)

Chaque appel `ctx.ecrire(table, sql, lues=..., hors_perimetre=..., rejets=...)` :
1. exécute `sql` dans une table de travail ;
2. vérifie le CONTRAT avant écriture (C9) : colonnes et types déclarés dans
   docs/modelisation/correspondance_colonnes.csv, clés non nulles et uniques.
   Sinon : exception, pas de table ;
3. range les lignes écartées dans rejet_<source> avec leur motif (rien n'est
   jeté, C6) ;
4. réconcilie lues = insérées + rejetées + hors périmètre + agrégées (C5 ; les
   agrégées sont les lignes sources fusionnées par une agrégation déclarée),
   sinon exception ;
5. écrit la table (DuckDB + Parquet), une ligne dans meta_chargement, et ses
   arêtes de lineage.

Chargement incrémental (sources `mode_chargement: incrémental` du registre) :
`ctx.debut_fenetre(table)` renvoie la date à partir de laquelle relire (dernière
date chargée − fenetre_recouvrement), ou None quand un rechargement complet est dû
(table absente, `rechargement_complet` échu, `--complet` / FEUX_COMPLET=1).
`ctx.ecrire(..., fenetre=("date", debut))` remplace alors les seules lignes de la
fenêtre ; la réconciliation porte sur les lignes relues.

Une colonne nouvelle s'ajoute au contrat comme colonne nullable ; on ne
renomme ni ne supprime une colonne sans entrée au journal.
"""
from __future__ import annotations

import csv
import datetime as dt
import functools
import glob
import os
import pathlib

from scripts import meta, registre
from scripts.config import RAW, ROOT, SILVER

CORRESPONDANCE = ROOT / "docs" / "modelisation" / "correspondance_colonnes.csv"
PERIODE_COMPLET = {"mensuel": 31, "annuel": 366}     # rechargement complet périodique (D-CONSO-120)
CONFLITS = {"nom", "unité", "type", "codage", "granularité", "valeur", "aucun"}


class ContratViole(Exception):
    pass


@functools.lru_cache(maxsize=1)
def correspondance() -> list[dict]:
    with open(CORRESPONDANCE, encoding="utf-8", newline="") as f:
        lignes = list(csv.DictReader(f))
    for i, r in enumerate(lignes, 2):
        for c in (x.strip() for x in r["conflit"].split(",")):
            if c not in CONFLITS:
                raise ValueError(f"correspondance_colonnes.csv l.{i} : conflit inconnu « {c} »")
    return lignes


def contrat(table: str) -> list[dict]:
    """Colonnes déclarées d'une table, dans l'ordre de la table de correspondance."""
    vues, out = set(), []
    for r in correspondance():
        if r["table_cible"] == table and r["colonne_cible"] not in vues:
            vues.add(r["colonne_cible"])
            out.append(r)
    return out


def _norm(t: str) -> str:
    t = t.upper().strip()
    return "GEOMETRY" if t.startswith("GEOMETRY") else t


def sql_liste(valeurs) -> str:
    return ", ".join(f"'{v}'" for v in valeurs)


class Contexte:
    def __init__(self, con, source: dict):
        self.con = con
        self.source = source
        self.code = source["code"]
        self.emprise = registre.emprise()
        self.deps_sql = sql_liste(self.emprise["departements"])
        self.rejet = f"rejet_{self.code.lower()}"
        con.sql(f"""CREATE OR REPLACE TABLE {self.rejet} (
            source VARCHAR, table_cible VARCHAR, motif VARCHAR, cle VARCHAR, contenu VARCHAR,
            run_id VARCHAR)""")
        self.tables = []

    # ------------------------------------------------------------ fichiers Bronze
    def fichiers(self, motif: str) -> list[str]:
        """Dernier instantané de chaque fichier Bronze correspondant au motif
        (chemin relatif au dossier de la source, après le dossier horodaté)."""
        base = RAW / self.source["bronze"]["dossier"]
        derniers = {}
        for h in sorted(glob.glob(str(base / "*" / motif), recursive=True)):
            if h.endswith((".manifest.json", ".part")):   # traces Bronze, pas des données
                continue
            p = pathlib.Path(h)
            rel = p.relative_to(base)
            cle = pathlib.Path(*rel.parts[1:]).as_posix()  # sans l'horodatage
            derniers[cle] = p.as_posix()
        if not derniers:
            raise FileNotFoundError(f"Bronze absent : {self.code} {motif} (lancer l'extraction)")
        return [derniers[k] for k in sorted(derniers)]

    def fichier(self, motif: str) -> str:
        f = self.fichiers(motif)
        if len(f) != 1:
            raise ValueError(f"{self.code} {motif} : {len(f)} fichiers, un seul attendu")
        return f[0]

    # ------------------------------------------------------ chargement incrémental
    @staticmethod
    def complet_force() -> bool:
        return os.environ.get("FEUX_COMPLET", "").lower() in ("1", "oui", "true")

    def debut_fenetre(self, table: str, colonne: str = "date") -> dt.date | None:
        """Début de la fenêtre de recouvrement, ou None si le rechargement doit être complet."""
        s = self.source
        if s.get("mode_chargement") != "incrémental" or self.complet_force():
            return None
        if not self.con.sql(f"SELECT count(*) FROM information_schema.tables WHERE table_name = '{table}'"
                            ).fetchall()[0][0]:
            return None
        dernier_complet = self.con.execute(
            "SELECT max(horodatage) FROM meta_chargement WHERE couche = 'silver' AND source = ? "
            "AND fichier = ? AND statut = 'succès' AND coalesce(mode, 'complet') = 'complet'",
            [self.code, table]).fetchall()[0][0]
        jours = PERIODE_COMPLET[s.get("rechargement_complet", "annuel")]
        if dernier_complet is None or (dt.datetime.now() - dernier_complet).days >= jours:
            return None
        fin = self.con.sql(f"SELECT max({colonne}) FROM {table}").fetchall()[0][0]
        if fin is None:
            return None
        return fin - dt.timedelta(days=int(s["fenetre_recouvrement"]))

    def compter(self, sql: str) -> int:
        return self.con.sql(f"SELECT count(*) FROM ({sql})").fetchall()[0][0]

    def lignes_bronze(self, fichier: str, lecture: str) -> int:
        """Nombre de lignes d'un fichier Bronze, mis en cache par (chemin, taille,
        date de modification) : un fichier Bronze est immuable, le recompter à
        chaque exécution ne prouverait rien de plus."""
        p = pathlib.Path(fichier)
        st = p.stat()
        cle = f"{p.as_posix()}|{st.st_size}|{int(st.st_mtime)}"
        self.con.sql("CREATE TABLE IF NOT EXISTS meta_comptage_bronze (cle VARCHAR PRIMARY KEY, "
                     "lignes BIGINT)")
        r = self.con.execute("SELECT lignes FROM meta_comptage_bronze WHERE cle = ?", [cle]).fetchall()
        if r:
            return r[0][0]
        n = self.compter(lecture)
        self.con.execute("INSERT INTO meta_comptage_bronze VALUES (?, ?)", [cle, n])
        return n

    # ------------------------------------------------------------------ écriture
    def ecrire(self, table: str, sql: str, *, lues, hors_perimetre=0, rejets: str | None = None,
               agregees: int = 0, fenetre: tuple[str, dt.date] | None = None):
        """fenetre = (colonne, début) : seules les lignes colonne ≥ début sont remplacées."""
        con = self.con
        mode = "incrémental" if fenetre else "complet"
        decl = contrat(table)
        if not decl:
            raise ContratViole(f"{table} : aucune colonne déclarée dans correspondance_colonnes.csv")
        if table not in self.source["tables_silver"]:
            raise ContratViole(f"{table} n'est pas déclarée dans tables_silver de {self.code}")
        con.sql(f"CREATE OR REPLACE TEMP TABLE _stg AS {sql}")
        reel = {c: t for c, t in con.sql("SELECT column_name, column_type FROM (DESCRIBE _stg)").fetchall()}
        attendu = {r["colonne_cible"]: r["type"] for r in decl}
        erreurs = [f"colonne absente : {c}" for c in attendu if c not in reel]
        erreurs += [f"colonne non déclarée : {c}" for c in reel if c not in attendu]
        erreurs += [f"{c} : type {reel[c]} au lieu de {t}" for c, t in attendu.items()
                    if c in reel and _norm(reel[c]) != _norm(t)]
        cles = [r["colonne_cible"] for r in decl if r["cle"].strip().lower() == "oui"]
        if cles and not erreurs:
            k = ", ".join(cles)
            nuls = con.sql("SELECT count(*) FROM _stg WHERE " +
                           " OR ".join(f"{c} IS NULL" for c in cles)).fetchall()[0][0]
            doublons = con.sql(f"SELECT count(*) - count(DISTINCT ({k})) FROM _stg").fetchall()[0][0]
            if nuls:
                erreurs.append(f"clé ({k}) nulle sur {nuls} lignes")
            if doublons:
                erreurs.append(f"clé ({k}) en double sur {doublons} lignes")
        if fenetre and not erreurs:
            hors = con.sql(f"SELECT count(*) FROM _stg WHERE NOT ({fenetre[0]} >= DATE '{fenetre[1]}')"
                           ).fetchall()[0][0]
            if hors:
                erreurs.append(f"{hors} lignes hors de la fenêtre {fenetre[0]} ≥ {fenetre[1]}")
        if erreurs:
            meta.chargement(con, "silver", self.code, table, statut="échec : contrat", mode=mode,
                            message="; ".join(erreurs)[:1000])
            raise ContratViole(f"{table} : contrat non tenu, table non écrite :\n  - " +
                               "\n  - ".join(erreurs))
        nrej = 0
        if rejets:
            con.sql(f"""INSERT INTO {self.rejet}
                        SELECT '{self.code}', '{table}', motif, cle::VARCHAR, contenu::VARCHAR,
                               '{meta.RUN_ID}' FROM ({rejets})""")
            nrej = con.sql(f"SELECT count(*) FROM {self.rejet} WHERE table_cible = '{table}'").fetchall()[0][0]
        lues = lues if isinstance(lues, int) else self.compter(lues)
        ins = con.sql("SELECT count(*) FROM _stg").fetchall()[0][0]
        if lues != ins + nrej + hors_perimetre + agregees:
            meta.chargement(con, "silver", self.code, table, lues=lues, inserees=ins, rejetees=nrej,
                            hors_perimetre=hors_perimetre, agregees=agregees, statut="échec : perte", mode=mode,
                            message="lues ≠ insérées + rejetées + hors périmètre + agrégées")
            raise ContratViole(f"{table} : perte silencieuse : lues {lues} ≠ insérées {ins} "
                               f"+ rejetées {nrej} + hors périmètre {hors_perimetre} "
                               f"+ agrégées {agregees}")
        cols = ", ".join(r["colonne_cible"] for r in decl)
        if fenetre:
            # fenêtre relue : les lignes de la fenêtre sont remplacées, le reste est gardé
            con.sql("BEGIN TRANSACTION")
            con.sql(f"DELETE FROM {table} WHERE {fenetre[0]} >= DATE '{fenetre[1]}'")
            con.sql(f"INSERT INTO {table} SELECT {cols} FROM _stg")
            con.sql("COMMIT")
        else:
            con.sql(f"CREATE OR REPLACE TABLE {table} AS SELECT {cols} FROM _stg")
        con.sql("DROP TABLE _stg")
        exporter(con, table, SILVER)
        meta.chargement(con, "silver", self.code, table, lues=lues, inserees=ins, rejetees=nrej,
                        hors_perimetre=hors_perimetre, agregees=agregees, mode=mode)
        meta.lineage(con, table, "silver", sql + (rejets or ""), self.code)
        self.tables.append(table)
        print(f"  {table:<30} lues {lues:>11,}  insérées {ins:>10,}  rejetées {nrej:>7,}  "
              f"hors périmètre {hors_perimetre:>10,}" + (f"  agrégées {agregees:,}" if agregees else "")
              + (f"  [incrémental depuis {fenetre[1]}]" if fenetre else ""))


def exporter(con, table: str, dossier: pathlib.Path):
    """Export Parquet d'une table (géométries en WKB, Parquet n'ayant pas de type
    géométrie portable)."""
    dossier.mkdir(parents=True, exist_ok=True)
    types = dict(con.sql(f"SELECT column_name, column_type FROM (DESCRIBE {table})").fetchall())
    sel = ", ".join(f'ST_AsWKB("{c}") AS "{c}"' if t.upper().startswith("GEOMETRY") else f'"{c}"'
                    for c, t in types.items())
    con.sql(f"COPY (SELECT {sel} FROM {table}) TO '{(dossier / table).as_posix()}.parquet' "
            f"(FORMAT parquet)")
