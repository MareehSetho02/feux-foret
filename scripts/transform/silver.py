"""Couche Silver : une table propre par source, construite par le module de la source.

Le lanceur boucle sur les sources intégrées du registre (config/sources.yaml),
dans l'ordre de leurs dépendances, et appelle
scripts/transform/sources/<code>.py:construire(ctx). Le contrat de chaque table
(colonnes, types, clés) est vérifié avant écriture : voir scripts/transform/cadre.py.

Conventions : code INSEE ramené au COG 2026 (silver_passage_commune) ; num_dep
sur 2 caractères ; dates en heure de Paris ; géométries en Lambert 93
(EPSG:2154) ; surfaces en m² ; colonne `millesime` pour les couches statiques.

Usage : python -m scripts.transform.silver [CODE ...]
"""
from __future__ import annotations

import argparse
import importlib

from scripts import meta, registre
from scripts.config import connect
from scripts.transform.cadre import ContratViole, Contexte


def construire_source(con, s: dict):
    mod = importlib.import_module(f"scripts.transform.sources.{registre.module(s)}")
    ctx = Contexte(con, s)
    mod.construire(ctx)
    manquantes = set(s["tables_silver"]) - set(ctx.tables)
    if manquantes:
        raise ContratViole(f"{s['code']} : tables déclarées non produites : {', '.join(sorted(manquantes))}")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("sources", nargs="*", help="codes du registre (défaut : toutes les intégrées)")
    a = p.parse_args(argv)
    con = connect()
    meta.preparer(con)
    for s in registre.integrees():
        if a.sources and s["code"] not in a.sources:
            continue
        print(f"[silver] {s['code']}")
        try:
            construire_source(con, s)
        except Exception:
            con.close()
            raise
    con.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
