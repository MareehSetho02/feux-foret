# Seuil de déclenchement · seuil-indice-pilotage

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Dris |
| Indice | `fichier:data/gold/gold_indice_risque.parquet` |
| Seuil proposé | **0,302** (critère `rappel_cible` = 0.7, calibration 2006-2023) |
| Commit | `12e7868` |
| Environnement | Python 3.12.7, DuckDB 2.0.1 |

## Question posée

Quel seuil de l'indice de risque (régression logistique de Théo, 5 sous-KPI) déclenche le dispositif renforcé en 2027, et fait-il mieux que la MDF J1 ≥ 2 ?

## Reproduire

```bash
python -m analyses_seuil.calculer --indice fichier:data/gold/gold_indice_risque.parquet --sujet seuil-indice-pilotage --question "Quel seuil de l'indice de risque (régression logistique de Théo, 5 sous-KPI) déclenche le dispositif renforcé en 2027, et fait-il mieux que la MDF J1 ≥ 2 ?" --note "Indice : régression logistique apprise sur 2006-2023 (analyses_kpi/indice) ; sur la calibration ce sont des valeurs ajustées (dans l'échantillon), seule l'évaluation 2024-2025 est hors échantillon." --note "Le fichier data/gold/gold_indice_risque.parquet n'est pas versionné : le régénérer par python -m analyses_kpi.indice.scripts.export_indice."
```

## Paramètres (fixés avant le calcul)

```yaml
periodes:
  calibration:
  - 2006
  - 2023
  evaluation:
  - 2024
  - 2025
grille:
  mode: quantiles
  points: 1001
  min: 0
  max: 100
  pas: 1
criteres:
  rappel_cible:
  - 0.6
  - 0.7
  - 0.8
  charge_max:
  - 0.1
  - 0.2
  - 0.3
  cout_k:
    bas: 250
    central: 1000
    haut: 4000
critere_principal:
  nom: rappel_cible
  valeur: 0.7
agregation_departement: moyenne
bootstrap:
  tirages: 1000
  graine: 2027
  niveau: 0.9
```

## Données lues

| Table | Lignes |
| --- | --: |
| `fct_commune_jour` | 3 023 160 |
| `dim_commune` | 1 203 |
| `dim_date` | 8 036 |

Calibration : 2 591 280 commune-jours, 3 680 feux. Évaluation : 280 840 commune-jours, 244 feux.

## Seuil selon chaque critère (calibration 2006-2023)

| Critère | Paramètre | Seuil | Feux couverts (calib.) | Mobilisation (calib.) |
| --- | --- | --- | --- | --- |
| rappel_cible | 0.6 | 0,411 | 60,2 % | 8,6 % |
| rappel_cible | 0.7 | 0,302 | 70,1 % | 11,6 % |
| rappel_cible | 0.8 | 0,182 | 80,1 % | 17,1 % |
| charge_max | 0.1 | 0,357 | 64,9 % | 9,9 % |
| charge_max | 0.2 | 0,145 | 83,2 % | 19,9 % |
| charge_max | 0.3 | 0,0723 | 91,0 % | 30,0 % |
| cout_k | bas (k=250) | 0,324 | 68,3 % | 10,9 % |
| cout_k | central (k=1000) | 0,0915 | 89,3 % | 26,3 % |
| cout_k | haut (k=4000) | 0,0234 | 97,5 % | 54,2 % |
| youden | rappel − charge maximal | 0,144 | 83,4 % | 20,0 % |

## Évaluation 2024-2025, contre MDF J1 ≥ 2

