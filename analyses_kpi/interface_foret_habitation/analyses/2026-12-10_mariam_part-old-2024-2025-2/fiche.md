# interface_foret_habitation · part-old-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Mariam |
| Sous-KPI | [interface_foret_habitation](../../README.md) |
| Verdict | **à creuser** |
| Commit | `d2cf31c (+ modifications non commitées)` |
| Environnement | Python 3.12.10, DuckDB 2.0.1 |

## Question posée

Maintenant je voudrais passer a la visualisation des KPIs je veux qu'on procede kpi par kpis d'abord interface foret-habitat fais moi des graphes, j'avais en tete une courbe des departs de feux dans une zone avec les interfaces forets-habitats dans cette zone et pour la periode 2024-2025, tu peux faire tout autres graphes que tu trouves pertinent quand meme

## Reproduire

```bash
python -m analyses_kpi.interface_foret_habitation.scripts.old_feux --annees 2024 2025 --question "Maintenant je voudrais passer a la visualisation des KPIs je veux qu'on procede kpi par kpis d'abord interface foret-habitat fais moi des graphes, j'avais en tete une courbe des departs de feux dans une zone avec les interfaces forets-habitats dans cette zone et pour la periode 2024-2025, tu peux faire tout autres graphes que tu trouves pertinent quand meme"
```

Paramètres : `question=Maintenant je voudrais passer a la visualisation des KPIs je veux qu'on procede kpi par kpis d'abord interface foret-habitat fais moi des graphes, j'avais en tete une courbe des departs de feux dans une zone avec les interfaces forets-habitats dans cette zone et pour la periode 2024-2025, tu peux faire tout autres graphes que tu trouves pertinent quand meme`, `classes=5`, `mesure=part_old`, `cible=nb_feux`, `annees=[2024, 2025]`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_facteur_commune` | 24 780 |
| `dim_facteur` | 22 |
| `dim_commune` | 1 203 |
| `gold_commune_saison` | 24 780 |
| `gold_feu_cause` | 5 948 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 1180 |
| feux | 245 |
| rho_spearman | 0.225 |
| p_value | 0.001 |
| rapport_classe_extreme | 22.0 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_dep_33 | 0.153 |
| rho_dep_40 | 0.145 |
| rho_dep_47 | 0.182 |
| rapport_dep_33 | 4.2 |
| rapport_dep_40 | 2.0 |
| rapport_dep_47 | 6.57 |
| ref_rho_spearman | 0.318 |
| ref_rapport_classe_extreme | 19.11 |
| ref_monotonie | 1.0 |
| rho_référence T1 | 0.098 |
| rho_référence T2 | -0.019 |
| rho_référence T3 | -0.093 |
| rapport_référence T1 | 6.56 |
| rapport_référence T2 | 1.5 |
| rapport_référence T3 | 0.37 |

## Graphiques

### Feux par commune-saison selon les classes de part de la commune soumise au débroussaillement

![Feux par commune-saison selon les classes de part de la commune soumise au débroussaillement](taux-par-classe.png)

### Taux par classe : part de la commune soumise au débroussaillement et taux de boisement (édition)

![Taux par classe : part de la commune soumise au débroussaillement et taux de boisement (édition)](comparaison-boisement.png)

### Taux par classe de part de la commune soumise au débroussaillement, dans chaque strate de taux de boisement (édition)

![Taux par classe de part de la commune soumise au débroussaillement, dans chaque strate de taux de boisement (édition)](taux-par-classe-strate-boisement.png)

### Départs de feu par mois selon le niveau d'interface, 2024-2025

![Départs de feu par mois selon le niveau d'interface, 2024-2025](courbe-mensuelle.png)

### Les mêmes courbes dans chaque département, 2024-2025

![Les mêmes courbes dans chaque département, 2024-2025](courbe-mensuelle-par-departement.png)

### Carte des communes : interface et départs de feu, 2024-2025

![Carte des communes : interface et départs de feu, 2024-2025](carte-interface-feux.png)

## Tableaux

- [`feux-par-mois-et-niveau.csv`](feux-par-mois-et-niveau.csv)
- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`taux-par-classe-reference.csv`](taux-par-classe-reference.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-boisement.csv`](resume-par-strate-boisement.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.001 < 0.05 ; rapport classe extrême 22.0 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; à taux de boisement (édition) comparable, gradient positif avec rapport ≥ 1.5 dans 33% des strates ; l'OLD n'apporte pas assez au boisement : plafonné à « à creuser » (README § 3))
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Zonage OLD 2026 et forêt de l'édition BD Forêt appliqués à toutes les saisons 2024-2025.
- Le zonage OLD mesure une obligation (terrains à moins de 200 m des bois et landes), pas la présence réelle de maisons ni la conformité du débroussaillement.
- Critère propre du README rendu opérationnel par ce script (règle écrite avant les résultats, voir l'en-tête du script) : gradient de l'OLD dans chaque strate de la référence.
- Grain commune (une ligne par commune, feux cumulés sur les saisons) : le rho n'est pas comparable à celui des analyses commune × saison ou commune × jour.
- Courbes et carte 2024-2025 : tous les mois (les chiffres du verdict portent sur juin à septembre) ; 316 feux sur 316 rattachés à une commune.
- Sur 2 saisons seulement, les effectifs sont faibles : à lire avec prudence.
