# population · analyse et visualisation

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Mariam |
| Sous-KPI | [population](../../README.md) |
| Verdict | **à creuser** |
| Commit | `573c67b (+ modifications non commitées)` |
| Environnement | Python 3.12.10, DuckDB 2.0.1 |

## Question posée

je penses que depuis le debut j'ai oublié de te preciser que je travailles uniquement sur le territoire de la Gironde

## Reproduire

```bash
python -m analyses_kpi.population.scripts.population_feux --deps 33 --annees 2024 2025 --sujet population-gironde-2024-2025 --question "je penses que depuis le debut j'ai oublié de te preciser que je travailles uniquement sur le territoire de la Gironde"
```

Paramètres : `sujet=population-gironde-2024-2025`, `question=je penses que depuis le debut j'ai oublié de te preciser que je travailles uniquement sur le territoire de la Gironde`, `deps=['33']`, `classes=5`, `annees=[2024, 2025]`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_facteur_commune` | 24 780 |
| `dim_facteur` | 22 |
| `dim_commune` | 1 203 |
| `gold_commune_tourisme` | 1 180 |
| `gold_feu_cause` | 5 948 |
| `gold_commune_saison` | 24 780 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| lignes | 534 |
| feux | 127 |
| rho_spearman | 0.249 |
| p_value | 0.001 |
| rapport_classe_extreme | 11.33 |
| monotonie | 0.75 |
| classes | 5 |
| effectif_min_classe | 106 |
| densite_rho_spearman | -0.066 |
| densite_p_value | 0.125 |
| densite_rapport_classe_extreme | 0.58 |
| densite_monotonie | 0.5 |
| rho_dep_33 | 0.249 |

## Graphiques

### Feux et population présente par mois dans chaque département, 2024 - 2025

![Feux et population présente par mois dans chaque département, 2024 - 2025](feux-et-population-par-departement.png)

### Part des habitants et part des départs de feu selon la taille de la commune, 2024 - 2025

![Part des habitants et part des départs de feu selon la taille de la commune, 2024 - 2025](part-habitants-et-feux.png)

### Carte : densité de population et départs de feu, 2024 - 2025

![Carte : densité de population et départs de feu, 2024 - 2025](carte-densite-feux.png)

## Tableaux

- [`feux-et-population-par-mois.csv`](feux-et-population-par-mois.csv)
- [`feux-par-taille-de-commune.csv`](feux-par-taille-de-commune.csv)
- [`taux-par-classe-densite.csv`](taux-par-classe-densite.csv)

## Verdict

- Verdict proposé par les critères communs : **à creuser** (p-value 0.001 < 0.05 ; rapport classe extrême 11.33 ; monotonie 0.75 ; même sens que l'ensemble dans 100% des groupes ; avec la densité : rapport 0.58, monotonie 0.5 ; la densité ne confirme pas le lien : plafonné à « à creuser » (README § 3))
- Verdict retenu : **à creuser**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Population légale et capacité touristique : photos appliquées à toute la période.
- La population « en été » est un maximum estimé (habitants + lits touristiques), pas une fréquentation mesurée ; elle est appliquée à l'identique de juin à septembre.
- La population brute suit la taille de la commune : une grande commune a plus de place pour des feux.
- Courbes et carte : tous les mois ; chiffres du verdict et classes : juin à septembre.
