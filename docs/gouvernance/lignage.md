# Lignage des tables

Généré par `python -m scripts.gouvernance.documenter` le 09/12/2026 à 22:24. Les tables lues sont relevées dans le SQL réellement exécuté (`meta.lineage`), sans déclaration manuelle.

## Vue d'ensemble : étoile et marts

```mermaid
flowchart LR
    fct_feu --> fct_commune_jour
    fct_niveau_mdf --> fct_commune_jour
    int_ifm_commune_jour --> fct_commune_jour
    int_niveau_mdf_commune_jour --> fct_commune_jour
    fct_feu --> fct_commune_saison
    int_commune --> fct_detection_satellite
    int_detection_effis --> fct_detection_satellite
    silver_surface_brulee_effis --> fct_detection_satellite
    int_commune --> fct_facteur_commune
    int_foret_brulee_commune_effis --> fct_facteur_commune
    int_foret_commune_bdforet --> fct_facteur_commune
    int_foret_commune_clc --> fct_facteur_commune
    int_foret_commune_ocsge --> fct_facteur_commune
    int_old_commune --> fct_facteur_commune
    int_route_foret_commune --> fct_facteur_commune
    int_trafic_foret_commune_2019 --> fct_facteur_commune
    silver_commune --> fct_facteur_commune
    silver_logement --> fct_facteur_commune
    silver_tourisme --> fct_facteur_commune
    fct_facteur_commune --> fct_facteur_commune_saison
    int_foret_brulee_commune_saison_effis --> fct_facteur_commune_saison
    int_commune_version --> fct_feu
    silver_feu --> fct_feu
    silver_intervention_sdis --> fct_intervention_sdis
    int_ifm_maille_jour --> fct_meteo_maille_jour
    silver_meteo_sim2 --> fct_meteo_maille_jour
    silver_niveau_mdf --> fct_niveau_mdf
    fct_facteur_commune --> gold_commune_combustible
    fct_facteur_commune --> gold_commune_combustible_saison
    fct_facteur_commune_saison --> gold_commune_combustible_saison
    fct_commune_jour --> gold_commune_jour
    fct_feu --> gold_commune_jour
    fct_facteur_commune --> gold_commune_route
    fct_commune_saison --> gold_commune_saison
    fct_facteur_commune --> gold_commune_tourisme
    gold_commune_combustible_saison --> gold_evaluation_regles
    gold_commune_jour --> gold_evaluation_regles
    gold_commune_route --> gold_evaluation_regles
    gold_commune_saison --> gold_evaluation_regles
    gold_commune_tourisme --> gold_evaluation_regles
    fct_feu --> gold_feu_cause
    gold_commune_combustible_saison --> gold_indice_causalite
    gold_commune_route --> gold_indice_causalite
    gold_commune_saison --> gold_indice_causalite
    gold_commune_tourisme --> gold_indice_causalite
    fct_niveau_mdf --> gold_mdf_jour
    int_carreau_commune --> pont_carreau_commune
```

## Toutes les tables

