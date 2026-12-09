"""Orchestrateur : Bronze → Silver → consolidation → étoile → marts → qualité → indicateurs
→ non-régression → gouvernance (dictionnaire, lignage, licences générés).

Usage :
    python -m scripts.pipeline            # tout, dans l'ordre
    python -m scripts.pipeline silver consolidation etoile marts qualite indicateurs non_regression gouvernance
                                          # sans retélécharger

Portes : un contrôle de non-perte en échec (consolidation, étoile), un contrôle qualité
bloquant en échec, un écart non expliqué à la base précédente ou une colonne non
documentée arrête le pipeline.
"""
from __future__ import annotations

import sys

from scripts.analysis import indicateurs
from scripts.config import ROOT
from scripts.consolidation import run as consolidation
from scripts.extract import bronze
from scripts.gouvernance import documenter
from scripts.modele import etoile, marts
from scripts.quality import controles, non_regression
from scripts.transform import silver

ETAPES = ["bronze", "silver", "consolidation", "etoile", "marts", "qualite", "indicateurs",
          "non_regression", "gouvernance"]
REFERENCE_GOLD = ROOT / "docs" / "resultats" / "reference" / "gold_databreak.json"


def _etape(e: str) -> str | None:
    """Exécute une étape ; renvoie le motif d'arrêt, ou None."""
    if e == "bronze":
        if bronze.main([]):
            print("Avertissement : sources Bronze en échec (voir meta_chargement) ; "
                  "Silver reconstruit avec le dernier instantané disponible.")
    elif e == "silver":
        if silver.main([]):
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
    etapes = (argv if argv is not None else sys.argv[1:]) or ETAPES
    if bad := set(etapes) - set(ETAPES):
        print(f"Étapes inconnues : {', '.join(sorted(bad))} (choix : {', '.join(ETAPES)})")
        return 2
    for e in ETAPES:
        if e not in etapes:
            continue
        print(f"\n=== {e} ===")
        if motif := _etape(e):
            print(f"Arrêt à l'étape {e} : {motif}.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
