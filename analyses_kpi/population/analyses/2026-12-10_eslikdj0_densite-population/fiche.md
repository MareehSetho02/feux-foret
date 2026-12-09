# population · densite-population

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | eslikdj0 |
| Sous-KPI | [population](../../README.md) |
| Verdict | **rejeté** |
| Commit | `561e392` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Vérifier le sous-KPI population : la mesure densite_population est-elle liée aux départs de feu, y compris à boisement comparable ?

## Reproduire

```bash
python -m analyses_kpi.population.scripts.population_feux --membre eslikdj0 --mesure densite_population --question "Vérifier le sous-KPI population : la mesure densite_population est-elle liée aux départs de feu, y compris à boisement comparable ?"
```

Paramètres : `membre=eslikdj0`, `question=Vérifier le sous-KPI population : la mesure densite_population est-elle liée aux départs de feu, y compris à boisement comparable ?`, `classes=5`, `mesure=densite_population`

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
| rho_spearman | -0.037 |
| p_value | 0.207 |
| rapport_classe_extreme | 0.73 |
| monotonie | 0.5 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | -0.048 |
| rho_dep_40 | -0.312 |
| rho_dep_47 | 0.076 |
| rapport_dep_33 | 0.6 |
| rapport_dep_40 | 0.42 |
| rapport_dep_47 | 0.89 |
| rho_boisement T1 | 0.27 |
| rho_boisement T2 | 0.208 |
| rho_boisement T3 | -0.097 |

## Graphiques

### Feux par commune-saison selon les classes de densité de population (hab/km²)

![Feux par commune-saison selon les classes de densité de population (hab/km²)](taux-par-classe.png)

### Taux de feux par classe de densité de population (hab/km²), dans chaque strate de taux de boisement

![Taux de feux par classe de densité de population (hab/km²), dans chaque strate de taux de boisement](taux-par-classe-strate-boisement.png)

### densité de population (hab/km²) et feux moyens par saison, par commune

![densité de population (hab/km²) et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **rejeté** (p-value 0.207 ≥ 0.05 ; rapport classe extrême 0.73 ; monotonie 0.5 ; même sens que l'ensemble dans 67% des groupes ; même sens à boisement comparable dans 33% des strates (information, pas un critère du README))
- Verdict retenu : **rejeté**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Photos récentes (population légale, hébergements, communes 2026) appliquées à toutes les saisons 2006-2025 ; aucune fréquentation journalière.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
