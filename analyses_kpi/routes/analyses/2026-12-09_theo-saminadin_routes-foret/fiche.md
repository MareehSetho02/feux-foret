# routes · routes-foret

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **retenu** |
| Commit | `c762329` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Lance l'analyse de Route et combustible. En suivant le skill

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.trafic_feux --mesure routes --question "Lance l'analyse de Route et combustible. En suivant le skill"
```

Paramètres : `question=Lance l'analyse de Route et combustible. En suivant le skill`, `classes=5`, `millesime=2019`, `mesure=routes`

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
| feux | 3925 |
| rho_spearman | 0.662 |
| p_value | 0.001 |
| rapport_classe_extreme | 61.41 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.689 |
| rho_dep_40 | 0.782 |
| rho_dep_47 | 0.483 |
| rho_forêt T1 | 0.298 |
| rho_forêt T2 | 0.309 |
| rho_forêt T3 | 0.708 |

## Graphiques

### Feux par commune-saison selon les classes de Routes revêtues à moins de 50 m de la forêt (km)

![Feux par commune-saison selon les classes de Routes revêtues à moins de 50 m de la forêt (km)](taux-par-classe.png)

### Routes revêtues à moins de 50 m de la forêt (km) et feux moyens par saison, par commune

![Routes revêtues à moins de 50 m de la forêt (km) et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 61.41 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; même sens à surface boisée comparable dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Longueur à moins de 50 m de la forêt (tampon : hypothèse D-CONSO-82), BD TOPO 2026.
- Couches statiques (trafic 2019, BD TOPO 2026, communes 2026) appliquées à toutes les saisons 2006-2025.
