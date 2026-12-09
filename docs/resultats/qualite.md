# Rapport de contrôle qualité

Généré par `python -m scripts.quality.controles` le 09/12/2026 à 22:23. Ne pas modifier à la main.

Chaque ligne est une exigence mesurable au sens d'ISO/IEC 25012 : une caractéristique, une mesure SQL et un seuil d'acceptation. Un échec bloquant arrête le pipeline.

Deux origines : les contrôles **déclarés** un par un dans `scripts/quality/controles.py`, et les contrôles **génériques** dérivés du schéma par `scripts/quality/generiques.py` (clés, grain, intégrité référentielle, part de -1, couverture temporelle, grille complète, non-perte), appliqués d'office à toute table `dim_*`, `fct_*`, `pont_*`. Les contrôles d'**actualité** viennent du registre (`seuil_actualite`, `scripts/quality/actualite.py`) : âge de la dernière donnée de chaque source, signalé au-delà du seuil (avertissement).

| Origine | Contrôles | Conformes | Avertissements | Échecs bloquants | Non exécutés |
| --- | --: | --: | --: | --: | --: |
| déclaré | 30 | 30 | 0 | 0 | 0 |
| générique | 178 | 178 | 0 | 0 | 0 |
| actualité | 17 | 15 | 2 | 0 | 0 |

## Contrôles déclarés

| Table | Caractéristique | Exigence | Mesure | Seuil | Statut |
| --- | --- | --- | --- | --- | --- |
| `silver_feu` | Complétude | Toutes les fiches annoncées par l'export sont chargées (5 948) | 5948 | `v == 5948` | ✅ conforme |
| `silver_feu` | Exactitude (syntaxe) | id_feu (année + numéro) est unique | 0 | `v == 0` | ✅ conforme |
| `silver_feu` | Cohérence | Chaque code INSEE est retrouvé dans le référentiel communal 2026 | 0 | `v == 0` | ✅ conforme |
| `silver_feu` | Cohérence | Surface forêt ≤ surface parcourue | 0 | `v == 0` | ✅ conforme |
| `silver_feu` | Complétude | Date d'alerte renseignée et lisible | 0 | `v == 0` | ✅ conforme |
| `silver_feu` | Complétude | Part des causes inconnues (%) — limite connue, seuil d'alerte 60 % | 56.3 | `v <= 60` | ✅ conforme |
| `silver_feu` | Crédibilité | Fiches « partielles ou non valides » | 10 | `v <= 20` | ✅ conforme |
| `silver_feu` | Cohérence | Feux rattachés à une commune issue d'une scission (ambiguïté) | 1 | `v <= 10` | ✅ conforme |
| `silver_niveau_mdf` | Exactitude | Niveau compris entre 1 et 4 | 0 | `v == 0` | ✅ conforme |
| `silver_niveau_mdf` | Exactitude (syntaxe) | Clé (département, date de validité, échéance) unique | 0 | `v == 0` | ✅ conforme |
| `silver_niveau_mdf` | Complétude | 3 départements présents chaque jour d'émission | 0 | `v == 0` | ✅ conforme |
| `silver_commune` | Complétude | Communes 2026 des 3 départements (≈ 1 180) | 1180 | `1150 <= v <= 1210` | ✅ conforme |
| `silver_commune` | Exactitude | Géométries valides | 0 | `v == 0` | ✅ conforme |
| `silver_tourisme` | Cohérence | Codes tourisme retrouvés dans le référentiel 2026 | 0 | `v == 0` | ✅ conforme |
| `silver_logement` | Complétude | Population 2023 renseignée pour chaque commune | 0 | `v <= 5` | ✅ conforme |
| `silver_tmja` | Complétude | Tronçons TMJA avec trafic renseigné (%) | 100.0 | `v >= 80` | ✅ conforme |
| `silver_foret` | Complétude | Polygones BD Forêt chargés pour 33, 40 et 47 | 3 | `v == 3` | ✅ conforme |
| `silver_route` | Complétude | Tronçons BD TOPO chargés pour 33, 40 et 47 | 3 | `v == 3` | ✅ conforme |
| `gold_commune_combustible` | Cohérence | Taux de boisement ≤ 1,05 (tolérance de géométrie) | 0 | `v == 0` | ✅ conforme |
| `gold_commune_saison` | Exactitude | Antécédents : aucune saison future utilisée (1re saison sans antécédent) | 0 | `v == 0` | ✅ conforme |
| `gold_commune_saison` | Cohérence | Feux de saison : total = feux juin-septembre de la BDIFF | 0 | `v == 0` | ✅ conforme |
| `gold_commune_jour` | Cohérence | Commune-jours sans niveau MDF J1 | 0 | `v <= 1500` | ✅ conforme |
| `dim_commune` | Cohérence | SCD 2 : aucun chevauchement entre deux versions d'un même code | 0 | `v == 0` | ✅ conforme |
| `dim_commune` | Cohérence | SCD 2 : aucun trou entre deux versions successives d'un même code | 0 | `v == 0` | ✅ conforme |
| `dim_commune` | Cohérence | SCD 2 : au plus une version courante par code | 0 | `v == 0` | ✅ conforme |
| `dim_commune` | Cohérence | SCD 2 : version courante ⇔ valide_au = 9999-12-31 | 0 | `v == 0` | ✅ conforme |
| `dim_commune` | Complétude | Territoire courant = communes 2026 de l'emprise | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Cohérence | Chaque feu pointe vers la version de commune en vigueur à sa date | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Cohérence | Chaque détection pointe vers la version en vigueur à sa date | 0 | `v == 0` | ✅ conforme |
| `v_feu_courante` | Complétude | Chaque feu se retrouve sur le territoire courant | 0 | `v == 0` | ✅ conforme |

