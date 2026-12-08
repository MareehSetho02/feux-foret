# Rapport de contrôle qualité

Généré par `python -m scripts.quality.controles` le 08/12/2026 à 11:50. Ne pas modifier à la main.

Chaque ligne est une exigence mesurable au sens d'ISO/IEC 25012 : une caractéristique, une mesure SQL et un seuil d'acceptation. Un échec bloquant arrête le pipeline.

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
| `silver_niveau_mdf` | Actualité | Dernière émission chargée (date max) | 20261005 | `v >= 20260901` | ✅ conforme |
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
