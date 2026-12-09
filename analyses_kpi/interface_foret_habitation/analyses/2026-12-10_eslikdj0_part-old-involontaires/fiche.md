# interface_foret_habitation · part-old-involontaires

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | eslikdj0 |
| Sous-KPI | [interface_foret_habitation](../../README.md) |
| Verdict | **retenu** |
| Commit | `4aa7d52` |
| Environnement | Python 3.12.0, DuckDB 2.0.1 |

## Question posée

Vérifier le sous-KPI interface forêt-habitation (--mesure part_old --cible nb_involontaires_particulier) : l'OLD est-elle liée aux départs de feu, au-delà du seul boisement ?

## Reproduire

```bash
python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --membre eslikdj0 --mesure part_old --cible nb_involontaires_particulier --question "Vérifier le sous-KPI interface forêt-habitation (--mesure part_old --cible nb_involontaires_particulier) : l'OLD est-elle liée aux départs de feu, au-delà du seul boisement ?"
```

Paramètres : `membre=eslikdj0`, `question=Vérifier le sous-KPI interface forêt-habitation (--mesure part_old --cible nb_involontaires_particulier) : l'OLD est-elle liée aux départs de feu, au-delà du seul boisement ?`, `classes=5`, `mesure=part_old`, `cible=nb_involontaires_particulier`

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
| feux | 134 |
| rho_spearman | 0.118 |
| p_value | 0.001 |
| rapport_classe_extreme | 5.86 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.009 |
| rho_dep_40 | 0.107 |
| rho_dep_47 | 0.018 |
| rapport_dep_33 | 1.77 |
| rapport_dep_40 | 2.2 |
| rapport_dep_47 | 2.5 |
| ref_rho_spearman | 0.162 |
| ref_rapport_classe_extreme | 3.94 |
| ref_monotonie | 0.75 |
| rho_référence T1 | 0.073 |
| rho_référence T2 | 0.076 |
| rho_référence T3 | -0.136 |
| rapport_référence T1 | 1.64 |
| rapport_référence T2 | 2.0 |
| rapport_référence T3 | 0.15 |

## Graphiques

### Feux involontaires de particuliers par commune-saison selon les classes de part de la commune soumise au débroussaillement

![Feux involontaires de particuliers par commune-saison selon les classes de part de la commune soumise au débroussaillement](taux-par-classe.png)

### Taux par classe : part de la commune soumise au débroussaillement et taux de boisement (édition)

![Taux par classe : part de la commune soumise au débroussaillement et taux de boisement (édition)](comparaison-boisement.png)

### Taux par classe de part de la commune soumise au débroussaillement, dans chaque strate de taux de boisement (édition)

![Taux par classe de part de la commune soumise au débroussaillement, dans chaque strate de taux de boisement (édition)](taux-par-classe-strate-boisement.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`taux-par-classe-reference.csv`](taux-par-classe-reference.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 5.86 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; à taux de boisement (édition) comparable, gradient positif avec rapport ≥ 1.5 dans 67% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Zonage OLD 2026 et forêt de l'édition BD Forêt appliqués à toutes les saisons 2006-2025.
- Le zonage OLD mesure une obligation (terrains à moins de 200 m des bois et landes), pas la présence réelle de maisons ni la conformité du débroussaillement.
- Critère propre du README rendu opérationnel par ce script (règle écrite avant les résultats, voir l'en-tête du script) : gradient de l'OLD dans chaque strate de la référence.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
- 56 % des causes sont inconnues : la cible « involontaires de particuliers » sous-estime la réalité.