| Grain | Règle | Feux couverts | IC | Mobilisation | Feux pour 1 000 déclenchés |
| --- | --- | --- | --- | --- | --- |
| commune × jour | indice ≥ 0,302 (proposé) | 70,9 % | 64,7 % – 75,9 % | 11,5 % | 5.34 |
| commune × jour | indice ≥ 0,171 (même charge que la MDF, lu sur l'évaluation) | 80,7 % | – | 17,9 % | 3.91 |
| commune × jour | MDF J1 ≥ 2 | 52,9 % | 39,3 % – 64,4 % | 17,9 % | 2.57 |
| département × jour | indice (moyenne) ≥ 0,135 | 82,8 % | – | 37,0 % | 765.2 |
| département × jour | MDF J1 ≥ 2 | 52,9 % | – | 16,8 % | 1075.0 |

Au seuil proposé, l'indice fait au moins aussi bien que la MDF (plus de feux couverts pour une mobilisation égale ou moindre).

## Seuil par département (adaptation locale)

| Dép. | Seuil local | Feux (éval.) | Seuil local : feux / mobilisation | Seuil commun 0,302 : feux / mobilisation | MDF J1 ≥ 2 : feux / mobilisation |
| --- | --- | --- | --- | --- | --- |
| 33 | 0,307 | 127 | 63,8 % / 12,1 % | 63,8 % / 12,3 % | 62,2 % / 23,1 % |
| 40 | 0,368 | 105 | 77,1 % / 15,4 % | 83,8 % / 18,7 % | 41,0 % / 8,8 % |
| 47 | 0,0443 | 12 | 91,7 % / 21,5 % | 33,3 % / 2,9 % | 58,3 % / 18,5 % |

## Graphiques

### Calibration : part des feux couverts et part des communes-jours mobilisés pour chaque seuil ; tirets = seuil proposé

![Calibration : part des feux couverts et part des communes-jours mobilisés pour chaque seuil ; tirets = seuil proposé](seuil-rappel-charge.png)

### Plus un point est haut et à gauche, mieux c'est : même coût, plus de feux couverts

![Plus un point est haut et à gauche, mieux c'est : même coût, plus de feux couverts](arbitrage.png)

### Coût = communes-jours mobilisés + k × feux non couverts ; point = seuil le moins coûteux de chaque scénario

![Coût = communes-jours mobilisés + k × feux non couverts ; point = seuil le moins coûteux de chaque scénario](cout-par-scenario.png)

### Évaluation 2024-2025 ; traits fins = intervalle à 90% (rééchantillonnage des jours)

![Évaluation 2024-2025 ; traits fins = intervalle à 90% (rééchantillonnage des jours)](evaluation-contre-mdf.png)

### Rappel et charge au seuil proposé, chaque saison (zone grisée : saisons d'évaluation)

![Rappel et charge au seuil proposé, chaque saison (zone grisée : saisons d'évaluation)](stabilite-par-saison.png)

## Tableaux

- [`courbe-calibration.csv`](courbe-calibration.csv)
- [`courbe-evaluation.csv`](courbe-evaluation.csv)
- [`seuils-par-critere.csv`](seuils-par-critere.csv)
- [`seuils-par-departement.csv`](seuils-par-departement.csv)
- [`par-saison.csv`](par-saison.csv)
- [`intervalles-evaluation.csv`](intervalles-evaluation.csv)

## Limites

- Évaluation restreinte aux jours où la MDF est publiée (280 840 commune-jours sur 287 920 ; 1 feu(x) écarté(s)) pour comparer la règle MDF et l'indice sur les mêmes jours.
- Seuils testés : 1299 valeurs aux quantiles de la calibration (de 0,000193 à 8,89), axes des seuils en échelle logarithmique.
- Indice : régression logistique apprise sur 2006-2023 (analyses_kpi/indice) ; sur la calibration ce sont des valeurs ajustées (dans l'échantillon), seule l'évaluation 2024-2025 est hors échantillon.
- Le fichier data/gold/gold_indice_risque.parquet n'est pas versionné : le régénérer par python -m analyses_kpi.indice.scripts.export_indice.
- Le coût d'un feu non couvert (k) est une hypothèse de scénario, pas une donnée mesurée.
- Les feux sont localisés à la commune : un feu compte comme couvert si sa commune est déclenchée ce jour-là.
- La part de fausses alertes reste proche de 100 % à tout seuil au grain commune × jour : l'événement est rare. Elle se compare entre règles, pas dans l'absolu.
- Le seuil « même charge que la MDF » est lu sur l'évaluation : il illustre, il ne se retient pas.

## Décision

_Seuil proposé par le critère principal, à valider en groupe._
