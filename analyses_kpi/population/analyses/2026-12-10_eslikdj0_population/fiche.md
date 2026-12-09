# population · population

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | eslikdj0 |
| Sous-KPI | [population](../../README.md) |
| Verdict | **retenu** |
| Commit | `561e392` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Vérifier le sous-KPI population : la mesure population est-elle liée aux départs de feu, y compris à boisement comparable ?

## Reproduire

```bash
python -m analyses_kpi.population.scripts.population_feux --membre eslikdj0 --mesure population --question "Vérifier le sous-KPI population : la mesure population est-elle liée aux départs de feu, y compris à boisement comparable ?"
```

Paramètres : `membre=eslikdj0`, `question=Vérifier le sous-KPI population : la mesure population est-elle liée aux départs de feu, y compris à boisement comparable ?`, `classes=5`, `mesure=population`

## Données lues

| Table | Lignes |
| --- | --: |
| `gold_commune_saison` | 24 780 |
| `fct_facteur_commune` | 24 780 |
| `dim_facteur` | 22 |
| `dim_commune` | 1 203 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 1180 |
| feux | 3925 |
| rho_spearman | 0.4 |
| p_value | 0.001 |
| rapport_classe_extreme | 9.38 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.455 |
| rho_dep_40 | 0.352 |
| rho_dep_47 | 0.269 |
| rapport_dep_33 | 10.12 |
| rapport_dep_40 | 5.86 |
| rapport_dep_47 | 2.49 |
| rho_boisement T1 | 0.46 |
| rho_boisement T2 | 0.376 |
| rho_boisement T3 | 0.473 |

## Graphiques

### Feux par commune-saison selon les classes de population légale (habitants)

![Feux par commune-saison selon les classes de population légale (habitants)](taux-par-classe.png)

### Taux de feux par classe de population légale (habitants), dans chaque strate de taux de boisement

![Taux de feux par classe de population légale (habitants), dans chaque strate de taux de boisement](taux-par-classe-strate-boisement.png)

### population légale (habitants) et feux moyens par saison, par commune

![population légale (habitants) et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 9.38 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; même sens à boisement comparable dans 100% des strates (information, pas un critère du README))
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Photos récentes (population légale, hébergements, communes 2026) appliquées à toutes les saisons 2006-2025 ; aucune fréquentation journalière.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
