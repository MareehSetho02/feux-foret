"""Contrôles génériques, dérivés du schéma : ils s'appliquent d'office à toute table
dim_*, fct_* ou pont_* présente dans la base, sans déclaration au cas par cas.

Pour chaque dimension (première colonne = clé de substitution *_sk) :
- clé unique et non nulle ; ligne -1 « Inconnu » présente.
Pour chaque fait ou pont :
- grain déclaré dans scripts.modele.etoile.GRAINS (un fait non déclaré échoue) et unique ;
- chaque colonne *_sk : aucune valeur NULL, aucune clé orpheline dans sa dimension,
  part de -1 ≤ PART_INCONNU_MAX ;
- couverture temporelle : aucune année sans ligne entre la première et la dernière ;
- grille complète pour un instantané périodique (toutes les combinaisons entité × date).
Pour la consolidation et l'étoile : chaque contrôle de non-perte (meta_non_perte) conforme.
"""
from __future__ import annotations

from scripts.modele.etoile import GRAINS

PART_INCONNU_MAX = 5.0   # % de lignes d'un fait rattachées à -1 au-delà duquel on bloque
# Clé qui n'a de sens que sur une partie des lignes : la part de -1 est mesurée sur ce
# périmètre seulement (journal D-CONSO-111). Le niveau MDF n'est publié que depuis 2024.
PERIMETRE_CLE = {
    ("fct_commune_jour", "niveau_source_sk"): "mdf_publie",
}


def dimension_de(colonne: str, dims: set[str]) -> str | None:
    """Dimension référencée par une colonne *_sk d'un fait (convention de nommage)."""
    nom = colonne.removesuffix("_sk")
    if nom.startswith("date") or nom.endswith("_saison"):
        return "dim_date"
    if nom == "source" or nom.endswith("_source"):
        return "dim_source"
    if f"dim_{nom}" in dims:
        return f"dim_{nom}"
    if nom == "maille" and "dim_maille_meteo" in dims:
        return "dim_maille_meteo"
    return None


def controles(con, C) -> list:
    """C : la classe Controle de scripts.quality.controles."""
    tables = {r[0]: r[1] for r in con.sql(
        "SELECT table_name, table_type FROM information_schema.tables").fetchall()}
    cols = {}
    for t, c in con.sql("SELECT table_name, column_name FROM information_schema.columns "
                        "ORDER BY table_name, ordinal_position").fetchall():
        cols.setdefault(t, []).append(c)
    dims = {t for t, ty in tables.items() if t.startswith("dim_") and ty == "BASE TABLE"}
    faits = sorted(t for t, ty in tables.items()
                   if t.startswith(("fct_", "pont_")) and ty == "BASE TABLE")
    out = []

    for d in sorted(dims):
        k = cols[d][0]
        out += [
            C(d, "Unicité", f"Clé `{k}` unique",
              f"SELECT count(*) - count(DISTINCT {k}) FROM {d}", "v == 0"),
            C(d, "Complétude", f"Clé `{k}` jamais nulle",
              f"SELECT count(*) FILTER ({k} IS NULL) FROM {d}", "v == 0"),
            C(d, "Cohérence", "Ligne -1 « Inconnu » présente",
              f"SELECT count(*) FILTER ({k} = -1) FROM {d}", "v == 1"),
        ]

    for f in faits:
        grain = GRAINS.get(f)
        if grain is None:
            out.append(C(f, "Cohérence", "Grain déclaré dans etoile.GRAINS", "SELECT 0", "False"))
        else:
            cle, type_ = grain
            liste = ", ".join(cle)
            out.append(C(f, "Unicité", f"Grain ({liste}) unique",
                         f"SELECT count(*) - count(DISTINCT ({liste})) FROM {f}", "v == 0"))
            if type_ == "grille":
                produit = " * ".join(f"count(DISTINCT {c})" for c in cle)
                out.append(C(f, "Complétude", f"Grille complète ({' × '.join(cle)})",
                             f"SELECT {produit} - count(*) FROM {f}", "v == 0"))
        for k in (c for c in cols[f] if c.endswith("_sk")):
            dim = dimension_de(k, dims)
            out.append(C(f, "Complétude", f"`{k}` jamais NULL (-1 si inconnu)",
                         f"SELECT count(*) FILTER ({k} IS NULL) FROM {f}", "v == 0"))
            if dim is None:
                out.append(C(f, "Cohérence", f"`{k}` : dimension identifiable par son nom",
                             "SELECT 0", "False"))
                continue
            dk = cols[dim][0]
            perim = PERIMETRE_CLE.get((f, k))
            ou = f" WHERE {perim}" if perim else ""
            out += [
                C(f, "Cohérence", f"Intégrité référentielle `{k}` → `{dim}`",
                  f"SELECT count(*) FROM {f} x ANTI JOIN {dim} d ON d.{dk} = x.{k} "
                  f"WHERE x.{k} IS NOT NULL", "v == 0"),
                C(f, "Exactitude", f"Part de `{k}` = -1 (%)" + (f" sur `{perim}`" if perim else ""),
                  f"SELECT round(100 * coalesce(avg(({k} = -1)::INT), 0), 2) FROM {f}{ou}",
                  f"v <= {PART_INCONNU_MAX}"),
            ]
            if dim == "dim_date":
                out.append(C(f, "Actualité", f"Couverture `{k}` : années sans ligne entre la "
                             "première et la dernière",
                             f"SELECT count(*) FROM (SELECT range AS a FROM range("
                             f"(SELECT min({k}) // 10000 FROM {f} WHERE {k} <> -1), "
                             f"(SELECT max({k}) // 10000 FROM {f} WHERE {k} <> -1) + 1)) "
                             f"WHERE a NOT IN (SELECT DISTINCT {k} // 10000 FROM {f})", "v == 0"))

    if "meta_non_perte" in tables:
        for etape, mesure in con.sql("SELECT etape, mesure FROM meta_non_perte "
                                     "ORDER BY etape, mesure").fetchall():
            e, m = etape.replace("'", "''"), mesure.replace("'", "''")
            out.append(C("meta_non_perte", "Cohérence", f"Non-perte : {etape} — {mesure}",
                         f"SELECT count(*) FROM meta_non_perte WHERE etape = '{e}' "
                         f"AND mesure = '{m}' AND NOT conforme", "v == 0"))
    return out
