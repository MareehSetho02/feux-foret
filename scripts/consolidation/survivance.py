"""Moteur de survivance : une règle par attribut, lue dans regles_survivance.csv.

Pour chaque attribut d'une entité, les sources candidates sont classées par
rang. Deux niveaux de règle :
- « valeur » : pour chaque clé, la première source de rang le plus haut dont la
  valeur est renseignée l'emporte (COALESCE ordonné) ;
- « jeu »    : la première source disponible l'emporte pour toutes les clés (on
  ne mélange pas deux millésimes d'un même réseau).
Une source dont la table n'existe pas (à ingérer, écartée) est ignorée et
signalée. Chaque valeur retenue garde sa source (colonne <attribut>_source).
Le code ne code aucun choix en dur : ajouter une source = ajouter une ligne.
"""
from __future__ import annotations

import csv
import functools

from scripts.config import ROOT

REGLES = ROOT / "docs" / "modelisation" / "regles_survivance.csv"
CLES = {"commune": ["code_insee"], "commune_jour": ["code_insee", "date"]}


@functools.lru_cache(maxsize=1)
def regles() -> list[dict]:
    with open(REGLES, encoding="utf-8", newline="") as f:
        r = list(csv.DictReader(f))
    for x in r:
        x["rang"] = int(x["rang"])
        if x["niveau"] not in ("valeur", "jeu"):
            raise ValueError(f"regles_survivance.csv : niveau inconnu {x['niveau']}")
    return r


def attributs(entite: str) -> list[str]:
    vus = []
    for x in regles():
        if x["entite"] == entite and x["attribut"] not in vus:
            vus.append(x["attribut"])
    return vus


def appliquer(con, entite: str, base: str, attributs_voulus: list[str] | None = None) -> str:
    """Renvoie un SELECT : les clés de `base` (requête qui fournit les clés de
    l'entité), plus, pour chaque attribut, sa valeur survivante et sa source."""
    cles = CLES[entite]
    existantes = {r[0] for r in con.sql("SELECT table_name FROM information_schema.tables").fetchall()}
    joins, sel, notes = [], [], []
    for attr in attributs_voulus or attributs(entite):
        cands = sorted((x for x in regles() if x["entite"] == entite and x["attribut"] == attr),
                       key=lambda x: x["rang"])
        dispo = [c for c in cands if c["table"] in existantes]
        notes += [f"{attr} : {c['source']} ({c['table']}) absente, ignorée"
                  for c in cands if c not in dispo]
        if not dispo:
            raise ValueError(f"Survivance {entite}.{attr} : aucune source disponible")
        if dispo[0]["niveau"] == "jeu":
            # première source disponible avec au moins une valeur : elle seule
            for c in dispo:
                if con.sql(f"SELECT count({c['colonne']}) FROM {c['table']}").fetchall()[0][0]:
                    dispo = [c]
                    break
        exprs, srcs = [], []
        for c in dispo:  # une jointure qui multiplie fausserait tout (C6) : clé unique exigée
            k = ", ".join(cles)
            n, d = con.sql(f"SELECT count(*), count(DISTINCT ({k})) FROM {c['table']}").fetchall()[0]
            if n != d:
                raise ValueError(f"Survivance {attr} : {c['table']} n'est pas unique sur ({k})")
        for i, c in enumerate(dispo):
            a = f"_s_{attr}_{i}"
            on = " AND ".join(f"{a}.{k} = b.{k}" for k in cles)
            joins.append(f"LEFT JOIN (SELECT {', '.join(cles)}, {c['colonne']} AS v FROM {c['table']}) {a} ON {on}")
            exprs.append(f"{a}.v")
            srcs.append(f"WHEN {a}.v IS NOT NULL THEN '{c['source']}'")
        sel.append(f"coalesce({', '.join(exprs)}) AS {attr}" if len(exprs) > 1 else f"{exprs[0]} AS {attr}")
        sel.append(f"CASE {' '.join(srcs)} END AS {attr}_source")
    for n in notes:
        print(f"  [survivance] {n}")
    return (f"SELECT {', '.join('b.' + k for k in cles)}, {', '.join(sel)} "
            f"FROM ({base}) b {' '.join(joins)}")
