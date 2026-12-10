# Recette de la base consolidée

Générée par `python -m scripts.quality.recette` le 10/12/2026 à 10:44. Deux reconstructions complètes sans retéléchargement (étapes : silver, consolidation, etoile, marts, qualite, indicateurs, non_regression, gouvernance).

| Vérification | Résultat | Détail |
| --- | --- | --- |
| Passage 1 terminé en code 0 | ✅ | code 0, 17.3 min |
| Passage 2 terminé en code 0 | ✅ | code 0, 25.4 min |
| Même nombre de lignes dans chaque table (hors journaux) | ✅ | 101 tables |
| Journaux en ajout seul : le passage 2 ajoute ses lignes | ✅ | meta_chargement 450 → 493 |
| Aucune table résiduelle (nom en _…, hors tables temporaires) | ✅ | aucune |
| Empreintes dim_*, fct_*, pont_*, gold_* identiques | ✅ | 28 tables |
| Feux : 5 948 dont 3 555 en Gironde | ✅ | 5948 dont 3555 |
| MDF Gironde, jours par niveau J1 (campagne de publication) | ✅ | 2024 : 106/13/1 ; 2025 : 79/37/4 ; 2026 : 56/61/14 |
| Non-perte : tous les contrôles conformes | ✅ | 19 contrôles, 0 en écart |
| Combustible daté sans fuite du futur | ✅ | saisons 2006-2027, première forêt retirée en 2020 |
| Plan de la branche en tête du récapitulatif, à jour du dernier commit | ✅ | conforme |
| Sortie redirigée sans PYTHONIOENCODING | ✅ | python -m scripts.pipeline marts > fichier : code 0, sortie UTF-8 avec « → » |

## Nombre de lignes par table (passage 2)

| Table | Lignes |
| --- | --: |
| `dim_carreau` | 7 100 |
| `dim_cause` | 7 |
| `dim_commune` | 1 203 |
| `dim_date` | 8 036 |
| `dim_departement` | 4 |
| `dim_facteur` | 22 |
| `dim_maille_meteo` | 475 |
| `dim_source` | 50 |
| `fct_commune_jour` | 3 023 160 |
| `fct_commune_saison` | 24 780 |
| `fct_detection_satellite` | 129 |
| `fct_facteur_commune` | 24 780 |
| `fct_facteur_commune_saison` | 129 800 |
| `fct_feu` | 5 948 |
| `fct_intervention_sdis` | 2 649 |
| `fct_meteo_maille_jour` | 3 621 360 |
| `fct_niveau_mdf` | 2 226 |
| `gold_commune_combustible` | 1 180 |
| `gold_commune_combustible_saison` | 25 960 |
| `gold_commune_jour` | 280 840 |
| `gold_commune_route` | 1 180 |
| `gold_commune_saison` | 24 780 |
| `gold_commune_tourisme` | 1 180 |
| `gold_evaluation_regles` | 18 |
| `gold_feu_cause` | 5 948 |
| `gold_indice_causalite` | 1 180 |
| `gold_mdf_jour` | 1 122 |
| `int_carreau_commune` | 14 604 |
| `int_commune` | 1 180 |
| `int_commune_maille` | 1 180 |
| `int_commune_version` | 1 202 |
| `int_detection_effis` | 129 |
| `int_foret_brulee_commune_effis` | 1 180 |
| `int_foret_brulee_commune_saison_effis` | 125 |
| `int_foret_brulee_morceau_effis` | 3 792 |
| `int_foret_commune` | 139 102 |
| `int_foret_commune_bdforet` | 1 180 |
| `int_foret_commune_clc` | 1 180 |
| `int_foret_commune_ocsge` | 1 180 |
| `int_foret_morceau_clc` | 7 548 |
| `int_foret_morceau_ocsge` | 208 025 |
| `int_ifm_commune_jour` | 5 302 920 |
| `int_ifm_maille_jour` | 2 130 156 |
| `int_niveau_mdf_commune_jour` | 441 320 |
| `int_old_commune` | 1 180 |
| `int_rapprochement_feu_effis` | 128 |
| `int_route_foret_commune` | 1 180 |
| `int_trafic_foret_commune_2019` | 1 180 |
| `int_trafic_foret_commune_2024` | 1 180 |
| `int_zone_foret_commune` | 1 180 |
| `meta_chargement` | 493 |
| `meta_comptage_bronze` | 21 |
| `meta_lineage` | 206 |
| `meta_non_perte` | 19 |
| `meta_scd_attribut` | 13 |
| `pont_carreau_commune` | 14 604 |
| `rejet_admin` | 0 |
| `rejet_bdforet` | 0 |
| `rejet_bdiff` | 0 |
| `rejet_bdtopo` | 61 346 |
| `rejet_calscol` | 0 |
| `rejet_clc` | 0 |
| `rejet_cog` | 0 |
| `rejet_dfci` | 0 |
| `rejet_effis` | 0 |
| `rejet_feries` | 0 |
| `rejet_foret` | 4 693 |
| `rejet_geoapi` | 0 |
| `rejet_isdis` | 0 |
| `rejet_mdf` | 0 |
| `rejet_ocsge` | 0 |
| `rejet_old` | 0 |
| `rejet_rapprochement_effis` | 76 |
| `rejet_rp` | 0 |
| `rejet_sim2` | 0 |
| `rejet_tmja` | 0 |
| `rejet_tour` | 0 |
| `silver_admin_commune` | 1 180 |
| `silver_admin_departement` | 9 |
| `silver_carreau_dfci` | 7 099 |
| `silver_clc` | 14 246 |
| `silver_commune` | 1 180 |
| `silver_emprise` | 1 |
| `silver_evenement_commune` | 23 |
| `silver_feu` | 5 948 |
| `silver_foret` | 121 983 |
| `silver_intervention_sdis` | 2 649 |
| `silver_jour_ferie` | 285 |
| `silver_logement` | 1 180 |
| `silver_maille_sim2` | 474 |
| `silver_meteo_sim2` | 3 621 360 |
| `silver_mouvement_commune` | 198 |
| `silver_niveau_mdf` | 2 226 |
| `silver_ocsge` | 2 623 714 |
| `silver_passage_commune` | 36 714 |
| `silver_ref_cause` | 6 |
| `silver_route` | 923 709 |
| `silver_surface_brulee_effis` | 129 |
| `silver_tmja` | 174 |
| `silver_tourisme` | 1 180 |
| `silver_vacances_scolaires` | 75 |
| `silver_zone_old` | 449 |
