"""Accès aux données pour les analyses de KPI : lecture seule de l'entrepôt.

Toutes les analyses lisent `data/warehouse/feux.duckdb`, construit par
`python -m scripts.pipeline`. On n'écrit jamais dans l'entrepôt depuis une
analyse. Les lectures passent par le modèle en étoile (dim_*, fct_*) et ses
marts gold_* (docs/modelisation/matrice_bus.md, docs/gouvernance/dictionnaire.md).

Les cibles (« ce qu'on cherche à expliquer ») sont fournies ici une fois pour
toutes, pour que chaque membre compte les feux de la même façon :

    feux()                 un feu par ligne (BDIFF : date, commune, cause, surface)
    feux_commune_saison()  commune 2026 × saison publiée (juin-septembre)
    feux_commune_jour()    commune 2026 × jour de saison, avec IFM et niveau MDF
    facteurs(...)          facteurs communaux (fct_facteur_commune), en colonnes
"""
from __future__ import annotations

import os
import pathlib

import pandas as pd

from scripts import registre
from scripts.config import DEPARTEMENTS, WAREHOUSE

# FEUX_WAREHOUSE permet de pointer vers une autre copie de l'entrepôt (tests).
ENTREPOT = pathlib.Path(os.environ.get("FEUX_WAREHOUSE", WAREHOUSE))

_CON = None
_TABLES_LUES: dict[str, int] = {}   # table → nombre de lignes, recopié dans la fiche


class EntrepotAbsent(RuntimeError):
    pass


def connexion():
    """Connexion DuckDB en lecture seule, ouverte une fois par exécution."""
    global _CON
    if _CON is None:
        if not ENTREPOT.exists():
            raise EntrepotAbsent(
                f"Entrepôt introuvable : {ENTREPOT}. Lancez d'abord `python -m scripts.pipeline`.")
        import duckdb
        _CON = duckdb.connect(str(ENTREPOT), read_only=True)
        try:
            _CON.sql("LOAD spatial;")
        except Exception:  # extension non installée : seules les requêtes géométriques en ont besoin
            pass
    return _CON


def tables_disponibles() -> set[str]:
    return {r[0] for r in connexion().sql(
        "SELECT table_name FROM information_schema.tables").fetchall()}


def exiger(*tables: str) -> None:
    """Arrête l'analyse avec un message clair si une table manque, et note le
    nombre de lignes de chaque table pour la fiche."""
    dispo = tables_disponibles()
    manquantes = [t for t in tables if t not in dispo]
    if manquantes:
        raise EntrepotAbsent(
            f"Tables absentes de l'entrepôt : {', '.join(manquantes)}. "
            "Relancez `python -m scripts.pipeline` (voir le README du KPI).")
    for t in tables:
        _TABLES_LUES[t] = connexion().sql(f"SELECT count(*) FROM {t}").fetchall()[0][0]


def requete(sql: str, **params) -> pd.DataFrame:
    """Exécute un SELECT et renvoie un DataFrame. Les paramètres nommés sont
    passés à DuckDB (`$nom` dans le SQL), jamais concaténés au texte."""
    sql_min = sql.strip().lower()
    if not (sql_min.startswith("select") or sql_min.startswith("with")):
        raise ValueError("Les analyses ne font que des lectures (SELECT / WITH).")
    con = connexion()
    return (con.execute(sql, params) if params else con.execute(sql)).df()


def tables_lues() -> dict[str, int]:
    return dict(_TABLES_LUES)


def periode(annee_debut: int | None = None, annee_fin: int | None = None) -> tuple[int, int]:
    """Période d'historique : début au registre (emprise.annee_debut), fin tirée de
    la donnée (dernière année de feux BDIFF), comme le pipeline (plus d'année en dur)."""
    a0 = annee_debut if annee_debut is not None else int(registre.emprise()["annee_debut"])
    if annee_fin is None:
        exiger("gold_feu_cause")
        annee_fin = int(connexion().sql("SELECT max(annee) FROM gold_feu_cause").fetchall()[0][0])
    return a0, annee_fin


def _deps(deps) -> list[str]:
    return list(deps) if deps else list(DEPARTEMENTS)


