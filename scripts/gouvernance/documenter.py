"""Documentation de gouvernance générée depuis la base et le code (C9).

Produit, sans rien écrire à la main :
- docs/gouvernance/dictionnaire.md : chaque table dim_*, fct_*, pont_*, gold_*, v_*
  (propriétaire, intendant, sensibilité, grain, tables lues) et chaque colonne
  (type réel, définition, unité, source et colonne d'origine, règle) ;
- docs/gouvernance/lignage.md : tables lues par chaque table, relevées par
  meta.lineage à partir du SQL exécuté (aucune déclaration manuelle) ;
- docs/gouvernance/licences.md : licence de chaque source intégrée et tables Gold
  qui en dépendent.

Entrées déclaratives : docs/gouvernance/definitions.csv (sens d'une colonne) et
responsabilites.csv (propriétaire, intendant, sensibilité par motif de table).
L'origine d'une colonne est déduite : tables Silver en amont (lignage) croisées avec
le contrat docs/modelisation/correspondance_colonnes.csv.

Échec (code 1) si une colonne n'a pas de définition ou une table pas de responsable :
la documentation ne peut pas diverger du code.

Usage : python -m scripts.gouvernance.documenter
"""
from __future__ import annotations

import csv
import datetime as dt
import fnmatch
import sys

from scripts import registre
from scripts.config import ROOT, connect
from scripts.modele.etoile import GRAINS

GOUV = ROOT / "docs" / "gouvernance"
CORRESPONDANCE = ROOT / "docs" / "modelisation" / "correspondance_colonnes.csv"
DOCUMENTEES = ("dim_", "fct_", "pont_", "gold_", "v_")


