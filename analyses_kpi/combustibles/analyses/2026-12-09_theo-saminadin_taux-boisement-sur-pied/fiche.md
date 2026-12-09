# combustibles · taux_boisement-sur-pied

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-09 |
| Membre | Théo Saminadin |
| Sous-KPI | [combustibles](../../README.md) |
| Verdict | **retenu** |
| Commit | `ab3e959` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Lance l'analyse de Route et combustible. En suivant le skill

## Reproduire

```bash
python -m analyses_kpi.combustibles.scripts.combustible_feux --mesure taux_boisement --sur-pied --question "Lance l'analyse de Route et combustible. En suivant le skill"
```

Paramètres : `question=Lance l'analyse de Route et combustible. En suivant le skill`, `classes=5`, `mesure=taux_boisement`, `sur_pied=True`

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
| rho_spearman | 0.497 |
| p_value | 0.001 |
| rapport_classe_extreme | 14.05 |
| monotonie | 0.75 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.461 |
| rho_dep_40 | 0.743 |
| rho_dep_47 | 0.332 |
| rho_commune T1 | 0.143 |
| rho_commune T2 | 0.311 |
| rho_commune T3 | 0.546 |

## Graphiques

### Feux par commune-saison selon les classes de « Taux de boisement (sur pied) »

![Feux par commune-saison selon les classes de « Taux de boisement (sur pied) »](taux-par-classe.png)

### « Taux de boisement (sur pied) » et feux moyens par saison, par commune

![« Taux de boisement (sur pied) » et feux moyens par saison, par commune](nuage-communes.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate.csv`](resume-par-strate.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 14.05 ; monotonie 0.75 ; même sens que l'ensemble dans 100% des groupes ; même sens à taille comparable dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Forêt sur pied : elle retire la forêt brûlée pendant la période étudiée et dépend donc des feux eux-mêmes (D-CONSO-123). Résultat à lire comme un contrôle.
- Sous-bois et biomasse : aucune source publique ; la forêt sans couvert n'est qu'un proxy.
