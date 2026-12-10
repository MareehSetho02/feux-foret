"""Couche Silver : une table propre par source, construite par le module de la source.

Le lanceur boucle sur les sources intégrées du registre (config/sources.yaml),
dans l'ordre de leurs dépendances, et appelle
scripts/transform/sources/<code>.py:construire(ctx). Le contrat de chaque table
(colonnes, types, clés) est vérifié avant écriture : voir scripts/transform/cadre.py.

Conventions : code INSEE ramené au COG 2026 (silver_passage_commune) ; num_dep
sur 2 caractères ; dates en heure de Paris ; géométries en Lambert 93
(EPSG:2154) ; surfaces en m² ; colonne `millesime` pour les couches statiques.

Après chaque source, la dernière date de donnée (requête `derniere_donnee` du
registre) est enregistrée dans meta_chargement (fichier NULL, mode de la source) :
le contrôle d'actualité de qualite.md la compare au `seuil_actualite`.

Usage : python -m scripts.transform.silver [CODE ...] [--frequence quotidienne] [--complet]
"""
from __future__ import annotations

import argparse
import importlib
import os

from scripts import meta, registre
from scripts.config import connect, console_utf8
from scripts.transform.cadre import ContratViole, Contexte


def construire_source(con, s: dict):
    mod = importlib.import_module(f"scripts.transform.sources.{registre.module(s)}")
    ctx = Contexte(con, s)
    mod.construire(ctx)
    manquantes = set(s["tables_silver"]) - set(ctx.tables)
    if manquantes:
        raise ContratViole(f"{s['code']} : tables déclarées non produites : {', '.join(sorted(manquantes))}")
    enregistrer_actualite(con, s)


def enregistrer_actualite(con, s: dict):
    """Dernière date de donnée de la source, d'après la requête du registre."""
    if not s.get("derniere_donnee"):
        return
    d = con.sql(s["derniere_donnee"]).fetchall()[0][0]
    mode = s.get("mode_chargement")
    if mode == "incrémental" and Contexte.complet_force():
        mode = "complet"
    meta.chargement(con, "silver", s["code"], None, mode=mode, date_max_donnee=d,
                    message="dernière date de donnée (registre : derniere_donnee)")
    print(f"  dernière donnée : {d}")


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("sources", nargs="*", help="codes du registre (défaut : toutes les intégrées)")
    p.add_argument("--frequence", help="seulement les sources de cette périodicité (registre : periodicite)")
    p.add_argument("--complet", action="store_true", help="rechargement complet des sources incrémentales")
    a = p.parse_args(argv)
    from scripts.extract.bronze import charger_env

    charger_env()   # FEUX_COMPLET éventuel dans .env
    if a.complet:
        os.environ["FEUX_COMPLET"] = "1"
    con = connect()
    meta.preparer(con)
    for s in registre.integrees():
        if a.sources and s["code"] not in a.sources:
            continue
        if a.frequence and s.get("periodicite") != a.frequence:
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
    console_utf8()
    raise SystemExit(main())
