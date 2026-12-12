# routes · trafic-A64

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **rejeté** |
| Commit | `c762329` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Lance l'analyse de Route et combustible. En suivant le skill

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.trafic_feux --route A64 --question "Lance l'analyse de Route et combustible. En suivant le skill"
```

Paramètres : `question=Lance l'analyse de Route et combustible. En suivant le skill`, `classes=5`, `route=A64`, `millesime=2019`, `mesure=trafic`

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
| rho_spearman | -0.026 |
| p_value | 0.371 |
| rapport_classe_extreme | 0.16 |
| monotonie | 0.25 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | nan |
| rho_dep_40 | -0.057 |
| rho_dep_47 | nan |
| rho_forêt T1 | nan |
| rho_forêt T2 | -0.024 |
| rho_forêt T3 | nan |

## Graphiques

### Feux par commune-saison selon les classes de TMJA A64 2019 (véh/jour)

![Feux par commune-saison selon les classes de TMJA A64 2019 (véh/jour)](taux-par-classe.png)

### TMJA A64 2019 (véh/jour) et feux moyens par saison, par commune

![TMJA A64 2019 (véh/jour) et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **rejeté** (p-value 0.371 ≥ 0.05 ; rapport classe extrême 0.16 ; monotonie 0.25 ; même sens que l'ensemble dans 100% des groupes ; même sens à surface boisée comparable dans 100% des strates)
- Verdict retenu : **rejeté**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- La route traverse peu de communes : vérifier l'effectif de chaque classe.
- Couches statiques (trafic 2019, BD TOPO 2026, communes 2026) appliquées à toutes les saisons 2006-2025.
