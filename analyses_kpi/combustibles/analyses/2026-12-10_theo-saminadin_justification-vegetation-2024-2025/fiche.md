# combustibles · justification-vegetation-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [combustibles](../../README.md) |
| Verdict | **retenu** |
| Commit | `e9097e4` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Donne moi, plusieurs graphiques qui peuvent justifier ce KPI le taux de végétation combustible

## Reproduire

```bash
python -m analyses_kpi.combustibles.scripts.justification_vegetation --annee-debut 2024 --annee-fin 2025 --sujet justification-vegetation-2024-2025 --question "Donne moi, plusieurs graphiques qui peuvent justifier ce KPI le taux de végétation combustible"
```

Paramètres : `sujet=justification-vegetation-2024-2025`, `question=Donne moi, plusieurs graphiques qui peuvent justifier ce KPI le taux de végétation combustible`, `classes=5`, `annee_debut=2024`, `annee_fin=2025`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_facteur_commune` | 23 600 |
| `dim_facteur` | 21 |
| `dim_commune` | 1 203 |
| `gold_commune_saison` | 24 780 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 1180 |
| feux | 245 |
| rho_spearman | 0.328 |
| p_value | 0.001 |
| rapport_classe_extreme | 21.38 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_peu d'accès | 0.055 |
| rho_accès moyen | -0.026 |
| rho_beaucoup d'accès | 0.25 |

## Graphiques

### Feux par commune-saison selon le KPI, avec intervalle à 95 %

![Feux par commune-saison selon le KPI, avec intervalle à 95 %](1-courbe-risque.png)

### Part cumulée des feux, communes triées par le KPI

![Part cumulée des feux, communes triées par le KPI](2-concentration.png)

### Courbe de risque du KPI dans chaque tiers du KPI routes

![Courbe de risque du KPI dans chaque tiers du KPI routes](3-risque-par-acces.png)

### Corrélation et concentration des feux pour chaque KPI candidat

![Corrélation et concentration des feux pour chaque KPI candidat](4-comparaison-candidats.png)

### Part des feux dans le top 20 % du KPI, saison par saison (toutes saisons publiées)

![Part des feux dans le top 20 % du KPI, saison par saison (toutes saisons publiées)](5-stabilite-par-saison.png)

### Carte bivariée : tiers du KPI × niveau de feux par commune

![Carte bivariée : tiers du KPI × niveau de feux par commune](6-carte-bivariee.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`comparaison-candidats.csv`](comparaison-candidats.csv)
- [`rho-par-tiers-acces.csv`](rho-par-tiers-acces.csv)
- [`stabilite-par-saison.csv`](stabilite-par-saison.csv)
- [`croisement-carte.csv`](croisement-carte.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-commune.csv`](resume-par-strate-commune.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 21.38 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; même sens à taille de commune comparable dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Surfaces de l'édition BD Forêt (D-CONSO-123) appliquées aux saisons 2024-2025. La forêt datée au 1er juin de chaque saison (fct_facteur_commune_saison) n'est pas encore dans l'entrepôt utilisé : la forêt sur pied sert de contrôle dans la comparaison.
