# Seuil de déclenchement · reference-ifm-provisoire

| Rubrique | Valeur |
| --- | --- |
| Date | 2026-12-10 |
| Membre | Dris |
| Indice | `ifm` |
| Seuil proposé | **48** (critère `rappel_cible` = 0.7, calibration 2006-2023) |
| Commit | `77944fa` |
| Environnement | Python 3.12.7, DuckDB 2.0.1 |

## Question posée

Préparer le calcul du seuil optimal de déclenchement de l'indice de risque 0-100 ; référence avec l'IFM provisoire en attendant l'indice de pilotage.

## Reproduire

```bash
python -m analyses_seuil.calculer --sujet reference-ifm-provisoire --question "Préparer le calcul du seuil optimal de déclenchement de l'indice de risque 0-100 ; référence avec l'IFM provisoire en attendant l'indice de pilotage."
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
| rappel_cible | 0.6 | 59.0 | 60,8 % | 41,0 % |
| rappel_cible | 0.7 | 48.0 | 70,1 % | 52,0 % |
| rappel_cible | 0.8 | 36.0 | 80,5 % | 64,0 % |
| charge_max | 0.1 | 91.0 | 20,6 % | 9,0 % |
| charge_max | 0.2 | 81.0 | 37,4 % | 19,0 % |
| charge_max | 0.3 | 71.0 | 48,8 % | 29,0 % |
| cout_k | bas (k=250) | 99.0 | 3,3 % | 1,0 % |
| cout_k | central (k=1000) | 30.0 | 85,3 % | 70,0 % |
| cout_k | haut (k=4000) | 5.0 | 99,4 % | 95,0 % |
| youden | rappel − charge maximal | 74.0 | 46,4 % | 26,0 % |

## Évaluation 2024-2025, contre MDF J1 ≥ 2

| Grain | Règle | Feux couverts | IC | Mobilisation | Feux pour 1 000 déclenchés |
| --- | --- | --- | --- | --- | --- |
| commune × jour | indice ≥ 48 (proposé) | 84,0 % | 77,5 % – 89,2 % | 52,7 % | 1.38 |
| commune × jour | indice ≥ 84 (même charge que la MDF, lu sur l'évaluation) | 44,3 % | – | 18,4 % | 2.09 |
| commune × jour | MDF J1 ≥ 2 | 52,9 % | 39,3 % – 64,4 % | 17,9 % | 2.57 |
| département × jour | indice (moyenne) ≥ 50 | 84,0 % | – | 49,2 % | 584.0 |
| département × jour | MDF J1 ≥ 2 | 52,9 % | – | 16,8 % | 1075.0 |

Au seuil proposé, l'indice ne domine pas la MDF (plus de feux couverts pour une mobilisation égale ou moindre).

## Seuil par département (adaptation locale)

| Dép. | Seuil local | Feux (éval.) | Seuil local : feux / mobilisation | Seuil commun 48 : feux / mobilisation | MDF J1 ≥ 2 : feux / mobilisation |
| --- | --- | --- | --- | --- | --- |
| 33 | 54.0 | 127 | 85,0 % / 53,8 % | 87,4 % / 59,8 % | 62,2 % / 23,1 % |
| 40 | 37.0 | 105 | 86,7 % / 53,6 % | 79,0 % / 40,9 % | 41,0 % / 8,8 % |
| 47 | 70.0 | 12 | 75,0 % / 33,8 % | 91,7 % / 52,8 % | 58,3 % / 18,5 % |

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

- Indice PROVISOIRE : IFM converti en 0-100 par rang sur la calibration. Il sert à tester la chaîne ; le seuil 2027 se fixe sur l'indice de pilotage.
- Évaluation restreinte aux jours où la MDF est publiée (280 840 commune-jours sur 287 920 ; 1 feu(x) écarté(s)) pour comparer la règle MDF et l'indice sur les mêmes jours.
- Le coût d'un feu non couvert (k) est une hypothèse de scénario, pas une donnée mesurée.
- Les feux sont localisés à la commune : un feu compte comme couvert si sa commune est déclenchée ce jour-là.
- La part de fausses alertes reste proche de 100 % à tout seuil au grain commune × jour : l'événement est rare. Elle se compare entre règles, pas dans l'absolu.
- Le seuil « même charge que la MDF » est lu sur l'évaluation : il illustre, il ne se retient pas.

## Décision

_Seuil proposé par le critère principal, à valider en groupe._
