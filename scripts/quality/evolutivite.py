"""Test d'évolutivité (C9) : ajouter une source = une déclaration + un module.

Le test ajoute, en mémoire seulement (aucun fichier du dépôt modifié) :
1. une entrée de registre DEMO (module scripts/transform/sources/demo_evolutivite.py) ;
2. son contrat de colonnes (comme une ligne de correspondance_colonnes.csv) ;
3. une règle de survivance « population » insérée au rang 2 : les règles de rang ≥ 2
   sont décalées d'un rang, comme on le ferait dans regles_survivance.csv.
Puis il reconstruit Silver (DEMO seule), le territoire, l'étoile et les marts, et
vérifie :
- que la source est prise en compte (table Silver écrite, ligne dans dim_source,
  règle visible par la survivance) ;
- que chaque table fct_* et gold_* est identique, empreinte par empreinte : GEOAPI
  (rang 1) couvre toutes les communes, une source de rang 2 ne doit rien changer ;
- que les contrôles qualité passent.
Il retire enfin la source et reconstruit, pour rendre la base dans son état initial.

Usage : python -m scripts.quality.evolutivite   (≈ 3 min ; code 1 si un point échoue)
"""
from __future__ import annotations

import sys

from scripts import registre
from scripts.config import connect
from scripts.consolidation import survivance, territoire
from scripts.modele import etoile, marts
from scripts.quality import controles
from scripts.quality.non_regression import empreinte, identiques
from scripts.transform import cadre as silver_cadre
from scripts.transform import silver

DEMO = {
    "code": "DEMO", "libelle": "Source fictive du test d'évolutivité", "producteur": "test",
    "statut": "intégrée", "perimetre": "entrepôt", "licence": "sans objet (copie de RP)",
    "millesime": "2023", "module": "demo_evolutivite", "tables_silver": ["silver_demo_population"],
    "depend_de": ["RP"],
}
CONTRAT = [
    {"source": "DEMO", "table_cible": "silver_demo_population", "colonne_source": "code_insee",
     "colonne_cible": "code_insee", "type": "VARCHAR", "unite": "code INSEE", "transformation": "tel quel",
     "conflit": "aucun", "cle": "oui"},
    {"source": "DEMO", "table_cible": "silver_demo_population", "colonne_source": "population",
     "colonne_cible": "population", "type": "DOUBLE", "unite": "habitants", "transformation": "réel",
     "conflit": "type", "cle": "non"},
    {"source": "DEMO", "table_cible": "silver_demo_population", "colonne_source": "(fichier)",
     "colonne_cible": "millesime", "type": "INTEGER", "unite": "année", "transformation": "2023",
     "conflit": "aucun", "cle": "non"},
]
REGLE = {"attribut": "population", "entite": "commune", "rang": 2, "source": "DEMO",
         "table": "silver_demo_population", "colonne": "population", "critere": "test",
         "niveau": "valeur", "millesime": "2023", "commentaire": "test d'évolutivité"}


def _empreintes() -> dict:
    con = connect(read_only=True)
    tables = sorted(r[0] for r in con.sql("SHOW TABLES").fetchall() if r[0].startswith(("fct_", "gold_")))
    out = {t: empreinte(con, t) for t in tables}
    con.close()
    return out


def _reconstruire():
    con = connect()
    territoire.communes(con)
    con.close()
    etoile.main([])
    marts.main([])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows cp1252
    echecs = []
    avant = _empreintes()
    sources0, corr0, regles0 = registre.sources, silver_cadre.correspondance, survivance.regles
    regles_demo = [dict(r, rang=r["rang"] + 1) if r["attribut"] == "population" and r["rang"] >= 2 else r
                   for r in regles0()] + [REGLE]
    try:
        registre.sources = lambda: sources0() + [DEMO]
        silver_cadre.correspondance = lambda: corr0() + CONTRAT
        survivance.regles = lambda: regles_demo
        print("[évolutivité] Silver DEMO")
        con = connect()
        silver.construire_source(con, DEMO)
        con.close()
        print("[évolutivité] territoire, étoile, marts")
        _reconstruire()
        con = connect(read_only=True)
        n_demo = con.sql("SELECT count(*) FROM silver_demo_population").fetchall()[0][0]
        n_src = con.sql("SELECT count(*) FROM dim_source WHERE code = 'DEMO'").fetchall()[0][0]
        pop_src = con.sql("SELECT population_source, count(*) FROM int_commune GROUP BY 1").fetchall()
        con.close()
        print(f"  silver_demo_population : {n_demo} lignes ; dim_source DEMO : {n_src} ; "
              f"population retenue : {pop_src}")
        if not n_demo or n_src != 1:
            echecs.append("source DEMO non prise en compte")
        apres = _empreintes()
        diff = sorted(t for t in avant if t not in apres or not identiques(avant[t], apres[t]))
        print(f"  tables fct_* et gold_* identiques : {len(avant) - len(diff)} / {len(avant)}"
              + (f" ; différentes : {', '.join(diff)}" if diff else ""))
        if diff:
            echecs.append(f"Gold modifié : {', '.join(diff)}")
        if controles.main():
            echecs.append("contrôle qualité bloquant en échec")
    finally:
        registre.sources, silver_cadre.correspondance, survivance.regles = sources0, corr0, regles0
        con = connect()
        con.sql("DROP TABLE IF EXISTS silver_demo_population")
        con.sql("DROP TABLE IF EXISTS rejet_demo")
        con.sql("DELETE FROM meta_chargement WHERE source = 'DEMO'")
        con.sql("DELETE FROM meta_lineage WHERE table_produite = 'silver_demo_population'")
        con.close()
        print("[évolutivité] retrait de DEMO, reconstruction")
        _reconstruire()
    fin = _empreintes()
    if any(t not in fin or not identiques(avant[t], fin[t]) for t in avant):
        echecs.append("base non rendue dans son état initial")
    for e in echecs:
        print(f"ÉCHEC : {e}")
    print("Test d'évolutivité : " + ("réussi" if not echecs else "en échec"))
    return 1 if echecs else 0


if __name__ == "__main__":
    sys.exit(main())