def _csv(chemin):
    with open(chemin, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _cellule(x) -> str:
    return "" if x is None else str(x).replace("|", "\\|").replace("\n", " ")


def charger(con):
    tables = {t: ty for t, ty in con.sql(
        "SELECT table_name, table_type FROM information_schema.tables").fetchall()}
    colonnes = {}
    for t, c, ty in con.sql("SELECT table_name, column_name, data_type FROM information_schema.columns "
                            "ORDER BY table_name, ordinal_position").fetchall():
        colonnes.setdefault(t, []).append((c, ty))
    lues = {}
    for t, couche, l, prod in con.sql("SELECT table_produite, couche, table_lue, producteur "
                                      "FROM meta_lineage ORDER BY 1, 3").fetchall():
        e = lues.setdefault(t, {"couche": couche, "producteur": prod, "lues": []})
        if l:
            e["lues"].append(l)
    # Vues : tables lues relevées dans leur définition
    for nom, sql in con.sql("SELECT view_name, sql FROM duckdb_views() WHERE NOT internal").fetchall():
        lues[nom] = {"couche": "vue", "producteur": "etoile",
                     "lues": sorted(t for t in tables if t != nom and t in (sql or ""))}
    return tables, colonnes, lues


def amont(table, lues, vus=None) -> set[str]:
    """Toutes les tables en amont (fermeture transitive du lignage)."""
    vus = set() if vus is None else vus
    for l in lues.get(table, {}).get("lues", []):
        if l not in vus:
            vus.add(l)
            amont(l, lues, vus)
    return vus


def responsable(table, resp):
    for r in resp:
        if fnmatch.fnmatch(table, r["motif"]):
            return r
    return None


def definition(table, col, defs):
    return defs.get((col, table)) or defs.get((col, "*"))


def origine(table, col, lues, corr) -> str:
    silver = {t for t in amont(table, lues) if t.startswith("silver_")}
    vus = []
    for r in corr:
        if r["table_cible"] in silver and r["colonne_cible"] == col:
            x = f"{r['source']} « {r['colonne_source']} » ({r['table_cible']})"
            if x not in vus:
                vus.append(x)
    return " ; ".join(vus[:3]) if vus else "calculée (voir règle)"


def dictionnaire(tables, colonnes, lues, defs, resp, corr):
    manquantes, sans_resp, md = [], [], []
    noms = sorted(t for t in tables if t.startswith(DOCUMENTEES))
    for t in noms:
        r = responsable(t, resp)
        if r is None:
            sans_resp.append(t)
            r = {"proprietaire": "—", "intendant": "—", "sensibilite": "—", "justification": ""}
        grain = GRAINS.get(t)
        e = lues.get(t, {})
        md += [f"### `{t}`", "",
               f"- Propriétaire : {r['proprietaire']} ; intendant : {r['intendant']}",
               f"- Sensibilité : {r['sensibilite']} ({r['justification']})",
               *( [f"- Grain : {', '.join(grain[0])} ({grain[1]})"] if grain else [] ),
               f"- Produite par : `{e.get('producteur', '?')}` ; lit : "
               + (", ".join(f"`{x}`" for x in e.get("lues", [])) or "—"),
               "",
               "| Colonne | Type | Définition | Unité | Source et colonne | Règle |",
               "| --- | --- | --- | --- | --- | --- |"]
        for c, ty in colonnes.get(t, []):
            d = definition(t, c, defs)
            if d is None:
                manquantes.append(f"{t}.{c}")
                d = {"definition": "**non documentée**", "unite": "", "regle": ""}
            md.append(f"| `{c}` | {ty} | {_cellule(d['definition'])} | {_cellule(d['unite'])} | "
                      f"{_cellule(origine(t, c, lues, corr))} | {_cellule(d['regle'])} |")
        md.append("")
    entete = ["# Dictionnaire de données Gold", "",
              f"Généré par `python -m scripts.gouvernance.documenter` le {dt.datetime.now():%d/%m/%Y à %H:%M} "
              "depuis la base, le lignage relevé à l'exécution et les fichiers "
              "`definitions.csv` et `responsabilites.csv`. Ne pas modifier à la main.", "",
              f"{len(noms)} tables, {sum(len(colonnes.get(t, [])) for t in noms)} colonnes. "
              "« Source et colonne » : colonne du fichier source, retrouvée par le contrat Silver "
              "dans les tables en amont ; « calculée » sinon.", ""]
    (GOUV / "dictionnaire.md").write_text("\n".join(entete + md) + "\n", encoding="utf-8")
    return manquantes, sans_resp


def lignage(tables, lues):
    md = ["# Lignage des tables", "",
          f"Généré par `python -m scripts.gouvernance.documenter` le {dt.datetime.now():%d/%m/%Y à %H:%M}. "
          "Les tables lues sont relevées dans le SQL réellement exécuté (`meta.lineage`), "
          "sans déclaration manuelle.", "",
          "## Vue d'ensemble : étoile et marts", "", "```mermaid", "flowchart LR"]
    for t in sorted(lues):
        if t.startswith(("fct_", "pont_", "gold_")):
            for l in lues[t]["lues"]:
                if l.startswith(("fct_", "pont_", "gold_", "int_", "silver_")):
                    md.append(f"    {l} --> {t}")
    md += ["```", "", "## Toutes les tables", "",
           "| Table | Couche | Producteur | Tables lues |", "| --- | --- | --- | --- |"]
    for t in sorted(lues):
        if t in tables:
            e = lues[t]
            md.append(f"| `{t}` | {e['couche']} | `{e['producteur']}` | "
                      + (", ".join(f"`{x}`" for x in e["lues"]) or "—") + " |")
    (GOUV / "lignage.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def licences(tables, lues):
    gold = sorted(t for t in tables if t.startswith(("fct_", "dim_", "pont_", "gold_")))
    md = ["# Licences des sources", "",
          f"Généré par `python -m scripts.gouvernance.documenter` le {dt.datetime.now():%d/%m/%Y à %H:%M} "
          "depuis le registre `config/sources.yaml` et le lignage. Une table Gold hérite des "
          "obligations de chaque source en amont (mention, date d'extraction…).", "",
          "| Source | Producteur | Licence | Millésime | Tables Silver | Tables Gold qui en dépendent |",
          "| --- | --- | --- | --- | --- | --- |"]
    for s in registre.integrees():
        silver = set(s.get("tables_silver") or [])
        dependantes = [t for t in gold if amont(t, lues) & silver]
        md.append(f"| {s['code']} | {_cellule(s.get('producteur'))} | {_cellule(s.get('licence'))} | "
                  f"{_cellule(s.get('millesime'))} | {', '.join(f'`{x}`' for x in sorted(silver))} | "
                  f"{', '.join(f'`{x}`' for x in dependantes) or '—'} |")
    autres = [s for s in registre.sources() if s.get("statut") != "intégrée"]
    md += ["", "Sources non intégrées (aucune donnée dans la base) : "
           + ", ".join(f"{s['code']} ({s.get('statut')})" for s in autres) + "."]
    (GOUV / "licences.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows cp1252
    defs = {(r["colonne"], r["table"]): r for r in _csv(GOUV / "definitions.csv")}
    resp = _csv(GOUV / "responsabilites.csv")
    corr = _csv(CORRESPONDANCE)
    con = connect(read_only=True)
    tables, colonnes, lues = charger(con)
    con.close()
    manquantes, sans_resp = dictionnaire(tables, colonnes, lues, defs, resp, corr)
    lignage(tables, lues)
    licences(tables, lues)
    for x in manquantes:
        print(f"colonne non documentée : {x}")
    for x in sans_resp:
        print(f"table sans responsable : {x}")
    print(f"Gouvernance : docs/gouvernance/dictionnaire.md, lignage.md, licences.md "
          f"({len(manquantes)} colonne(s) non documentée(s), {len(sans_resp)} table(s) sans responsable).")
    return 1 if manquantes or sans_resp else 0


if __name__ == "__main__":
    sys.exit(main())
