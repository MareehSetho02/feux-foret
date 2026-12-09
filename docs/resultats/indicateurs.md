# Résultats des indicateurs

Généré par `python -m scripts.analysis.indicateurs` le 09/12/2026 à 19:43. Ne pas modifier à la main : relancer le pipeline.

Périmètre : Gironde (33), Landes (40) et Lot-et-Garonne (47). Saison = juin à septembre.

## 1. Indicateur Météo des forêts (P3.1)

Source : archives Météo des forêts 2024-2026 (data.gouv.fr). Table : `gold_mdf_jour` (département × date de validité ; niveau J1, niveau J2 émis la veille, révision).

### 1.1. Jours par niveau J1

| Dép. | Saison | Niv. 1 | Niv. 2 | Niv. 3 | Niv. 4 | Jours | % de jours où J1 ≠ J2 de la veille |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 33 | 2024 | 106 | 13 | 1 | 0 | 120 | 1.7 |
| 33 | 2025 | 79 | 37 | 4 | 0 | 120 | 7.6 |
| 33 | 2026 | 56 | 61 | 14 | 0 | 131 | 9.2 |
| 40 | 2024 | 119 | 1 | 0 | 0 | 120 | 0.0 |
| 40 | 2025 | 100 | 19 | 1 | 0 | 120 | 1.7 |
| 40 | 2026 | 73 | 53 | 5 | 0 | 131 | 10.8 |
| 47 | 2024 | 110 | 10 | 0 | 0 | 120 | 1.7 |
| 47 | 2025 | 86 | 29 | 5 | 0 | 120 | 5.9 |
| 47 | 2026 | 64 | 54 | 13 | 0 | 131 | 13.8 |

### 1.2. Fréquence des feux selon le niveau J1 (Gironde, saisons 2024 et 2025)

Grain commune × jour (`gold_commune_jour`). C'est la mesure de base de tout seuil : plus le niveau est élevé, plus la fréquence doit l'être.

| Niveau J1 | Communes-jours | Feux | Feux pour 1 000 communes-jours |
| --- | --- | --- | --- |
| 1 | 97722 | 48 | 0.49 |
| 2 | 26700 | 71 | 2.66 |
| 3 | 2670 | 8 | 3.0 |

## 2. Cause de chaque feu et degré de certitude (P1.2)

Table : `gold_feu_cause` (une ligne par feu). La BDIFF publique n'a **pas** de champ de certitude : le degré est un proxy à 3 niveaux (3 = cause déclarée sur une fiche valide, 2 = cause déclarée sur une fiche « partielle ou non valide », 1 = inconnue). La famille de causalité relie chaque cause déclarée à la famille de facteurs qui peut l'expliquer (définitions officielles de la BDIFF).

### 2.1. Causes des feux de saison (juin à septembre, 2006-2025)

| Dép. | Cause | Famille de causalité | Feux | % |
| --- | --- | --- | --- | --- |
| 33 | Inconnue | non attribuable | 1425 | 61.3 |
| 33 | Naturelle | combustible et météo (foudre) | 447 | 19.2 |
| 33 | Accidentelle | infrastructures (véhicules, lignes électriques) | 196 | 8.4 |
| 33 | Malveillance | malveillance | 104 | 4.5 |
| 33 | Involontaire (travaux) | activités professionnelles | 78 | 3.4 |
| 33 | Involontaire (particulier) | présence humaine (loisirs, particuliers) | 73 | 3.1 |
| 40 | Inconnue | non attribuable | 608 | 44.9 |
| 40 | Naturelle | combustible et météo (foudre) | 497 | 36.7 |
| 40 | Accidentelle | infrastructures (véhicules, lignes électriques) | 82 | 6.1 |
| 40 | Involontaire (travaux) | activités professionnelles | 70 | 5.2 |
| 40 | Involontaire (particulier) | présence humaine (loisirs, particuliers) | 51 | 3.8 |
| 40 | Malveillance | malveillance | 46 | 3.4 |
| 47 | Inconnue | non attribuable | 155 | 62.5 |
| 47 | Involontaire (travaux) | activités professionnelles | 29 | 11.7 |
| 47 | Accidentelle | infrastructures (véhicules, lignes électriques) | 24 | 9.7 |
| 47 | Naturelle | combustible et météo (foudre) | 24 | 9.7 |
| 47 | Involontaire (particulier) | présence humaine (loisirs, particuliers) | 10 | 4.0 |
| 47 | Malveillance | malveillance | 6 | 2.4 |

### 2.2. Degré de certitude (toute l'année)

| Dép. | Degré | Libellé | Feux |
| --- | --- | --- | --- |
| 33 | 3 | déclarée, fiche valide | 1364 |
| 33 | 2 | déclarée, fiche partielle | 5 |
| 33 | 1 | inconnue | 2186 |
| 40 | 3 | déclarée, fiche valide | 1028 |
| 40 | 1 | inconnue | 877 |
| 47 | 3 | déclarée, fiche valide | 204 |
| 47 | 1 | inconnue | 284 |

