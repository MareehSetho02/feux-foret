# Données

Les données ne sont **pas versionnées** (voir `.gitignore`). Elles se reconstruisent toutes par le pipeline :

```bash
python -m scripts.pipeline            # Bronze → Silver → consolidation → étoile → marts → qualité → indicateurs → non-régression → gouvernance
```

Le catalogue complet des sources du projet se trouve au § 1 de [`docs/sources/indicateurs-x-donnees.md`](../docs/sources/indicateurs-x-donnees.md).

## Organisation

| Dossier | Couche | Contenu |
| --- | --- | --- |
| `raw/<source>/<AAAAMMJJ-HHMM>/` | Bronze | Fichiers tels que téléchargés, jamais modifiés. Chaque fichier a son `<fichier>.manifest.json` (URL, paramètres, date, taille, `sha256`, licence). |
| `raw/_registre.jsonl` | Bronze | Journal de tous les téléchargements, une ligne par fichier. |
| `silver/*.parquet` | Silver | Une table propre par source (clés harmonisées). |
| `gold/*.parquet` | Gold | Marts `gold_*` (dérivés de l'étoile) et indicateurs. |
| `warehouse/feux.duckdb` | Silver + consolidation + Gold | Entrepôt DuckDB : `silver_*`, `rejet_*`, `int_*` (consolidation), `dim_*` / `fct_*` / `pont_*` (étoile, voir `docs/modelisation/matrice_bus.md`), `gold_*` (marts), vues `v_*`, journaux `meta_*` (chargements, lignage, non-perte, types SCD). |

## Documentation générée

À chaque passage, le pipeline régénère [`docs/gouvernance/dictionnaire.md`](../docs/gouvernance/dictionnaire.md) (chaque colonne Gold : définition, unité, source et colonne d'origine, règle ; propriétaire, intendant et sensibilité de chaque table), [`lignage.md`](../docs/gouvernance/lignage.md) (tables lues, relevées dans le SQL exécuté) et [`licences.md`](../docs/gouvernance/licences.md) (licence de chaque source et tables qui en dépendent). Une colonne non documentée arrête le pipeline.

## Registre de provenance (Bronze)

Le registre déclaratif [`config/sources.yaml`](../config/sources.yaml) fait foi (statut, licence, millésime, tables Silver de chaque source) ; le tableau ci-dessous décrit l'obtention des principaux fichiers.

| Source (`raw/…`) | Jeu de données | Producteur | Obtention automatique | Remarques |
| --- | --- | --- | --- | --- |
| `bdiff/` | [BDIFF](https://bdiff.agriculture.gouv.fr/incendies) | Ministère de l'Agriculture, IGN | Recherche GET filtrée (33, 40, 47 ; 2006-2025) puis `/incendies/zip` dans la même session | `Incendies.csv` : séparateur `;`, 3 lignes de métadonnées, 5 948 feux ; `Définitions.pdf` |
| `mdf/` | [Archives Météo des forêts](https://www.data.gouv.fr/datasets/archives-de-la-meteo-des-forets) | Météo-France | `mdf_2024.csv.gz` à `mdf_2026.csv.gz` | Schéma variable selon l'année (séparateur, nom de colonne, code département) |
| `cog/` | [Table de passage des communes 2003-2026](https://www.insee.fr/fr/information/7671867) | INSEE | Zip contenant un classeur Excel | Onglet « Table de passage » : `CODGEO_INI` → `CODGEO_2026` |
| `communes/` | [geo.api.gouv.fr](https://geo.api.gouv.fr/decoupage-administratif/communes) | IGN (ADMIN EXPRESS COG), INSEE | Un JSON par département : contour, centre, population, surface | Géographie au 1er janvier 2026 |
| `bdforet/` | [BD Forêt V2](https://geoservices.ign.fr/bdforet) | IGN | Archives 7z de la Géoplateforme, couche `FORMATION_VEGETALE` | Éditions : 33 en 2017, 40 et 47 en 2018 (antérieures aux feux de 2022) |
| `bdtopo/` | [BD TOPO v3.5](https://geoservices.ign.fr/bdtopo) | IGN | Archives 7z GPKG de la Géoplateforme, édition du 15/09/2026 | Couche `troncon_de_route` ; environ 1,2 Go compressés, 7 Go décompressés |
| `tmja/` | [TMJA du réseau routier national](https://www.data.gouv.fr/datasets/trafic-moyen-journalier-annuel-sur-le-reseau-routier-national/) | Ministère de la Transition écologique | Shapefiles 2019 et 2024 | **2019 retenu** : le 2024 ne couvre pas les autoroutes concédées |
| `tourisme/` | [Capacité des communes en hébergement touristique 2025](https://www.insee.fr/fr/statistiques/2021703) | INSEE | Zip CSV (format SDMX) | Géographie 2025, ramenée au COG 2026 |
| `logement/` | [Comparateur de territoires](https://www.insee.fr/fr/statistiques/2521169) | INSEE | Parquet | Population et résidences secondaires 2023 |
| `AAAAMMJJ-HHMM/` | [API Météo des forêts](https://portail-api.meteofrance.fr/web/fr/api/DonneesPubliquesMeteoForets) | Météo-France | `python3 scripts/extract/meteo_forets_api.py` | Suivi en direct seulement (rétention de 5 jours) ; 404 hors saison |
