"""Contrôles d'actualité dérivés du registre (config/sources.yaml).

Pour chaque source chargée qui déclare un `seuil_actualite` (jours), la mesure est
l'âge de sa dernière donnée : aujourd'hui − `date_max_donnee` du dernier chargement
Silver enregistré dans meta_chargement (requête `derniere_donnee` du registre). Au-delà
du seuil, la source est signalée dans qualite.md (avertissement, non bloquant : une
source en retard n'invalide pas la base, elle la date). Une source marquée
`en_saison_seulement` (MDF) n'est attendue qu'en saison : hors saison, l'âge est 0.

Les seuils sont des hypothèses (journal D-CONSO-120 à 122).
"""
from __future__ import annotations

from scripts import registre


def age_sql(code: str) -> str:
    return (f"SELECT date_diff('day', date_max_donnee, current_date) FROM meta_chargement "
            f"WHERE couche = 'silver' AND source = '{code}' AND fichier IS NULL "
            f"AND date_max_donnee IS NOT NULL ORDER BY horodatage DESC LIMIT 1")


def controles(con, C) -> list:
    mois = ", ".join(str(m) for m in registre.emprise()["saison_mois"])
    out = []
    for s in registre.integrees():
        seuil = s.get("seuil_actualite")
        if seuil is None or not s.get("derniere_donnee"):
            continue
        sql = age_sql(s["code"])
        precision = ""
        if s.get("en_saison_seulement"):
            sql = (f"SELECT CASE WHEN month(current_date) IN ({mois}) THEN ({sql}) ELSE 0 END")
            precision = ", attendue en saison seulement"
        relance = " ; ré-extraction attendue : " + s["reextraction"] if s.get("reextraction") else ""
        out.append(C("meta_chargement", "Actualité",
                     f"{s['code']} ({s['periodicite']}, {s['mode_chargement']}) : dernière donnée "
                     f"de moins de {seuil} jours{precision}{relance}",
                     sql, f"v is not None and v <= {seuil}", bloquant=False))
    return out
