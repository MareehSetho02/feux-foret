# routes · trafic-A64-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **à creuser** |
| Commit | `357abd3` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Travaille sur des données de 2024 à 2025

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.trafic_feux --route A64 --millesime 2024 --annee-debut 2024 --annee-fin 2025 --sujet trafic-A64-2024-2025 --question "Travaille sur des données de 2024 à 2025"
```

Paramètres : `sujet=trafic-A64-2024-2025`, `question=Travaille sur des données de 2024 à 2025`, `classes=5`, `annee_debut=2024`, `annee_fin=2025`, `route=A64`, `millesime=2024`, `mesure=trafic`

## Données lues

| Table | Lignes |
| --- | --: |
| `silver_tmja` | 174 |
| `dim_commune` | 1 203 |
| `gold_commune_saison` | 24 780 |
| `fct_facteur_commune` | 23 600 |
| `dim_facteur` | 21 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 1180 |
| feux | 245 |
| rho_spearman | -0.019 |
| p_value | 1.0 |
| rapport_classe_extreme | 0.14 |
| monotonie | 0.25 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | nan |
| rho_dep_40 | -0.044 |
| rho_dep_47 | nan |
| rho_T1 petite forêt | nan |
| rho_T2 forêt moyenne | -0.022 |
| rho_T3 grande forêt | nan |

## Graphiques

### Feux par commune-saison selon TMJA A64 2024 (véh/jour), en courbe avec intervalle à 95 %

![Feux par commune-saison selon TMJA A64 2024 (véh/jour), en courbe avec intervalle à 95 %](courbe-risque.png)

### Part cumulée des feux, communes triées par TMJA A64 2024 (véh/jour)

![Part cumulée des feux, communes triées par TMJA A64 2024 (véh/jour)](concentration.png)

### Feux par commune-saison, classes de TMJA A64 2024 (véh/jour) × tiers de surface boisée

![Feux par commune-saison, classes de TMJA A64 2024 (véh/jour) × tiers de surface boisée](chaleur-strates.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 1.0 ≥ 0.05 ; rapport classe extrême 0.14 ; monotonie 0.25 ; même sens que l'ensemble dans 100% des groupes ; même sens à surface boisée comparable dans 100% des strates ; seulement 3 communes concernées : lien non testable sur l'historique, plafonné à « à creuser »)
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- La route traverse peu de communes : vérifier l'effectif de chaque classe.
- Couches statiques (trafic 2024, BD TOPO 2026, communes 2026) appliquées à toutes les saisons 2024-2025.
