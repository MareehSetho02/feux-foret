"""Contrôle du « Plan de la branche » (D-CONSO-126).

La section « Plan de la branche » doit être la première section (`## `) de
docs/cadrage/recapitulatif_consolidation.md, porter ses quatre rubriques (étape en
cours, dernier commit, étapes restantes, points bloqués) et citer le sujet du dernier
commit de la branche : elle est mise à jour dans chaque commit. Le hash d'un commit ne
peut pas figurer dans ce même commit : la rubrique « Dernier commit » cite son sujet.

Usage (après chaque commit) : python -m scripts.quality.plan_branche
Code 0 si conforme, 1 sinon (le motif est affiché).
"""
from __future__ import annotations

import re
import subprocess
import sys

from scripts.config import ROOT

RECAP = ROOT / "docs" / "cadrage" / "recapitulatif_consolidation.md"
RUBRIQUES = ("Étape en cours", "Dernier commit", "Étapes restantes", "Points bloqués")


def verifier() -> list[str]:
    """Liste des défauts (vide si le plan est conforme)."""
    texte = RECAP.read_text(encoding="utf-8")
    sections = re.findall(r"^## (.+)$", texte, flags=re.M)
    if not sections or sections[0].strip() != "Plan de la branche":
        return [f"la première section est « {sections[0] if sections else '(aucune)'} », "
                "pas « Plan de la branche »"]
    plan = texte.split("## Plan de la branche", 1)[1].split("\n## ", 1)[0]
    defauts = [f"rubrique manquante : « {r} »" for r in RUBRIQUES if f"**{r}**" not in plan]
    sujet = subprocess.run(["git", "log", "-1", "--format=%s"], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8").stdout.strip()
    if sujet and sujet not in plan:
        defauts.append(f"le plan ne cite pas le sujet du dernier commit : « {sujet} »")
    return defauts


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    defauts = verifier()
    print("Plan de la branche : " + ("conforme" if not defauts else "; ".join(defauts)))
    return 1 if defauts else 0


if __name__ == "__main__":
    raise SystemExit(main())
