"""Tableau de triage du catalogue, généré depuis le registre (config/sources.yaml).

Usage : python -m scripts.gouvernance.triage   → docs/modelisation/triage_sources.md
"""
from __future__ import annotations

from collections import Counter

from scripts import registre
from scripts.config import ROOT, console_utf8

SORTIE = ROOT / "docs" / "modelisation" / "triage_sources.md"
ORDRE = {s: i for i, s in enumerate(registre.STATUTS)}


def _c(v) -> str:
    if isinstance(v, list):
        v = ", ".join(str(x) for x in v) or "aucun"
    return str(v if v not in (None, "") else "—").replace("|", "/").replace("\n", " ")


def main():
    src = registre.sources()
    n = Counter(s["statut"] for s in src)
    md = [
        "# Triage du catalogue des sources",
        "",
        "Généré par `python -m scripts.gouvernance.triage` depuis le registre "
        "[`config/sources.yaml`](../../config/sources.yaml). Ne pas modifier à la main : "
        "on modifie le registre, puis on régénère.",
        "",
        "Règle (C2, C9) : une source sans indicateur servi, sans géolocalisation exploitable "
        "ou à licence incompatible est `écartée`, avec son motif. Chaque statut est tracé "
        "dans le journal de décisions (`D-CONSO-xx`).",
        "",
        "| Statut | Nombre |",
        "| --- | --- |",
    ]
    md += [f"| {s} | {n.get(s, 0)} |" for s in registre.STATUTS]
    md += [f"| **Total** | **{len(src)}** |", ""]
    for perimetre, titre in (("défi", "Sources du défi (§ 1.1)"),
                             ("HD", "Sources hors défi (§ 1.2)"),
                             ("entrepôt", "Référentiels propres à l'entrepôt")):
        md += [f"## {titre}", "",
               "| Code | Statut | Motif | Grain natif | Clé de jointure | Licence | Fraîcheur "
               "| Indicateurs servis | Tables silver |",
               "| --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for s in sorted((s for s in src if s["perimetre"] == perimetre),
                        key=lambda s: (ORDRE[s["statut"]], s["code"])):
            md.append(f"| {s['code']} | {s['statut']} | {_c(s.get('motif') or 'Source retenue.')} "
                      f"| {_c(s['grain_natif'])} | {_c(s['cle_jointure'])} | {_c(s['licence'])} "
                      f"| {_c(s['fraicheur'])} | {_c(s['indicateurs'])} "
                      f"| {_c([f'`{t}`' for t in s['tables_silver']])} |")
        md.append("")
    SORTIE.write_text("\n".join(md), encoding="utf-8")
    print(f"{len(src)} sources → {SORTIE.relative_to(ROOT)} ({dict(n)})")


if __name__ == "__main__":
    console_utf8()
    main()
