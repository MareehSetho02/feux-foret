# routes · trafic-reseau

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **retenu** |
| Commit | `0a24889` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Refaire le graphique du trafic : risque et répartition séparés

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.trafic_feux --mesure trafic --question "Refaire le graphique du trafic : risque et répartition séparés"
```

Paramètres : `question=Refaire le graphique du trafic : risque et répartition séparés`, `classes=5`, `millesime=2019`, `mesure=trafic`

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
| rho_spearman | 0.165 |
| p_value | 0.001 |
| rapport_classe_extreme | 3.46 |
| monotonie | 0.75 |
| classes | 5 |
| effectif_min_classe | 44 |
| rho_dep_33 | 0.166 |
| rho_dep_40 | 0.215 |
| rho_dep_47 | 0.114 |
| rho_forêt T1 | 0.118 |
| rho_forêt T2 | 0.143 |
| rho_forêt T3 | 0.106 |

## Graphiques

### Feux par commune-saison selon les classes de Trafic en zone forestière (véh·km/jour)

![Feux par commune-saison selon les classes de Trafic en zone forestière (véh·km/jour)](taux-par-classe.png)

### Trafic en zone forestière (véh·km/jour) et feux moyens par saison, par commune

![Trafic en zone forestière (véh·km/jour) et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 3.46 ; monotonie 0.75 ; même sens que l'ensemble dans 100% des groupes ; même sens à surface boisée comparable dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Trafic connu sur le seul réseau national (TMJA) : les départementales forestières n'ont pas de comptage public.
- Couches statiques (trafic 2019, BD TOPO 2026, communes 2026) appliquées à toutes les saisons 2006-2025.
