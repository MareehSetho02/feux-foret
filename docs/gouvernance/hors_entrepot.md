# Données produites hors de l'entrepôt

`dictionnaire.md`, `lignage.md` et `licences.md` sont générés depuis `feux.duckdb` par `python -m scripts.gouvernance.documenter`. Trois productions vivent hors de l'entrepôt et n'y apparaissent donc pas : l'indice de risque, le comptage des bâtiments de l'interface forêt-habitation et les données préparées du tableau de bord. Elles sont décrites ici, à la main, avec les mêmes rubriques (cours C9 : définition, unité, source, règle, sensibilité).

L'entrée de l'indice dans l'entrepôt (`--indice table:<nom>`) est prévue par D-SEUIL-03, une fois l'indice validé. Les lignes `gold_indice_risque` de `definitions.csv` et `responsabilites.csv` sont déjà écrites pour ce moment-là.

## `data/gold/gold_indice_risque.parquet`

- **Produit par** : `python -m analyses_kpi.indice.scripts.export_indice` (D-INDICE-12, D-APP-15).
- **Propriétaire** : Responsable pipeline et modèle. **Intendant** : Responsable qualité et conformité.
- **Sensibilité** : interne jusqu'à la présentation au SDIS 33 ; aucune donnée personnelle (agrégat à la commune).
- **Grain** : commune × jour de saison (1er juin – 30 septembre), 2006-2025 : 2 879 200 lignes (1 180 communes × 2 440 jours).
- **Contrôles avant écriture** : aucun doublon (`code_insee`, `date`), aucune valeur manquante, valeurs dans [0, 100], grille commune × jour complète.

| Colonne | Définition | Unité | Source | Règle |
| --- | --- | --- | --- | --- |
| `code_insee` | Code INSEE de la commune (géographie 2026) | code INSEE | `dim_commune` | – |
| `date` | Jour de saison | date locale (Europe/Paris) | `dim_date` | 1er juin – 30 septembre |
| `indice` | Probabilité d'au moins un départ de feu BDIFF dans la commune ce jour-là | probabilité × 100 (0-100) | régression logistique, coefficients de [`odds-ratios.csv`](../../analyses_kpi/indice/analyses/2026-12-10_theo-saminadin_regression-logistique/odds-ratios.csv) | apprise sur 2006-2023 ; 2024-2025 hors échantillon ; seuil de déclenchement 0,302 (D-SEUIL-12) |

## `analyses_kpi/indice/donnees/batiments_interface.csv`

- **Produit par** : `python -m analyses_kpi.indice.scripts.batiments_interface` (D-INDICE-6), lu dans les GeoPackage bruts de la BD TOPO (couche `batiment`, non ingérée dans l'entrepôt).
- **Définition** : nombre de bâtiments d'habitation (usage résidentiel ou logements > 0, en service, hors construction légère) dont le centroïde est dans le zonage OLD (massifs + 200 m), par commune 2026 et par année d'apparition.
- **Colonnes** : `code_insee`, `annee_apparition`, `nb_batiments`.
- **Sensibilité** : publique (agrégat à la commune). Les géométries des bâtiments ne sont ni gardées ni diffusées ([RGPD](rgpd.md)).

## `data/app/` (tableau de bord)

- **Produit par** : `python -m scripts.app.preparer`, en lecture seule de `feux.duckdb` et des sorties de `analyses_kpi/indice` (D-APP-04, D-APP-12) ; non versionné.
- **Contenu** : contours simplifiés (WGS84), `indice_commune_jour.parquet`, `sous_kpi_commune.parquet`, `ifm_commune_jour.parquet`, `mdf_jour.parquet`, `feux.parquet`, `zones_carreau.parquet`, `evaluation_reference.parquet`, `sources.parquet`, `indice.json`, `meta.json`, `analyses.json`.
- **Sensibilité** : comme leurs tables d'origine ; les feux sont des points BDIFF localisés à la commune, sans donnée personnelle.

## Lignage

```mermaid
flowchart LR
    fct_commune_jour --> indice[gold_indice_risque.parquet]
    dim_commune --> indice
    dim_date --> indice
    int_foret_commune_bdforet --> indice
    gold_commune_combustible --> indice
    gold_commune_route --> indice
    gold_commune_tourisme --> indice
    bdtopo_batiment[BD TOPO brute, couche batiment] --> bat[batiments_interface.csv] --> indice
    indice --> seuil[analyses_seuil : seuil 0,302]
    indice --> app[data/app/]
    seuil --> app
```

Les licences héritées sont celles des sources en amont de ces tables ([`licences.md`](licences.md)) : BDIFF, SIM2, BD Forêt, BD TOPO, zonage OLD, populations légales, COG.
