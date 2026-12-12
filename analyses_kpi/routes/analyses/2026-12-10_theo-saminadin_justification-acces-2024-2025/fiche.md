# routes · justification-acces-2024-2025

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Théo Saminadin |
| Sous-KPI | [routes](../../README.md) |
| Verdict | **retenu** |
| Commit | `25b868e` |
| Environnement | Python 3.12.9, DuckDB 2.0.1 |

## Question posée

Donne moi, plusieurs graphiques qui peuvent justifier ce KPI

## Reproduire

```bash
python -m analyses_kpi.routes.scripts.justification_acces --annee-debut 2024 --annee-fin 2025 --sujet justification-acces-2024-2025 --question "Donne moi, plusieurs graphiques qui peuvent justifier ce KPI"
```

Paramètres : `sujet=justification-acces-2024-2025`, `question=Donne moi, plusieurs graphiques qui peuvent justifier ce KPI`, `classes=5`, `annee_debut=2024`, `annee_fin=2025`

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
| feux | 245 |
| rho_spearman | 0.391 |
| p_value | 0.001 |
| rapport_classe_extreme | 190.0 |
| monotonie | 1.0 |
| classes | 5 |
| effectif_min_classe | 236 |
| rho_commune peu boisée | 0.189 |
| rho_moyennement boisée | 0.142 |
| rho_très boisée | 0.461 |
| saisons_top20_sup_40pct | 20 |
| saisons_total | 20 |

## Graphiques

### Feux par commune-saison selon le KPI, avec intervalle à 95 %

![Feux par commune-saison selon le KPI, avec intervalle à 95 %](1-courbe-risque.png)

### Part cumulée des feux, communes triées par le KPI

![Part cumulée des feux, communes triées par le KPI](2-concentration.png)

### Courbe de risque du KPI dans chaque tiers de taux de boisement

![Courbe de risque du KPI dans chaque tiers de taux de boisement](3-risque-par-boisement.png)

### Corrélation et concentration des feux pour chaque KPI candidat

![Corrélation et concentration des feux pour chaque KPI candidat](4-comparaison-candidats.png)

### Part des feux dans le top 20 % du KPI, saison par saison (toutes saisons publiées)

![Part des feux dans le top 20 % du KPI, saison par saison (toutes saisons publiées)](5-stabilite-par-saison.png)

### Carte bivariée : tiers du KPI × niveau de feux par commune

![Carte bivariée : tiers du KPI × niveau de feux par commune](6-carte-bivariee.png)

## Tableaux

- [`taux-par-classe.csv`](taux-par-classe.csv)
- [`comparaison-candidats.csv`](comparaison-candidats.csv)
- [`rho-par-tiers-boisement.csv`](rho-par-tiers-boisement.csv)
- [`stabilite-par-saison.csv`](stabilite-par-saison.csv)
- [`croisement-carte.csv`](croisement-carte.csv)
- [`resume-par-departement.csv`](resume-par-departement.csv)
- [`resume-par-strate-foret.csv`](resume-par-strate-foret.csv)

## Verdict

- Verdict proposé par les critères communs : **retenu** (p-value 0.001 < 0.05 ; rapport classe extrême 190.0 ; monotonie 1.0 ; même sens que l'ensemble dans 100% des groupes ; même sens à surface boisée comparable dans 100% des strates)
- Verdict retenu : **retenu**

<!-- justification -->
_Verdict proposé, pas encore relu. Confirmer ou corriger avec `python -m analyses_kpi._commun.verdict`._
<!-- /justification -->

## Limites

- Couches statiques (BD TOPO 2026, communes 2026) appliquées aux saisons 2024-2025.
- Routes et chemins comptés à moins de 50 m de la forêt (tampon : hypothèse D-CONSO-82).
