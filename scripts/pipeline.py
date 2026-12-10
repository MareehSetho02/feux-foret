"""Orchestrateur : Bronze → Silver → consolidation → étoile → marts → qualité → indicateurs
→ non-régression → gouvernance (dictionnaire, lignage, licences générés).

Usage :
    python -m scripts.pipeline            # tout, dans l'ordre
    python -m scripts.pipeline silver consolidation etoile marts qualite indicateurs non_regression gouvernance
                                          # sans retélécharger
    python -m scripts.pipeline --frequence quotidienne   # actualise les sources quotidiennes
    python -m scripts.pipeline --source BDIFF            # ré-extraction d'une source
    python -m scripts.pipeline --source SIM2 --complet   # rechargement complet d'une incrémentale

Avec --source ou --frequence, Bronze actualise les sources choisies (nouvel instantané
seulement si le sha256 change) et Silver ne reconstruit qu'elles (en incrémental si le
registre le prévoit) ; les couches suivantes, dérivées, sont toujours reconstruites.

Portes : un contrôle de non-perte en échec (consolidation, étoile), un contrôle qualité
bloquant en échec, un écart non expliqué à la base précédente ou une colonne non
documentée arrête le pipeline.
"""
from __future__ import annotations

import argparse
import sys

from scripts.analysis import indicateurs
from scripts.config import ROOT, console_utf8
from scripts.consolidation import run as consolidation
from scripts.extract import bronze
from scripts.gouvernance import documenter
from scripts.modele import etoile, marts
from scripts.quality import controles, non_regression
from scripts.transform import silver

ETAPES = ["bronze", "silver", "consolidation", "etoile", "marts", "qualite", "indicateurs",
          "non_regression", "gouvernance"]
REFERENCE_GOLD = ROOT / "docs" / "resultats" / "reference" / "gold_databreak.json"


def _etape(e: str, choix: list[str] | None = None) -> str | None:
    """Exécute une étape ; renvoie le motif d'arrêt, ou None. choix : options de
    sélection des sources (--source, --frequence, --complet) pour Bronze et Silver."""
    choix = choix or []
    if e == "bronze":
        # sélection (--source / --frequence) : actualisation des sources choisies
        args = [c for c in choix if c != "--complet"]
        if args:
            args.append("--actualiser")
        if bronze.main(args):
            print("Avertissement : sources Bronze en échec (voir meta_chargement) ; "
                  "Silver reconstruit avec le dernier instantané disponible.")
    elif e == "silver":
        if silver.main(choix):
            return "table Silver non écrite (contrat ou réconciliation)"
    elif e == "consolidation":
        if consolidation.main([]):
            return "non-perte en échec dans la consolidation (meta_non_perte)"
    elif e == "etoile":
        if etoile.main([]):
            return "non-perte en échec dans les faits (meta_non_perte)"
    elif e == "marts":
        if marts.main([]):
            return "mart non construit"
    elif e == "qualite":
        if controles.main():
            return "contrôle qualité bloquant en échec (docs/resultats/qualite.md)"
    elif e == "indicateurs":
        indicateurs.main()
    elif e == "non_regression":
        if non_regression.main(["comparer", str(REFERENCE_GOLD)]):
            return "écart non expliqué à la base précédente (docs/resultats/non_regression.md)"
    elif e == "gouvernance":
        if documenter.main():
            return "colonne non documentée ou table sans responsable (docs/gouvernance/)"
    return None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Pipeline feux-foret")
    p.add_argument("etapes", nargs="*", help=f"étapes ({', '.join(ETAPES)}) ; défaut : toutes")
    p.add_argument("--source", action="append", default=[], help="code du registre (répétable)")
    p.add_argument("--frequence", choices=["quotidienne", "événementielle", "annuelle",
                                            "pluriannuelle", "stable"])
    p.add_argument("--complet", action="store_true",
                   help="rechargement complet des sources incrémentales")
    a = p.parse_args(argv if argv is not None else sys.argv[1:])
    etapes = a.etapes or ETAPES
    choix = list(a.source) + (["--frequence", a.frequence] if a.frequence else [])
    choix += ["--complet"] if a.complet else []
    if bad := set(etapes) - set(ETAPES):
        print(f"Étapes inconnues : {', '.join(sorted(bad))} (choix : {', '.join(ETAPES)})")
        return 2
    for e in ETAPES:
        if e not in etapes:
            continue
        print(f"\n=== {e} ===")
        if motif := _etape(e, choix):
            print(f"Arrêt à l'étape {e} : {motif}.")
            return 1
    return 0


if __name__ == "__main__":
    console_utf8()
    sys.exit(main())
