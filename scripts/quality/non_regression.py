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
docs/resultats/non_regression.md et renvoie 1 si une table diffère. Un écart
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


def capturer(chemin: pathlib.Path, prefixe: str) -> dict:
    con = connect(read_only=True)
    tables = sorted(r[0] for r in con.sql("SHOW TABLES").fetchall() if r[0].startswith(prefixe))
    ref = {"capturee_le": dt.datetime.now().isoformat(timespec="seconds"),
           "tables": {t: empreinte(con, t) for t in tables}}
    con.close()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(ref, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return ref


def comparer(chemin: pathlib.Path, prefixe: str, rapport: bool = True) -> int:
    ref = json.loads(chemin.read_text(encoding="utf-8"))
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
        diff = []
        for c, rc in r["colonnes"].items():
            ec = e["colonnes"].get(c)
            if ec is None:
                diff.append(f"`{c}` absente")
            elif ec != rc:
                diff.append(f"`{c}` : {rc} → {ec}")
        diff += [f"`{c}` nouvelle" for c in e["colonnes"] if c not in r["colonnes"]]
        ok = e["lignes"] == r["lignes"] and e["md5"] == r["md5"] and not diff
        ecarts += not ok
        lignes.append((t, r["lignes"], e["lignes"], "✅ identique" if ok else "❌ écart",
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
        md += ["", f"{ecarts} table(s) en écart. Chaque écart est expliqué dans le journal "
               "de décisions (section « Consolidation de la base »)."]
        (RESULTATS / "non_regression.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    for t, a, b, v, d in lignes:
        print(f"{v:<16} {t:<28} {a} → {b}  {d.replace('<br>', ' ; ')[:200]}")
    return 1 if ecarts else 0


def main(argv=None) -> int:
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