# --------------------------------------------------------------- cibles communes
def feux(deps=None, saison_seulement: bool = True,
         annee_debut: int | None = None, annee_fin: int | None = None) -> pd.DataFrame:
    """Un feu par ligne (mart gold_feu_cause) : id_feu, annee, date, en_saison,
    num_dep, code_insee, surface_m2, nature, cause_groupe, famille_causalite,
    certitude_cause."""
    exiger("gold_feu_cause")
    a0, a1 = periode(annee_debut, annee_fin)
    filtre = "AND en_saison" if saison_seulement else ""
    return requete(f"""
        SELECT * FROM gold_feu_cause
        WHERE list_contains($deps, num_dep) AND annee BETWEEN $a0 AND $a1 {filtre}""",
        deps=_deps(deps), a0=a0, a1=a1)


def feux_commune_saison(deps=None, annee_debut: int | None = None,
                        annee_fin: int | None = None) -> pd.DataFrame:
    """Commune 2026 × saison publiée (mart gold_commune_saison) : nb_feux,
    décomptes par cause et antécédents. La saison non publiée (2026) est exclue.
    annee_debut / annee_fin restreignent les saisons (bornes incluses)."""
    exiger("gold_commune_saison")
    return requete("""
        SELECT * FROM gold_commune_saison
        WHERE list_contains($deps, num_dep) AND NOT saison_non_publiee
          AND saison BETWEEN $a0 AND $a1""", deps=_deps(deps),
        a0=annee_debut if annee_debut is not None else 0,
        a1=annee_fin if annee_fin is not None else 9999)


def feux_commune_jour(deps=None, annee_debut: int | None = None,
                      annee_fin: int | None = None) -> pd.DataFrame:
    """Commune 2026 × jour de saison (fct_commune_jour), jours sans feu compris :
    code_insee, num_dep, date, saison, nb_feux, surface_m2, ifm (indice continu
    SIM2), niveau_mdf_j1, niveau_mdf_j2, mdf_publie, est_weekend, est_ferie."""
    exiger("fct_commune_jour", "dim_commune", "dim_date")
    a0, a1 = periode(annee_debut, annee_fin)
    return requete("""
        SELECT c.code_insee, c.num_dep, d.date, d.annee AS saison, d.mois,
               d.est_weekend, d.est_ferie,
               j.nb_feux, j.surface_m2, j.ifm, j.niveau_mdf_j1, j.niveau_mdf_j2, j.mdf_publie
        FROM fct_commune_jour j
        JOIN dim_commune c USING (commune_sk)
        JOIN dim_date d USING (date_sk)
        WHERE list_contains($deps, c.num_dep) AND d.annee BETWEEN $a0 AND $a1""",
        deps=_deps(deps), a0=a0, a1=a1)


def facteurs(*codes: str, deps=None) -> pd.DataFrame:
    """Facteurs communaux en colonnes (une ligne par commune 2026).

    codes : codes de dim_facteur (ex. 'surface_foret_m2', 'vehicules_km_jour_foret').
    Sans code, renvoie tous les facteurs. Liste : catalogue_facteurs()."""
    exiger("fct_facteur_commune", "dim_facteur", "dim_commune")
    df = requete("""
        SELECT c.code_insee, c.nom, c.num_dep, f.code AS facteur, x.valeur
        FROM fct_facteur_commune x
        JOIN dim_facteur f USING (facteur_sk)
        JOIN dim_commune c USING (commune_sk)
        WHERE c.courante AND c.commune_sk <> -1 AND list_contains($deps, c.num_dep)
          AND (len($codes) = 0 OR list_contains($codes, f.code))""",
        deps=_deps(deps), codes=list(codes))
    inconnus = set(codes) - set(df["facteur"])
    if inconnus:
        raise KeyError(f"Facteurs inconnus : {', '.join(sorted(inconnus))}. Voir catalogue_facteurs().")
    return (df.pivot_table(index=["code_insee", "nom", "num_dep"], columns="facteur",
                           values="valeur", aggfunc="first")
              .reset_index().rename_axis(columns=None))


def catalogue_facteurs() -> pd.DataFrame:
    """Les facteurs disponibles : code, libellé, unité, rôle, indicateur."""
    exiger("dim_facteur")
    return requete("SELECT code, libelle, unite, role, indicateur FROM dim_facteur "
                   "WHERE facteur_sk <> -1 ORDER BY indicateur, code")


def communes(deps=None) -> pd.DataFrame:
    """Communes du territoire 2026 : code_insee, nom, num_dep."""
    exiger("dim_commune")
    return requete("""
        SELECT code_insee, nom, num_dep FROM dim_commune
        WHERE courante AND commune_sk <> -1 AND list_contains($deps, num_dep)""", deps=_deps(deps))
