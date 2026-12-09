# interface_foret_habitation · surface-old

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | eslikdj0 |
| Sous-KPI | [interface_foret_habitation](../../README.md) |
| Verdict | **retenu** |
| Commit | `4aa7d52` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Vérifier le sous-KPI interface forêt-habitation (--mesure surface_old) : l'OLD est-elle liée aux départs de feu, au-delà du seul boisement ?

## Reproduire

```bash
python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --membre eslikdj0 --mesure surface_old --question "Vérifier le sous-KPI interface forêt-habitation (--mesure surface_old) : l'OLD est-elle liée aux départs de feu, au-delà du seul boisement ?"
```

Paramètres : `membre=eslikdj0`, `question=Vérifier le sous-KPI interface forêt-habitation (--mesure surface_old) : l'OLD est-elle liée aux départs de feu, au-delà du seul boisement ?`, `classes=5`, `mesure=surface_old`, `cible=nb_feux`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_facteur_commune` | 24 780 |
| `dim_facteur` | 22 |
| `dim_commune` | 1 203 |
| `gold_commune_saison` | 24 780 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 1180 |
| feux | 3925 |
| rho_spearman | 0.606 |
| p_value | 0.001 |
| rapport_classe_extreme | 25.14 |
| monotonie | 0.75 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.705 |
| rho_dep_40 | 0.802 |
| rho_dep_47 | 0.278 |
| rapport_dep_33 | 56.94 |
| rapport_dep_40 | 253.25 |
| rapport_dep_47 | 6.74 |
| ref_rho_spearman | 0.64 |
| ref_rapport_classe_extreme | 43.18 |
| ref_monotonie | 1.0 |
| rho_référence T1 | 0.25 |
| rho_référence T2 | 0.139 |
| rho_référence T3 | 0.712 |
| rapport_référence T1 | 2.75 |
| rapport_référence T2 | 2.89 |
| rapport_référence T3 | 13.03 |

## Graphiques

### Feux par commune-saison selon les classes de surface soumise au débroussaillement (m²)

![Feux par commune-saison selon les classes de surface soumise au débroussaillement (m²)](taux-par-classe.png)

### Taux par classe : surface soumise au débroussaillement (m²) et surface boisée de l'édition (m²)

![Taux par classe : surface soumise au débroussaillement (m²) et surface boisée de l'édition (m²)](comparaison-boisement.png)

### Taux par classe de surface soumise au débroussaillement (m²), dans chaque strate de surface boisée de l'édition (m²)

![Taux par classe de surface soumise au débroussaillement (m²), dans chaque strate de surface boisée de l'édition (m²)](taux-par-classe-strate-boisement.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`taux-par-classe-reference.csv`](taux-par-classe-reference.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 25.14 ; monotonie 0.75 ; même sens que l'ensemble dans 100% des groupes ; à surface boisée de l'édition (m²) comparable, gradient positif avec rapport ≥ 1.5 dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Zonage OLD 2026 et forêt de l'édition BD Forêt appliqués à toutes les saisons 2006-2025.
- Le zonage OLD mesure une obligation (terrains à moins de 200 m des bois et landes), pas la présence réelle de maisons ni la conformité du débroussaillement.
- Critère propre du README rendu opérationnel par ce script (règle écrite avant les résultats, voir l'en-tête du script) : gradient de l'OLD dans chaque strate de la référence.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
