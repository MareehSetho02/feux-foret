"""Contrôle du « Plan de la branche » (D-CONSO-126).

La section « Plan de la branche » doit être la première section (`## `) de
docs/cadrage/recapitulatif_consolidation.md, porter ses quatre rubriques (étape en
cours, dernier commit, étapes restantes, points bloqués) et citer le sujet du dernier
commit de la branche : elle est mise à jour dans chaque commit. Le hash d'un commit ne
peut pas figurer dans ce même commit : la rubrique « Dernier commit » cite son sujet.

Le plan décrit une branche de travail : sur main, ou quand HEAD est un commit de fusion
(le plan y est archivé, son « dernier commit » ne peut pas citer la fusion), le contrôle
est sans objet ; la recette l'affiche sans compter d'échec (sans_objet()).

Usage (après chaque commit, sur une branche de travail) : python -m scripts.quality.plan_branche
Code 0 si conforme, 1 sinon (le motif est affiché).
"""
from __future__ import annotations

import pathlib
import re
import subprocess
import sys

from scripts.config import ROOT, console_utf8

RECAP = ROOT / "docs" / "cadrage" / "recapitulatif_consolidation.md"
# récapitulatif propre à une branche de travail ; par défaut celui de la consolidation (D-APP-01)
RECAPS = {"feat/streamlit": ROOT / "docs" / "cadrage" / "recapitulatif_streamlit.md",
          "fix/streamlit-audit": ROOT / "docs" / "cadrage" / "recapitulatif_streamlit.md",
          "feat/streamlit-sdis": ROOT / "docs" / "cadrage" / "recapitulatif_streamlit.md"}
RUBRIQUES = ("Étape en cours", "Dernier commit", "Étapes restantes", "Points bloqués")


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8").stdout.strip()


def sans_objet() -> str | None:
    """Motif pour lequel le contrôle ne s'applique pas (main, commit de fusion), ou None."""
    if _git("rev-parse", "--abbrev-ref", "HEAD") == "main":
        return "sans objet sur main"
    if len(_git("rev-list", "--parents", "-n", "1", "HEAD").split()) > 2:
        return "sans objet sur un commit de fusion"
    return None


def recap() -> pathlib.Path:
    """Récapitulatif dont le plan décrit la branche courante."""
    return RECAPS.get(_git("rev-parse", "--abbrev-ref", "HEAD"), RECAP)


def verifier() -> list[str]:
    """Liste des défauts (vide si le plan est conforme)."""
    texte = recap().read_text(encoding="utf-8")
    sections = re.findall(r"^## (.+)$", texte, flags=re.M)
    if not sections or sections[0].strip() != "Plan de la branche":
        return [f"la première section est « {sections[0] if sections else '(aucune)'} », "
                "pas « Plan de la branche »"]
    plan = texte.split("## Plan de la branche", 1)[1].split("\n## ", 1)[0]
    defauts = [f"rubrique manquante : « {r} »" for r in RUBRIQUES if f"**{r}**" not in plan]
    sujet = _git("log", "-1", "--format=%s")
    if sujet and sujet not in plan:
        defauts.append(f"le plan ne cite pas le sujet du dernier commit : « {sujet} »")
    return defauts


def main() -> int:
    console_utf8()
    defauts = verifier()
    print(f"Plan de la branche ({recap().relative_to(ROOT).as_posix()}) : " + ("conforme" if not defauts else "; ".join(defauts)))
    return 1 if defauts else 0


if __name__ == "__main__":
    console_utf8()
    raise SystemExit(main())
