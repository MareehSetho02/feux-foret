"""Test de non-régression des marts gold_* (et de toute table listée).

Empreinte d'une table, indépendante de l'ordre des lignes :
- nombre de lignes ;
- par colonne : nombre de nuls, somme (numériques, arrondie à 6 décimales) ou
  nombre de valeurs distinctes (autres types) ;
- empreinte md5 de l'ensemble des lignes (flottants arrondis à 6 décimales,
  géométries exclues).

Usage :
    python -m scripts.quality.non_regression capturer <fichier.json> [--prefixe gold_]
    python -m scripts.quality.non_regression comparer <fichier.json> [--prefixe gold_]

`comparer` écrit le rapport table par table dans
docs/resultats/non_regression.md et renvoie 1 si une table a un écart non expliqué. Un écart
ne se corrige pas en silence : il s'explique dans le journal de décisions.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import sys

from scripts.config import RESULTATS, ROOT, connect

NUM = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "DOUBLE", "FLOAT", "DECIMAL",
       "UTINYINT", "USMALLINT", "UINTEGER", "UBIGINT", "REAL")


def _is_num(t: str) -> bool:
    return t.upper().startswith(NUM)


def empreinte(con, table: str) -> dict:
    cols = con.sql(f"SELECT column_name, column_type FROM (DESCRIBE {table})").fetchall()
    n = con.sql(f"SELECT count(*) FROM {table}").fetchall()[0][0]
    out = {"lignes": n, "colonnes": {}}
    parts = []
    for c, t in cols:
        q = f'"{c}"'
        if t.upper().startswith("GEOMETRY"):
            continue
        if _is_num(t):
            nul, s = con.sql(f"SELECT count(*) - count({q}), round(sum({q})::DOUBLE, 6) "
                             f"FROM {table}").fetchall()[0]
            out["colonnes"][c] = {"type": t, "nuls": nul, "somme": s}
            parts.append(f"coalesce(round({q}::DOUBLE, 6)::VARCHAR, '∅')")
        else:
            nul, d = con.sql(f"SELECT count(*) - count({q}), count(DISTINCT {q}) "
                             f"FROM {table}").fetchall()[0]
            out["colonnes"][c] = {"type": t, "nuls": nul, "distincts": d}
            parts.append(f"coalesce({q}::VARCHAR, '∅')")
    row = " || '|' || ".join(parts) if parts else "''"
    out["md5"] = con.sql(f"SELECT md5(string_agg(r, '\n' ORDER BY r)) FROM "
                         f"(SELECT {row} AS r FROM {table})").fetchall()[0][0]
    return out


def egales(a: dict, b: dict) -> bool:
    """Deux empreintes de colonne sont égales ; une somme flottante est comparée à 1e-9
    près en relatif : l'ordre d'addition d'un agrégat parallèle change les derniers
    chiffres d'une lecture à l'autre (constaté sur fct_meteo_maille_jour). Le md5 des
    lignes reste la preuve exacte du contenu."""
    if a.keys() != b.keys():
        return False
    for k in a:
        x, y = a[k], b[k]
        if k == "somme" and x is not None and y is not None:
            if abs(x - y) > 1e-9 * max(1.0, abs(x), abs(y)):
                return False
        elif x != y:
            return False
    return True


def identiques(a: dict, b: dict) -> bool:
    """Deux empreintes de table décrivent le même contenu."""
    return (a["lignes"] == b["lignes"] and a["md5"] == b["md5"] and a["colonnes"].keys() == b["colonnes"].keys()
            and all(egales(a["colonnes"][c], b["colonnes"][c]) for c in a["colonnes"]))


def capturer(chemin: pathlib.Path, prefixe: str) -> dict:
    con = connect(read_only=True)
    tables = sorted(r[0] for r in con.sql("SHOW TABLES").fetchall() if r[0].startswith(prefixe))
    ref = {"capturee_le": dt.datetime.now().isoformat(timespec="seconds"),
           "tables": {t: empreinte(con, t) for t in tables}}
    con.close()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(ref, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return ref


EXPLIQUES = ROOT / "docs" / "resultats" / "reference" / "ecarts_expliques.csv"


def _expliques() -> dict:
    """(table, colonne) → identifiant du journal. Colonne « * » : nombre de lignes."""
    if not EXPLIQUES.exists():
        return {}
    import csv
    with open(EXPLIQUES, encoding="utf-8", newline="") as f:
        return {(r["table"], r["colonne"]): r["decision"] for r in csv.DictReader(f)}


def comparer(chemin: pathlib.Path, prefixe: str, rapport: bool = True) -> int:
    """Renvoie 1 si une table a un écart NON expliqué (absent de ecarts_expliques.csv)."""
    ref = json.loads(chemin.read_text(encoding="utf-8"))
    expl = _expliques()
    con = connect(read_only=True)
    presentes = {r[0] for r in con.sql("SHOW TABLES").fetchall()}
    lignes, ecarts = [], 0
    for t, r in ref["tables"].items():
        if not t.startswith(prefixe):
            continue
        if t not in presentes:
            lignes.append((t, r["lignes"], "—", "❌ table absente", ""))
            ecarts += 1
            continue
        e = empreinte(con, t)
        diff, cols = [], []
        if e["lignes"] != r["lignes"]:
            cols.append("*")
        for c, rc in r["colonnes"].items():
            ec = e["colonnes"].get(c)
            if ec is None:
                diff.append(f"`{c}` absente")
                cols.append(c)
            elif not egales(rc, ec):
                diff.append(f"`{c}` : {rc} → {ec}")
                cols.append(c)
        nouvelles = [c for c in e["colonnes"] if c not in r["colonnes"]]
        diff += [f"`{c}` nouvelle" for c in nouvelles]
        cols += nouvelles
        ok = e["lignes"] == r["lignes"] and e["md5"] == r["md5"] and not diff
        refs = sorted({expl[(t, c)] for c in cols if (t, c) in expl})
        explique = not ok and bool(cols) and all((t, c) in expl for c in cols)
        ecarts += not (ok or explique)
        manquantes = [c for c in cols if (t, c) not in expl]
        verdict = ("✅ identique" if ok else f"🟡 écart expliqué ({', '.join(refs)})" if explique
                   else "❌ écart non expliqué : " + ", ".join(f"`{c}`" for c in manquantes))
        lignes.append((t, r["lignes"], e["lignes"], verdict,
                       "<br>".join(diff[:6]) + (" …" if len(diff) > 6 else "")))
    con.close()
    if rapport:
        md = ["# Non-régression des marts", "",
              f"Généré par `python -m scripts.quality.non_regression comparer` le "
              f"{dt.datetime.now():%d/%m/%Y à %H:%M}. Ne pas modifier à la main.", "",
              f"Référence : `{chemin.relative_to(ROOT).as_posix()}` (capturée le "
              f"{ref['capturee_le']}). Empreinte = nombre de lignes, nuls et sommes par "
              "colonne, md5 de l'ensemble des lignes (flottants arrondis à 6 décimales).", "",
              "| Table | Lignes (réf.) | Lignes | Verdict | Colonnes en écart |",
              "| --- | --- | --- | --- | --- |"]
        md += [f"| `{t}` | {a} | {b} | {v} | {d} |" for t, a, b, v, d in lignes]
        md += ["", f"{ecarts} table(s) en écart non expliqué. Un écart est expliqué quand chaque "
               "colonne en écart figure dans `docs/resultats/reference/ecarts_expliques.csv` avec "
               "l'entrée du journal de décisions qui le justifie."]
        nom = "non_regression.md" if prefixe == "gold_" else f"non_regression_{prefixe.rstrip('_')}.md"
        (RESULTATS / nom).write_text("\n".join(md) + "\n", encoding="utf-8")
    for t, a, b, v, d in lignes:
        print(f"{v:<16} {t:<28} {a} → {b}  {d.replace('<br>', ' ; ')[:200]}")
    return 1 if ecarts else 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # console Windows cp1252
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["capturer", "comparer"])
    p.add_argument("fichier")
    p.add_argument("--prefixe", default="gold_")
    a = p.parse_args(argv)
    chemin = pathlib.Path(a.fichier).resolve()
    if a.action == "capturer":
        ref = capturer(chemin, a.prefixe)
        print(f"{len(ref['tables'])} tables capturées → {chemin}")
        return 0
    return comparer(chemin, a.prefixe)


if __name__ == "__main__":
    sys.exit(main())