| Table | Couche | Producteur | Tables lues |
| --- | --- | --- | --- |
| `dim_carreau` | gold | `etoile` | `dim_maille_meteo`, `silver_carreau_dfci` |
| `dim_cause` | gold | `etoile` | `silver_ref_cause` |
| `dim_commune` | gold | `etoile` | `dim_departement`, `int_commune`, `int_commune_version`, `silver_evenement_commune`, `silver_mouvement_commune` |
| `dim_date` | gold | `etoile` | `silver_jour_ferie`, `silver_vacances_scolaires` |
| `dim_departement` | gold | `etoile` | `silver_admin_departement` |
| `dim_facteur` | gold | `etoile` | — |
| `dim_maille_meteo` | gold | `etoile` | `silver_maille_sim2` |
| `dim_source` | gold | `etoile` | `meta_chargement` |
| `fct_commune_jour` | gold | `etoile` | `dim_commune`, `dim_date`, `dim_departement`, `dim_source`, `fct_feu`, `fct_niveau_mdf`, `int_ifm_commune_jour`, `int_niveau_mdf_commune_jour` |
| `fct_commune_saison` | gold | `etoile` | `dim_cause`, `dim_commune`, `dim_date`, `dim_source`, `fct_feu` |
| `fct_detection_satellite` | gold | `etoile` | `dim_commune`, `dim_source`, `int_commune`, `int_detection_effis`, `silver_surface_brulee_effis` |
| `fct_facteur_commune` | gold | `etoile` | `dim_commune`, `dim_facteur`, `dim_source`, `int_commune`, `int_foret_brulee_commune_effis`, `int_foret_commune_bdforet`, `int_foret_commune_clc`, `int_foret_commune_ocsge`, `int_old_commune`, `int_route_foret_commune`, `int_trafic_foret_commune_2019`, `silver_commune`, `silver_logement`, `silver_tourisme` |
| `fct_facteur_commune_saison` | gold | `etoile` | `dim_commune`, `dim_facteur`, `dim_source`, `fct_facteur_commune`, `int_foret_brulee_commune_saison_effis` |
| `fct_feu` | gold | `etoile` | `dim_cause`, `dim_departement`, `dim_source`, `int_commune_version`, `silver_feu` |
| `fct_intervention_sdis` | gold | `etoile` | `dim_departement`, `dim_source`, `silver_intervention_sdis` |
| `fct_meteo_maille_jour` | gold | `etoile` | `dim_maille_meteo`, `dim_source`, `int_ifm_maille_jour`, `silver_meteo_sim2` |
| `fct_niveau_mdf` | gold | `etoile` | `dim_departement`, `dim_source`, `silver_niveau_mdf` |
| `gold_commune_combustible` | gold | `marts` | `dim_commune`, `dim_facteur`, `fct_facteur_commune` |
| `gold_commune_combustible_saison` | gold | `marts` | `dim_commune`, `dim_facteur`, `fct_facteur_commune`, `fct_facteur_commune_saison` |
| `gold_commune_jour` | gold | `marts` | `dim_commune`, `dim_date`, `fct_commune_jour`, `fct_feu` |
| `gold_commune_route` | gold | `marts` | `dim_commune`, `dim_facteur`, `fct_facteur_commune` |
| `gold_commune_saison` | gold | `marts` | `dim_commune`, `fct_commune_saison` |
| `gold_commune_tourisme` | gold | `marts` | `dim_commune`, `dim_facteur`, `fct_facteur_commune` |
| `gold_evaluation_regles` | gold | `indicateurs` | `gold_commune_combustible_saison`, `gold_commune_jour`, `gold_commune_route`, `gold_commune_saison`, `gold_commune_tourisme` |
| `gold_feu_cause` | gold | `marts` | `dim_cause`, `dim_commune`, `dim_date`, `dim_departement`, `fct_feu` |
| `gold_indice_causalite` | gold | `indicateurs` | `gold_commune_combustible_saison`, `gold_commune_route`, `gold_commune_saison`, `gold_commune_tourisme` |
| `gold_mdf_jour` | gold | `marts` | `dim_date`, `dim_departement`, `fct_niveau_mdf` |
| `int_carreau_commune` | int | `carreau` | `int_commune`, `int_foret_commune`, `silver_carreau_dfci` |
| `int_commune` | int | `territoire` | `silver_admin_commune`, `silver_commune`, `silver_logement` |
| `int_commune_maille` | int | `meteo` | `int_commune`, `int_foret_commune`, `silver_maille_sim2` |
| `int_commune_version` | int | `territoire` | `silver_evenement_commune`, `silver_passage_commune` |
| `int_detection_effis` | int | `rapprochement` | `int_rapprochement_feu_effis`, `silver_surface_brulee_effis` |
| `int_foret_brulee_commune_effis` | int | `foret` | `int_commune`, `int_foret_brulee_commune_saison_effis` |
| `int_foret_brulee_commune_saison_effis` | int | `foret` | `int_foret_brulee_morceau_effis`, `silver_foret` |
| `int_foret_brulee_morceau_effis` | int | `foret` | `int_commune`, `silver_foret`, `silver_surface_brulee_effis` |
| `int_foret_commune` | int | `foret` | `int_commune`, `silver_foret` |
| `int_foret_commune_bdforet` | int | `foret` | `int_commune`, `int_foret_commune`, `silver_foret` |
| `int_foret_commune_clc` | int | `foret` | `int_commune`, `int_foret_morceau_clc`, `silver_clc` |
| `int_foret_commune_ocsge` | int | `foret` | `int_commune`, `int_foret_morceau_ocsge`, `silver_ocsge` |
| `int_foret_morceau_clc` | int | `foret` | `int_commune`, `silver_clc` |
| `int_foret_morceau_ocsge` | int | `foret` | `int_commune`, `silver_ocsge` |
| `int_ifm_commune_jour` | int | `meteo` | `int_commune_maille`, `int_ifm_maille_jour` |
| `int_ifm_maille_jour` | int | `meteo` | — |
| `int_niveau_mdf_commune_jour` | int | `meteo` | `int_commune`, `silver_niveau_mdf` |
| `int_old_commune` | int | `carreau` | `int_commune`, `silver_zone_old` |
| `int_rapprochement_feu_effis` | int | `rapprochement` | `int_commune`, `silver_feu`, `silver_surface_brulee_effis` |
| `int_route_foret_commune` | int | `foret` | `int_commune`, `int_zone_foret_commune`, `silver_carreau_dfci`, `silver_route` |
| `int_trafic_foret_commune_2019` | int | `foret` | `int_commune`, `int_zone_foret_commune`, `silver_carreau_dfci`, `silver_tmja` |
| `int_trafic_foret_commune_2024` | int | `foret` | `int_commune`, `int_zone_foret_commune`, `silver_carreau_dfci`, `silver_tmja` |
| `int_zone_foret_commune` | int | `foret` | `int_foret_commune` |
| `meta_scd_attribut` | meta | `etoile` | — |
| `pont_carreau_commune` | gold | `etoile` | `dim_carreau`, `dim_commune`, `dim_source`, `int_carreau_commune` |
| `silver_admin_commune` | silver | `ADMIN` | — |
| `silver_admin_departement` | silver | `ADMIN` | — |
| `silver_carreau_dfci` | silver | `DFCI` | — |
| `silver_clc` | silver | `CLC` | — |
| `silver_commune` | silver | `GEOAPI` | — |
| `silver_emprise` | silver | `ADMIN` | `silver_admin_departement` |
| `silver_evenement_commune` | silver | `COG` | — |
| `silver_feu` | silver | `BDIFF` | `silver_passage_commune` |
| `silver_foret` | silver | `BDFORET` | — |
| `silver_intervention_sdis` | silver | `ISDIS` | — |
| `silver_jour_ferie` | silver | `FERIES` | — |
| `silver_logement` | silver | `RP` | — |
| `silver_maille_sim2` | silver | `SIM2` | `silver_emprise` |
| `silver_meteo_sim2` | silver | `SIM2` | — |
| `silver_mouvement_commune` | silver | `COG` | — |
| `silver_niveau_mdf` | silver | `MDF` | — |
| `silver_ocsge` | silver | `OCSGE` | — |
| `silver_passage_commune` | silver | `COG` | — |
| `silver_ref_cause` | silver | `BDIFF` | — |
| `silver_route` | silver | `BDTOPO` | — |
| `silver_surface_brulee_effis` | silver | `EFFIS` | — |
| `silver_tmja` | silver | `TMJA` | — |
| `silver_tourisme` | silver | `TOUR` | — |
| `silver_vacances_scolaires` | silver | `CALSCOL` | — |
| `silver_zone_old` | silver | `OLD` | — |
| `v_commune_courante` | vue | `etoile` | `dim_commune` |
| `v_commune_jour` | vue | `etoile` | `dim_commune`, `dim_date`, `dim_departement`, `dim_source`, `fct_commune_jour` |
| `v_detection_satellite_courante` | vue | `etoile` | `dim_commune`, `fct_detection_satellite`, `v_commune_courante` |
| `v_feu` | vue | `etoile` | `dim_cause`, `dim_commune`, `dim_date`, `dim_departement`, `dim_source`, `fct_commune_jour`, `fct_feu` |
| `v_feu_courante` | vue | `etoile` | `dim_commune`, `fct_feu`, `v_commune_courante`, `v_feu` |
| `v_niveau_mdf` | vue | `etoile` | `dim_date`, `dim_departement`, `dim_source`, `fct_niveau_mdf` |
