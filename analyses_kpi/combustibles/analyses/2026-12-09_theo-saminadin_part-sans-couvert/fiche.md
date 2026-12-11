# combustibles · part_sans_couvert

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Théo Saminadin |
| Sous-KPI | [combustibles](../../README.md) |
| Verdict | **à creuser** |
| Commit | `ab3e959` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Lance l'analyse de Route et combustible. En suivant le skill

## Reproduire

```bash
python -m analyses_kpi.combustibles.scripts.combustible_feux --mesure part_sans_couvert --question "Lance l'analyse de Route et combustible. En suivant le skill"
```

Paramètres : `question=Lance l'analyse de Route et combustible. En suivant le skill`, `classes=5`, `mesure=part_sans_couvert`, `sur_pied=False`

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
| rho_spearman | 0.452 |
| p_value | 0.001 |
| rapport_classe_extreme | 17.58 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 230 |
| rho_dep_33 | 0.57 |
| rho_dep_40 | 0.632 |
| rho_dep_47 | 0.14 |
| rho_forêt T1 | -0.053 |
| rho_forêt T2 | -0.038 |
| rho_forêt T3 | 0.512 |

## Graphiques

### Feux par commune-saison selon les classes de « Part de forêt sans couvert (coupes, brûlis) »

![Feux par commune-saison selon les classes de « Part de forêt sans couvert (coupes, brûlis) »](taux-par-classe.png)

### « Part de forêt sans couvert (coupes, brûlis) » et feux moyens par saison, par commune

![« Part de forêt sans couvert (coupes, brûlis) » et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate.csv`](resume-par-strate.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.001 < 0.05 ; rapport classe extrême 17.58 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; même sens à taille comparable dans 33% des strates ; lien non confirmé à taille comparable : plafonné à « à creuser »)
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Surfaces de l'édition BD Forêt (33 : 2017 ; 40 et 47 : 2018) appliquées à toutes les saisons ; les feux de 2022 n'y sont pas retirés.
- Sous-bois et biomasse : aucune source publique ; la forêt sans couvert n'est qu'un proxy.