## Contrôles génériques

| Table | Caractéristique | Exigence | Mesure | Seuil | Statut |
| --- | --- | --- | --- | --- | --- |
| `dim_carreau` | Unicité | Clé `carreau_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_carreau` | Complétude | Clé `carreau_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_carreau` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_cause` | Unicité | Clé `cause_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_cause` | Complétude | Clé `cause_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_cause` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_commune` | Unicité | Clé `commune_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_commune` | Complétude | Clé `commune_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_commune` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_date` | Unicité | Clé `date_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_date` | Complétude | Clé `date_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_date` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_departement` | Unicité | Clé `departement_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_departement` | Complétude | Clé `departement_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_departement` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_facteur` | Unicité | Clé `facteur_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_facteur` | Complétude | Clé `facteur_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_facteur` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_maille_meteo` | Unicité | Clé `maille_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_maille_meteo` | Complétude | Clé `maille_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_maille_meteo` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `dim_source` | Unicité | Clé `source_sk` unique | 0 | `v == 0` | ✅ conforme |
| `dim_source` | Complétude | Clé `source_sk` jamais nulle | 0 | `v == 0` | ✅ conforme |
| `dim_source` | Cohérence | Ligne -1 « Inconnu » présente | 1 | `v == 1` | ✅ conforme |
| `fct_commune_jour` | Unicité | Grain (commune_sk, date_sk) unique | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Complétude | Grille complète (commune_sk × date_sk) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Exactitude | Part de `commune_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_jour` | Complétude | `date_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Cohérence | Intégrité référentielle `date_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Exactitude | Part de `date_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_jour` | Actualité | Couverture `date_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_jour` | Complétude | `niveau_source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Cohérence | Intégrité référentielle `niveau_source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Exactitude | Part de `niveau_source_sk` = -1 (%) sur `mdf_publie` | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_jour` | Complétude | `indice_source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Cohérence | Intégrité référentielle `indice_source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_jour` | Exactitude | Part de `indice_source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_saison` | Unicité | Grain (commune_sk, date_debut_saison_sk) unique | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Complétude | Grille complète (commune_sk × date_debut_saison_sk) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Exactitude | Part de `commune_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_saison` | Complétude | `date_debut_saison_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Cohérence | Intégrité référentielle `date_debut_saison_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Exactitude | Part de `date_debut_saison_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_commune_saison` | Actualité | Couverture `date_debut_saison_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_commune_saison` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_detection_satellite` | Unicité | Grain (id_detection) unique | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Complétude | `date_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Cohérence | Intégrité référentielle `date_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Exactitude | Part de `date_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_detection_satellite` | Actualité | Couverture `date_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Exactitude | Part de `commune_sk` = -1 (%) | 2.33 | `v <= 5.0` | ✅ conforme |
| `fct_detection_satellite` | Complétude | `departement_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Cohérence | Intégrité référentielle `departement_sk` → `dim_departement` | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Exactitude | Part de `departement_sk` = -1 (%) | 2.33 | `v <= 5.0` | ✅ conforme |
| `fct_detection_satellite` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_detection_satellite` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune` | Unicité | Grain (commune_sk, facteur_sk) unique | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Complétude | Grille complète (commune_sk × facteur_sk) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Exactitude | Part de `commune_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune` | Complétude | `facteur_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Cohérence | Intégrité référentielle `facteur_sk` → `dim_facteur` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Exactitude | Part de `facteur_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune_saison` | Unicité | Grain (commune_sk, facteur_sk, date_debut_saison_sk) unique | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Complétude | Grille complète (commune_sk × facteur_sk × date_debut_saison_sk) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Exactitude | Part de `commune_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune_saison` | Complétude | `facteur_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Cohérence | Intégrité référentielle `facteur_sk` → `dim_facteur` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Exactitude | Part de `facteur_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune_saison` | Complétude | `date_debut_saison_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Cohérence | Intégrité référentielle `date_debut_saison_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Exactitude | Part de `date_debut_saison_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_facteur_commune_saison` | Actualité | Couverture `date_debut_saison_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_facteur_commune_saison` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_feu` | Unicité | Grain (id_feu) unique | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Complétude | `date_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Cohérence | Intégrité référentielle `date_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Exactitude | Part de `date_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_feu` | Actualité | Couverture `date_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Exactitude | Part de `commune_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_feu` | Complétude | `departement_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Cohérence | Intégrité référentielle `departement_sk` → `dim_departement` | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Exactitude | Part de `departement_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_feu` | Complétude | `cause_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Cohérence | Intégrité référentielle `cause_sk` → `dim_cause` | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Exactitude | Part de `cause_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_feu` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_feu` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_intervention_sdis` | Unicité | Grain (departement_sk, annee, nature_intervention, categorie_sdis) unique | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Complétude | `departement_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Cohérence | Intégrité référentielle `departement_sk` → `dim_departement` | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Exactitude | Part de `departement_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_intervention_sdis` | Complétude | `date_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Cohérence | Intégrité référentielle `date_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Exactitude | Part de `date_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_intervention_sdis` | Actualité | Couverture `date_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_intervention_sdis` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_meteo_maille_jour` | Unicité | Grain (maille_sk, date_sk) unique | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Complétude | Grille complète (maille_sk × date_sk) | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Complétude | `maille_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Cohérence | Intégrité référentielle `maille_sk` → `dim_maille_meteo` | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Exactitude | Part de `maille_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_meteo_maille_jour` | Complétude | `date_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Cohérence | Intégrité référentielle `date_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Exactitude | Part de `date_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_meteo_maille_jour` | Actualité | Couverture `date_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_meteo_maille_jour` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_niveau_mdf` | Unicité | Grain (departement_sk, date_validite_sk, echeance) unique | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Complétude | `departement_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Cohérence | Intégrité référentielle `departement_sk` → `dim_departement` | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Exactitude | Part de `departement_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_niveau_mdf` | Complétude | `date_validite_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Cohérence | Intégrité référentielle `date_validite_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Exactitude | Part de `date_validite_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_niveau_mdf` | Actualité | Couverture `date_validite_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Complétude | `date_emission_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Cohérence | Intégrité référentielle `date_emission_sk` → `dim_date` | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Exactitude | Part de `date_emission_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `fct_niveau_mdf` | Actualité | Couverture `date_emission_sk` : années sans ligne entre la première et la dernière | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `fct_niveau_mdf` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `pont_carreau_commune` | Unicité | Grain (carreau_sk, commune_sk) unique | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Complétude | `carreau_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Cohérence | Intégrité référentielle `carreau_sk` → `dim_carreau` | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Exactitude | Part de `carreau_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `pont_carreau_commune` | Complétude | `commune_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Cohérence | Intégrité référentielle `commune_sk` → `dim_commune` | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Exactitude | Part de `commune_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `pont_carreau_commune` | Complétude | `source_sk` jamais NULL (-1 si inconnu) | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Cohérence | Intégrité référentielle `source_sk` → `dim_source` | 0 | `v == 0` | ✅ conforme |
| `pont_carreau_commune` | Exactitude | Part de `source_sk` = -1 (%) | 0.0 | `v <= 5.0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : carreau × commune — surface boisée (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : carreau × commune — surface communale (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_commune_jour — feux en saison 2006-2026 | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_commune_saison — feux de saison | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_detection_satellite — contours EFFIS | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_facteur_commune — commune × facteur | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_facteur_commune_saison — commune × facteur × saison | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_facteur_commune_saison — écart à fct_facteur_commune (saison 2027, m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_feu — feux | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_feu — surface (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_meteo_maille_jour — maille-jours | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : fct_niveau_mdf — niveaux publiés | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : forêt BDFORET × commune — surface (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : forêt CLC × commune — surface (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : forêt EFFIS × commune — surface (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : forêt OCSGE × commune — surface (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : rapprochement BDIFF-EFFIS — contours EFFIS | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : rapprochement BDIFF-EFFIS — surface EFFIS (m²) | 0 | `v == 0` | ✅ conforme |
| `meta_non_perte` | Cohérence | Non-perte : zone forêt × carreau — surface (m²) | 0 | `v == 0` | ✅ conforme |

## Actualité des sources (registre)

| Table | Caractéristique | Exigence | Mesure | Seuil | Statut |
| --- | --- | --- | --- | --- | --- |
| `meta_chargement` | Actualité | BDIFF (annuelle, complet) : dernière donnée de moins de 180 jours ; ré-extraction attendue : Saison 2026 (mégafeu du bassin d'Arcachon) absente : ré-extraire dès publication (python -m scripts.pipeline --source BDIFF), journal D-CONSO-121 | 346 | `v is not None and v <= 180` | ⚠️ avertissement |
| `meta_chargement` | Actualité | ISDIS (annuelle, complet) : dernière donnée de moins de 730 jours | 708 | `v is not None and v <= 730` | ✅ conforme |
| `meta_chargement` | Actualité | ADMIN (annuelle, complet) : dernière donnée de moins de 425 jours | 342 | `v is not None and v <= 425` | ✅ conforme |
| `meta_chargement` | Actualité | EFFIS (événementielle, complet) : dernière donnée de moins de 45 jours | 37 | `v is not None and v <= 45` | ✅ conforme |
| `meta_chargement` | Actualité | MDF (quotidienne, complet) : dernière donnée de moins de 3 jours, attendue en saison seulement | 0 | `v is not None and v <= 3` | ✅ conforme |
| `meta_chargement` | Actualité | SIM2 (quotidienne, incrémental) : dernière donnée de moins de 7 jours | 8 | `v is not None and v <= 7` | ⚠️ avertissement |
| `meta_chargement` | Actualité | BDTOPO (annuelle, complet) : dernière donnée de moins de 400 jours | 85 | `v is not None and v <= 400` | ✅ conforme |
| `meta_chargement` | Actualité | BDFORET (pluriannuelle, complet) : dernière donnée de moins de 3650 jours | 2991 | `v is not None and v <= 3650` | ✅ conforme |
| `meta_chargement` | Actualité | CLC (pluriannuelle, complet) : dernière donnée de moins de 2920 jours | 2900 | `v is not None and v <= 2920` | ✅ conforme |
| `meta_chargement` | Actualité | OCSGE (pluriannuelle, complet) : dernière donnée de moins de 1460 jours | 708 | `v is not None and v <= 1460` | ✅ conforme |
| `meta_chargement` | Actualité | TMJA (pluriannuelle, complet) : dernière donnée de moins de 2190 jours | 708 | `v is not None and v <= 2190` | ✅ conforme |
| `meta_chargement` | Actualité | OLD (annuelle, complet) : dernière donnée de moins de 400 jours | 342 | `v is not None and v <= 400` | ✅ conforme |
| `meta_chargement` | Actualité | TOUR (annuelle, complet) : dernière donnée de moins de 730 jours | 707 | `v is not None and v <= 730` | ✅ conforme |
| `meta_chargement` | Actualité | RP (annuelle, complet) : dernière donnée de moins de 1640 jours | 1438 | `v is not None and v <= 1640` | ✅ conforme |
| `meta_chargement` | Actualité | GEOAPI (annuelle, complet) : dernière donnée de moins de 425 jours | 342 | `v is not None and v <= 425` | ✅ conforme |
| `meta_chargement` | Actualité | CALSCOL (annuelle, complet) : dernière donnée de moins de 0 jours | -573 | `v is not None and v <= 0` | ✅ conforme |
| `meta_chargement` | Actualité | FERIES (annuelle, complet) : dernière donnée de moins de 0 jours | -1842 | `v is not None and v <= 0` | ✅ conforme |
