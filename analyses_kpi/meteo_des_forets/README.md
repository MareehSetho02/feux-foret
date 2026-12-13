# Sous-KPI : Météo des forêts

## 1. Hypothèse

> Plus le niveau de la Météo des forêts publié pour le département est élevé, plus il y a de départs de feu ce jour-là.

- **Place dans le KPI de pilotage** : facteur naturel « danger météorologique officiel », tel que publié par Météo-France (indicateur P3.1). C'est la référence actuelle du déclenchement : l'indice de risque doit faire au moins aussi bien.
- **Mécanisme supposé** : le niveau résume le danger météorologique prévu (IFM officiel, seuils départementaux).

## 2. Mesures

| Rôle | Mesure | Grain | Table | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | Niveau publié la veille (J1) et l'avant-veille (J2) | commune × jour | `fct_commune_jour` | `niveau_mdf_j1`, `niveau_mdf_j2`, `mdf_publie` |
| KPI | Niveau par département, révision J1 − J2 | département × jour | `gold_mdf_jour` | `niveau_j1`, `niveau_j2`, `revision` |
| Évaluation | Commune × jour où MDF et BDIFF coexistent (2024-2025) | commune × jour | `gold_commune_jour` | `niveau_j1`, `niveau_j2`, `nb_feux` |
| Cible | Feux du jour | commune × jour | `fct_commune_jour` | `nb_feux` |
| Comparaison | IFM continu le même jour | commune × jour | `fct_commune_jour` | `ifm` |

## 3. Critères de verdict

Le niveau est déjà discret : utiliser `stats.resume(..., discret=True)` (une classe par niveau, pas de quintiles). Critères communs, avec un critère propre : comparer au FWI sur les **mêmes jours** (2024-2025). Si l'IFM sépare mieux les jours, le noter dans la fiche, c'est une information pour le choix du KPI de pilotage.

## 4. Pièges connus

- **Deux saisons seulement** (2024, 2025) où MDF et feux BDIFF coexistent, dont une très calme : verdict « retenu » impossible sans réserve.
- Le niveau est **départemental** : toutes les communes d'un département ont le même niveau le même jour. Les effectifs « indépendants » sont des département-jours, pas des commune-jours.
- Le niveau 4 n'a jamais été atteint en Gironde sur la période ; les classes vides sont normales.
- Réémissions dans la journée : le dernier bulletin fait foi (les autres sont en rejet dans la Silver).

## 5. Scripts

| Script | Rôle | Paramètres |
| --- | --- | --- |
| [`scripts/niveau_feux.py`](scripts/niveau_feux.py) | Taux de feux par commune-jour selon le niveau MDF publié (classes = niveaux), département par département, robustesse au grain département × jour, comparaison à l'IFM des mêmes jours | `--echeance J1/J2`, `--deps`, `--classes` (quintiles de l'IFM) |
| [`scripts/bilan_saisons.py`](scripts/bilan_saisons.py) | Mêmes tests, graphiques de présentation : feux pour 1 000 communes-jours par niveau, part des jours et part des feux, jours par niveau et par saison, calendrier niveau × feux par département | `--echeance J1/J2`, `--annees DEBUT FIN`, `--deps`, `--classes` (quintiles de l'IFM de comparaison) |

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Graphique retenu pour la présentation (2024-2025)** : [part des jours et part des feux à chaque niveau J1](analyses/2026-12-10_dris_bilan-j1-2024-2025-3/part-jours-part-feux.png).

- **Statut du sous-KPI** : Retenu : J1 ≥ 2 pour la décision, J2 ≥ 2 pour la pré-alerte. Niveau 3 à creuser (trop peu de jours, 2 saisons).
- **Mise à jour du 13/12/2026** : depuis l'[arbre des KPI du 10/12/2026](../../docs/cadrage/arbre_kpi.md), la MDF n'entre pas dans l'indice (publiée seulement depuis 2024, elle ne peut pas servir à l'apprentissage 2006-2023). La règle MDF J1 ≥ 2 est la **référence de validation** que l'indice doit battre : en 2024-2025, 52,9 % des feux couverts pour 17,9 % des communes-jours, contre 70,9 % pour 11,5 % avec l'indice au seuil 0,302 (D-SEUIL-12).
