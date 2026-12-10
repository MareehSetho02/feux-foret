"""Critères de verdict par défaut, communs à tous les sous-KPI.

Ils sont fixés AVANT de regarder les résultats. Un KPI peut les durcir dans son
README (section « Critères de verdict ») ; il ne les assouplit pas après coup.
Les valeurs ci-dessous sont une proposition à valider par l'équipe.
"""
from __future__ import annotations

SEUILS = {
    "p_value_max": 0.05,          # le lien n'est pas dû au hasard
    "rapport_retenu_min": 1.5,    # classe la plus exposée ≥ 1,5 × la moins exposée
    "rapport_rejet_max": 1.2,     # en dessous : effet trop faible pour peser dans l'indice
    "monotonie_min": 0.75,        # au moins 3 marches sur 4 dans le bon sens (quintiles)
    "part_groupes_min": 2 / 3,    # le sens tient dans au moins 2 départements sur 3
    "effectif_classe_min": 10,    # en dessous, une classe est trop petite pour conclure
}

VERDICTS = ("retenu", "rejeté", "à creuser")


def verdict_propose(r: dict, groupes=None, seuils: dict | None = None) -> tuple[str, list[str]]:
    """Verdict proposé à partir de stats.resume() (et de stats.par_groupe() si fourni).

    Renvoie (verdict, raisons). L'analyste confirme ou corrige dans la fiche, en
    justifiant tout écart avec le verdict proposé.
    """
    s = {**SEUILS, **(seuils or {})}
    raisons = []
    signif = r["p_value"] < s["p_value_max"]
    raisons.append(f"p-value {r['p_value']} {'<' if signif else '≥'} {s['p_value_max']}")
    raisons.append(f"rapport classe extrême {r['rapport_classe_extreme']}")
    raisons.append(f"monotonie {r['monotonie']}")
    stable = True
    if groupes is not None and len(groupes):
        part = float(((groupes["rho_spearman"] > 0) == (r["rho_spearman"] > 0)).mean())
        stable = part >= s["part_groupes_min"]
        raisons.append(f"même sens que l'ensemble dans {part:.0%} des groupes")
    petit = r.get("effectif_min_classe", s["effectif_classe_min"]) < s["effectif_classe_min"]
    if petit:
        raisons.append(f"classe la plus petite : {r['effectif_min_classe']} lignes "
                       f"(< {s['effectif_classe_min']}) : verdict plafonné à « à creuser »")

    if not signif or r["rapport_classe_extreme"] < s["rapport_rejet_max"]:
        return "rejeté", raisons
    if (r["rapport_classe_extreme"] >= s["rapport_retenu_min"]
            and r["monotonie"] >= s["monotonie_min"] and stable and not petit):
        return "retenu", raisons
    return "à creuser", raisons
