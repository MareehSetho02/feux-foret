# routes · trafic-A63

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **à creuser** |
| Commit | `c81423b` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Graphiques des routes refaits sans barres (tous types autorisés)

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.trafic_feux --route A63 --question "Graphiques des routes refaits sans barres (tous types autorisés)"
```

Paramètres : `question=Graphiques des routes refaits sans barres (tous types autorisés)`, `classes=5`, `route=A63`, `millesime=2019`, `mesure=trafic`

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
| feux | 3925 |
| rho_spearman | 0.214 |
| p_value | 0.001 |
| rapport_classe_extreme | 7.88 |
| monotonie | 0.75 |
| classes | 5 |
| effectif_min_classe | 7 |
| rho_dep_33 | 0.211 |
| rho_dep_40 | 0.267 |
| rho_dep_47 | nan |
| rho_T1 petite forêt | nan |
| rho_T2 forêt moyenne | 0.095 |
| rho_T3 grande forêt | 0.204 |

## Graphiques

### Feux par commune-saison selon TMJA A63 2019 (véh/jour), en courbe avec intervalle à 95 %

![Feux par commune-saison selon TMJA A63 2019 (véh/jour), en courbe avec intervalle à 95 %](courbe-risque.png)

### Part cumulée des feux, communes triées par TMJA A63 2019 (véh/jour)

![Part cumulée des feux, communes triées par TMJA A63 2019 (véh/jour)](concentration.png)

### Feux par commune-saison, classes de TMJA A63 2019 (véh/jour) × tiers de surface boisée

![Feux par commune-saison, classes de TMJA A63 2019 (véh/jour) × tiers de surface boisée](chaleur-strates.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.001 < 0.05 ; rapport classe extrême 7.88 ; monotonie 0.75 ; même sens que l'ensemble dans 67% des groupes ; classe la plus petite : 7 lignes (< 10) : verdict plafonné à « à creuser » ; même sens à surface boisée comparable dans 67% des strates)
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- La route traverse peu de communes : vérifier l'effectif de chaque classe.
- Couches statiques (trafic 2019, BD TOPO 2026, communes 2026) appliquées à toutes les saisons 2006-2025.
