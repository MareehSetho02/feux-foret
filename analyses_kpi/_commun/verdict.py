"""Confirmer ou corriger le verdict d'une analyse, après lecture des graphiques.

    python -m analyses_kpi._commun.verdict analyses_kpi/routes/analyses/2026-12-09_theo_trafic-a64 \\
        --verdict "à creuser" --justification "Gradient net en Gironde, absent dans les Landes : ..."

Met à jour fiche.md (verdict retenu, justification, relecteur) et la ligne de
l'INDEX du KPI. Ne touche ni aux chiffres ni aux graphiques : pour les changer,
on relance le script, ce qui crée une nouvelle analyse.
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import re

from analyses_kpi._commun import criteres
from analyses_kpi._commun.fiche import _git


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("dossier", type=pathlib.Path, help="Dossier de l'analyse (contient fiche.md)")
    p.add_argument("--verdict", required=True, choices=criteres.VERDICTS)
    p.add_argument("--justification", required=True,
                   help="Ce que montrent les graphiques et pourquoi ce verdict")
    p.add_argument("--membre", default=None, help="Relecteur (défaut : git config user.name)")
    a = p.parse_args(argv)

    fiche = a.dossier / "fiche.md"
    texte = fiche.read_text(encoding="utf-8")
    propose = re.search(r"Verdict proposé par les critères communs : \*\*(.+?)\*\*", texte).group(1)
    relecteur = a.membre or _git("config", "user.name") or "anonyme"
    texte = re.sub(r"\| Verdict \| \*\*.+?\*\* \|", f"| Verdict | **{a.verdict}** |", texte, count=1)
    texte = re.sub(r"- Verdict retenu : \*\*.+?\*\*", f"- Verdict retenu : **{a.verdict}**", texte, count=1)
    ecart = "" if a.verdict == propose else f" (différent du verdict proposé « {propose} »)"
    bloc = (f"<!-- justification -->\n{a.justification}\n\n"
            f"_Relu par {relecteur} le {dt.date.today().isoformat()}{ecart}._\n<!-- /justification -->")
    texte = re.sub(r"<!-- justification -->.*?<!-- /justification -->", lambda _: bloc, texte,
                   count=1, flags=re.S)
    fiche.write_text(texte, encoding="utf-8")

    index = a.dossier.parent / "INDEX.md"
    if index.exists():
        lignes = index.read_text(encoding="utf-8").splitlines()
        lien = f"({a.dossier.name}/fiche.md)"
        for i, l in enumerate(lignes):
            if lien in l:
                cols = l.split(" | ")
                cols[3] = a.verdict
                lignes[i] = " | ".join(cols)
        index.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print(f"[verdict] {fiche} : {a.verdict}{ecart}")


if __name__ == "__main__":
    from scripts.config import console_utf8

    console_utf8()
    main()
