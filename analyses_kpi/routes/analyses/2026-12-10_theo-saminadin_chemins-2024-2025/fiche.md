# routes · chemins-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **retenu** |
| Commit | `357abd3` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Travaille sur des données de 2024 à 2025

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.trafic_feux --mesure chemins --millesime 2024 --annee-debut 2024 --annee-fin 2025 --sujet chemins-2024-2025 --question "Travaille sur des données de 2024 à 2025"
```

Paramètres : `sujet=chemins-2024-2025`, `question=Travaille sur des données de 2024 à 2025`, `classes=5`, `annee_debut=2024`, `annee_fin=2025`, `millesime=2024`, `mesure=chemins`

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
| rho_spearman | 0.377 |
| p_value | 0.001 |
| rapport_classe_extreme | 62.0 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.392 |
| rho_dep_40 | 0.504 |
| rho_dep_47 | 0.134 |
| rho_T1 petite forêt | 0.187 |
| rho_T2 forêt moyenne | 0.007 |
| rho_T3 grande forêt | 0.453 |

## Graphiques

### Feux par commune-saison selon Chemins carrossables à moins de 50 m de la forêt (km), en courbe avec intervalle à 95 %

![Feux par commune-saison selon Chemins carrossables à moins de 50 m de la forêt (km), en courbe avec intervalle à 95 %](courbe-risque.png)

### Part cumulée des feux, communes triées par Chemins carrossables à moins de 50 m de la forêt (km)

![Part cumulée des feux, communes triées par Chemins carrossables à moins de 50 m de la forêt (km)](concentration.png)

### Feux par commune-saison, classes de Chemins carrossables à moins de 50 m de la forêt (km) × tiers de surface boisée

![Feux par commune-saison, classes de Chemins carrossables à moins de 50 m de la forêt (km) × tiers de surface boisée](chaleur-strates.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 62.0 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; même sens à surface boisée comparable dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Longueur à moins de 50 m de la forêt (tampon : hypothèse D-CONSO-82), BD TOPO 2026.
- Couches statiques (trafic 2024, BD TOPO 2026, communes 2026) appliquées à toutes les saisons 2024-2025.