### 2.3. Gironde : part des feux dont la cause est connue, par année (%)

| Année | % cause connue |
| --- | --- |
| 2006 | 53.5 |
| 2007 | 31.1 |
| 2008 | 31.8 |
| 2009 | 36.5 |
| 2010 | 32.9 |
| 2011 | 40.1 |
| 2012 | 30.2 |
| 2013 | 43.0 |
| 2014 | 40.2 |
| 2015 | 36.4 |
| 2016 | 29.0 |
| 2017 | 42.0 |
| 2018 | 30.3 |
| 2019 | 28.6 |
| 2020 | 35.9 |
| 2021 | 43.1 |
| 2022 | 36.3 |
| 2023 | 65.0 |
| 2024 | 37.9 |
| 2025 | 48.1 |

## 3. Indicateur de causalité

Il relie les départs de feu de chaque commune à quatre familles de facteurs : **combustible** (P3.2, BD Forêt), **routes et trafic** (P4.5, BD TOPO et TMJA), **tourisme et population** (P4.2, INSEE : capacité touristique, taux de fonction touristique, population résidente) et **antécédents de malveillance** (P4.9, BDIFF). Méthode : régression de Poisson sur commune × saison, apprentissage 2011-2019, test 2020-2025. Les effets fixes département (40, 47) servent de contrôle.

> Il s'agit d'une **association statistique**, pas d'une preuve de causalité : une commune touristique a plus de feux, mais le modèle ne dit pas que le tourisme en est la cause. Le lien causal est éclairé par la matrice 3.3, qui confronte les facteurs aux causes déclarées.

### 3.1. Pouvoir prédictif sur les saisons de test

D² = part de déviance expliquée (0 = pas mieux que la moyenne). « Top 20 % » = part des feux de la saison tombés dans les 20 % de communes classées les plus à risque.

| Modèle | D² (test) | % des feux dans le top 20 % |
| --- | --- | --- |
| Modèle complet (4 familles) | 0.325 | 78.4 |
| Référence : feux des 5 saisons précédentes | — | 72.3 |

### 3.2. Apport de chaque famille de facteurs

« Seule » : D² du modèle réduit à cette famille. « Perte si retirée » : baisse du D² du modèle complet sans cette famille (apport propre, une fois les autres connues).

| Famille | D² seule | Perte de D² si retirée |
| --- | --- | --- |
| combustible | 0.318 | -0.002 |
| routes_trafic | 0.333 | 0.004 |
| tourisme_population | 0.176 | -0.006 |
| malveillance | 0.052 | -0.000 |

### 3.3. Matrice facteurs × causes déclarées

Rapport de taux pour une hausse d'un écart-type du facteur, toutes choses égales par ailleurs (> 1 : plus de feux de cette cause ; < 1 : moins). Un modèle par type de cause, sur 2011-2025.

| Facteur | toutes causes | humaines | malveillance | accidentelle | involontaire (particulier) | naturelle |
| --- | --- | --- | --- | --- | --- | --- |
| l_surface_foret | 1.30 | 1.30 | 1.19 | 1.25 | 1.17 | 2.11 |
| part_coniferes | 1.12 | 1.14 | 1.08 | 1.23 | 1.17 | 1.49 |
| l_surface_lande | 1.06 | 1.17 | 1.20 | 1.16 | 1.29 | 1.28 |
| part_sans_couvert | 1.03 | 1.00 | 1.05 | 0.90 | 0.89 | 1.10 |
| l_km_routes_foret | 1.44 | 1.39 | 1.56 | 1.29 | 1.13 | 1.08 |
| l_km_chemins_foret | 1.64 | 1.30 | 1.20 | 1.49 | 1.19 | 2.07 |
| l_vehicules_km | 0.98 | 1.01 | 1.05 | 1.04 | 1.00 | 0.94 |
| l_capacite_touristique | 0.98 | 1.09 | 1.11 | 1.03 | 1.28 | 0.91 |
| l_taux_touristique | 1.01 | 0.98 | 1.07 | 0.90 | 1.07 | 0.93 |
| l_population | 1.19 | 1.18 | 1.19 | 1.24 | 1.08 | 0.94 |
| l_malveillance_5 | 1.01 | 0.98 | 0.94 | 1.11 | 0.80 | 1.00 |
| l_malveillance_10 | 0.97 | 0.99 | 1.02 | 0.94 | 1.00 | 1.00 |

### 3.4. Indice de causalité 2027 (`gold_indice_causalite`)

Pour chaque commune : feux attendus par saison (modèle réentraîné sur 2011-2025, antécédents 2021-2025), indice 0-1 (rang), classe 1 à 5 (quintiles), sous-indice 0-1 par famille et famille dominante. Les 15 communes girondines les plus exposées :

