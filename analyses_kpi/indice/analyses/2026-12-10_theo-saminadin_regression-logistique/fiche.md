# indice · regression-logistique

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [indice](../../README.md) |
| Verdict | **retenu** |
| Commit | `8fbde76 (+ modifications non commitées)` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Lance la régression logistique sur la branche calcul

## Reproduire

```bash
python -m analyses_kpi.indice.scripts.regression_logistique --question "Lance la régression logistique sur la branche calcul"
```

Paramètres : `question=Lance la régression logistique sur la branche calcul`, `classes=5`, `fin_apprentissage=2023`, `debut_glissante=2010`

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_commune_jour` | 3 023 160 |
| `dim_commune` | 1 203 |
| `dim_date` | 8 036 |
| `gold_feu_cause` | 5 948 |
| `int_foret_commune_bdforet` | 1 180 |
| `gold_commune_combustible` | 1 180 |
| `gold_commune_route` | 1 180 |
| `gold_commune_tourisme` | 1 180 |

## Chiffres

| Mesure | Valeur |
| --- | --: |
| saison retenue | 1er juin – 30 septembre |
| part des feux 2006-2025 en juin-septembre | 66% |
| part des surfaces brûlées en juin-septembre | 90% |
| communes-jours apprentissage (2006-2023) | 2 591 280 |
| feux apprentissage | 3680 |
| communes-jours test (2024-2025, MDF publiée) | 280 840 |
| feux test | 244 |
| AUC indice 2024-2025 | 0.891 |
| AUC IFM seul 2024-2025 | 0.717 |
| AUC MDF J1 2024-2025 | 0.667 |
| part alertes MDF J1 ≥ 2 | 17.9% |
| rappel MDF J1 ≥ 2 / IFM seul / indice | 53% / 44% / 81% |
| fausses alertes MDF J1 ≥ 2 / IFM seul / indice | 99.76% / 99.80% / 99.62% |
| part alertes MDF J1 ≥ 3 | 1.6% |
| rappel MDF J1 ≥ 3 / IFM seul / indice | 5% / 3% / 30% |
| seuil par défaut (indice) | 0,36 |
| seuil par défaut : part en alerte 2024-2025 | 9.9% |
| seuil par défaut : feux détectés 2024-2025 | 67% |
| seuil par défaut : fausses alertes | 99.44% |
| seuil par défaut : communes en alerte par jour en Gironde | 56.9 |
| AUC glissante moyenne indice / IFM seul | 0.877 / 0.652 |
| saisons glissantes où l'indice bat l'IFM seul (AUC) | 100% (16/16) |

## Graphiques

### Feux détectés selon la part de communes-jours en alerte, 2024-2025 : indice, IFM seul, MDF J1

![Feux détectés selon la part de communes-jours en alerte, 2024-2025 : indice, IFM seul, MDF J1](courbe-feux-detectes-2024-2025.png)

### À part d'alertes égale à la MDF J1 ≥ 2 et ≥ 3 : rappel et fausses alertes

![À part d'alertes égale à la MDF J1 ≥ 2 et ≥ 3 : rappel et fausses alertes](meme-part-alertes-2024-2025.png)

### Odds ratios des variables (2006-2023)

![Odds ratios des variables (2006-2023)](odds-ratios.png)

### Validation glissante saison par saison : AUC et rappel au seuil 10 %

![Validation glissante saison par saison : AUC et rappel au seuil 10 %](stabilite-par-saison.png)

### Seuils candidats : feux détectés et charge en 2024-2025

![Seuils candidats : feux détectés et charge en 2024-2025](seuils-2024-2025.png)

### Taux de départ par décile de l'indice, 2024-2025 (graphique des taux par classe)

![Taux de départ par décile de l'indice, 2024-2025 (graphique des taux par classe)](taux-par-decile-indice.png)

## Tableaux

- [`odds-ratios.csv`](odds-ratios.csv)
- [`effet-voies-selon-vegetation.csv`](effet-voies-selon-vegetation.csv)
- [`comparaison-meme-part-alertes.csv`](comparaison-meme-part-alertes.csv)
- [`seuils.csv`](seuils.csv)
- [`validation-glissante.csv`](validation-glissante.csv)
- [`taux-par-decile.csv`](taux-par-decile.csv)
- [`centrage.csv`](centrage.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (rappel à part égale MDF J1 ≥ 2 : indice 81%, IFM 44%, MDF 53% ; AUC glissante supérieure à l'IFM seul dans 100% des saisons)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Forêt et landes de l'édition BD Forêt (2017 en Gironde, 2018 ailleurs), pas la forêt sur pied, qui retire les surfaces brûlées après l'édition et utiliserait donc les feux à prédire.
- Routes (BD TOPO 2026), population 2026 et zonage OLD 2026 sont figés à leur date : légère fuite du futur pour les saisons anciennes. Les bâtiments sont comptés à leur année d'apparition (BD TOPO), ceux sans date sont supposés présents.
- Les bâtiments d'habitation sont lus dans les GeoPackage BD TOPO bruts (scripts/batiments_interface.py), pas dans l'entrepôt : couche non ingérée.
- Événement rare : la part de fausses alertes reste au-dessus de 99 % pour toute règle au grain commune-jour ; les règles se comparent à part d'alertes égale.
- Les trois départements servent à l'apprentissage ; la MDF est départementale, sa part d'alertes ne prend que quelques valeurs. Tableau par département dans comparaison-meme-part-alertes.csv.
