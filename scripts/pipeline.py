"""Orchestrateur : Bronze → Silver → Gold → qualité → indicateurs.

Usage :
    python -m scripts.pipeline            # tout, dans l'ordre
    python -m scripts.pipeline silver gold qualite indicateurs   # sans retélécharger

La qualité est une porte : un contrôle bloquant en échec arrête le pipeline
avant le calcul des indicateurs.
"""
from __future__ import annotations

import sys

from scripts.analysis import indicateurs
from scripts.extract import bronze
from scripts.quality import controles
from scripts.transform import gold, silver

ETAPES = ["bronze", "silver", "gold", "qualite", "indicateurs"]


def main(argv=None) -> int:
    etapes = (argv if argv is not None else sys.argv[1:]) or ETAPES
    if bad := set(etapes) - set(ETAPES):
        print(f"Étapes inconnues : {', '.join(sorted(bad))} (choix : {', '.join(ETAPES)})")
        return 2
    for e in ETAPES:
        if e not in etapes:
            continue
        print(f"\n=== {e} ===")
        if e == "bronze":
            if bronze.main([]):
                print("Avertissement : sources Bronze en échec (voir meta_chargement) ; "
                      "Silver reconstruit avec le dernier instantané disponible.")
        elif e == "silver":
            silver.main([])
        elif e == "gold":
            gold.main([])
        elif e == "qualite":
            if controles.main():
                print("Arrêt : contrôle qualité bloquant en échec (docs/resultats/qualite.md).")
                return 1
        elif e == "indicateurs":
            indicateurs.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