| Code | Commune | Dép. | Feux attendus / saison | Classe | Famille dominante |
| --- | --- | --- | --- | --- | --- |
| 33214 | Lacanau | 33 | 3.84 | 5 | routes_trafic |
| 33529 | La Teste-de-Buch | 33 | 2.98 | 5 | routes_trafic |
| 33203 | Hourtin | 33 | 2.7 | 5 | routes_trafic |
| 33284 | Mios | 33 | 2.31 | 5 | routes_trafic |
| 33097 | Carcans | 33 | 2.26 | 5 | routes_trafic |
| 33236 | Lège-Cap-Ferret | 33 | 2.23 | 5 | routes_trafic |
| 33042 | Belin-Béliet | 33 | 2.2 | 5 | routes_trafic |
| 33498 | Salles | 33 | 2.16 | 5 | routes_trafic |
| 33333 | Le Porge | 33 | 2.09 | 5 | routes_trafic |
| 33122 | Cestas | 33 | 1.89 | 5 | routes_trafic |
| 33229 | Lanton | 33 | 1.85 | 5 | routes_trafic |
| 33449 | Saint-Médard-en-Jalles | 33 | 1.79 | 5 | routes_trafic |
| 33417 | Sainte-Hélène | 33 | 1.64 | 5 | routes_trafic |
| 33527 | Le Teich | 33 | 1.57 | 5 | routes_trafic |
| 33422 | Saint-Jean-d'Illac | 33 | 1.49 | 5 | routes_trafic |

Famille dominante des communes en classe 4 ou 5 :

| Dép. | Famille dominante | Communes |
| --- | --- | --- |
| 33 | routes_trafic | 159 |
| 33 | tourisme_population | 66 |
| 33 | combustible | 16 |
| 33 | malveillance | 5 |
| 40 | routes_trafic | 166 |
| 40 | tourisme_population | 2 |
| 40 | combustible | 1 |
| 47 | routes_trafic | 54 |
| 47 | tourisme_population | 2 |
| 47 | combustible | 1 |

## 4. Première évaluation de règles de déclenchement (2024 et 2025)

Grain commune × jour, saisons où MDF et BDIFF coexistent. La classe de causalité utilisée ici vient du modèle entraîné jusqu'en 2019 : aucune information de 2024-2025 n'a servi à la construire. **Rappel** = part des feux tombés un jour déclenché ; **charge** = part des communes-jours déclenchés (proportionnelle au coût) ; **fausses alertes** = part des déclenchements sans feu.

| Règle | Dép. | Feux | Feux couverts | Rappel % | Charge % | Fausses alertes % |
| --- | --- | --- | --- | --- | --- | --- |
| Classe ≥ 4 (tous les jours) | 33 | 127 | 108 | 85.0 | 43.8 | 99.81 |
| MDF J1 ≥ 2 | 33 | 127 | 79 | 62.2 | 23.1 | 99.74 |
| MDF J1 ≥ 2 et classe ≥ 3 | 33 | 127 | 76 | 59.8 | 14.8 | 99.62 |
| MDF J1 ≥ 2 et classe ≥ 4 | 33 | 127 | 69 | 54.3 | 10.1 | 99.49 |
| MDF J1 ≥ 3, ou MDF J1 ≥ 2 et classe 5 | 33 | 127 | 58 | 45.7 | 6.7 | 99.36 |
| MDF J1 ≥ 3 | 33 | 127 | 8 | 6.3 | 2.1 | 99.7 |
| Classe ≥ 4 (tous les jours) | 40 | 105 | 102 | 97.1 | 50.2 | 99.75 |
| MDF J1 ≥ 2 | 40 | 105 | 43 | 41.0 | 8.8 | 99.45 |
| MDF J1 ≥ 2 et classe ≥ 3 | 40 | 105 | 42 | 40.0 | 5.7 | 99.17 |
| MDF J1 ≥ 2 et classe ≥ 4 | 40 | 105 | 42 | 40.0 | 4.4 | 98.93 |
| MDF J1 ≥ 3, ou MDF J1 ≥ 2 et classe 5 | 40 | 105 | 37 | 35.2 | 2.9 | 98.6 |
| MDF J1 ≥ 3 | 40 | 105 | 3 | 2.9 | 0.4 | 99.08 |
| Classe ≥ 4 (tous les jours) | 47 | 12 | 8 | 66.7 | 23.2 | 99.95 |
| MDF J1 ≥ 2 | 47 | 12 | 7 | 58.3 | 18.5 | 99.95 |
| MDF J1 ≥ 2 et classe ≥ 3 | 47 | 12 | 7 | 58.3 | 8.8 | 99.9 |
| MDF J1 ≥ 3, ou MDF J1 ≥ 2 et classe 5 | 47 | 12 | 5 | 41.7 | 3.1 | 99.79 |
| MDF J1 ≥ 2 et classe ≥ 4 | 47 | 12 | 3 | 25.0 | 4.3 | 99.91 |
| MDF J1 ≥ 3 | 47 | 12 | 2 | 16.7 | 2.1 | 99.87 |

> 2 saison(s) seulement : ces chiffres illustrent la méthode, ils ne suffisent pas à fixer le seuil 2027. L'allongement de l'historique passe par un indice météo continu (SIM2), prévu dans la conception.
