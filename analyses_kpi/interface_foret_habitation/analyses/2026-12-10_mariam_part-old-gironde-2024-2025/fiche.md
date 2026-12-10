# interface_foret_habitation · part-old-gironde-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Mariam |
| Sous-KPI | [interface_foret_habitation](../../README.md) |
| Verdict | **à creuser** |
| Commit | `7a4ba77 (+ modifications non commitées)` |
| Environnement | Python 3.12.10, DuckDB 2.0.1 |

## Question posée

Refaire les graphes interface forêt-habitat pour la Gironde uniquement

## Reproduire

```bash
python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --deps 33 --annees 2024 2025 --sujet part-old-gironde-2024-2025 --question "Refaire les graphes interface forêt-habitat pour la Gironde uniquement"
```

Paramètres : `sujet=part-old-gironde-2024-2025`, `question=Refaire les graphes interface forêt-habitat pour la Gironde uniquement`, `deps=['33']`, `classes=5`, `mesure=part_old`, `cible=nb_feux`, `annees=[2024, 2025]`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_facteur_commune` | 24 780 |
| `dim_facteur` | 22 |
| `dim_commune` | 1 203 |
| `gold_commune_saison` | 24 780 |
| `gold_feu_cause` | 5 948 |
| `silver_foret` | 121 983 |
| `silver_zone_old` | 449 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 534 |
| feux | 127 |
| rho_spearman | 0.153 |
| p_value | 0.002 |
| rapport_classe_extreme | 4.2 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 106 |
| rho_dep_33 | 0.153 |
| rapport_dep_33 | 4.2 |
| ref_rho_spearman | 0.277 |
| ref_rapport_classe_extreme | 10.86 |
| ref_monotonie | 1.0 |
| rho_référence T1 | -0.032 |
| rho_référence T2 | -0.149 |
| rho_référence T3 | -0.086 |
| rapport_référence T1 | 0.75 |
| rapport_référence T2 | 0.22 |
| rapport_référence T3 | 0.3 |

## Graphiques

### Départs de feu par mois selon le niveau d'interface, 2024-2025

![Départs de feu par mois selon le niveau d'interface, 2024-2025](courbe-mensuelle.png)

### Carte : forêts, interface et départs de feu, 2024-2025

![Carte : forêts, interface et départs de feu, 2024-2025](carte-interface-feux.png)

### Communes avec le plus de départs de feu, 2024-2025

![Communes avec le plus de départs de feu, 2024-2025](top-communes.png)

## Tableaux

- [`top-communes.csv`](top-communes.csv)
- [`feux-par-mois-et-niveau.csv`](feux-par-mois-et-niveau.csv)
- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`taux-par-classe-reference.csv`](taux-par-classe-reference.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.002 < 0.05 ; rapport classe extrême 4.2 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; à taux de boisement (édition) comparable, gradient positif avec rapport ≥ 1.5 dans 0% des strates ; l'OLD n'apporte pas assez au boisement : plafonné à « à creuser » (README § 3))
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Zonage OLD 2026 et forêt de l'édition BD Forêt appliqués à toutes les saisons 2024-2025.
- Le zonage OLD mesure une obligation (terrains à moins de 200 m des bois et landes), pas la présence réelle de maisons ni la conformité du débroussaillement.
- Critère propre du README rendu opérationnel par ce script (règle écrite avant les résultats, voir l'en-tête du script) : gradient de l'OLD dans chaque strate de la référence.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
- Courbes et carte 2024-2025 : tous les mois (les chiffres du verdict portent sur juin à septembre) ; 158 feux sur 158 rattachés à une commune.
- Sur 2 saisons seulement, les effectifs sont faibles : à lire avec prudence.
