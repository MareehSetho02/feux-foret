# Matrice en bus : modèle dimensionnel de `feux.duckdb`

Construit par `python -m scripts.modele.etoile` (dimensions puis faits), à partir des tables `silver_*` et `int_*` de la consolidation. Les tables `gold_*` sont des **marts** dérivés de l'étoile par `python -m scripts.modele.marts` : mêmes noms et mêmes chiffres que la base précédente. Leurs écarts sont listés dans [`ecarts_expliques.csv`](../resultats/reference/ecarts_expliques.csv).

Décisions : journal [§ 6.5 et 6.6](../cadrage/journal_de_decisions.md), D-CONSO-90 à D-CONSO-109.

## 1. Matrice

✔ : le fait porte la clé de la dimension. Les faits `fct_facteur_commune` et `fct_facteur_commune_saison` portent aussi un `millesime` (texte ; pour le second, « forêt sur pied au 1er juin S ») ; le pont `pont_carreau_commune` relie deux dimensions et n'est pas un fait.

| Fait ↓ / Dimension → | `dim_date` | `dim_commune` | `dim_departement` | `dim_cause` | `dim_carreau` | `dim_maille_meteo` | `dim_facteur` | `dim_source` |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| `fct_feu` | ✔ | ✔ (version en vigueur) | ✔ | ✔ | | | | ✔ |
| `fct_niveau_mdf` | ✔ ×2 (validité, émission) | | ✔ | | | | | ✔ |
| `fct_meteo_maille_jour` | ✔ | | | | | ✔ | | ✔ |
| `fct_detection_satellite` | ✔ | ✔ (version en vigueur) | ✔ | | | | | ✔ |
| `fct_intervention_sdis` | ✔ (1er janvier) | | ✔ | | | | | ✔ |
| `fct_facteur_commune` | | ✔ (territoire 2026) | | | | | ✔ | ✔ |
| `fct_commune_saison` | ✔ (1er juin) | ✔ (territoire 2026) | | | | | | ✔ |
| `fct_facteur_commune_saison` | ✔ (1er juin) | ✔ (territoire 2026) | | | | | ✔ | ✔ |
| `fct_commune_jour` | ✔ | ✔ (territoire 2026) | | | | | | ✔ ×3 |
| `pont_carreau_commune` | | ✔ (territoire 2026) | | | ✔ | | | ✔ |

`dim_carreau` porte `maille_sk` : la maille SIM2 qui contient le centre du carreau. C'est par là que la météo rejoint le carreau, jamais par une jointure entre faits.

## 2. Grains (une phrase, sans « et »)

| Table | Type | Grain | Lignes |
| --- | --- | --- | --: |
| `fct_feu` | transaction | Une ligne par feu de la BDIFF. | 5 948 |
| `fct_niveau_mdf` | transaction | Une ligne par département × date de validité × échéance publiée. | 2 226 |
| `fct_meteo_maille_jour` | instantané périodique | Une ligne par maille SIM2 × jour. | 3 621 360 |
| `fct_detection_satellite` | transaction | Une ligne par contour de feu EFFIS. | 129 |
| `fct_intervention_sdis` | instantané périodique | Une ligne par département × année × nature d'intervention × catégorie de SDIS. | 2 649 |
| `fct_facteur_commune` | instantané (état) | Une ligne par commune du territoire 2026 × facteur. | 24 780 |
| `fct_commune_saison` | instantané périodique | Une ligne par commune du territoire 2026 × saison (2006 à 2026). | 24 780 |
| `fct_facteur_commune_saison` | instantané périodique | Une ligne par commune du territoire 2026 × facteur combustible × saison (2006 à la saison du score  valeur au 1er juin ; D-CONSO-123). | 129 800 |
| `fct_commune_jour` | instantané périodique | Une ligne par commune du territoire 2026 × jour de saison (juin à septembre). | 3 023 160 |
| `pont_carreau_commune` | pont | Une ligne par intersection non vide d'un carreau DFCI avec une commune. | 14 604 |
| `dim_date` | dimension | Une ligne par jour du calendrier 2006-2027. | 8 036 |
| `dim_commune` | dimension SCD 2 | Une ligne par version d'une commune. | 1 203 |
| `dim_departement` | dimension | Une ligne par département d'étude. | 4 |
| `dim_cause` | dimension | Une ligne par nature de cause BDIFF. | 7 |
| `dim_carreau` | dimension | Une ligne par carreau DFCI de 2 km. | 7 100 |
| `dim_maille_meteo` | dimension | Une ligne par maille de grille météo. | 475 |
| `dim_facteur` | dimension | Une ligne par facteur explicatif communal. | 18 |
| `dim_source` | dimension | Une ligne par source du registre. | 50 |

Les nombres de lignes incluent la ligne `-1` « Inconnu » de chaque dimension.

## 3. Règles du modèle

| Règle | Application |
| --- | --- |
| Clé de substitution stable | `('0x' \|\| left(md5('<nature>\|' \|\| clé naturelle), 15))::BIGINT` ; `date_sk` = AAAAMMJJ. Deux reconstructions donnent les mêmes clés. |
| Ligne `-1` « Inconnu » | Dans chaque dimension. Un fait sans correspondance pointe vers `-1`, jamais vers NULL. La part de `-1` est contrôlée en qualité. |
| Numérateur et dénominateur | Stockés séparément (`surface_foret_m2` et `surface_commune_m2`, `nb_feux` et `nb_feux_humains`…). Aucun ratio n'est stocké dans un fait ; les ratios naissent dans les marts. |
| Pas de jointure directe entre faits | Deux faits se croisent par leurs dimensions communes (`dim_date`, `dim_commune`, `dim_departement`). `id_feu_rapproche` de `fct_detection_satellite` est un attribut dégénéré, pas une clé étrangère vers `fct_feu`. |
| `source_sk` sur chaque ligne | Chaque fait porte la source de sa ligne. `fct_commune_jour` porte aussi `niveau_source_sk` (niveau MDF) et `indice_source_sk` (indice continu IFM). |
| Commune | Un fait transactionnel (feu, détection) pointe vers la version de la commune en vigueur à sa date. Un instantané pointe vers le territoire 2026 (`courante`), pour que les séries restent comparables d'une année à l'autre. |
| Non-perte | Chaque fait rapproche ses lignes de la table d'origine (`meta_non_perte`, étapes `fct_*`). |

## 4. Historisation

| Élément | Règle |
| --- | --- |
| `dim_commune` | SCD 2 : une version par période de validité [`valide_du`, `valide_au`[, 9999-12-31 pour la version courante. Contrôles bloquants : ni chevauchement, ni trou, au plus une version courante par code. |
| Type SCD par attribut | Table `meta_scd_attribut` : 0 figé, 1 écrasé, 2 versionné. |
| Faits transactionnels | `fct_feu`, `fct_detection_satellite` pointent vers la version en vigueur à leur date (contrôle bloquant). |
| Territoire courant | Vues `v_commune_courante`, `v_feu_courante`, `v_detection_satellite_courante` (colonne `commune_courante_sk`). |
| Millésime | `dim_carreau.millesime`, `dim_commune.millesime_contour`, `pont_carreau_commune.millesime_carreau` / `millesime_commune`, `fct_facteur_commune.millesime` ; un nouveau millésime s'ajoute sans écraser l'ancien. |
