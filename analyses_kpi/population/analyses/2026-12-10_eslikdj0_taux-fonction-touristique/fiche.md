# population · taux-fonction-touristique

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | eslikdj0 |
| Sous-KPI | [population](../../README.md) |
| Verdict | **à creuser** |
| Commit | `561e392` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Vérifier le sous-KPI population : la mesure taux_fonction_touristique est-elle liée aux départs de feu, y compris à boisement comparable ?

## Reproduire

```bash
python -m analyses_kpi.population.scripts.population_feux --membre eslikdj0 --mesure taux_fonction_touristique --question "Vérifier le sous-KPI population : la mesure taux_fonction_touristique est-elle liée aux départs de feu, y compris à boisement comparable ?"
```

Paramètres : `membre=eslikdj0`, `question=Vérifier le sous-KPI population : la mesure taux_fonction_touristique est-elle liée aux départs de feu, y compris à boisement comparable ?`, `classes=5`, `mesure=taux_fonction_touristique`

## Données lues

| Table | Lignes |
| --- | --: |
| `gold_commune_saison` | 24 780 |
| `fct_facteur_commune` | 24 780 |
| `dim_facteur` | 22 |
| `dim_commune` | 1 203 |
| `gold_commune_tourisme` | 1 180 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 1180 |
| feux | 3925 |
| rho_spearman | 0.083 |
| p_value | 0.009 |
| rapport_classe_extreme | 2.01 |
| monotonie | 0.5 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.058 |
| rho_dep_40 | 0.379 |
| rho_dep_47 | 0.005 |
| rapport_dep_33 | 1.64 |
| rapport_dep_40 | 6.54 |
| rapport_dep_47 | 1.54 |
| rho_boisement T1 | -0.099 |
| rho_boisement T2 | -0.116 |
| rho_boisement T3 | 0.195 |

## Graphiques

### Feux par commune-saison selon les classes de lits touristiques par habitant

![Feux par commune-saison selon les classes de lits touristiques par habitant](taux-par-classe.png)

### Taux de feux par classe de lits touristiques par habitant, dans chaque strate de taux de boisement

![Taux de feux par classe de lits touristiques par habitant, dans chaque strate de taux de boisement](taux-par-classe-strate-boisement.png)

### lits touristiques par habitant et feux moyens par saison, par commune

![lits touristiques par habitant et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.009 < 0.05 ; rapport classe extrême 2.01 ; monotonie 0.5 ; même sens que l'ensemble dans 100% des groupes ; même sens à boisement comparable dans 33% des strates (information, pas un critère du README))
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Photos récentes (population légale, hébergements, communes 2026) appliquées à toutes les saisons 2006-2025 ; aucune fréquentation journalière.
- Lits touristiques convertis par convention (hôtel × 2, camping × 3, résidence secondaire × 5), hypothèse du README § 4.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
