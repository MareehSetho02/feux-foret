# Indice de risque de départ de feu (KPI de pilotage)

Le KPI de pilotage de l'arbre ([`docs/cadrage/arbre_kpi.md`](../../docs/cadrage/arbre_kpi.md), branche `docs/arbre-kpi`) : un **indice de risque de départ de feu par commune et par jour**, avec un **seuil de déclenchement du dispositif renforcé** du SDIS 33 pour l'été 2027.

Ce dossier n'est pas un sous-KPI : il assemble les cinq sous-KPI validés dans les autres dossiers. Il suit le même protocole (scripts paramétrables, dossier d'analyse daté, fiche, PNG, CSV, `INDEX.md`). `analyses_kpi/_commun` est utilisé tel quel, jamais modifié.

## Hypothèse

Une régression logistique sur les cinq sous-KPI, apprise sur 2006-2023, classe les communes-jours de 2024-2025 mieux que l'IFM seul et que la Météo des forêts J1 : à part égale de communes-jours en alerte, elle couvre plus de départs de feu, donc avec moins de fausses alertes.

## Modèle

- **Unité** : commune × jour de saison (1er juin – 30 septembre), Gironde, Landes, Lot-et-Garonne. Cible = 1 si au moins un départ BDIFF ce jour-là dans la commune.
- **Entrées** (jamais un taux de feux passé) :

  | Variable | Source | Transformation |
  | --- | --- | --- |
  | km de routes revêtues + chemins carrossables à moins de 50 m de la forêt | `gold_commune_route` | log2(1 + km) |
  | taux de végétation combustible = (forêt + landes de l'édition BD Forêt) / surface communale | `int_foret_commune_bdforet`, `gold_commune_combustible` | par 10 points de % |
  | bâtiments d'habitation à moins de 200 m de la forêt (zone OLD), présents à la saison | BD TOPO `batiment` × `silver_zone_old` ([`scripts/batiments_interface.py`](scripts/batiments_interface.py)) | log2(1 + nb) |
  | habitants | `gold_commune_tourisme.population_2026` | log2(1 + hab.) |
  | IFM du jour | `fct_commune_jour.ifm` | log2(1 + IFM) |
  | interaction voies × végétation | | produit des deux termes centrés |

  Variables centrées sur la moyenne d'apprentissage : chaque odds ratio se lit « toutes choses égales par ailleurs, pour une commune moyenne ».
- **Indice** = probabilité prédite × 100.
- **Apprentissage** 2006-2023, **test** 2024-2025 tel quel. Validation glissante : pour chaque saison S de 2010 à 2025, apprentissage sur 2006 à S-1, test sur S.

## Critères (fixés avant l'analyse)

- **Références à battre** sur 2024-2025, mêmes communes-jours (MDF J1 publiée), même part de communes-jours en alerte : IFM seul, et Météo des forêts J1 ≥ 2 (puis ≥ 3).
- **Métriques** : AUC ; rappel (part des feux tombés dans une commune-jour en alerte) ; part de fausses alertes (communes-jours en alerte sans départ) ; courbe feux détectés / part en alerte ; stabilité par saison (validation glissante).
- **Verdict proposé** : `retenu` si l'indice a un rappel supérieur à l'IFM seul et à la MDF J1 ≥ 2 à part d'alertes égale sur 2024-2025, et une AUC supérieure à l'IFM seul dans au moins 2 saisons glissantes sur 3 ; sinon `à creuser`.
- **Seuil** : par défaut, le seuil qui met 10 % des communes-jours d'apprentissage en alerte ; alternatives à 5 %, 15 % et 20 %, à arbitrer par le SDIS.

## Pièges

- **Fuite du futur** : la forêt « sur pied » retire les surfaces brûlées après l'édition, elle utilise donc les feux à prédire. On prend la forêt de l'édition BD Forêt (2017 en Gironde, 2018 dans les Landes et le Lot-et-Garonne). Les bâtiments sont comptés à leur année d'apparition. Restent figés à leur date : routes (BD TOPO 2026), population 2026, zonage OLD 2026.
- **Événement rare** (environ 1 commune-jour sur 800) : la part de fausses alertes reste au-dessus de 99 % pour toute règle ; on compare les règles entre elles, à part d'alertes égale.
- **MDF départementale** : un niveau vaut pour tout le département, sa part d'alertes ne prend que quelques valeurs.

## Scripts

| Script | Rôle |
| --- | --- |
| [`scripts/batiments_interface.py`](scripts/batiments_interface.py) | bâtiments d'habitation dans la zone OLD, par commune et année d'apparition → `donnees/batiments_interface.csv` |
| [`scripts/regression_logistique.py`](scripts/regression_logistique.py) | table commune-jour, régression, test 2024-2025, validation glissante, seuils, fiche |
| [`scripts/graphe_alertes_justifiees.py`](scripts/graphe_alertes_justifiees.py) | alertes suivies d'un départ pour 1 000, à part d'alertes égale |
| [`scripts/export_indice.py`](scripts/export_indice.py) | indice de toutes les communes-jours 2006-2025 → `data/gold/gold_indice_risque.parquet` (`code_insee`, `date`, `indice` entre 0 et 100, contrôles de doublons, de valeurs manquantes et de couverture) |

## Statut

Première version calculée le 2026-12-10 (voir [`analyses/INDEX.md`](analyses/INDEX.md)). Verdict `retenu`, indice v1 validé en groupe le 10/12/2026 (D-APP-23).

**Seuil retenu (D-SEUIL-12)** : le seuil n'est pas choisi ici (D-INDICE-13). Il est fixé à **0,302** dans [`analyses_seuil/`](../../analyses_seuil/README.md) : le plus haut qui couvre au moins 70 % des feux de 2006-2023. Les pistes à 5, 10, 15 et 20 % du critère ci-dessus (10 % : 0,36 dans la fiche) restent dans `seuils.csv`, pour comparaison.
