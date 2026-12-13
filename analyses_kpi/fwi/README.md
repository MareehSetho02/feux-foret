# Sous-KPI : Fire Weather Index (IFM)

## 1. Hypothèse

> Plus l'indice forêt météo (IFM / FWI) du jour est élevé, plus la probabilité d'un départ de feu dans la commune ce jour-là est élevée.

- **Place dans le KPI de pilotage** : facteur naturel « danger météorologique », en continu (indicateur P3.1). C'est le candidat pour remplacer ou compléter la Météo des forêts, qui n'a que 3 saisons d'archives.
- **Mécanisme supposé** : sécheresse du combustible (FFMC, DMC, DC) et vent (ISI) facilitent l'éclosion et la propagation.

## 2. Mesures

| Rôle | Mesure | Grain | Table | Colonnes |
| --- | --- | --- | --- | --- |
| KPI | IFM approché, calculé depuis SIM2 sur la maille dominante de la commune | commune × jour | `fct_commune_jour` | `ifm` |
| KPI | Composantes de l'IFM | maille SIM2 × jour | `int_ifm_maille_jour` | `ffmc`, `dmc`, `dc`, `isi`, `bui`, `ifm` |
| Lien commune → maille | Maille SIM2 où se trouve le plus de forêt de la commune | commune | `int_commune_maille` | `id_maille`, `selon_foret` |
| Météo brute | Température, humidité, vent, pluie, indice d'humidité des sols | maille × jour | `fct_meteo_maille_jour`, `silver_meteo_sim2` | `tsup_h_c`, `hu_pct`, `ff_ms`, `preliq_mm`, `swi` |
| Cible | Feux du jour | commune × jour (juin-septembre 2006-2025) | `fct_commune_jour` | `nb_feux` |

Lecture : `donnees.feux_commune_jour()` renvoie déjà `ifm` et `nb_feux` au même grain.

## 3. Critères de verdict

Critères communs, durcis : un indice quotidien doit séparer nettement les jours. **Retenu** seulement si le rapport classe extrême ≥ 3 et la monotonie = 1 (taux croissant à chaque classe), dans chaque département.

## 4. Pièges connus

- C'est un IFM **approché** (formules canadiennes appliquées à SIM2, maille 8 km), pas l'IFM officiel EWDS ou EFFIS (non ingéré : clé d'API manquante).
- Les jours qui se suivent se ressemblent : la p-value par permutation est optimiste. Juger d'abord la stabilité par saison et par département.
- 3 millions de lignes commune × jour : agréger avant de tracer un nuage (par classe, par jour, par département).
- Le calcul démarre en mars : les premiers jours de juin héritent d'un printemps calculé, pas d'une valeur par défaut.

## 5. Scripts

Dans `stats.resume()`, utiliser `exposition=None` au grain commune × jour (le taux est alors la probabilité de feu par commune-jour).

| Script | Rôle | Paramètres |
| --- | --- | --- |
| [`scripts/ifm_feux.py`](scripts/ifm_feux.py) | Taux de feux par commune-jour selon les quintiles de l'IFM (ou d'une composante), département par département (critère durci), stabilité saison par saison | `--indice ifm/ffmc/dmc/dc/isi/bui`, `--deps`, `--classes` |
| [`scripts/bilan_saisons.py`](scripts/bilan_saisons.py) | Mêmes tests (critère durci compris) sur une période choisie, graphiques de présentation : feux pour 1 000 communes-jours par quintile, IFM des jours avec et sans feu, mois par mois, chronologie | `--annees DEBUT FIN`, `--deps`, `--classes` |

## 6. Analyses

Journal automatique : [`analyses/INDEX.md`](analyses/INDEX.md).

- **Graphique retenu pour la présentation (2024-2025)** : [feux pour 1 000 communes-jours selon l'IFM du jour](analyses/2026-12-10_dris_bilan-ifm-2024-2025-2/taux-par-classe.png).

- **Statut du sous-KPI** : Retenu : gradient régulier de l'IFM (×12,9 entre quintiles extrêmes en 2024-2025), critère durci tenu en 33 et 40, non tenu en 47 sur trop peu de feux (12). IFM approché sur SIM2. Entre dans l'indice v1 comme variable `ifm` (IFM du jour, log2(1 + IFM)) : odds ratio 1,51 quand 1 + IFM double. L'IFM seul sert aussi de référence de validation.
