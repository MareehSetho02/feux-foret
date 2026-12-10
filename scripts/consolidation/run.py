"""Consolidation (C6) : territoire, survivance, rapprochement, contrôles de non-perte.

Lit uniquement les tables silver_* et produit les tables int_* (et les rejets du
rapprochement). Ordre : territoire → forêt → réseau → carreaux → météo →
rapprochement BDIFF ↔ EFFIS. Chaque étape trace sa non-perte dans meta_non_perte ;
un écart arrête la consolidation.

Usage : python -m scripts.consolidation.run [étape ...]   (territoire forêt réseau carreaux météo rapprochement)
"""
from __future__ import annotations

from scripts import meta
from scripts.config import connect, console_utf8
from scripts.consolidation import carreau, foret, meteo, rapprochement, territoire
from scripts.consolidation.cadre import valeur

ETAPES = [
    ("territoire", [territoire.versions, territoire.communes]),
    ("forêt", [foret.foret_bdforet, foret.foret_ocsge, foret.foret_clc, foret.masque_effis]),
    ("réseau", [foret.reseau]),
    ("carreaux", [carreau.carreau_commune, carreau.old_commune]),
    ("météo", [meteo.ifm, meteo.maille_dominante, meteo.candidats]),
    ("rapprochement", [rapprochement.effis]),
]


def main(argv=None) -> int:
    import sys
    voulues = (argv if argv is not None else sys.argv[1:]) or [n for n, _ in ETAPES]
    if inconnues := set(voulues) - {n for n, _ in ETAPES}:
        print(f"Étapes inconnues : {', '.join(sorted(inconnues))} "
              f"(choix : {', '.join(n for n, _ in ETAPES)})")
        return 2
    con = connect()
    meta.preparer(con)
    for nom, fonctions in ETAPES:
        if nom not in voulues:
            continue
        print(f"[consolidation] {nom}")
        for f in fonctions:
            f(con)
    ecarts = valeur(con, f"SELECT count(*) FROM meta_non_perte WHERE run_id = '{meta.RUN_ID}' AND NOT conforme")
    con.close()
    if ecarts:
        print(f"Arrêt : {ecarts} contrôle(s) de non-perte en écart (meta_non_perte).")
        return 1
    return 0


if __name__ == "__main__":
    console_utf8()
    raise SystemExit(main())
